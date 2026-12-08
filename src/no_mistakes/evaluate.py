"""Host orchestrator. Generated Python executes only inside restricted Docker."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import time
import uuid
import re
from .environment import now
from .storage import atomic_bytes, write_json, read_json, sha_file, run_lock
from .prompts import digest


def image_identity(image):
    if not shutil.which('docker'):
        raise RuntimeError('Docker unavailable; host execution is forbidden')
    # This Docker Desktop/client pair lists local tags correctly but sometimes
    # returns "No such image" when inspecting the tag. Resolve an exact local
    # tag to a unique immutable ID, then inspect and execute that same ID.
    if re.fullmatch(r'sha256:[0-9a-f]{64}',image):
        selected=image
    else:
        q=subprocess.run(['docker','image','ls','--no-trunc','--quiet','--filter',f'reference={image}'],
                         capture_output=True,text=True,timeout=20)
        if q.returncode:raise RuntimeError(f'Docker image listing failed: {q.stderr.strip()}')
        ids=set(q.stdout.split())
        if len(ids)!=1 or not all(re.fullmatch(r'sha256:[0-9a-f]{64}',v) for v in ids):
            raise RuntimeError(f'Expected one local image ID for {image}; got {sorted(ids)}')
        selected=ids.pop()
    r=subprocess.run(['docker','image','inspect',selected,'--format','{{json .}}'],
                     capture_output=True,text=True,timeout=20)
    if r.returncode:raise RuntimeError(f'Docker image inspection failed for {selected}: {r.stderr.strip()}')
    d=json.loads(r.stdout)
    if d['Id']!=selected or (image!=selected and image not in d.get('RepoTags',[])):
        raise RuntimeError('Docker image tag/immutable-ID binding mismatch')
    return dict(id=d['Id'],repo_digests=d.get('RepoDigests',[]),image=image)


def docker_command(image_id, input_dir, config, name):
    return ['docker','run','--name',name,'--pull','never','--network','none',
        '--read-only','--user','65534:65534','--cap-drop','ALL','--security-opt','no-new-privileges',
        '--memory',str(config['memory']),'--memory-swap',str(config['memory']),
        '--cpus',str(config['cpus']),'--pids-limit',str(config['pids']),
        '--ulimit','nofile=128:128','--ulimit','core=0:0',
        '--tmpfs','/work:rw,noexec,nosuid,size=512m,mode=1777',
        '--tmpfs','/tmp:rw,noexec,nosuid,size=256m,mode=1777',
        '--shm-size','64m','--mount',f'type=bind,src={input_dir},dst=/input,readonly',
        image_id]


def run_container(payload, dataset_path, sandbox, image_id):
    """Only a private read-only input directory is mounted; no output/host sockets."""
    with tempfile.TemporaryDirectory(prefix='no-mistakes-input-') as tmp:
        root=Path(tmp);root.chmod(0o755)
        (root/'sample.json').write_text(json.dumps(payload),encoding='utf-8')
        (root/'sample.json').chmod(0o444)
        if dataset_path:
            shutil.copyfile(dataset_path,root/'benchmark.jsonl')
            (root/'benchmark.jsonl').chmod(0o444)
        name='no-mistakes-'+uuid.uuid4().hex
        args=docker_command(image_id,str(root),sandbox,name)
        started=time.monotonic(); error=None; rc=None; state=None
        with tempfile.TemporaryFile() as out:
            try:
                p=subprocess.Popen(args,stdout=out,stderr=subprocess.STDOUT)
                while p.poll() is None:
                    if time.monotonic()-started > sandbox['wall_seconds']:
                        error='container_wall_timeout';break
                    if out.tell()>8*1024*1024:
                        error='container_output_limit';break
                    time.sleep(0.1)
                if error:
                    subprocess.run(['docker','kill',name],capture_output=True,timeout=20)
                    p.kill()
                rc=p.wait(timeout=20)
                q=subprocess.run(['docker','inspect',name,'--format','{{json .State}}'],capture_output=True,text=True,timeout=20)
                if q.returncode==0: state=json.loads(q.stdout)
            except (OSError,subprocess.SubprocessError) as e:
                error=str(e)
            finally:
                subprocess.run(['docker','rm','--force',name],capture_output=True,timeout=20)
            out.seek(0);output=out.read(8*1024*1024).decode('utf-8',errors='replace')
        metadata=dict(timestamp=now(),wall_seconds=time.monotonic()-started,returncode=rc,
                      state=state,error=error,command=args,output=output)
        if rc!=0 or error:
            return None,metadata
        lines=[l[len('STUDY_RESULT='):] for l in output.splitlines() if l.startswith('STUDY_RESULT=')]
        try:
            if len(lines)!=1: raise ValueError('Expected exactly one structured evaluator result')
            result=json.loads(lines[0])
        except ValueError as e:
            metadata['error']=str(e);return None,metadata
        return result,metadata


def validate_sandbox(run, evaluation=None, image=None):
    from .generate import verify_run
    run=Path(run)
    with run_lock(run):
        m,_,_=verify_run(run,require_source=evaluation is None)
        if image and not evaluation:raise ValueError('An alternate image requires an explicit evaluation version')
        if evaluation and not re.fullmatch(r'[A-Za-z0-9_-]+',evaluation):raise ValueError('Invalid evaluation version')
        identity=image_identity(image or m['config']['sandbox']['image'])
        result,meta=run_container({'selftest':True,'benchmark':m['benchmark']['name'],
            'benchmark_sha256':m['benchmark']['sha256']},run/'benchmark.jsonl',m['config']['sandbox'],identity['id'])
        attempt=0
        while (run/f'sandbox-validation-attempt-{attempt:02d}.json').exists():attempt+=1
        write_json(run/f'sandbox-validation-attempt-{attempt:02d}.json',dict(image=identity,result=result,metadata=meta))
        if not result or result.get('ok') is not True:
            raise RuntimeError(f'Sandbox selftest failed: {meta}')
        validation_path=run/'evaluation-validations'/f'{evaluation}.json' if evaluation else run/'sandbox_validation.json'
        write_json(validation_path,dict(timestamp=now(),image=identity,result=result,metadata=meta))
        if evaluation is None and not (run/'sandbox.json').exists():write_json(run/'sandbox.json',identity)
    return result


def evaluate(run, version, image=None, job_ids=None):
    import re
    from .generate import verify_run,verify_record,verified_sandbox
    if not re.fullmatch(r'[A-Za-z0-9_-]+',version):raise ValueError('Invalid evaluation version')
    run=Path(run)
    with run_lock(run):
        m,tasks,jobs=verify_run(run,require_source=False)
        if job_ids is not None:
            if not set(job_ids)<={j['job_id'] for j in jobs}:raise ValueError('Unknown evaluation job IDs')
            jobs=[j for j in jobs if j['job_id'] in job_ids]
        sandbox={**m['config']['sandbox'],'image':image or m['config']['sandbox']['image']}
        identity=image_identity(sandbox['image'])
        validation_path=run/'evaluation-validations'/f'{version}.json'
        if validation_path.exists():
            evidence=read_json(validation_path)
            if evidence.get('image')!=identity or evidence.get('result',{}).get('ok') is not True:
                raise RuntimeError('Successful versioned evaluator validation required')
        else:
            if image:raise RuntimeError('Validate the alternate image for this evaluation version first')
            evidence=verified_sandbox(run,identity)
        dest=run/'evaluations'/version
        dest.mkdir(parents=True,exist_ok=True)
        eval_identity=dict(source_sha256=sha_file(__file__),image=identity,
            benchmark_sha256=m['benchmark']['sha256'],settings=sandbox,evalplus_version='0.3.1',
            evalplus_patch=evidence.get('result',{}).get('evalplus_patch'))
        if (dest/'manifest.json').exists():
            if read_json(dest/'manifest.json')['identity']!=eval_identity:
                raise RuntimeError('Evaluator changed; select a new evaluation version')
        else:
            write_json(dest/'manifest.json',dict(identity=eval_identity,created_at=now()))
        for j in jobs:
            out=dest/f'{j["job_id"]}.json'
            if out.exists():continue
            raw=run/'raw'/j['job_id']/'record.json'
            if not raw.exists():continue
            r=read_json(raw)
            verify_record(run,m,tasks[j['task_id']],j,r)
            if sha_file(run/r['raw_response_path'])!=r['raw_response_sha256']:
                raise RuntimeError('Raw response checksum mismatch')
            if r['extracted_code_path'] and sha_file(run/r['extracted_code_path'])!=r['extracted_code_sha256']:
                raise RuntimeError('Extracted solution checksum mismatch')
            failure=r['failure_category']
            if not r['syntax_valid'] or r['signature_compatible'] is False:
                result=dict(job_id=j['job_id'],base_test_status='not_run_invalid',plus_test_status='not_run_invalid',
                            correct=0,failure_category=failure)
            else:
                payload=dict(job_id=j['job_id'],task_id=j['task_id'],benchmark=m['benchmark']['name'],
                    benchmark_sha256=m['benchmark']['sha256'],solution=(run/r['extracted_code_path']).read_text(),
                    min_time_limit=sandbox['min_time_limit'],gt_time_limit_factor=sandbox['gt_time_limit_factor'])
                result,meta=run_container(payload,run/'benchmark.jsonl',sandbox,identity['id'])
                attempt=0
                while (dest/f'{j["job_id"]}-attempt-{attempt}.json').exists():attempt+=1
                write_json(dest/f'{j["job_id"]}-attempt-{attempt}.json',meta)
                if result is None:
                    raise RuntimeError('Evaluation infrastructure failed; raw output retained, no incorrect score assigned')
                if (result.get('job_id')!=j['job_id'] or result.get('correct') not in (0,1)
                    or result.get('base_test_status') not in ('pass','fail','timeout')
                    or result.get('plus_test_status') not in ('pass','fail','timeout')
                    or result['correct'] != int(result['base_test_status']==result['plus_test_status']=='pass')):
                    raise RuntimeError('Evaluation result identifier/schema mismatch')
            result.update(evaluation_version=version,raw_response_sha256=r['raw_response_sha256'],
                          extracted_code_sha256=r['extracted_code_sha256'],timestamp=now())
            write_json(out,result)
            print(j['job_id'],'evaluated',flush=True)
    return dict(evaluation=version)
