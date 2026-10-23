"""Container-only entrypoint. Never run this file in the research host process."""
import os
import json
import hashlib
import sys
from pathlib import Path

if not Path('/.dockerenv').exists() or os.getuid() == 0:
    raise SystemExit('Requires a non-root isolated Docker container')


def emit(value):
    print('STUDY_RESULT=' + json.dumps(value,allow_nan=False),flush=True)

def load_tasks(payload):
    name=payload['benchmark']
    data=Path('/input/benchmark.jsonl')
    if hashlib.sha256(data.read_bytes()).hexdigest()!=payload['benchmark_sha256']:
        raise RuntimeError('Benchmark checksum mismatch in sandbox')
    os.environ['HUMANEVAL_OVERRIDE_PATH' if name=='humaneval' else 'MBPP_OVERRIDE_PATH']=str(data)
    from evalplus.data import get_human_eval_plus, get_mbpp_plus
    return get_human_eval_plus() if name=='humaneval' else get_mbpp_plus()

def main():
    payload=json.loads(Path('/input/sample.json').read_text())
    if payload.get('selftest'):
        from evalplus.eval import untrusted_check
        solutions=[('correct','def f(x):\n    return x + 1\n','pass'),
            ('wrong','def f(x):\n    return x - 1\n','fail'),
            ('malformed','def f(:','fail'),
            ('exception','def f(x):\n    raise ValueError()\n','fail'),
            ('timeout','while True: pass\ndef f(x): return x\n','timeout')]
        checks={}
        for label,code,expected in solutions:
            status,_=untrusted_check('humaneval',code,[[1]],'f',[2],0,[0.001],
                                      fast_check=True,min_time_limit=0.1,gt_time_limit_factor=4)
            checks[label]={'observed':status,'expected':expected,'ok':status==expected}
        # Exercise the real official original+extended suites on trusted reference
        # code entirely in the container. Do not emit solutions or test inputs.
        tasks=load_tasks(payload)
        task_id=sorted(tasks)[0]; problem=tasks[task_id]
        from evalplus.evaluate import get_groundtruth,check_correctness
        from evalplus.eval._special_oracle import MBPP_OUTPUT_NOT_NONE_TASKS
        oracle=get_groundtruth({task_id:problem},payload['benchmark_sha256']+'-selftest',
            [] if payload['benchmark']=='humaneval' else MBPP_OUTPUT_NOT_NONE_TASKS)[task_id]
        for label,code,expected in [('official_reference',problem['prompt']+problem['canonical_solution'],'pass'),
                                    ('official_malformed','def broken(:','fail')]:
            result=check_correctness(payload['benchmark'],0,problem,code,oracle,base_only=False,fast_check=True)
            statuses=[result['base'][0],result['plus'][0]]
            checks[label]={'observed':statuses,'expected':expected,'ok':all(v==expected for v in statuses)}
        # Check important restrictions at runtime, without attempting external access.
        checks['isolation']={'ok':os.getuid()!=0 and Path('/input/sample.json').exists()}
        emit({'selftest':checks,'ok':all(v['ok'] for v in checks.values())})
        return
    name=payload['benchmark']
    tasks=load_tasks(payload)
    from evalplus.evaluate import get_groundtruth, check_correctness
    from evalplus.eval._special_oracle import MBPP_OUTPUT_NOT_NONE_TASKS
    task_id=payload['task_id']
    problem=tasks[task_id]
    oracle=get_groundtruth({task_id:problem},payload['benchmark_sha256']+'-'+task_id.replace('/','_'),
                          [] if name=='humaneval' else MBPP_OUTPUT_NOT_NONE_TASKS)[task_id]
    result=check_correctness(name,0,problem,payload['solution'],oracle,
        base_only=False,fast_check=True,identifier=payload['job_id'],
        min_time_limit=payload['min_time_limit'],gt_time_limit_factor=payload['gt_time_limit_factor'])
    base,plus=result['base'][0],result['plus'][0]
    if base not in ('pass','fail','timeout') or plus not in ('pass','fail','timeout'):
        raise RuntimeError('Unexpected EvalPlus status')
    emit(dict(job_id=payload['job_id'],base_test_status=base,plus_test_status=plus,
              correct=int(base==plus=='pass'),failure_category=None if base==plus=='pass'
              else 'execution_timeout' if 'timeout' in (base,plus) else 'wrong_answer_or_runtime'))

if __name__=='__main__':
    main()
