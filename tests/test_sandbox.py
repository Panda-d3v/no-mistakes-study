import unittest
from no_mistakes.evaluate import docker_command
class SandboxTests(unittest.TestCase):
    def test_restrictions(self):
        args=docker_command('sha256:unit-test','/tmp/private-input',{'memory':'4g','cpus':2,'pids':128},'study-test')
        for option,value in [('--network','none'),('--user','65534:65534'),('--cap-drop','ALL'),('--security-opt','no-new-privileges'),('--memory','4g'),('--memory-swap','4g')]:
            self.assertEqual(args[args.index(option)+1],value)
        self.assertIn('--read-only',args);self.assertNotIn('--privileged',args)
        self.assertEqual(sum(x=='--mount' for x in args),1);self.assertTrue(args[args.index('--mount')+1].endswith(',readonly'))

class ImageIdentityTests(unittest.TestCase):
    def test_tag_resolves_to_unique_immutable_id(self):
        import json,subprocess
        from unittest.mock import patch
        from no_mistakes.evaluate import image_identity
        image='no-mistakes-eval:0.1.0';identifier='sha256:'+'a'*64
        replies=[subprocess.CompletedProcess([],0,identifier+'\n',''),
                 subprocess.CompletedProcess([],0,json.dumps({'Id':identifier,'RepoTags':[image],'RepoDigests':[]}),'')]
        with patch('no_mistakes.evaluate.shutil.which',return_value='/docker'),patch('no_mistakes.evaluate.subprocess.run',side_effect=replies) as run:
            self.assertEqual(image_identity(image)['id'],identifier)
            self.assertEqual(run.call_args_list[1].args[0][3],identifier)

    def test_ambiguous_image_resolution_rejected(self):
        import subprocess
        from unittest.mock import patch
        from no_mistakes.evaluate import image_identity
        reply=subprocess.CompletedProcess([],0,'sha256:'+'a'*64+'\nsha256:'+'b'*64+'\n','')
        with patch('no_mistakes.evaluate.shutil.which',return_value='/docker'),patch('no_mistakes.evaluate.subprocess.run',return_value=reply):
            with self.assertRaisesRegex(RuntimeError,'Expected one local image ID'):
                image_identity('no-mistakes-eval:0.1.0')

    def test_tag_binding_mismatch_rejected(self):
        import json,subprocess
        from unittest.mock import patch
        from no_mistakes.evaluate import image_identity
        identifier='sha256:'+'a'*64
        replies=[subprocess.CompletedProcess([],0,identifier+'\n',''),
                 subprocess.CompletedProcess([],0,json.dumps({'Id':identifier,'RepoTags':['different:tag']}),'')]
        with patch('no_mistakes.evaluate.shutil.which',return_value='/docker'),patch('no_mistakes.evaluate.subprocess.run',side_effect=replies):
            with self.assertRaisesRegex(RuntimeError,'binding mismatch'):
                image_identity('no-mistakes-eval:0.1.0')
