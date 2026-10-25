"""Synthetic workflow/recovery tests; never empirical observations or host execution."""
from contextlib import ExitStack
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from no_mistakes import incremental as inc
from no_mistakes.analyze import collect,infer,holm
from no_mistakes.extract import prompt_signature
from no_mistakes.generate import capture_job,verify_run
from no_mistakes.ollama_client import TransportFailure,RuntimeChanged,StreamProtocolError
from no_mistakes.resources import ResourceMonitor
from no_mistakes.storage import atomic_bytes,read_json,write_json,sha_file,run_lock
from test_storage import FakeClient
import test_storage as storage_support
from test_streaming import packets,encoded,PacketClient
from helpers import synthetic_rows


class PinnedFake(FakeClient):
    """Metadata and final responses are synthetic; no network requests."""
    def identity(self,model):
        return dict(model_name=model,model_digest=inc.MODEL_DIGEST,
                    show={'thinking':{'values':[True,False]}},version={'version':'synthetic-test'})


def resource_sample(monitor):
    monitor._append(dict(available=True,monotonic=time.monotonic(),wall_time=time.time(),
        ram_available_bytes=8*1024**3,ram_total_bytes=24*1024**3,
        swap_used_bytes=0,disk_free_bytes=64*1024**3,cpu_percent=0,gpu={'available':False}))


class IncrementalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.run=self.root/'runs'/'first-pass'
        self.dataset=self.root/'synthetic.jsonl';self.dataset.write_bytes(b'synthetic fixture only\n')
        prompt='def f(x):\n """Identity."""\n'
        self.tasks={f'Synthetic/{i}':dict(task_id=f'Synthetic/{i}',prompt=prompt,entry_point='f',signature=prompt_signature(prompt,'f')) for i in range(4)}
        benchmark=dict(name='humaneval',version='synthetic-test',sha256=sha_file(self.dataset),task_count=4)
        self.client=PinnedFake();self.client.calls=0
        self.image={'id':'sha256:synthetic-test','image':'no-mistakes-eval:0.1.1','repo_digests':[]}
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        for target,value in [('no_mistakes.generate.load_benchmark',(self.tasks,benchmark,self.dataset)),
                             ('no_mistakes.generate.snapshot',{'synthetic':True}),
                             ('no_mistakes.incremental.REPORTS',self.root/'reports'),
                             ('no_mistakes.incremental.Ollama',None),
                             ('no_mistakes.evaluate.image_identity',self.image)]:
            if target.endswith('.Ollama'):
                self.stack.enter_context(patch(target,return_value=self.client))
            elif target.endswith('.REPORTS'):self.stack.enter_context(patch(target,value))
            else:self.stack.enter_context(patch(target,return_value=value))
        self.stack.enter_context(patch.object(ResourceMonitor,'_sample_once',resource_sample))
        self.stack.enter_context(patch('no_mistakes.plots.make_plots'))
        self.stack.enter_context(patch('no_mistakes.evaluate.run_container',side_effect=self.container))
        self.stack.enter_context(patch('sys.stdout',new_callable=io.StringIO))

    def container(self,payload,*args):
        if payload.get('selftest'):return {'ok':True,'evalplus_patch':{'synthetic':True}},{'synthetic':True}
        return dict(job_id=payload['job_id'],correct=1,base_test_status='pass',plus_test_status='pass',failure_category=None),{'synthetic':True}

    def test_append_resume_and_reuse_baseline_without_resampling(self):
        first=inc.run_experiment(self.run,['No mistakes.'],max_new=1,batch_size=1)
        self.assertEqual((first['planned'],first['generated'],first['evaluated']),(8,1,1))
        self.assertEqual(self.client.calls,2)  # one unscored warm-up, one scored response
        records={str(p):p.read_bytes() for p in self.run.glob('raw/*/record.json')}
        status=inc.run_experiment(self.run,['No mistakes.'])
        self.assertEqual((status['generated'],status['evaluated']),(8,8))
        self.assertEqual(self.client.calls,9)
        for path,data in records.items():self.assertEqual(Path(path).read_bytes(),data)
        baseline={str(p):p.read_bytes() for p in self.run.glob('raw/*/record.json') if read_json(p)['condition_id']=='B0'}
        status=inc.run_experiment(self.run,['NO MISTAKES.'])
        self.assertEqual((status['planned'],status['generated'],status['evaluated']),(12,12,12))
        self.assertEqual(self.client.calls,13)  # four new C8 jobs, zero new B0 jobs
        for path,data in baseline.items():self.assertEqual(Path(path).read_bytes(),data)
        inc.run_experiment(self.run)  # omitted selection resumes the union; already complete
        self.assertEqual(self.client.calls,13)
        manifests=list((self.root/'reports').rglob('analysis_manifest.json'))
        self.assertEqual(len(manifests),4)
        latest=[read_json(p) for p in manifests if read_json(p)['n_planned']==12]
        self.assertTrue(all(m['exploratory'] and m['condition_ids']==['B0','C5','C8'] for m in latest))
        _,tasks,rows=collect(self.run,inc.EVALUATION,['B0','C5','C8'])
        for task in tasks:
            self.assertEqual(len({r['seed'] for r in rows if r['task_id']==task}),1)
        for report in (self.root/'reports').rglob('report.md'):
            if 'No inferential' not in report.read_text():
                self.assertIn('temporal confounding',report.read_text())

    def test_explicit_selection_does_not_collect_other_unfinished_condition(self):
        inc.run_experiment(self.run,['C5'],max_new=1)
        before=[r for r in inc.progress(self.run)['by_condition'] if r['condition_id']=='C5'][0]['generated']
        inc.run_experiment(self.run,['C8'])
        by={r['condition_id']:r for r in inc.progress(self.run)['by_condition']}
        self.assertEqual(by['C5']['generated'],before)
        self.assertEqual(by['C8']['generated'],4)
        inc.run_experiment(self.run)
        self.assertEqual(inc.progress(self.run)['evaluated'],12)

    def test_generation_schedule_uses_frozen_random_relative_order(self):
        inc.run_experiment(self.run,['C5'],max_new=1)
        _,_,jobs=verify_run(self.run)
        expected=[j['job_id'] for j in jobs if j['condition_id'] in ('B0','C5')][0]
        self.assertTrue((self.run/'raw'/expected/'record.json').exists())

    def test_repetitions_and_source_are_frozen(self):
        inc.run_experiment(self.run,['C5'],max_new=1)
        calls=self.client.calls
        with self.assertRaisesRegex(ValueError,'repetition'):inc.run_experiment(self.run,['C8'],repetitions=3)
        with patch('no_mistakes.generate.source_hash',return_value='changed'):
            with self.assertRaisesRegex(RuntimeError,'Source changed'):inc.run_experiment(self.run,['C8'])
            inc.progress(self.run)  # old artifacts can still be reported
        self.assertEqual(calls,self.client.calls)

    def test_runtime_update_rejected_before_another_generation(self):
        inc.run_experiment(self.run,['C5'],max_new=1)
        calls=self.client.calls
        changed={**self.client.identity('qwen3.5:9b'),'version':{'version':'updated-synthetic-test'}}
        with patch.object(self.client,'identity',return_value=changed):
            with self.assertRaisesRegex(RuntimeChanged,'Saved Ollama'):inc.run_experiment(self.run,['C5'])
        self.assertEqual(self.client.calls,calls)

    def test_resource_hard_stop_survives_resume_and_condition_changes(self):
        inc.run_experiment(self.run,['C5'],max_new=1)
        calls=self.client.calls
        folder=list(self.run.glob('raw/*/record.json'))[0].parent
        write_json(folder/'attempt-99.json',dict(status='transport_error',resources={'unacceptable_pressure':True}))
        with self.assertRaisesRegex(RuntimeError,'Prior resource-policy hard stop'):
            inc.run_experiment(self.run,['C8'])
        self.assertEqual(self.client.calls,calls)

    def test_no_model_substitution(self):
        changed={**self.client.identity('qwen3.5:9b'),'model_digest':'different'}
        with patch.object(self.client,'identity',return_value=changed):
            with self.assertRaisesRegex(RuntimeError,'Wrong model digest'):inc.run_experiment(self.run,['C5'])
        self.assertEqual(self.client.calls,0)

    def test_captured_pending_response_evaluated_before_any_more_generation(self):
        with patch('no_mistakes.evaluate.evaluate',side_effect=RuntimeError('synthetic Docker outage')):
            with self.assertRaises(RuntimeError):inc.run_experiment(self.run,['C5'],max_new=1,batch_size=1)
        self.assertEqual(inc.progress(self.run)['generated'],1)
        self.assertEqual(inc.progress(self.run)['evaluated'],0)
        def outage(*args,**kwargs):
            self.assertEqual(inc.progress(self.run)['evaluated'],1)
            raise TransportFailure('synthetic Ollama outage after pending evaluation')
        with patch('no_mistakes.incremental.connect',side_effect=outage):
            with self.assertRaises(TransportFailure):inc.run_experiment(self.run,['C5'])
        self.assertEqual(self.client.calls,2)

    def test_ctrl_c_records_stop_and_resume_uses_new_attempt(self):
        original=self.client.iter_response_bytes
        def interrupted(*args):
            self.client.calls+=1
            yield encoded(packets()[:-1])
            raise KeyboardInterrupt()
        # Set up warm-up first, then interrupt a scored request.
        inc.prepare_experiment(self.run,1)
        m,_,_=inc.verify_experiment(self.run)
        inc.connect(self.run,m)
        with patch.object(self.client,'iter_response_bytes',side_effect=interrupted):
            with self.assertRaises(KeyboardInterrupt):inc.run_experiment(self.run,['C5'],max_new=1)
        self.assertTrue(list((self.run/'invocations').glob('*/stopped.json')))
        self.assertEqual(inc.progress(self.run)['generated'],0)
        partial=list(self.run.glob('raw/*/attempt-00.stream.body'))[0]
        saved=partial.read_bytes()
        inc.run_experiment(self.run,['C5'],max_new=1)
        self.assertEqual(partial.read_bytes(),saved)
        self.assertTrue(partial.with_name('attempt-01.stream.body').exists())
        self.assertEqual(inc.progress(self.run)['evaluated'],1)

    def test_locks_prevent_two_drivers(self):
        with run_lock(self.run.parent,f'.{self.run.name}.driver.lock'):
            with self.assertRaisesRegex(RuntimeError,'Another process'):inc.run_experiment(self.run,['C5'])
        self.assertFalse((self.run/'manifest.json').exists())

    def test_legacy_generate_cannot_bypass_condition_selection(self):
        from no_mistakes.generate import generate
        inc.prepare_experiment(self.run,1)
        with patch('no_mistakes.evaluate.image_identity') as docker:
            with self.assertRaisesRegex(RuntimeError,'experiment.py run'):generate(self.run)
            docker.assert_not_called()

    def test_baseline_only_and_no_available_case_inference(self):
        inc.run_experiment(self.run,['baseline'],max_new=1)
        self.assertFalse(list((self.root/'reports').rglob('contrasts.csv')))
        inc.run_experiment(self.run,['baseline'])
        summaries=list((self.root/'reports').rglob('summary.csv'))
        self.assertEqual(len(summaries),1)
        report=summaries[0].parent/'report.md'
        self.assertIn('exploratory',report.read_text())
        self.assertNotIn('Prespecified main study',report.read_text())


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.helper=storage_support.StorageTests();self.helper.setUp();self.addCleanup(self.helper.doCleanups)
        self.run=self.helper.root;self.m,self.task,self.job=self.helper.setup_job()
        self.patch=patch.object(ResourceMonitor,'_sample_once',resource_sample);self.patch.start();self.addCleanup(self.patch.stop)

    def test_explicit_command_can_renew_only_transport_budget(self):
        client=PacketClient([encoded(packets()[:-1]),TransportFailure('synthetic disconnect')])
        self.assertIsNone(capture_job(self.run,self.m,self.task,self.job,client,sleep=lambda _:None))
        self.assertEqual(client.calls,4)
        folder=self.run/'raw'/self.job['job_id'];before={p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()}
        client=PacketClient([encoded(packets())])
        record=capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True,sleep=lambda _:None)
        self.assertEqual(client.calls,1)
        for name,data in before.items():self.assertEqual((folder/name).read_bytes(),data)
        self.assertTrue((folder/'attempt-04.stream.body').exists())
        self.assertIsNotNone(record)

    def test_complete_stream_after_process_death_recovers_original_telemetry(self):
        # A separate process is killed after fsynced terminal bytes, before record publication.
        script='''
import os,sys
from pathlib import Path
from no_mistakes.resources import ResourceMonitor
from no_mistakes.storage import write_json
from no_mistakes.streaming import capture_stream
from test_streaming import PacketClient,encoded,packets
from test_incremental import resource_sample
ResourceMonitor._sample_once=resource_sample
folder=Path(sys.argv[1]);folder.mkdir(parents=True)
with ResourceMonitor(telemetry_path=folder/'attempt-00.resources.jsonl'):
    capture_stream(PacketClient([encoded(packets())]),{},folder/'attempt-00.stream.body',folder/'attempt-00.stream-events.jsonl','synthetic')
    os.kill(os.getpid(),9)
'''
        folder=self.run/'raw'/self.job['job_id']
        env={**os.environ,'PYTHONPATH':os.pathsep.join([str(inc.ROOT/'src'),str(inc.ROOT/'tests')])}
        p=subprocess.run([sys.executable,'-c',script,str(folder)],env=env,capture_output=True,text=True,timeout=20)
        self.assertEqual(p.returncode,-signal.SIGKILL,p.stderr)
        client=PacketClient([TransportFailure('must not call')])
        record=capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True)
        self.assertEqual(client.calls,0)
        log=read_json(folder/'attempt-00.json')
        self.assertTrue(log['resources']['counters_available'])
        self.assertFalse(log['resources_missing_after_crash'])
        self.assertIsNotNone(record)

    def test_partial_telemetry_tail_is_ignored_without_new_samples(self):
        path=self.run/'telemetry.jsonl'
        with ResourceMonitor(telemetry_path=path):pass
        expected=ResourceMonitor.recover(path)
        with path.open('ab') as file:file.write(b'{"available":')
        self.assertEqual(ResourceMonitor.recover(path),expected)
        with path.open('ab') as file:file.write(b'\n')
        with self.assertRaisesRegex(RuntimeError,'Corrupt'):ResourceMonitor.recover(path)

    def test_known_protocol_error_never_renews(self):
        client=PacketClient([b'{bad}\n'])
        with self.assertRaises(StreamProtocolError):capture_job(self.run,self.m,self.task,self.job,client)
        with self.assertRaises(StreamProtocolError):capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True)
        self.assertEqual(client.calls,1)

    def test_mid_response_runtime_change_preserves_bytes_and_blocks_replacement(self):
        client=PacketClient([encoded(packets())])
        # check_runtime is called at entry, before HTTP, and after raw publication.
        with patch.object(client,'check_runtime',side_effect=[None,None,RuntimeChanged('synthetic version change')]):
            with self.assertRaisesRegex(RuntimeError,'Post-response'):capture_job(self.run,self.m,self.task,self.job,client)
        folder=self.run/'raw'/self.job['job_id']
        self.assertTrue((folder/'response.body').exists());self.assertFalse((folder/'record.json').exists())
        with self.assertRaises(RuntimeChanged):capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True)
        self.assertEqual(client.calls,1)

    def test_runtime_is_rechecked_before_transport_retry(self):
        client=PacketClient([encoded(packets()[:-1]),TransportFailure('synthetic disconnect')])
        with patch.object(client,'check_runtime',side_effect=[None,None,RuntimeChanged('changed before retry')]):
            with self.assertRaises(RuntimeChanged):
                capture_job(self.run,self.m,self.task,self.job,client,sleep=lambda _:None)
        self.assertEqual(client.calls,1)
        folder=self.run/'raw'/self.job['job_id']
        self.assertEqual(read_json(folder/'attempt-01.json')['status'],'runtime_changed')

    def test_lost_postcheck_keeps_terminal_response_without_resampling(self):
        client=PacketClient([encoded(packets())])
        with patch.object(client,'check_runtime',side_effect=[None,None,TransportFailure('postcheck offline')]):
            with self.assertRaisesRegex(RuntimeError,'Post-response'):
                capture_job(self.run,self.m,self.task,self.job,client)
        folder=self.run/'raw'/self.job['job_id']
        self.assertEqual(read_json(folder/'attempt-00.json')['status'],'runtime_verification_failed')
        record=capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True)
        self.assertIsNotNone(record);self.assertEqual(client.calls,1)

    def test_wrong_or_truncated_complete_response_never_retried(self):
        client=PacketClient([encoded(packets(content='',reason='length'))])
        one=capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True)
        two=capture_job(self.run,self.m,self.task,self.job,client,renew_transport_budget=True)
        self.assertEqual(one,two);self.assertEqual(client.calls,1)
        self.assertTrue(one['truncated']);self.assertFalse(one['syntax_valid'])

    def test_warmup_partial_restart_and_terminal_recovery(self):
        c=self.m['config'];client=PacketClient([encoded(packets()[:-1]),KeyboardInterrupt()])
        # PacketClient treats BaseException as a byte chunk, so use an explicit generator.
        def chunks(*args):yield encoded(packets()[:-1]);raise KeyboardInterrupt()
        with patch.object(client,'iter_response_bytes',side_effect=chunks):
            with self.assertRaises(KeyboardInterrupt):inc.ensure_warmup(self.run,c,client)
        partial=self.run/'warmup/attempt-00.body';before=partial.read_bytes()
        complete=PacketClient([encoded(packets())]);inc.ensure_warmup(self.run,c,complete)
        self.assertEqual(complete.calls,1);self.assertEqual(partial.read_bytes(),before)
        selected=self.run/'warmup/selected.json';selected.unlink()  # killed before atomic publication
        unused=PacketClient([TransportFailure('must not call')]);inc.ensure_warmup(self.run,c,unused)
        self.assertEqual(unused.calls,0)
        self.assertEqual(read_json(selected)['body'],'attempt-01.body')


