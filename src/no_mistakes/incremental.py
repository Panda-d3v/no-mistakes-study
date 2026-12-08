"""User-amended exploratory collection, with selectable conditions and durable resume.

No candidate Python is executed by this module. All correctness checks use evaluate.py.
"""
import argparse
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import re
import signal
import tempfile
import tarfile
import time
import uuid

from .environment import now
from .generate import (prepare,verify_run,capture_job,validate_thinking_support,
                       validate_warmup,verified_sandbox)
from .ollama_client import Ollama,TransportFailure,RuntimeChanged,parse_response
from .prompts import CONDITIONS,BY_ID,digest
from .resources import ResourceMonitor
from .storage import atomic_bytes,read_json,write_json,sha_file,run_lock
from .streaming import capture_stream

ROOT=Path(__file__).resolve().parents[2]
RUNS=ROOT/'data/runs/experiments'
REPORTS=ROOT/'results/runs/experiments'
AMENDMENT=ROOT/'protocol/amendment-6-incremental.md'
MODEL_DIGEST='d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911'
EVALUATION='eval-v1'
IDS=[c.id for c in CONDITIONS]


def condition_ids(values):
    """Suffixes are matched literally: case, punctuation and whitespace matter."""
    selected={'B0'}
    for value in values:
        if value=='all':selected.update(IDS)
        elif value in BY_ID:selected.add(value)
        elif value=='baseline':selected.add('B0')
        else:
            matches=[c.id for c in CONDITIONS if c.suffix==value]
            if len(matches)!=1:raise ValueError(f'Unknown exact condition {value!r}. Use the conditions command.')
            selected.update(matches)
    return [cid for cid in IDS if cid in selected]


def selected_conditions(run):
    selected=set()
    for path in sorted((Path(run)/'selections').glob('*.json')):
        item=read_json(path)
        ids=item['condition_ids']
        if not ids or not set(ids)<=set(IDS) or 'B0' not in ids:
            raise RuntimeError('Invalid saved condition selection')
        selected.update(ids)
    return [cid for cid in IDS if cid in selected]


