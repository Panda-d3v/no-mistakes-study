"""Synthetic checks for the explicit pilot-only patch-version continuation."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from no_mistakes.config import load_config
from no_mistakes.storage import read_json

spec=importlib.util.spec_from_file_location('pilot_runtime_script','scripts/continue_pilot_runtime.py')
runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)

class PilotRuntimeTests(unittest.TestCase):
    def identities(self):
        return {'version':{'version':'0.40.10'},'model_digest':'same'}, {'version':{'version':'0.40.11'},'model_digest':'same'}

    def test_explicit_pilot_transition_accepted(self):
        old,new=self.identities();runtime.validate_transition({'stage':'pilot'},old,new,'0.40.10','0.40.11')

    def test_main_transition_forbidden(self):
        old,new=self.identities()
        with self.assertRaises(RuntimeError):runtime.validate_transition({'stage':'main'},old,new,'0.40.10','0.40.11')

    def test_model_substitution_forbidden(self):
        old,new=self.identities();new['model_digest']='different'
        with self.assertRaises(RuntimeError):runtime.validate_transition({'stage':'pilot'},old,new,'0.40.10','0.40.11')

    def test_unexpected_version_forbidden(self):
        old,new=self.identities()
        with self.assertRaises(RuntimeError):runtime.validate_transition({'stage':'pilot'},old,new,'0.40.10','0.40.12')

    def fixture(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        identity=self.identities()[1]
        client=runtime.PinnedPilotClient(load_config('configs/main.yaml'),identity,Path(temp.name))
        client.request=Mock(return_value=identity['version']);client.digest=Mock(return_value='same')
        return client,Path(temp.name)

    def test_stable_runtime_evidence_before_and_after(self):
        client,folder=self.fixture()
        with patch.object(runtime.Ollama,'iter_response_bytes',return_value=iter([b'synthetic'])):
            self.assertEqual(list(client.iter_response_bytes('/api/chat',{})),[b'synthetic'])
        event=read_json(folder/'request-runtime-000.json')
        self.assertEqual(event['status'],'completed');self.assertEqual(event['before'],event['after'])

    def test_changed_runtime_before_transport_sends_nothing(self):
        client,_=self.fixture();client.request.return_value={'version':'0.40.12'}
        with patch.object(runtime.Ollama,'iter_response_bytes') as transport:
            with self.assertRaises(RuntimeError):list(client.iter_response_bytes('/api/chat',{}))
            transport.assert_not_called()

    def test_changed_runtime_after_transport_halts(self):
        client,folder=self.fixture();client.request.side_effect=[{'version':'0.40.11'},{'version':'0.40.12'}]
        with patch.object(runtime.Ollama,'iter_response_bytes',return_value=iter([b'synthetic'])):
            with self.assertRaises(RuntimeError):list(client.iter_response_bytes('/api/chat',{}))
        self.assertEqual(read_json(folder/'request-runtime-000.json')['status'],'interrupted')
