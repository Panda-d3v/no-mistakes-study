"""Import/signature verification only: never evaluate or execute a candidate here."""
import importlib.util
import inspect
import unittest

@unittest.skipUnless(importlib.util.find_spec('evalplus'),'Pinned optional benchmark dependencies not installed')
class OfficialContractTests(unittest.TestCase):
    def test_official_adapter_api(self):
        from importlib.metadata import version
        from evalplus.evaluate import check_correctness,get_groundtruth
        from evalplus.eval import PASS,FAIL,TIMEOUT
        self.assertEqual(version('evalplus'),'0.3.1')
        self.assertEqual((PASS,FAIL,TIMEOUT),('pass','fail','timeout'))
        self.assertTrue({'dataset','completion_id','problem','solution','expected_output','base_only','fast_check','identifier','min_time_limit','gt_time_limit_factor'}<=set(inspect.signature(check_correctness).parameters))
        self.assertEqual(list(inspect.signature(get_groundtruth).parameters),['problems','hashcode','tasks_only_output_not_none'])
