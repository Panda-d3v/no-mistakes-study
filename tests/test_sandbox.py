import unittest
from no_mistakes.evaluate import docker_command
class SandboxTests(unittest.TestCase):
    def test_restrictions(self):
        args=docker_command('sha256:unit-test','/tmp/private-input',{'memory':'4g','cpus':2,'pids':128},'study-test')
        for option,value in [('--network','none'),('--user','65534:65534'),('--cap-drop','ALL'),('--security-opt','no-new-privileges'),('--memory','4g'),('--memory-swap','4g')]:
            self.assertEqual(args[args.index(option)+1],value)
        self.assertIn('--read-only',args);self.assertNotIn('--privileged',args)
        self.assertEqual(sum(x=='--mount' for x in args),1);self.assertTrue(args[args.index('--mount')+1].endswith(',readonly'))