def prepare_experiment(run,repetitions):
    """Publish the whole new plan atomically; an interrupted setup leaves no half-run."""
    run=Path(run);run.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.prepare-',dir=run.parent) as tmp:
        staged=Path(tmp)/run.name
        prepare(ROOT/'configs/main.yaml',staged,stage='incremental',repetitions=repetitions)
        atomic_bytes(staged/'protocol-amendment.md',AMENDMENT.read_bytes())
        bundle=io.BytesIO()
        with tarfile.open(fileobj=bundle,mode='w:gz') as archive:
            paths=[ROOT/'experiment.py',ROOT/'pyproject.toml',ROOT/'requirements.lock',ROOT/'README.md']
            paths += [p for folder in ('src/no_mistakes','sandbox','configs','protocol','tests')
                      for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
            for path in sorted(paths):archive.add(path,arcname=str(path.relative_to(ROOT)),recursive=False)
        atomic_bytes(staged/'source.tar.gz',bundle.getvalue())
        write_json(staged/'campaign.json',dict(schema_version=1,run_id=run.name,
            kind='user-amended-incremental-exploratory',created_at=now(),
            required_model_digest=MODEL_DIGEST,condition_universe=IDS,baseline_reused=True,
            manifest_sha256=sha_file(staged/'manifest.json'),
            source_archive_sha256=sha_file(staged/'source.tar.gz'),
            amendment_sha256=sha_file(staged/'protocol-amendment.md'),evaluation=EVALUATION))
        os.rename(staged,run)
        fd=os.open(run.parent,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)


def verify_experiment(run,require_source=False):
    run=Path(run)
    m,tasks,jobs=verify_run(run,require_source=require_source)
    campaign=read_json(run/'campaign.json')
    if (m['stage']!='incremental' or campaign['run_id']!=m['run_id']
        or campaign['manifest_sha256']!=sha_file(run/'manifest.json')
        or campaign['amendment_sha256']!=sha_file(run/'protocol-amendment.md')
        or campaign['source_archive_sha256']!=sha_file(run/'source.tar.gz')
        or campaign['condition_universe']!=IDS or campaign['required_model_digest']!=MODEL_DIGEST
        or campaign['evaluation']!=EVALUATION):
        raise RuntimeError('Incremental experiment identity/integrity mismatch')
    if m['config']['model']!='qwen3.5:9b' or m['config']['think'] is not True or m['config']['stream'] is not True:
        raise RuntimeError('Incremental study requires the exact thinking-enabled streaming model')
    return m,tasks,jobs


def progress(run):
    """Read-only integrity-checked counts; works without Ollama or Docker."""
    from .analyze import collect
    m,_,jobs=verify_experiment(run)
    ids=selected_conditions(run)
    if not ids:return dict(experiment=m['run_id'],conditions=[],by_condition=[],planned=0,generated=0,evaluated=0)
    _,_,rows=collect(run,EVALUATION,ids)
    by=[]
    for cid in ids:
        group=[r for r in rows if r['condition_id']==cid]
        generated=sum(r['generation_status']=='completed' for r in group)
        evaluated=sum(r['correct'] is not None for r in group)
        by.append(dict(condition_id=cid,suffix=BY_ID[cid].suffix,planned=len(group),
            generated=generated,evaluated=evaluated,correct=sum(r['correct'] or 0 for r in group),
            generation_remaining=len(group)-generated,evaluation_pending=generated-evaluated))
    attempts=[p for p in (Path(run)/'raw').glob('*/attempt-*.json') if re.fullmatch(r'attempt-\d+\.json',p.name)]
    files=[p for p in Path(run).rglob('*') if p.is_file() and p.name.endswith(('.jsonl','.body','.json'))]
    latest=max(files,key=lambda p:p.stat().st_mtime) if files else None
    streams=list((Path(run)/'raw').glob('*/attempt-*.stream.body'))+list((Path(run)/'warmup').glob('attempt-*.body'))
    streams=[p for p in streams if p.stat().st_size]
    latest_stream=max(streams,key=lambda p:p.stat().st_mtime) if streams else None
    return dict(experiment=m['run_id'],stage=m['stage'],repetitions=m['repetitions'],conditions=ids,
        planned=len(rows),generated=sum(x['generated'] for x in by),evaluated=sum(x['evaluated'] for x in by),
        by_condition=by,planned_unrequested=len(jobs)-len(rows),attempts=len(attempts),
        last_artifact=str(latest.relative_to(run)) if latest else None,
        last_activity=latest.stat().st_mtime if latest else None,
        last_response_byte_at=latest_stream.stat().st_mtime if latest_stream else None,
        last_stream_bytes=latest_stream.stat().st_size if latest_stream else None)


def print_progress(status):
    print(f"{status['experiment']}: {status['generated']}/{status['planned']} captured, "
          f"{status['evaluated']}/{status['planned']} evaluated",flush=True)
    for row in status['by_condition']:
        print(f"  {row['condition_id']} {row['suffix']!r}: {row['generated']}/{row['planned']} captured; "
              f"{row['evaluated']} evaluated; {row['correct']} successes",flush=True)
    if status.get('last_artifact'):
        age=max(0,time.time()-status['last_activity'])
        print(f"Last artifact update {age:.0f}s ago: {status['last_artifact']}",flush=True)
    if status.get('last_response_byte_at'):
        print(f"Last model-response bytes {max(0,time.time()-status['last_response_byte_at']):.0f}s ago "
              f"({status['last_stream_bytes']} bytes in latest stream).",flush=True)


def check_saved_pressure(run):
    """An interruption or different condition selection cannot clear a hard stop."""
    run=Path(run)
    paths=list(run.glob('raw/*/attempt-*.json'))
    for path in paths:
        if re.fullmatch(r'attempt-\d+\.json',path.name):
            if (read_json(path).get('resources') or {}).get('unacceptable_pressure'):
                raise RuntimeError(f'Prior resource-policy hard stop in {path}; review required before more collection')
    for path in list(run.glob('raw/*/attempt-*.resources.jsonl'))+list(run.glob('warmup/attempt-*.resources.jsonl')):
        if ResourceMonitor.recover(path)['unacceptable_pressure']:
            raise RuntimeError(f'Prior resource-policy hard stop in {path}; review required before more collection')


def ensure_warmup(run,c,client):
    """Unscored attempts can restart; completed responses and telemetry never overwrite."""
    run=Path(run);folder=run/'warmup';folder.mkdir(exist_ok=True)
    request=client.chat_body(c,[{'role':'user','content':'Return only a Python function named warmup that returns its argument x.'}],0)
    if not (folder/'request.json').exists():write_json(folder/'request.json',request)
    elif read_json(folder/'request.json')!=request:raise RuntimeError('Warm-up request changed')
    if (folder/'selected.json').exists():
        selected=read_json(folder/'selected.json')
        body=folder/selected['body'];telemetry=folder/selected['telemetry']
        if sha_file(body)!=selected['body_sha256'] or sha_file(telemetry)!=selected['telemetry_sha256']:
            raise RuntimeError('Warm-up artifact checksum mismatch')
    else:
        attempts=sorted(folder.glob('attempt-*.body'))
        body=None;telemetry=None
        for saved in attempts:
            error=saved.with_suffix('.failure.json')
            if error.exists() and read_json(error).get('status')=='runtime_changed':
                raise RuntimeChanged('Runtime changed during warm-up; use a new experiment')
            try:parse_response(saved.read_bytes(),True)
            except TransportFailure:continue
            body=saved;telemetry=saved.with_suffix('.resources.jsonl');break
        if body is None:
            existing=[int(p.name.split('-')[1].split('.')[0]) for p in folder.glob('attempt-*')]
            start=max(existing,default=-1)+1
            for retry in range(len(c['retry_delays_seconds'])+1):
                stem=folder/f'attempt-{start+retry:02d}'
                body=stem.with_suffix('.body');telemetry=stem.with_suffix('.resources.jsonl')
                with ResourceMonitor(progress_label='unscored warm-up',telemetry_path=telemetry) as monitor:
                    try:
                        before=client.check_runtime()
                        if before is not None:write_json(stem.with_suffix('.runtime-before.json'),before)
                        capture_stream(client,request,body,stem.with_suffix('.events.jsonl'),'unscored warm-up')
                    except TransportFailure as e:
                        # Completed terminal bytes survive a transport error at the tail.
                        try:parse_response(body.read_bytes(),True)
                        except (TransportFailure,FileNotFoundError):
                            write_json(stem.with_suffix('.failure.json'),dict(status='transport_error',error=str(e),at=now()))
                            if monitor.summary()['unacceptable_pressure']:raise RuntimeError('Warm-up resource pressure') from e
                            if retry<len(c['retry_delays_seconds']):
                                time.sleep(c['retry_delays_seconds'][retry]);continue
                            raise RuntimeError('Warm-up transport retries exhausted; repeat the command to resume') from e
                    except RuntimeChanged as e:
                        write_json(stem.with_suffix('.failure.json'),dict(status='runtime_changed',error=str(e),at=now()))
                        raise
                try:
                    after=client.check_runtime()
                except RuntimeChanged as e:
                    write_json(stem.with_suffix('.failure.json'),dict(status='runtime_changed',error=str(e),at=now()))
                    raise
                if after is not None:write_json(stem.with_suffix('.runtime-after.json'),after)
                break
        if telemetry is None or not telemetry.exists():
            raise RuntimeError('Original warm-up resource telemetry missing; no recovery-time measurements substituted')
        client.check_runtime()
        validate_warmup(parse_response(body.read_bytes(),True),True)
        resources=ResourceMonitor.recover(telemetry)
        if not resources['counters_available'] or resources['unacceptable_pressure']:
            raise RuntimeError('Warm-up telemetry unavailable or resource pressure observed')
        write_json(folder/'selected.json',dict(body=body.name,telemetry=telemetry.name,
            body_sha256=sha_file(body),telemetry_sha256=sha_file(telemetry),selected_at=now()))
    validate_warmup(parse_response(body.read_bytes(),True),True)
    resources=ResourceMonitor.recover(telemetry)
    if not resources['counters_available'] or resources['unacceptable_pressure']:
        raise RuntimeError('Warm-up telemetry unavailable or resource pressure observed')


def connect(run,m):
    from .evaluate import image_identity,validate_sandbox
    run=Path(run);c=m['config']
    identity=image_identity(c['sandbox']['image'])
    if not (run/'sandbox_validation.json').exists():
        print('Validating restricted Docker evaluator before collection…',flush=True)
        validate_sandbox(run)
    verified_sandbox(run,identity)
    if (run/'sandbox.json').exists() and read_json(run/'sandbox.json')!=identity:
        raise RuntimeError('Evaluation image changed; start a separate experiment')
    client=Ollama(c['ollama_url'],c['request_timeout_seconds'])
    print('Checking exact Ollama model and runtime identity…',flush=True)
    observed=client.identity(c['model'])
    if observed['model_digest']!=MODEL_DIGEST:
        raise RuntimeError(f'Wrong model digest: expected {MODEL_DIGEST}; observed {observed["model_digest"]}. No substitution allowed.')
    validate_thinking_support(observed,True)
    path=run/'model.json'
    if path.exists():
        frozen=read_json(path)
        if any(frozen[k]!=observed[k] for k in ('model_digest','show','version')):
            raise RuntimeChanged('Saved Ollama version/model differs; restore it or use a new experiment name')
    else:write_json(path,observed)
    client.pin_runtime(observed)
    with run_lock(run):ensure_warmup(run,c,client)
    return client


def save_report(run):
    from .analyze import analyze
    run=Path(run);verify_experiment(run)
    ids=selected_conditions(run)
    if not ids:raise ValueError('No conditions requested yet')
    out=REPORTS/run.name/uuid.uuid4().hex
    result=analyze(run,EVALUATION,out,condition_ids=ids)
    write_json(out/'collection.json',dict(condition_ids=ids,
        selections={p.name:sha_file(p) for p in sorted((run/'selections').glob('*.json'))},
        invocations={str(p.relative_to(run)):sha_file(p) for p in sorted((run/'invocations').rglob('*.json'))}))
    print(f'Report ({result["status"]}): {out/"report.md"}',flush=True)
    return result


@contextmanager
def graceful_termination():
    """SIGTERM follows the same durable cleanup path as Ctrl-C; SIGKILL needs recovery."""
    previous=signal.getsignal(signal.SIGTERM)
    def interrupted(signum,frame):raise KeyboardInterrupt('termination requested')
    signal.signal(signal.SIGTERM,interrupted)
    try:yield
    finally:signal.signal(signal.SIGTERM,previous)


def run_experiment(run,values=None,repetitions=None,max_new=None,batch_size=10):
    from .evaluate import evaluate
    run=Path(run)
    # Lock outside the run so initial preparation is atomic and concurrent commands fail.
    with run_lock(run.parent,f'.{run.name}.driver.lock'),graceful_termination():
        if not (run/'manifest.json').exists():
            if run.exists():raise RuntimeError('Run directory exists without a manifest; inspect it before proceeding')
            if not values:raise ValueError('Choose --condition for a new experiment')
            condition_ids(values)  # Reject typos before preparing anything.
            prepare_experiment(run,repetitions or 1)
        m,tasks,jobs=verify_experiment(run,require_source=True)
        if repetitions is not None and m['repetitions']!=repetitions:
            raise ValueError(f"This experiment has {m['repetitions']} repetition(s); use a new name to change it")
        requested=condition_ids(values) if values else selected_conditions(run)
        if not requested:raise ValueError('Choose --condition for this experiment')
        invocation=uuid.uuid4().hex;folder=run/'invocations'/invocation
        write_json(folder/'started.json',dict(started_at=now(),pid=os.getpid(),condition_ids=requested,
            max_new=max_new,batch_size=batch_size,
            transport_policy='Each explicit run command permits up to four new transport attempts per missing job; '
                             'partial attempts retained. Completed/protocol-error/runtime-changed outputs never resampled.'))
        write_json(run/'selections'/f'{invocation}.json',dict(at=now(),invocation=invocation,
            condition_ids=requested,exact_suffixes={cid:BY_ID[cid].suffix for cid in requested}))
        # An explicit selection controls this invocation. Omitting it resumes the union.
        target=[j for j in jobs if j['condition_id'] in requested]
        try:
            print_progress(progress(run))
            check_saved_pressure(run)
            # Evaluate captured-but-unscored responses before making another generation.
            pending=[j['job_id'] for j in target if (run/'raw'/j['job_id']/'record.json').exists()
                     and not (run/'evaluations'/EVALUATION/f'{j["job_id"]}.json').exists()]
            if pending:evaluate(run,EVALUATION,job_ids=set(pending))
            missing=[j for j in target if not (run/'raw'/j['job_id']/'record.json').exists()]
            if max_new is not None:missing=missing[:max_new]
            client=connect(run,m) if missing else None
            generated=0;batch=[]
            for j in missing:
                with run_lock(run):
                    record=capture_job(run,m,tasks[j['task_id']],j,client,renew_transport_budget=True)
                if record is None:
                    raise RuntimeError(f'Transport attempts exhausted for {j["job_id"]}; repeat the command to resume')
                generated+=1;batch.append(j['job_id'])
                write_json(folder/f'captured-{generated:05d}.json',dict(at=now(),job_id=j['job_id'],
                    raw_response_sha256=record['raw_response_sha256']))
                print(f"Captured {generated}/{len(missing)} this invocation: {j['task_id']} {j['condition_id']} "
                      f"rep {j['repetition']+1}, {record['output_tokens']} tokens, {record['generation_duration']:.1f}s",flush=True)
                pressure=any((read_json(p).get('resources') or {}).get('unacceptable_pressure')
                    for p in (run/'raw'/j['job_id']).glob('attempt-*.json') if re.fullmatch(r'attempt-\d+\.json',p.name))
                if pressure:raise RuntimeError('Unacceptable resource pressure; completed response retained')
                if len(batch)>=batch_size or generated==len(missing):
                    evaluate(run,EVALUATION,job_ids=set(batch));batch=[]
                    status=progress(run)
                    write_json(folder/f'checkpoint-{generated:05d}.json',dict(at=now(),**status))
                    print_progress(status)
            write_json(folder/'finished.json',dict(finished_at=now(),status='invocation_complete',**progress(run)))
            save_report(run)
            return progress(run)
        except BaseException as error:
            write_json(folder/'stopped.json',dict(stopped_at=now(),status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',
                error_type=type(error).__name__,error=str(error),resume='Repeat the same run command; saved responses are reused.'))
            raise


def parser():
    p=argparse.ArgumentParser(description='Select exact prompt conditions; append and safely resume one exploratory experiment.')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('conditions',help='List literal suffixes and IDs (no services needed)')
    for name in ('run','status','report'):
        q=sub.add_parser(name)
        q.add_argument('--experiment',required=True,help='Persistent experiment name; reuse it to append/resume')
        if name=='run':
            q.add_argument('--condition',action='append',help='Exact suffix, ID, baseline, or all; repeat to select several. Omit to resume.')
            q.add_argument('--repetitions',type=int,choices=(1,2,3),help='Fixed at creation; default 1. Later commands reuse it.')
            q.add_argument('--max-new',type=int,help='Capture at most N missing responses this invocation; total plan is unchanged')
            q.add_argument('--batch-size',type=int,default=10,help='Evaluate after this many captures (default 10)')
            q.add_argument('--dry-run',action='store_true',help='Show plan; no writes, Docker or model requests')
        if name=='status':q.add_argument('--json',action='store_true')
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=='conditions':
            for c in CONDITIONS:print(f'{c.id:2s}  {c.suffix!r}' if c.suffix else 'B0  baseline (no suffix)')
            return 0
        if not re.fullmatch(r'[A-Za-z0-9_-]+',args.experiment):raise ValueError('Experiment name must contain only letters, digits, hyphens and underscores')
        run=RUNS/args.experiment
        if args.command=='status':
            status=progress(run)
            if args.json:print(json.dumps(status,indent=2))
            else:print_progress(status)
        elif args.command=='report':
            with run_lock(run.parent,f'.{run.name}.driver.lock'):save_report(run)
        else:
            if args.batch_size<1 or (args.max_new is not None and args.max_new<1):
                raise ValueError('--batch-size and --max-new must be positive')
            if args.dry_run:
                if (run/'manifest.json').exists():
                    m,tasks,_=verify_experiment(run)
                    if args.repetitions is not None and args.repetitions!=m['repetitions']:raise ValueError('Repetitions differ from the saved plan')
                    ids=set(selected_conditions(run))|set(condition_ids(args.condition) if args.condition else [])
                    reps=m['repetitions'];n=len(tasks)
                else:
                    if not args.condition:raise ValueError('Choose --condition for a new experiment')
                    ids=set(condition_ids(args.condition));reps=args.repetitions or 1;n=164
                active=condition_ids(args.condition) if args.condition else [cid for cid in IDS if cid in ids]
                print(json.dumps(dict(experiment=args.experiment,conditions=[cid for cid in IDS if cid in ids],
                    collect_this_invocation=active,
                    tasks=n,repetitions=reps,planned_selected=n*reps*len(ids),max_new=args.max_new,
                    baseline='Collected if missing, otherwise reused',stage='incremental exploratory',
                    run=str(run),dry_run=True),indent=2))
            else:run_experiment(run,args.condition,args.repetitions,args.max_new,args.batch_size)
        return 0
    except KeyboardInterrupt:
        print('\nStopped safely. Completed responses and partial attempts are saved. Repeat the command to resume.',flush=True)
        return 130
    except (RuntimeError,ValueError,OSError) as error:
        print(f'ERROR: {error}',flush=True)
        print('Existing artifacts were retained. No incorrect score is assigned to infrastructure failures.',flush=True)
        return 1
