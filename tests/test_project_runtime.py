"""Synthetic checks for connection isolation, identity comparison and cleanup."""
import copy
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('project_runtime', Path(__file__).resolve().parents[1] / 'project.py')
project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)


def identity():
    return dict(model_name='qwen3.5:9b', model_digest='pinned', version={'version': '0.40.11'},
                show=dict(parameters='top_p 0.95\ntemperature 1',
                          modelfile='FROM qwen3.5:9b\nPARAMETER top_p 0.95\nPARAMETER temperature 1\nLICENSE original\n',
                          template='original', thinking={'values': [False, True]}))


class IdentityTests(unittest.TestCase):
    def test_identical_identity_and_unique_parameter_reordering(self):
        original = identity()
        project.check_identity(original, copy.deepcopy(original))
        reordered = identity()
        reordered['show']['parameters'] = 'temperature 1\ntop_p 0.95'
        reordered['show']['modelfile'] = 'FROM qwen3.5:9b\nPARAMETER temperature 1\nPARAMETER top_p 0.95\nLICENSE original\n'
        project.check_identity(original, reordered)

    def test_rejects_model_runtime_settings_template_and_unknown_field_changes(self):
        for field, value in [('model_digest', 'new'), ('model_name', 'other'),
                             ('version', {'version': '0.40.16'}),
                             ('parameters', 'top_p 0.5\ntemperature 1'),
                             ('template', 'changed'), ('new_field', True),
                             ('modelfile', 'FROM other\nPARAMETER top_p 0.95\nPARAMETER temperature 1\nLICENSE original\n')]:
            with self.subTest(field=field):
                changed = identity()
                (changed if field in ('model_digest', 'model_name', 'version') else changed['show'])[field] = value
                with self.assertRaises(project.RuntimeChanged):
                    project.check_identity(identity(), changed)

    def test_duplicate_parameter_reordering_is_rejected(self):
        old = identity()
        old['show']['parameters'] = 'stop a\nstop b'
        changed = copy.deepcopy(old)
        changed['show']['parameters'] = 'stop b\nstop a'
        with self.assertRaises(project.RuntimeChanged):
            project.check_identity(old, changed)

    def test_adapter_routes_only_transport_and_preserves_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / 'run'
            evidence = Path(tmp) / 'evidence'
            run.mkdir(); evidence.mkdir()
            original = identity()
            project.write_json(run / 'model.json', original)
            changed = copy.deepcopy(original)
            changed['show']['parameters'] = 'temperature 1\ntop_p 0.95'
            client = project.project_client(run, evidence)('http://localhost:11434', 42)
            self.assertEqual((client.url, client.timeout), (project.URL, 42))
            with patch.object(project.Ollama, 'identity', return_value=changed):
                result = client.identity(original['model_name'])
            self.assertEqual(result['show'], original['show'])
            saved = list(evidence.glob('identity-*.json'))
            self.assertEqual(len(saved), 1)
            self.assertEqual(project.read_json(saved[0]), changed)
            config = dict(model='qwen3.5:9b', think=True, stream=True, options={'num_ctx': 16384})
            messages = [{'role': 'user', 'content': 'original prompt'}]
            self.assertEqual(client.chat_body(config, messages, 123),
                             project.Ollama().chat_body(config, messages, 123))
            with self.assertRaisesRegex(RuntimeError, 'endpoint'):
                project.project_client(run, evidence)('http://unexpected:11434')

    def test_post_transport_runtime_change_remains_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = identity()
            project.write_json(root / 'model.json', original)
            client = project.project_client(root, root)()
            client.pin_runtime(original)
            changed = copy.deepcopy(original)
            changed['version'] = {'version': '0.40.16'}
            with patch.object(project.Ollama, 'identity', return_value=changed):
                with self.assertRaises(project.RuntimeChanged):
                    client.check_runtime()

    def test_new_experiment_cannot_adopt_an_updated_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            client = project.project_client(root, root)()
            changed = identity()
            changed['version'] = {'version': '0.40.16'}
            with patch.object(project.Ollama, 'identity', return_value=changed):
                with self.assertRaises(project.RuntimeChanged):
                    client.identity('qwen3.5:9b')


