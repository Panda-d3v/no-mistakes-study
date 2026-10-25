"""Synthetic streaming protocol and recovery tests; no model calls/code execution."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from no_mistakes.ollama_client import (Ollama,StreamAccumulator,parse_response,
    TransportFailure,IncompleteStream,StreamProtocolError)
from no_mistakes.generate import capture_job,verify_record,generate
from no_mistakes.storage import read_json,write_json
import test_storage as storage_support
from test_storage import FakeClient


def packets(thinking='synthetic reasoning',content='def f(x):\n return x\n',reason='stop'):
    return [dict(model='qwen3.5:9b',done=False,message={'role':'assistant','thinking':thinking}),
            dict(model='qwen3.5:9b',done=False,message={'role':'assistant','content':content}),
            dict(model='qwen3.5:9b',done=True,done_reason=reason,message={'role':'assistant','content':''},
                 eval_count=23,total_duration=1000000000)]


def encoded(rows):
    return b''.join(json.dumps(r,ensure_ascii=False).encode()+b'\n' for r in rows)


class PacketClient(FakeClient):
    def __init__(self,chunks):self.chunks=chunks;self.calls=0
    def iter_response_bytes(self,path,body):
        self.calls+=1
        for chunk in self.chunks:
            if isinstance(chunk,Exception):raise chunk
            yield chunk


class ParserTests(unittest.TestCase):
    def test_arbitrary_byte_boundaries_unicode_and_separate_fields(self):
        raw=encoded(packets('π thought','def f(x):\n # naïve\n return x\n'))
        parser=StreamAccumulator()
        for byte in raw:parser.feed(bytes([byte]))
        result=parser.finish()
        self.assertEqual(result['message']['thinking'],'π thought')
        self.assertEqual(result['message']['content'],'def f(x):\n # naïve\n return x\n')
        self.assertEqual(result['eval_count'],23)

    def test_terminal_deltas_are_included_once(self):
        rows=packets('think','def f(x):\n');rows[-1]['message'].update(thinking=' more',content=' return x\n')
        result=parse_response(encoded(rows),True)
        self.assertEqual(result['message']['thinking'],'think more')
        self.assertEqual(result['message']['content'],'def f(x):\n return x\n')

    def test_no_terminal_newline_needed(self):
        self.assertTrue(parse_response(encoded(packets()).rstrip(b'\n'),True)['done'])

    def test_missing_terminal_is_infrastructure_failure(self):
        with self.assertRaises(IncompleteStream):parse_response(encoded(packets()[:-1]),True)

    def test_malformed_packet_is_protocol_error(self):
        with self.assertRaises(StreamProtocolError):parse_response(b'{bad}\n',True)

    def test_server_error_is_transport_failure(self):
        with self.assertRaises(TransportFailure):parse_response(b'{"error":"server failure"}\n',True)

    def test_extra_data_after_terminal_is_rejected(self):
        with self.assertRaises(StreamProtocolError):parse_response(encoded(packets()+packets()),True)

    def test_field_type_or_role_or_model_change_rejected(self):
        for replacement in [{'content':None},{'thinking':[]},{'role':'user'}]:
            rows=packets();rows[1]['message']=replacement
            with self.subTest(replacement=replacement),self.assertRaises(StreamProtocolError):
                parse_response(encoded(rows),True)
        rows=packets();rows[-1]['model']='other'
        with self.assertRaises(StreamProtocolError):parse_response(encoded(rows),True)

    def test_historical_nonstream_response_stays_supported(self):
        raw=FakeClient().request_bytes('/api/chat')
        self.assertEqual(parse_response(raw,False),json.loads(raw))


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.support=storage_support.StorageTests();self.support.setUp();self.addCleanup(self.support.doCleanups)
        self.root=self.support.root;self.m,self.t,self.j=self.support.setup_job()

    def capture(self,client):return capture_job(self.root,self.m,self.t,self.j,client,sleep=lambda _:None)

    def test_only_final_code_extracted_all_raw_bytes_and_events_saved(self):
        raw=encoded(packets('def f(x):\n return WRONG_THINKING\n'))
        client=PacketClient([raw[:31],raw[31:]])
        record=self.capture(client)
        self.assertEqual(client.calls,1)
        self.assertEqual((self.root/record['raw_response_path']).read_bytes(),raw)
        self.assertEqual((self.root/record['raw_stream_path']).read_bytes(),raw)
        self.assertNotIn('WRONG_THINKING',(self.root/record['extracted_code_path']).read_text())
        events=[json.loads(line) for line in (self.root/record['stream_events_path']).read_bytes().splitlines()]
        self.assertEqual([e['chunk_bytes'] for e in events],[31,len(raw)-31])
        self.assertEqual(events[-1]['received_bytes'],len(raw))
        verify_record(self.root,self.m,self.t,self.j,record)

    def test_bytes_are_on_disk_before_next_chunk(self):
        raw=encoded(packets());path=self.root/'raw'/self.j['job_id']/'attempt-00.stream.body'
        class Observe(PacketClient):
            def iter_response_bytes(inner,path_arg,body):
                inner.calls+=1;yield raw[:20]
                self.assertEqual(path.read_bytes(),raw[:20])
                yield raw[20:]
        self.capture(Observe([]))

    def test_partial_transports_preserved_fixed_retry_budget(self):
        raw=encoded(packets()[:-1]);client=PacketClient([raw,TransportFailure('connection reset')])
        self.assertIsNone(self.capture(client));self.assertEqual(client.calls,4)
        folder=self.root/'raw'/self.j['job_id']
        self.assertEqual(len(list(folder.glob('*.stream.body'))),4)
        self.assertFalse((folder/'response.body').exists())
        self.assertIsNone(self.capture(client));self.assertEqual(client.calls,4)
        for path in folder.glob('*.stream.body'):self.assertEqual(path.read_bytes(),raw)

    def test_partial_json_and_unicode_disconnects_remain_infrastructure(self):
        raw=encoded(packets()[:-1])+b'{"message":{"thinking":"\xcf'
        client=PacketClient([raw,TransportFailure('connection reset')])
        self.assertIsNone(self.capture(client));self.assertEqual(client.calls,4)
        folder=self.root/'raw'/self.j['job_id']
        self.assertEqual((folder/'attempt-00.stream.body').read_bytes(),raw)

    def test_terminal_packet_survives_transport_tail_error(self):
        raw=encoded(packets());client=PacketClient([raw,TransportFailure('tail reset')])
        record=self.capture(client);self.assertEqual(client.calls,1)
        self.assertEqual((self.root/record['raw_response_path']).read_bytes(),raw)

    def test_malformed_success_is_preserved_without_retry(self):
        client=PacketClient([b'{bad}\n'])
        with self.assertRaises(StreamProtocolError):self.capture(client)
        self.assertEqual(client.calls,1)
        folder=self.root/'raw'/self.j['job_id']
        self.assertEqual((folder/'attempt-00.stream.body').read_bytes(),b'{bad}\n')
        self.assertEqual(read_json(folder/'attempt-00.json')['status'],'protocol_error')
        with self.assertRaises(StreamProtocolError):self.capture(client)
        self.assertEqual(client.calls,1)

    def test_recovery_of_complete_stream_never_calls_model(self):
        record=self.capture(PacketClient([encoded(packets())]));folder=self.root/'raw'/self.j['job_id']
        (folder/'record.json').unlink();(folder/'response.body').unlink()
        client=PacketClient([TransportFailure('must not call')])
        recovered=self.capture(client);self.assertEqual(client.calls,0)
        self.assertEqual(record,recovered)

    def test_unlogged_partial_crash_consumes_attempt(self):
        folder=self.root/'raw'/self.j['job_id'];folder.mkdir(parents=True)
        (folder/'attempt-00.stream.body').write_bytes(encoded(packets()[:-1]))
        (folder/'attempt-00.stream-events.jsonl').write_bytes(b'')
        client=PacketClient([encoded(packets())]);self.capture(client)
        self.assertEqual(client.calls,1)
        self.assertEqual(read_json(folder/'attempt-00.json')['status'],'interrupted_stream')
        self.assertTrue((folder/'attempt-01.stream.body').exists())

    def test_thinking_only_budget_exhaustion_retained_not_retried(self):
        record=self.capture(PacketClient([encoded(packets('thinking only','','length'))]))
        self.assertTrue(record['truncated']);self.assertEqual(record['answer_characters'],0)
        self.assertFalse(record['syntax_valid']);self.assertEqual(record['extraction_status'],'invalid')

    def test_stream_event_tampering_detected(self):
        record=self.capture(PacketClient([encoded(packets())]))
        (self.root/record['stream_events_path']).write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'Stream artifact'):self.capture(PacketClient([]))

    def test_fences_can_span_packets_and_are_extracted_only_when_complete(self):
        rows=packets('def f(x): return WRONG','```py')
        rows.insert(2,dict(done=False,message={'content':'thon\ndef f(x):\n return x\n`'}))
        rows[-1]['message']['content']='``\n'
        record=self.capture(PacketClient([encoded(rows)]))
        self.assertEqual(record['extraction_status'],'single_python_fence')
        self.assertEqual((self.root/record['extracted_code_path']).read_text(),'def f(x):\n return x\n')

    def test_warmup_recovery_cannot_invent_resource_telemetry(self):
        identity=dict(model_digest='unit-test-only',show={},version={})
        (self.root/'model.json').write_text(json.dumps(identity))
        image={'id':'synthetic'}
        write_json(self.root/'sandbox_validation.json',{'image':image,'result':{'ok':True}})
        (self.root/'warmup.stream.body').write_bytes(encoded(packets()))
        client=PacketClient([])
        with patch('no_mistakes.generate.verify_run',return_value=({**self.m,'pilot_freeze':None,'stage':'pilot'},{},[])),\
             patch('no_mistakes.evaluate.image_identity',return_value=image),\
             patch('no_mistakes.generate.Ollama',return_value=client),\
             patch.object(client,'identity',return_value=identity):
            with self.assertRaisesRegex(RuntimeError,'resource telemetry lost after crash'):
                generate(self.root)
        self.assertEqual(client.calls,0)
        self.assertFalse((self.root/'warmup-resources.json').exists())


class HttpDeadlineTests(unittest.TestCase):
    def test_streaming_cannot_extend_overall_deadline(self):
        class Response:
            status=200
            def isclosed(self):return False
            def read1(self,n):return b'{"done":false}\n'
        class Socket:
            def settimeout(self,value):self.timeout=value
        class Connection:
            def __init__(self,*args,**kwargs):self.sock=Socket()
            def request(self,*args,**kwargs):pass
            def getresponse(self):return Response()
            def close(self):pass
        with patch('no_mistakes.ollama_client.http.client.HTTPConnection',Connection),patch('no_mistakes.ollama_client.time.monotonic',side_effect=[0,0,1801]):
            with self.assertRaisesRegex(TransportFailure,'Overall streaming request deadline'):
                list(Ollama(timeout=1800).iter_response_bytes('/api/chat',{}))
