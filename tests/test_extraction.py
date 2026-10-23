import unittest
from no_mistakes.extract import extract,prompt_signature

class ExtractionTests(unittest.TestCase):
    code='def f(x):\n    return x + 1\n'
    def test_plain(self):self.assertEqual(extract(self.code,'f')['code'],self.code)
    def test_fenced(self):self.assertEqual(extract('Here:\n```python\n'+self.code+'```\n','f')['code'],self.code)
    def test_py_alias(self):self.assertTrue(extract('```py\n'+self.code+'```','f')['syntax_valid'])
    def test_multiple_blocks_rejected(self):self.assertEqual(extract('```python\n'+self.code+'```\n```python\npass\n```','f')['extraction_status'],'invalid')
    def test_unlabeled_rejected(self):self.assertEqual(extract('```\n'+self.code+'```','f')['extraction_status'],'invalid')
    def test_foreign_fence_rejected(self):self.assertEqual(extract('```javascript\nconst x=1;\n```','f')['extraction_status'],'invalid')
    def test_prose_not_repaired(self):self.assertIsNone(extract('Here is your code:\n'+self.code,'f')['code'])
    def test_no_imports_added(self):self.assertEqual(extract('def f(x):\n    return math.sqrt(x)','f')['code'],'def f(x):\n    return math.sqrt(x)')
    def test_empty(self):self.assertFalse(extract('','f')['syntax_valid'])
    def test_missing_function(self):self.assertEqual(extract('x=1','f')['failure_category'],'missing_function')
    def test_incompatible_signature(self):
        s=prompt_signature(self.code,'f');self.assertEqual(extract('def f(x,y):\n return x','f',s)['failure_category'],'incompatible_signature')
    def test_annotations_do_not_change_call_signature(self):
        self.assertTrue(extract('def f(x: int) -> int:\n return x','f',prompt_signature(self.code,'f'))['signature_compatible'])
    def test_defaults_affect_signature(self):
        self.assertFalse(extract('def f(x=1):\n return x','f',prompt_signature(self.code,'f'))['signature_compatible'])
    def test_async_missing(self):self.assertEqual(extract('async def f(x):\n return x','f')['failure_category'],'missing_function')
    def test_parse_does_not_execute(self):
        r=extract("raise RuntimeError('must not execute')\ndef f(x):\n return x",'f');self.assertTrue(r['syntax_valid'])
    def test_invalid_context(self):self.assertFalse(extract('return 1','f')['syntax_valid'])
