"""Only prompt/signature fields cross into generation. Oracles are evaluator-only."""
from importlib.metadata import version
from pathlib import Path
import os
from .extract import prompt_signature
from .storage import sha_file


def load_benchmark(name, requested_version='default'):
    if version('evalplus') != '0.3.1':
        raise RuntimeError('This adapter requires pinned EvalPlus 0.3.1')
    if any(os.environ.get(k) for k in ('HUMANEVAL_OVERRIDE_PATH','MBPP_OVERRIDE_PATH')):
        raise RuntimeError('External benchmark overrides forbidden when preparing the study')
    if name == 'humaneval':
        from evalplus.data.humaneval import (get_human_eval_plus, get_human_eval_plus_hash,
            _ready_human_eval_plus_path, HUMANEVAL_PLUS_VERSION)
        # 0.3.1 ignores the HumanEval version argument internally; reject mismatches.
        actual_version = HUMANEVAL_PLUS_VERSION
        if requested_version not in ('default', actual_version):
            raise ValueError('EvalPlus 0.3.1 supports only its bundled HumanEval+ version')
        all_fields = get_human_eval_plus()
        path = Path(_ready_human_eval_plus_path())
        official_hash = get_human_eval_plus_hash()
        if len(all_fields) != 164:
            raise RuntimeError('HumanEval+ must contain exactly 164 tasks')
    elif name == 'mbpp':
        from evalplus.data.mbpp import (get_mbpp_plus, get_mbpp_plus_hash,
            _ready_mbpp_plus_path, MBPP_PLUS_VERSION)
        actual_version = MBPP_PLUS_VERSION if requested_version == 'default' else requested_version
        all_fields = get_mbpp_plus(version=actual_version)
        path = Path(_ready_mbpp_plus_path(version=actual_version))
        official_hash = get_mbpp_plus_hash(version=actual_version)
    else:
        raise ValueError(name)
    tasks = {}
    for task_id in sorted(all_fields):
        p = all_fields[task_id]
        try:
            sig = prompt_signature(p['prompt'],p['entry_point'])
        except (ValueError, SyntaxError):
            if name == 'humaneval':
                raise
            sig = None  # MBPP+ often supplies a prose docstring, no call signature.
        tasks[task_id] = dict(task_id=task_id, prompt=p['prompt'], entry_point=p['entry_point'],
                             signature=sig)
    return tasks, dict(name=name, version=actual_version, evalplus_version=version('evalplus'),
        official_md5=official_hash, sha256=sha_file(path), task_count=len(tasks)), path
