"""Backport only upstream's find_zero success bookkeeping to pinned EvalPlus 0.3.1.

Oracle, test material and candidate solutions are unchanged.
https://github.com/evalplus/evalplus/blob/master/evalplus/eval/__init__.py
Verified 2026-10-25 UTC. Applied only at Docker image build time.
"""
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path

ORIGINAL_SHA256='76857b678cddca08dcaf54d7927b9a77826715cf657654ca5baf6c2b267f4c34'


def patched_bytes(original):
    if hashlib.sha256(original).hexdigest()!=ORIGINAL_SHA256:
        raise RuntimeError('Unexpected EvalPlus source; refuse an unreviewed patch')
    eol=b'\r\n' if b'\r\n' in original else b'\n'
    prefix=b'                            '
    before=prefix+b'assert abs(_poly(*inp, out)) <= atol'+eol+prefix+b'continue'
    after=prefix+b'assert abs(_poly(*inp, out)) <= atol'+eol+prefix+b'details[i] = True'+eol+prefix+b'progress.value += 1'+eol+prefix+b'continue'
    if original.count(before)!=1:raise RuntimeError('Expected exactly one find_zero branch')
    return original.replace(before,after,1)


def main():
    if os.environ.get('NO_MISTAKES_PATCH_BUILD')!='1' or Path(__file__).resolve()!=Path('/opt/study/patch_evalplus.py'):
        raise RuntimeError('Patch is restricted to its explicit image-build invocation')
    if importlib.metadata.version('evalplus')!='0.3.1':raise RuntimeError('Pinned package required')
    target=Path(importlib.util.find_spec('evalplus.eval').origin)
    original=target.read_bytes();patched=patched_bytes(original)
    target.write_bytes(patched)
    record=dict(package_version='0.3.1',patch='find-zero-success-bookkeeping-v1',
        original_sha256=ORIGINAL_SHA256,patched_sha256=hashlib.sha256(patched).hexdigest(),
        upstream_reference='https://github.com/evalplus/evalplus/blob/master/evalplus/eval/__init__.py',
        changes='Record details[i]=True and increment progress before existing successful find_zero continue. No oracle/test changes.')
    Path('/opt/study/evalplus-patch.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))


if __name__=='__main__':main()
