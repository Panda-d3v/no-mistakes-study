import json
import tempfile
import unittest
from pathlib import Path
from no_mistakes.storage import write_json,read_json,atomic_bytes,run_lock,sha_file
from no_mistakes.generate import capture_job
from no_mistakes.jobs import schedule
from no_mistakes.extract import prompt_signature
from no_mistakes.config import load_config
from no_mistakes.ollama_client import Ollama,TransportFailure

class FakeClient(Ollama):
    calls=0
    def iter_response_bytes(self,path,body):
        yield self.request_bytes(path,body)
    def request_bytes(self,path,body=None):
        self.calls+=1
        return json.dumps(dict(done=True,model='qwen3.5:9b',message={'thinking':'Synthetic fixture: identity returns its input.','content':'def f(x):\n return x\n'},
            prompt_eval_count=10,eval_count=8,total_duration=1000000000,done_reason='stop')).encode()

class FailClient(FakeClient):
    def request_bytes(self,path,body=None):
        self.calls+=1
        raise TransportFailure('offline')

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def setup_job(self):
        m={'config':load_config('configs/main.yaml'),'run_id':'test','benchmark':{'version':'v-test'}}
        task={'prompt':'def f(x):\n """Identity."""\n','entry_point':'f'}
        task['signature']=prompt_signature(task['prompt'],'f')
        write_json(self.root/'model.json',{'model_digest':'unit-test-only'})
        return m,task,schedule(['Synthetic/1'],1,2)[0]
    def test_atomic_roundtrip(self):write_json(self.root/'x',{'a':'é'});self.assertEqual(read_json(self.root/'x'),{'a':'é'})
    def test_never_overwrite(self):
        write_json(self.root/'x',{'a':1})
        with self.assertRaises(FileExistsError):write_json(self.root/'x',{'a':2})
        self.assertEqual(read_json(self.root/'x'),{'a':1})
    def test_no_partial_file(self):
        atomic_bytes(self.root/'x',b'a'*10000);self.assertEqual(len((self.root/'x').read_bytes()),10000)
        self.assertEqual([p.name for p in self.root.iterdir()],['x'])
    def test_single_writer(self):
        with run_lock(self.root):
            with self.assertRaises(RuntimeError):
                with run_lock(self.root):pass
    def test_capture_and_resume_no_new_request(self):
        m,t,j=self.setup_job();client=FakeClient();r=capture_job(self.root,m,t,j,client)
        self.assertEqual(client.calls,1);self.assertEqual(r,capture_job(self.root,m,t,j,client));self.assertEqual(client.calls,1)
    def test_raw_saved_exactly(self):
        m,t,j=self.setup_job();c=FakeClient();r=capture_job(self.root,m,t,j,c)
        self.assertEqual((self.root/r['raw_response_path']).read_bytes(),FakeClient().request_bytes('/api/chat'))
    def test_recover_between_raw_and_record(self):
        m,t,j=self.setup_job();c=FakeClient();r=capture_job(self.root,m,t,j,c)
        (self.root/'raw'/j['job_id']/'record.json').unlink()
        capture_job(self.root,m,t,j,c);self.assertEqual(c.calls,1)
    def test_fixed_retry_budget(self):
        m,t,j=self.setup_job();c=FailClient();self.assertIsNone(capture_job(self.root,m,t,j,c,sleep=lambda _:None))
        self.assertEqual(c.calls,4);self.assertIsNone(capture_job(self.root,m,t,j,c,sleep=lambda _:None));self.assertEqual(c.calls,4)
    def test_checksum_detects_tamper(self):
        m,t,j=self.setup_job();c=FakeClient();r=capture_job(self.root,m,t,j,c)
        (self.root/r['raw_response_path']).write_bytes(b'bad')
        with self.assertRaises(RuntimeError):capture_job(self.root,m,t,j,c)
    def test_request_tamper(self):
        m,t,j=self.setup_job();c=FakeClient();capture_job(self.root,m,t,j,c)
        (self.root/'raw'/j['job_id']/'request.json').write_text('{}')
        with self.assertRaises(RuntimeError):capture_job(self.root,m,t,j,c)
