"""Synthetic contract tests. Solutions are never executed on the host."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from no_mistakes.storage import write_json,atomic_bytes,sha_file,read_json
from no_mistakes.prompts import digest
from no_mistakes.jobs import schedule
from no_mistakes.config import load_config
from no_mistakes.extract import prompt_signature,restore_extracted
from no_mistakes.generate import capture_job,source_hash,completeness
from no_mistakes.evaluate import evaluate
from no_mistakes.analyze import analyze
from test_storage import FakeClient

class PipelineTests(unittest.TestCase):
    def fixture(self,root):
        run=root/'synthetic-test';run.mkdir()
        c=load_config('configs/main.yaml')
        prompt='def f(x):\n """Identity."""\n'
        tasks={f'Synthetic/{i}':dict(task_id=f'Synthetic/{i}',prompt=prompt,entry_point='f',signature=prompt_signature(prompt,'f')) for i in range(8)}
        jobs=schedule(tasks,1,c['order_seed'])
        atomic_bytes(run/'benchmark.jsonl',b'synthetic test bytes; never used as a benchmark\n')
        m=dict(run_id=run.name,stage='pilot',config=c,config_hash=digest(c),source_hash=source_hash(),tasks_hash=digest(tasks),
               jobs_hash=digest(jobs),expected_jobs=len(jobs),repetitions=1,benchmark={'name':'humaneval','version':'synthetic-test','sha256':sha_file(run/'benchmark.jsonl')})
        write_json(run/'tasks.json',tasks);write_json(run/'jobs.json',jobs);write_json(run/'manifest.json',m)
        write_json(run/'model.json',{'model_digest':'synthetic-test'})
        image={'id':'sha256:synthetic-test','repo_digests':[],'image':c['sandbox']['image']}
        write_json(run/'sandbox_validation.json',{'image':image})
        for j in jobs:capture_job(run,m,tasks[j['task_id']],j,FakeClient())
        return run,jobs,image
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_full_stages_and_figures(self):
        run,jobs,image=self.fixture(self.root)
        def evaluator(payload,*args):
            ok=0 if payload['job_id']==jobs[0]['job_id'] else 1
            return dict(job_id=payload['job_id'],base_test_status='pass' if ok else 'fail',plus_test_status='pass' if ok else 'fail',correct=ok,failure_category=None if ok else 'wrong_answer_or_runtime'),{'synthetic':True}
        with patch('no_mistakes.evaluate.image_identity',return_value=image),patch('no_mistakes.evaluate.run_container',side_effect=evaluator):
            evaluate(run,'test-v1')
        out=self.root/'analysis'
        result=analyze(run,'test-v1',out)
        self.assertEqual(result['status'],'complete')
        for ext in ['pdf','svg','png']:self.assertEqual(len(list((out/'figures').glob('*.'+ext))),4)
        report=(out/'report.md').read_text()
        self.assertIn('C5 - B0',report)
        self.assertIn('think:true',report)
        self.assertIn('context 16384',report)
        self.assertIn('maximum output 8192',report)
        self.assertEqual(completeness(run,'test-v1')['expected'],80)
    def test_incomplete_generates_only_missingness(self):
        run,_,_=self.fixture(self.root);out=self.root/'analysis'
        result=analyze(run,'not-evaluated',out)
        self.assertEqual(result['status'],'incomplete');self.assertFalse((out/'summary.csv').exists())
        self.assertFalse((out/'figures').exists());self.assertTrue((out/'sensitivity.csv').exists())
    def test_restore_extracted_without_contacting_model(self):
        run,jobs,_=self.fixture(self.root)
        record=read_json(run/'raw'/jobs[0]['job_id']/'record.json')
        (run/record['extracted_code_path']).unlink()
        self.assertEqual(restore_extracted(run)['restored'],1)
        self.assertEqual(restore_extracted(run)['restored'],0)
    def test_evaluation_infrastructure_not_incorrect(self):
        run,_,image=self.fixture(self.root)
        with patch('no_mistakes.evaluate.image_identity',return_value=image),patch('no_mistakes.evaluate.run_container',return_value=(None,{'error':'offline'})):
            with self.assertRaises(RuntimeError):evaluate(run,'test-v1')
        self.assertEqual(len(list((run/'evaluations'/'test-v1').glob('*.json'))),2)
    def test_bad_evaluation_schema_refused(self):
        run,jobs,image=self.fixture(self.root)
        bad={'job_id':jobs[0]['job_id'],'correct':1,'base_test_status':'fail','plus_test_status':'pass'}
        with patch('no_mistakes.evaluate.image_identity',return_value=image),patch('no_mistakes.evaluate.run_container',return_value=(bad,{})):
            with self.assertRaises(RuntimeError):evaluate(run,'test-v1')
