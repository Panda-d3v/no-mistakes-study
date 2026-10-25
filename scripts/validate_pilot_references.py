#!/usr/bin/env python3
"""Run trusted official reference checks inside the existing restricted image only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid
from no_mistakes.environment import now
from no_mistakes.evaluate import docker_command,image_identity
from no_mistakes.generate import verify_run,verified_sandbox
from no_mistakes.storage import read_json,write_json,sha_file

CONTAINER_CODE='''
import sys,json
from pathlib import Path
sys.path.insert(0,'/opt/study')
import worker
payload=json.loads(Path('/input/sample.json').read_text())
all_tasks=worker.load_tasks(payload)
from evalplus.evaluate import get_groundtruth,check_correctness
problems={task:all_tasks[task] for task in payload['task_ids']}
oracles=get_groundtruth(problems,payload['benchmark_sha256']+'-pilot-reference-validation',[])
results={}
for task in sorted(problems):
    problem=problems[task]
    code=problem['prompt']+problem['canonical_solution']
    result=check_correctness(payload['benchmark'],0,problem,code,oracles[task],base_only=False,fast_check=True,
                             min_time_limit=payload['min_time_limit'],gt_time_limit_factor=payload['gt_time_limit_factor'])
    results[task]={'base':result['base'][0],'plus':result['plus'][0]}
    if task=='HumanEval/32':
        from evalplus.eval._special_oracle import _poly
        diagnosis={'atol':problem['atol']}
        for suite in ('base','plus'):
            residuals=[abs(_poly(*inp,out)) for inp,out in zip(problem[suite+'_input'],oracles[task][suite])]
            diagnosis[suite]={'inputs':len(residuals),'canonical_residual_failures':sum(v>problem['atol'] for v in residuals),
                              'largest_residual':max(residuals),'recorded_details':len(result[suite][1])}
        results[task]['oracle_diagnostic']=diagnosis
        results[task]['expected_from_unchanged_oracle']={suite:'pass' if diagnosis[suite]['canonical_residual_failures']==0 else 'fail' for suite in ('base','plus')}
print('STUDY_REFERENCE_CHECK='+json.dumps(results),flush=True)
'''


def validate(run,out,evaluation=None,image=None):
    run=Path(run);manifest,tasks,_=verify_run(run,require_source=False)
    if manifest['benchmark']['name']!='humaneval':raise ValueError('This check is for the primary HumanEval+ pilot')
    sandbox={**manifest['config']['sandbox'],'image':image or manifest['config']['sandbox']['image']}
    identity=image_identity(sandbox['image'])
    if evaluation:
        validation=read_json(run/'evaluation-validations'/f'{evaluation}.json')
        if validation.get('image')!=identity or validation.get('result',{}).get('ok') is not True:
            raise RuntimeError('Versioned evaluator has not passed sandbox validation')
    elif not image:
        verified_sandbox(run,identity)
    name='no-mistakes-reference-'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix='no-mistakes-reference-') as temporary:
        root=Path(temporary);root.chmod(0o755)
        payload=dict(benchmark='humaneval',benchmark_sha256=manifest['benchmark']['sha256'],task_ids=sorted(tasks),
                     min_time_limit=sandbox['min_time_limit'],gt_time_limit_factor=sandbox['gt_time_limit_factor'])
        (root/'sample.json').write_text(json.dumps(payload));(root/'sample.json').chmod(0o444)
        shutil.copyfile(run/'benchmark.jsonl',root/'benchmark.jsonl');(root/'benchmark.jsonl').chmod(0o444)
        command=docker_command(identity['id'],str(root),sandbox,name)
        command[-1:-1]=['--entrypoint','python'];command+=['-c',CONTAINER_CODE]
        started=now()
        try:
            process=subprocess.run(command,capture_output=True,text=True,timeout=sandbox['wall_seconds'])
            state=subprocess.run(['docker','inspect',name,'--format','{{json .State}}'],capture_output=True,text=True,timeout=20)
        finally:subprocess.run(['docker','rm','--force',name],capture_output=True,timeout=20)
    lines=[line.split('=',1)[1] for line in process.stdout.splitlines() if line.startswith('STUDY_REFERENCE_CHECK=')]
    results=json.loads(lines[0]) if len(lines)==1 else None
    evidence=dict(started_at=started,finished_at=now(),image=identity,command=command,
        script_sha256=sha_file(__file__),trusted_container_code_sha256=hashlib.sha256(CONTAINER_CODE.encode()).hexdigest(),
        dataset_sha256=manifest['benchmark']['sha256'],returncode=process.returncode,
        stdout=process.stdout,stderr=process.stderr,state=state.stdout,results=results,
        all_references_passed=bool(process.returncode==0 and results and len(results)==len(tasks)
                                   and all(r['base']==r['plus']=='pass' for r in results.values())))
    evidence['all_reference_checks_consistent']=bool(process.returncode==0 and results and len(results)==len(tasks) and
        all(all(r[suite]==r.get('expected_from_unchanged_oracle',{}).get(suite,'pass') for suite in ('base','plus')) for r in results.values()))
    write_json(out,evidence)
    print(json.dumps({'all_references_passed':evidence['all_references_passed'],'all_reference_checks_consistent':evidence['all_reference_checks_consistent'],'results':results},indent=2))
    if not evidence['all_reference_checks_consistent']:raise RuntimeError('Trusted reference checker/oracle mismatch')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True);p.add_argument('--out',required=True)
    p.add_argument('--evaluation');p.add_argument('--image')
    a=p.parse_args();validate(a.run,a.out,a.evaluation,a.image)