class CLIAndStatisticsTests(unittest.TestCase):
    def test_exact_conditions_and_typo_rejection(self):
        self.assertEqual(inc.condition_ids(['No mistakes.']),['B0','C5'])
        self.assertEqual(inc.condition_ids(['NO MISTAKES.']),['B0','C8'])
        self.assertEqual(inc.condition_ids(['No mistakes']),['B0','C4'])
        self.assertEqual(inc.condition_ids(['all']),inc.IDS)
        for typo in ('No mistakes. ','no Mistakes.','NO MISTAKES!'):
            with self.assertRaises(ValueError):inc.condition_ids([typo])

    def test_dry_run_never_prepares_or_contacts_services(self):
        with patch('sys.stdout',new_callable=io.StringIO) as output,patch.object(inc,'prepare_experiment') as prepare,patch.object(inc,'connect') as connect:
            self.assertEqual(inc.main(['run','--experiment','synthetic-never-created','--condition','No mistakes.','--dry-run']),0)
            plan=json.loads(output.getvalue());self.assertEqual(plan['planned_selected'],328)
            self.assertEqual(plan['conditions'],['B0','C5'])
            prepare.assert_not_called();connect.assert_not_called()

    def test_subset_statistics_keep_tasks_independent_and_all_holm(self):
        ids=['B0','C5','C8']
        rows=[r for r in synthetic_rows(tasks=12,reps=3,changed={'C5':1,'C8':0}) if r['condition_id'] in ids]
        config={'bootstrap_draws':100,'bootstrap_seed':1,'permutation_draws':100,'permutation_seed':2}
        summary,contrasts,matrix,boots=infer(rows,[f'Synthetic/{i}' for i in range(12)],3,config,ids,exploratory=True)
        self.assertEqual(matrix.shape,(12,3));self.assertEqual(boots.shape,(100,3))
        self.assertTrue((summary.n_tasks==12).all());self.assertFalse((contrasts.family=='confirmatory').any())
        self.assertEqual(set(contrasts.contrast),{'C5 - B0','C8 - B0','C8 - C5'})
        self.assertEqual(list(contrasts.p_holm),list(holm(contrasts.p_raw)))
        with self.assertRaises(ValueError):infer(rows[:-1],[f'Synthetic/{i}' for i in range(12)],3,config,ids,exploratory=True)

    def test_subset_and_baseline_only_figures_mark_unrun_cells(self):
        from no_mistakes.plots import make_plots
        import pandas as pd
        config={'bootstrap_draws':100,'bootstrap_seed':1,'permutation_draws':100,'permutation_seed':2}
        for ids in (['B0','C5','C8'],['B0']):
            rows=[r for r in synthetic_rows(tasks=4,reps=1) if r['condition_id'] in ids]
            summary,contrasts,_,_=infer(rows,[f'Synthetic/{i}' for i in range(4)],1,config,ids,exploratory=True)
            with tempfile.TemporaryDirectory() as tmp:
                make_plots(summary,contrasts,pd.DataFrame(rows),tmp,config)
                self.assertEqual(len(list(Path(tmp).glob('*.pdf'))),4)
                self.assertIn('Not run',(Path(tmp)/'fig2_factorial_heatmap.svg').read_text())

    def test_top_level_launcher_uses_pinned_environment(self):
        result=subprocess.run(['python3',str(inc.ROOT/'experiment.py'),'conditions'],capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("C5  'No mistakes.'",result.stdout)
