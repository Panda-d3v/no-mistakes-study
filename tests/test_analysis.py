import unittest
import numpy as np
from no_mistakes.analyze import holm,signflip,infer,task_matrix,bootstrap_means,sensitivity_bounds
from no_mistakes.config import load_config
from helpers import synthetic_rows

class AnalysisTests(unittest.TestCase):
    def setUp(self):self.c=load_config('configs/main.yaml')
    def test_holm_known(self):np.testing.assert_allclose(holm([.03,.01,.2]),[.06,.03,.2])
    def test_zero_signflip(self):self.assertEqual(signflip([0]*30,7),1.)
    def test_exact_signflip(self):self.assertEqual(signflip([1]*5,7),2/32)
    def test_symmetric_known(self):self.assertEqual(signflip([-1,1,-1,1],7),1.)
    def test_randomization_reproducible(self):self.assertEqual(signflip(np.arange(20),7,1000),signflip(np.arange(20),7,1000))
    def test_invalid_signflip(self):
        with self.assertRaises(ValueError):signflip([np.nan],7)
    def test_bootstrap_cluster(self):
        x=np.array([[0,1],[1,2],[2,3]],dtype=float)
        b=bootstrap_means(x,10000,7);np.testing.assert_allclose(b[:,1]-b[:,0],1)
    def test_equal_conditions_zero_effect(self):
        rows=synthetic_rows();s,c,_,_=infer(rows,{r['task_id'] for r in rows},3,self.c)
        self.assertTrue((c.effect_pp.abs()<1e-10).all());self.assertTrue((c.p_raw==1).all())
    def test_known_effect(self):
        rows=synthetic_rows(changed={'B0':0,'C5':1});s,c,_,_=infer(rows,{r['task_id'] for r in rows},3,self.c)
        h=c.iloc[0];self.assertEqual(h.effect_pp,100);self.assertEqual(h.ci_low_pp,100);self.assertLess(h.p_holm,.01)
    def test_binary_denominator_invalid_counts(self):
        rows=synthetic_rows();rows[0].update(correct=0,syntax_valid=False,extraction_status='invalid')
        s,_,_,_=infer(rows,{r['task_id'] for r in rows},3,self.c)
        self.assertEqual(s.n_generations.iloc[0],36)
    def test_missing_refuses(self):
        rows=synthetic_rows()
        with self.assertRaises(ValueError):task_matrix(rows[:-1],{r['task_id'] for r in rows},3)
    def test_duplicate_refuses(self):
        rows=synthetic_rows()
        with self.assertRaises(ValueError):task_matrix(rows+[rows[0]],{r['task_id'] for r in rows},3)
    def test_unknown_correctness_refuses(self):
        rows=synthetic_rows();rows[0]['correct']=None
        with self.assertRaises(ValueError):task_matrix(rows,{r['task_id'] for r in rows},3)
    def test_bounds(self):
        rows=synthetic_rows(tasks=1,reps=1);rows[0]['correct']=None
        s=sensitivity_bounds(rows).iloc[0];self.assertEqual(s.all_missing_fail_rate,0);self.assertEqual(s.all_missing_pass_rate,1)
    def test_factorial_categorical(self):
        rows=synthetic_rows();_,c,_,_=infer(rows,{r['task_id'] for r in rows},3,self.c)
        self.assertEqual((c.family=='confirmatory').sum(),2);self.assertEqual((c.family=='exploratory_factorial').sum(),8)
    def test_repetitions_not_independent_tasks(self):
        rows=synthetic_rows(tasks=7);s,_,matrix,_=infer(rows,{r['task_id'] for r in rows},3,self.c)
        self.assertEqual(matrix.shape,(7,10));self.assertTrue((s.n_tasks==7).all())
