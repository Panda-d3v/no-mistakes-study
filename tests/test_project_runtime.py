"""Synthetic checks for connection isolation, identity comparison and cleanup."""
import copy
import importlib.util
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


if __name__ == '__main__':
    unittest.main()
