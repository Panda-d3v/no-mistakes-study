"""Fail-closed dependency backport checks; never execute candidate/reference code."""
import importlib.util
import unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location('container_patch','sandbox/patch_evalplus.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class EvalPlusPatchTests(unittest.TestCase):
    def test_patch_adds_only_missing_success_accounting(self):
        import difflib
        original=Path(importlib.util.find_spec('evalplus.eval').origin).read_bytes()
        patched=module.patched_bytes(original)
        changes=list(difflib.ndiff(original.decode().splitlines(),patched.decode().splitlines()))
        added=[line[2:].strip() for line in changes if line.startswith('+ ')]
        removed=[line for line in changes if line.startswith('- ')]
        self.assertEqual(added,['details[i] = True','progress.value += 1'])
        self.assertEqual(removed,[])
        compile(patched,'<patched-package-source-not-executed>','exec')

    def test_unexpected_dependency_source_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError,'Unexpected EvalPlus source'):
            module.patched_bytes(b'unexpected package source')
