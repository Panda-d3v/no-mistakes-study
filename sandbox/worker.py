"""Container-only entrypoint. Never run this file in the research host process."""
import os
import json
import hashlib
import socket
import fcntl
import struct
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
        for label,value,expected in [('find_zero_correct',0.0,'pass'),('find_zero_wrong',1.0,'fail')]:
            code=f'def find_zero(xs):\n    return {value}\n'
            status,_=untrusted_check('humaneval',code,[[[0.0,1.0]]],'find_zero',[0.0],1e-6,[0.001],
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
        if payload['benchmark']=='humaneval':
            special=tasks['HumanEval/32']
            expected=get_groundtruth({'HumanEval/32':special},payload['benchmark_sha256']+'-findzero-selftest',[])
            result=check_correctness('humaneval',0,special,special['prompt']+special['canonical_solution'],
                                     expected['HumanEval/32'],base_only=False,fast_check=True)
            statuses=[result['base'][0],result['plus'][0]]
            from evalplus.eval._special_oracle import _poly
            residual_failures={suite:sum(abs(_poly(*inp,out))>special['atol']
                for inp,out in zip(special[suite+'_input'],expected['HumanEval/32'][suite])) for suite in ('base','plus')}
            expected_statuses=['pass' if residual_failures[suite]==0 else 'fail' for suite in ('base','plus')]
            checks['official_find_zero_reference']={'observed':statuses,'expected_from_unchanged_oracle':expected_statuses,
                'canonical_residual_failures':residual_failures,'ok':statuses==expected_statuses,
                'note':'The canonical reference itself can fail extended residual checks. Tests and tolerance are unchanged.'}
        # Observe effective kernel restrictions, not just command-line intent.
        status=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
        mounts={parts[1]:parts[3].split(',') for line in Path('/proc/mounts').read_text().splitlines()
                if len(parts:=line.split())>=4}
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as probe:
            interfaces=[dict(name=name,flags=struct.unpack_from('H',fcntl.ioctl(probe,0x8913,
                struct.pack('256s',name.encode())),16)[0]) for _,name in socket.if_nameindex()]
        isolation=dict(uid=os.getuid(),cap_eff=status['CapEff'].strip(),
            no_new_privs=int(status['NoNewPrivs']),seccomp=int(status['Seccomp']),
            network_interfaces=sorted(name for _,name in socket.if_nameindex()),
            sysfs_network_entries=sorted(p.name for p in Path('/sys/class/net').iterdir()),
            interface_flags=interfaces,ipv4_routes=Path('/proc/net/route').read_text(),
            root_readonly='ro' in mounts.get('/',[]),input_readonly='ro' in mounts.get('/input',[]),
            memory_max=Path('/sys/fs/cgroup/memory.max').read_text().strip(),
            pids_max=Path('/sys/fs/cgroup/pids.max').read_text().strip(),
            cpu_max=Path('/sys/fs/cgroup/cpu.max').read_text().strip())
        isolation['ok']=(isolation['uid']==65534 and int(isolation['cap_eff'],16)==0
            and isolation['no_new_privs']==1 and isolation['seccomp']==2
            and all(not (i['flags'] & 1) or (i['flags'] & 8) for i in interfaces)
            and len(isolation['ipv4_routes'].splitlines())==1
            and isolation['root_readonly'] and isolation['input_readonly']
            and isolation['memory_max']!='max' and isolation['pids_max']!='max'
            and isolation['cpu_max'].split()[0]!='max')
        checks['isolation']=isolation
        patch_path=Path('/opt/study/evalplus-patch.json')
        emit({'selftest':checks,'ok':all(v['ok'] for v in checks.values()),
              'evalplus_patch':json.loads(patch_path.read_text()) if patch_path.exists() else None})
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