class LifecycleTests(unittest.TestCase):
    def test_owned_runtime_stops_on_success_error_and_interrupt(self):
        for error in (None, RuntimeError('synthetic failure'), KeyboardInterrupt()):
            with self.subTest(error=type(error).__name__), tempfile.TemporaryDirectory() as tmp:
                with patch.object(project, 'RUNTIME', Path(tmp)), \
                     patch.object(project, 'start_server', return_value=True), \
                     patch.object(project, 'stop_server') as stop:
                    try:
                        with project.runtime():
                            if error is not None:
                                raise error
                    except (RuntimeError, KeyboardInterrupt):
                        pass
                    stop.assert_called_once()

    def test_manually_started_runtime_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(project, 'RUNTIME', Path(tmp)), \
                 patch.object(project, 'start_server', return_value=False), \
                 patch.object(project, 'stop_server') as stop:
                with project.runtime():
                    pass
                stop.assert_not_called()

    def test_runtime_status_can_be_read_during_an_active_run(self):
        with patch.object(project, 'managed_process', return_value=None), \
             patch.object(project, 'run_lock', side_effect=AssertionError('status must not take writer lock')), \
             patch('sys.stdout', new_callable=__import__('io').StringIO) as output:
            self.assertEqual(project.main(['runtime', 'status']), 0)
            self.assertIn('stopped', output.getvalue())

    def test_pid_reuse_does_not_signal_an_unrelated_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / 'server.json'
            project.write_json(state, dict(pid=123, created=1))
            process = Mock()
            process.create_time.return_value = 2
            with patch.object(project, 'STATE', state), \
                 patch.object(project.psutil, 'Process', return_value=process), \
                 patch.object(project, 'project_listener', return_value=None), \
                 patch.object(project.os, 'killpg') as kill:
                project.stop_server()
                kill.assert_not_called()

    def test_other_executable_is_never_stopped(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / 'server.json'
            project.write_json(state, dict(pid=123, created=1))
            process = Mock()
            process.create_time.return_value = 1
            process.exe.return_value = '/Applications/Ollama.app/Contents/Resources/ollama'
            with patch.object(project, 'STATE', state), \
                 patch.object(project.psutil, 'Process', return_value=process), \
                 patch.object(project.os, 'killpg') as kill:
                with self.assertRaisesRegex(RuntimeError, 'refusing'):
                    project.stop_server()
                kill.assert_not_called()

    def test_occupied_unmanaged_port_is_rejected(self):
        probe = Mock()
        probe.__enter__ = Mock(return_value=probe)
        probe.__exit__ = Mock(return_value=False)
        probe.connect_ex.return_value = 0
        with patch.object(project, 'verify_installation', return_value={}), \
             patch.object(project, 'managed_process', return_value=None), \
             patch.object(project.socket, 'socket', return_value=probe), \
             patch.object(project.subprocess, 'Popen') as start:
            with self.assertRaisesRegex(RuntimeError, 'occupied'):
                project.start_server()
            start.assert_not_called()

    def test_status_help_and_dry_run_never_start_runtime(self):
        for args in (['status', '--experiment', 'first-pass'],
                     ['run', '--experiment', 'new', '--condition', 'C6', '--dry-run']):
            with self.subTest(args=args), patch.object(project, 'start_server') as start, \
                 patch.object(project.inc, 'main', return_value=0) as original:
                self.assertEqual(project.main(args), 0)
                original.assert_called_once_with(args)
                start.assert_not_called()

    def test_warmup_option_is_explicit_and_is_not_a_collector_argument(self):
        with patch.object(project, 'run_with_runtime', return_value=0) as run:
            self.assertEqual(project.main(['verify', '--experiment', 'first-pass', '--warmup']), 0)
            run.assert_called_once_with(['status', '--experiment', 'first-pass'], verify=True, warmup=True)


class OrphanRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.exe = self.root / 'ollama'
        self.state = self.root / 'server.json'
        self.receipt = {'models': '/existing/model/store'}
        self.env = dict(OLLAMA_HOST='127.0.0.1:11435', OLLAMA_MODELS=self.receipt['models'],
                        OLLAMA_CONTEXT_LENGTH='65536', OLLAMA_NOPRUNE='true')
        self.process = Mock(pid=456)
        self.process.exe.return_value = str(self.exe)
        self.process.cmdline.return_value = [str(self.exe), 'serve']
        self.process.cwd.return_value = str(self.root)
        self.process.uids.return_value = Mock(real=os.getuid(), effective=os.getuid())
        self.process.status.return_value = project.psutil.STATUS_SLEEPING
        self.process.environ.return_value = self.env.copy()
        self.process.create_time.return_value = 2
        patches = [patch.object(project, 'ROOT', self.root),
                   patch.object(project, 'RUNTIME', self.root),
                   patch.object(project, 'EXE', self.exe),
                   patch.object(project, 'STATE', self.state),
                   patch.object(project, 'verify_installation', return_value=self.receipt),
                   patch.object(project.subprocess, 'run', return_value=Mock(returncode=0, stdout='p456\n')),
                   patch.object(project.psutil, 'Process', return_value=self.process),
                   patch.object(project.os, 'getpgid', return_value=456),
                   patch.object(project, 'Ollama')]
        for item in patches:
            value = item.start()
            self.addCleanup(item.stop)
            if item.attribute == 'Ollama':
                value.return_value.request.return_value = {'version': project.VERSION}
                self.client = value.return_value

    def test_missing_state_recovers_and_cleans_up_the_existing_project_server(self):
        with patch.object(project.os, 'killpg') as kill, \
             patch.object(project.subprocess, 'Popen') as spawn:
            with project.runtime():
                self.assertEqual(project.read_json(self.state)['pid'], 456)
            kill.assert_called_once_with(456, project.signal.SIGTERM)
            self.process.wait.assert_called_once_with(timeout=15)
            spawn.assert_not_called()
            self.assertFalse(self.state.exists())

    def test_stale_pid_creation_time_recovers_through_listener_identity(self):
        project.write_json(self.state, dict(pid=456, created=1))
        self.assertTrue(project.start_server())
        self.assertEqual(project.read_json(self.state)['created'], 2)

    def test_stop_recovers_missing_tracking_without_signaling_the_normal_app(self):
        with patch.object(project.os, 'killpg') as kill:
            project.stop_server()
            kill.assert_called_once_with(456, project.signal.SIGTERM)

    def test_status_detects_the_orphan_without_writing_state(self):
        self.assertIs(project.managed_process(), self.process)
        self.assertFalse(self.state.exists())

    def test_a_recorded_manually_started_server_remains_persistent(self):
        project.write_json(self.state, dict(pid=456, created=2))
        with patch.object(project.os, 'killpg') as kill:
            with project.runtime():
                pass
            kill.assert_not_called()
            self.assertTrue(self.state.exists())

    def test_mismatching_listener_proofs_are_rejected(self):
        cases = [('exe', '/Applications/Ollama.app/Contents/Resources/ollama'),
                 ('cmdline', [str(self.exe), 'run', 'qwen3.5:9b']),
                 ('cwd', '/another/project'),
                 ('uids', Mock(real=os.getuid() + 1, effective=os.getuid() + 1)),
                 ('status', project.psutil.STATUS_ZOMBIE),
                 ('environ', {**self.env, 'OLLAMA_MODELS': '/other/models'}),
                 ('environ', {**self.env, 'OLLAMA_NUM_PARALLEL': '9'})]
        for method, value in cases:
            target = getattr(self.process, method)
            original = target.return_value
            try:
                with self.subTest(method=method, value=value):
                    target.return_value = value
                    self.assertIsNone(project.project_listener())
                    self.assertFalse(self.state.exists())
            finally:
                target.return_value = original

    def test_unexpected_process_group_is_not_adopted(self):
        with patch.object(project.os, 'getpgid', return_value=123):
            self.assertIsNone(project.project_listener())

    def test_ambiguous_listener_pids_are_not_adopted(self):
        with patch.object(project.subprocess, 'run', return_value=Mock(returncode=0, stdout='p456\np789\n')):
            self.assertIsNone(project.project_listener())

    def test_inaccessible_process_is_not_adopted(self):
        self.process.environ.side_effect = project.psutil.AccessDenied(456)
        self.assertIsNone(project.project_listener())

    def test_wrong_api_version_leaves_orphan_unmodified(self):
        self.client.request.return_value = {'version': 'updated'}
        with patch.object(project.os, 'killpg') as kill:
            with self.assertRaises(project.RuntimeChanged):
                project.start_server()
            kill.assert_not_called()
            self.assertFalse(self.state.exists())


if __name__ == '__main__':
    unittest.main()
