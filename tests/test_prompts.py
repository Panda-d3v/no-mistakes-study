import copy
import unittest
from pathlib import Path
from no_mistakes.prompts import CONDITIONS,render,SYSTEM,PREFIX,seed_for
from no_mistakes.jobs import schedule,validate_jobs
from no_mistakes.config import load_config,validate

class PromptTests(unittest.TestCase):
    def test_exact_suffixes(self):
        self.assertEqual([c.suffix for c in CONDITIONS],['','no mistakes','no mistakes.','no mistakes!!!',
            'No mistakes','No mistakes.','No mistakes!!!','NO MISTAKES','NO MISTAKES.','NO MISTAKES!!!'])
    def test_only_suffix_differs(self):
        prompt='\n  def x(a):\n    """Odd whitespace.\n    """\n'
        baseline=render(prompt,'B0')
        for c in CONDITIONS:
            messages=render(prompt,c.id)
            self.assertEqual(messages[0],{'role':'system','content':SYSTEM})
            self.assertEqual(messages[1]['content'],baseline[1]['content']+ ('\n\n'+c.suffix if c.suffix else ''))
            self.assertEqual(messages[1]['content'],PREFIX+prompt+'\n```'+ ('\n\n'+c.suffix if c.suffix else ''))
    def test_baseline_no_extra_newline(self):self.assertTrue(render('x','B0')[1]['content'].endswith('\n```'))
    def test_bad_condition(self):
        with self.assertRaises(KeyError):render('x','C10')
    def test_factorial(self):
        self.assertEqual(len({(c.capitalization,c.punctuation) for c in CONDITIONS[1:]}),9)
    def test_seed_matches_across_conditions(self):
        jobs=schedule(['a','b'],3,7)
        for t in ['a','b']:
            for r in range(3):self.assertEqual(len({j['seed'] for j in jobs if j['task_id']==t and j['repetition']==r}),1)
    def test_seed_stable_and_bounded(self):
        self.assertEqual(seed_for('HumanEval/1',2),seed_for('HumanEval/1',2))
        self.assertTrue(0<=seed_for('HumanEval/1',2)<2**31)
        self.assertNotEqual(seed_for('HumanEval/1',1),seed_for('HumanEval/1',2))
    def test_full_count(self):self.assertEqual(len(schedule([f'HumanEval/{i}' for i in range(164)],3,12)),4920)
    def test_order_reproducible(self):self.assertEqual(schedule(['a','b'],3,7),schedule(['b','a'],3,7))
    def test_shuffle_changes_order(self):self.assertNotEqual(schedule(['a','b'],3,7),schedule(['a','b'],3,8))
    def test_missing_job(self):
        j=schedule(['a'],3,7)
        with self.assertRaises(ValueError):validate_jobs(j[:-1],['a'],3)
    def test_duplicate_job(self):
        j=schedule(['a'],3,7)
        with self.assertRaises(ValueError):validate_jobs(j+[j[0]],['a'],3)
    def test_seed_tamper(self):
        j=schedule(['a'],3,7);j[0]['seed']+=1
        with self.assertRaises(ValueError):validate_jobs(j,['a'],3)
    def test_config_exact(self):validate(load_config('configs/main.yaml'))
    def test_config_rejects_changes(self):
        c=load_config('configs/main.yaml')
        for key,value in [('model','qwen3.5:latest'),('think','true'),('stream','true'),('repetitions',0),('bootstrap_draws',500),('surprise',True)]:
            x=copy.deepcopy(c);x[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate(x)
        c['options']['temperature']=.5
        with self.assertRaises(ValueError):validate(c)
