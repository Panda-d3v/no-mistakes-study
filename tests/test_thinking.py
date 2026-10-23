"""Thinking-mode contract checks using synthetic API responses only."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from no_mistakes.config import load_config,validate
from no_mistakes.ollama_client import Ollama
from no_mistakes.generate import capture_job,validate_warmup,validate_thinking_support
from no_mistakes.extract import prompt_signature
from no_mistakes.jobs import schedule
from no_mistakes.storage import read_json,write_json
import test_storage as support

class ThinkingTests(unittest.TestCase):
    def setUp(self):
        self.c=load_config('configs/main.yaml')
    def fixture(self,config=None):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        task=dict(prompt='def f(x):\n """Identity."""\n',entry_point='f')
        task['signature']=prompt_signature(task['prompt'],'f')
        write_json(root/'model.json',{'model_digest':'synthetic-thinking-test'})
        return root,dict(config=config or self.c,run_id='thinking-test',benchmark={'version':'synthetic'}),task,schedule(['Synthetic/1'],1,7)[0]
    def test_primary_settings(self):
        self.assertIs(self.c['think'],True)
        self.assertEqual(self.c['options']['num_predict'],8192)
        self.assertEqual(self.c['options']['num_ctx'],16384)
        self.assertGreaterEqual(self.c['request_timeout_seconds'],1800)
    def test_api_enables_thinking(self):
        payload=Ollama().chat_body(self.c,[{'role':'user','content':'test'}],7)
        self.assertIs(payload['think'],True);self.assertIs(payload['stream'],False)
        self.assertEqual(payload['options']['seed'],7)
    def test_historical_nonthinking_payload(self):
        c=load_config('protocol/superseded/nonthinking-main.yaml')
        self.assertIs(Ollama().chat_body(c,[],7)['think'],False)
    def test_ambiguous_mode_rejected(self):
        for value in [None,1,'true','high']:
            c=copy.deepcopy(self.c);c['think']=value
            with self.subTest(value=value),self.assertRaises(ValueError):validate(c)
    def test_old_budget_rejected_in_thinking_study(self):
        c=copy.deepcopy(self.c);c['options']['num_predict']=1024
        with self.assertRaises(ValueError):validate(c)
    def test_advertised_supported_boolean(self):
        validate_thinking_support({'show':{'thinking':{'values':[False,True]}}},True)
    def test_advertised_unsupported_boolean(self):
        for values in [[False],['high'],[1]]:
            with self.subTest(values=values),self.assertRaises(RuntimeError):
                validate_thinking_support({'show':{'thinking':{'values':values}}},True)
    def test_older_metadata_requires_warmup_evidence(self):
        validate_thinking_support({'show':{'capabilities':['thinking'] }},True)
        with self.assertRaises(RuntimeError):validate_warmup({'done':True,'message':{'content':'def f(): pass'}},True)
    def test_warmup_requires_both_fields(self):
        validate_warmup({'done':True,'done_reason':'stop','message':{'thinking':'Synthetic fixture','content':'def f(): pass'}},True)
    def test_warmup_truncation_refused(self):
        with self.assertRaises(RuntimeError):validate_warmup({'done':True,'done_reason':'length','message':{'thinking':'Synthetic','content':'def f(): pass'}},True)
    def test_nonthinking_warmup_rejects_thinking(self):
        with self.assertRaises(RuntimeError):validate_warmup({'done':True,'message':{'thinking':'Synthetic','content':'def f(): pass'}},False)
    def test_saved_thinking_is_separate_from_extracted_code(self):
        root,m,t,j=self.fixture();r=capture_job(root,m,t,j,support.FakeClient())
        self.assertTrue(r['thinking_present']);self.assertTrue(r['think_requested']);self.assertGreater(r['thinking_characters'],0)
        raw=json.loads((root/r['raw_response_path']).read_bytes())
        self.assertIn('thinking',raw['message'])
        self.assertEqual((root/r['extracted_code_path']).read_text(),raw['message']['content'])
        self.assertNotIn(raw['message']['thinking'],(root/r['extracted_code_path']).read_text())
    def test_truncated_thinking_only_response_is_scored_invalid_without_retry(self):
        class ThinkingOnly(support.FakeClient):
            def request_bytes(self,path,body=None):
                self.calls+=1
                return json.dumps(dict(done=True,done_reason='length',message={'thinking':'Synthetic truncated fixture','content':''},eval_count=8192)).encode()
        root,m,t,j=self.fixture();client=ThinkingOnly();r=capture_job(root,m,t,j,client)
        self.assertEqual(client.calls,1);self.assertTrue(r['truncated']);self.assertFalse(r['syntax_valid'])
        self.assertEqual(r['extraction_status'],'invalid');self.assertIsNone(r['correct'])
    def test_empty_thinking_on_scored_response_is_retained_without_resampling(self):
        class NoThinking(support.FakeClient):
            def request_bytes(self,path,body=None):
                d=json.loads(super().request_bytes(path,body));d['message'].pop('thinking')
                return json.dumps(d).encode()
        root,m,t,j=self.fixture();client=NoThinking();r=capture_job(root,m,t,j,client)
        self.assertFalse(r['thinking_present']);self.assertTrue(r['think_requested']);self.assertEqual(client.calls,1)
    def test_unexpected_thinking_in_nonthinking_run_preserved_and_halted(self):
        c=load_config('protocol/superseded/nonthinking-main.yaml')
        root,m,t,j=self.fixture(c)
        with self.assertRaises(RuntimeError):capture_job(root,m,t,j,support.FakeClient())
        self.assertTrue((root/'raw'/j['job_id']/'response.body').exists())
        self.assertFalse((root/'raw'/j['job_id']/'record.json').exists())
