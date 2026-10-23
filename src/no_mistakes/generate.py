"""Independent generation stage. No correctness tests or execution here."""
from pathlib import Path
import json
import random
import re
import time
from .benchmarks import load_benchmark
from .config import load_config
from .environment import now, snapshot
from .extract import extract, VERSION
from .jobs import schedule, validate_jobs
from .resources import ResourceMonitor
from .ollama_client import Ollama, TransportFailure
from .prompts import render, digest
from .storage import atomic_bytes, write_json, read_json, sha_file, run_lock


def source_hash():
    root = Path(__file__).resolve().parent
    project = root.parent.parent
    paths = list(root.glob('*.py')) + list((project/'sandbox').glob('*'))
    paths += [project/'pyproject.toml', project/'requirements.lock']
    return digest({str(p.relative_to(project)):sha_file(p) for p in sorted(paths) if p.is_file()})

def prepare(config_path, run, stage='pilot', pilot=None):
    run = Path(run)
    c = load_config(config_path)
    if stage not in ('pilot','main'):
        raise ValueError(stage)
    if not re.fullmatch(r'[A-Za-z0-9_-]+', run.name):
        raise ValueError('Use an alphanumeric run directory name')
    freeze = None
    if stage == 'main':
        if pilot is None:
            raise ValueError('Main run requires --pilot with a technically validated frozen pilot')
        freeze = read_json(Path(pilot)/'freeze.json')
        if freeze['config_hash'] != digest(c) or freeze['source_hash'] != source_hash():
            raise RuntimeError('Pilot freeze does not match current source/configuration')
    tasks, benchmark, dataset_path = load_benchmark(c['benchmark'],c['benchmark_version'])
    if stage == 'pilot':
        ids = random.Random(c['pilot_seed']).sample(sorted(tasks), c['pilot_tasks'])
        tasks = {t:tasks[t] for t in sorted(ids)}
    reps = 1 if stage == 'pilot' else c['repetitions']
    jobs = schedule(tasks, reps, c['order_seed'])
    if (run/'manifest.json').exists():
        raise FileExistsError('Run already exists; use generate to resume')
    run.mkdir(parents=True, exist_ok=False)
    atomic_bytes(run/'benchmark.jsonl', dataset_path.read_bytes())
    write_json(run/'tasks.json', tasks)
    write_json(run/'jobs.json',jobs)
    manifest = dict(schema_version=1, run_id=run.name, stage=stage, created_at=now(), config=c,
        config_hash=digest(c), source_hash=source_hash(), extraction_version=VERSION,
        tasks_hash=digest(tasks), jobs_hash=digest(jobs), expected_jobs=len(jobs),
        repetitions=reps, benchmark=benchmark, environment=snapshot(), pilot_freeze=freeze)
    write_json(run/'manifest.json',manifest)
    return dict(run=str(run),stage=stage,jobs=len(jobs),benchmark=benchmark)

def verify_run(run, require_source=True):
    run = Path(run)
    m = read_json(run/'manifest.json')
    tasks = read_json(run/'tasks.json')
    jobs = read_json(run/'jobs.json')
    if m['config_hash'] != digest(m['config']) or m['tasks_hash'] != digest(tasks) or m['jobs_hash'] != digest(jobs):
        raise RuntimeError('Immutable run manifest mismatch')
    if sha_file(run/'benchmark.jsonl') != m['benchmark']['sha256']:
        raise RuntimeError('Benchmark checksum mismatch')
    if require_source and m['source_hash'] != source_hash():
        raise RuntimeError('Source changed after preparation; start a new run and log deviation')
    validate_jobs(jobs, tasks, m['repetitions'])
    return m,tasks,jobs

def capture_job(run, manifest, task, job, client, sleep=time.sleep):
    """Recovery reuses captured bytes; a finished generation is never resampled."""
    run = Path(run)
    folder = run/'raw'/job['job_id']
    folder.mkdir(parents=True,exist_ok=True)
    messages = render(task['prompt'],job['condition_id'])
    request = client.chat_body(manifest['config'],messages,job['seed'])
    if (folder/'request.json').exists():
        if read_json(folder/'request.json') != request:
            raise RuntimeError('Request changed on resume')
    else:
        write_json(folder/'request.json',request)
    if (folder/'record.json').exists():
        record = read_json(folder/'record.json')
        if record['extracted_code_path'] and sha_file(run/record['extracted_code_path']) != record['extracted_code_sha256']:
            raise RuntimeError('Extracted code checksum mismatch')
        if sha_file(folder/'response.body') != record['raw_response_sha256']:
            raise RuntimeError('Raw output checksum mismatch')
        if record['prompt_hash'] != digest(messages):
            raise RuntimeError('Prompt checksum mismatch')
        return record
    c = manifest['config']
    body_path = folder/'response.body'
    if not body_path.exists():
        delays = c['retry_delays_seconds']
        for attempt in range(len(delays)+1):
            log_path = folder/f'attempt-{attempt:02d}.json'
            if log_path.exists():
                continue
            t = time.monotonic()
            stamp = now()
            try:
                with ResourceMonitor() as monitor:
                    body = client.request_bytes('/api/chat',request)
            except TransportFailure as e:
                write_json(log_path,dict(started_at=stamp,wall_seconds=time.monotonic()-t,
                                         status='transport_error',error=str(e)))
                if attempt < len(delays):
                    sleep(delays[attempt])
                continue
            # Store exact HTTP response before any parsing, validation, or extraction.
            atomic_bytes(body_path,body)
            write_json(log_path,dict(started_at=stamp,wall_seconds=time.monotonic()-t,status='response_captured',resources=monitor.summary()))
            break
    if not body_path.exists():
        return None  # Infrastructure missingness; not an incorrect generation.
    try:
        response = json.loads(body_path.read_bytes())
    except (ValueError,UnicodeError) as e:
        raise RuntimeError(f'Malformed captured API JSON for {job["job_id"]}: {e}') from e
    if response.get('error') or response.get('done') is not True or not isinstance(response.get('message',{}).get('content'),str):
        raise RuntimeError(f'Incomplete API response captured for {job["job_id"]}; requires infrastructure review')
    msg = response['message']
    if not c['think'] and msg.get('thinking'):
        raise RuntimeError('Unexpected thinking content with think:false; run halted, raw response retained')
    extraction = extract(msg['content'],task['entry_point'],task['signature'])
    code = extraction.pop('code')
    code_path = run/'extracted'/f'{job["job_id"]}.py'
    if code is not None:
        if not code_path.exists():
            atomic_bytes(code_path,code.encode('utf-8'))
        elif code_path.read_text() != code:
            raise RuntimeError('Extraction changed on resume')
    record = dict(**job, run_id=manifest['run_id'],model_name=c['model'],
        model_digest=read_json(run/'model.json')['model_digest'], benchmark_version=manifest['benchmark']['version'],
        prompt_hash=digest(messages), request_sha256=sha_file(folder/'request.json'),
        raw_response_path=str(body_path.relative_to(run)),raw_response_sha256=sha_file(body_path),
        extracted_code_path=str(code_path.relative_to(run)) if code is not None else None,
        extracted_code_sha256=sha_file(code_path) if code is not None else None,
        **extraction, base_test_status=None,plus_test_status=None,correct=None,
        think_requested=c['think'],thinking_present=bool(msg.get('thinking')),
        thinking_characters=len(msg.get('thinking') or ''),answer_characters=len(msg['content']),
        prompt_tokens=response.get('prompt_eval_count'),output_tokens=response.get('eval_count'),
        generation_duration=response.get('total_duration',0)/1e9,
        eval_duration=response.get('eval_duration',0)/1e9,
        truncated=response.get('done_reason')=='length',completion_reason=response.get('done_reason'),
        code_length=len(code) if code is not None else 0, timestamp=response.get('created_at',now()))
    write_json(folder/'record.json',record)
    return record


def validate_thinking_support(identity, requested):
    """Reject an explicitly unsupported boolean; older metadata can use warm-up evidence."""
    metadata=identity.get('show',{}).get('thinking')
    if isinstance(metadata,dict) and isinstance(metadata.get('values'),list):
        if not any(type(value) is bool and value is requested for value in metadata['values']):
            raise RuntimeError(f'Model does not advertise support for think:{str(requested).lower()}')


def validate_warmup(response, requested):
    message=response.get('message',{})
    if response.get('done') is not True or not message.get('content') or response.get('done_reason')=='length':
        raise RuntimeError('Warm-up did not produce a completed final answer; check model/budget before collection')
    observed=bool(message.get('thinking'))
    if observed != requested:
        raise RuntimeError(f'Warm-up thinking output does not match think:{str(requested).lower()}')


def generate(run):
    from .evaluate import image_identity
    run = Path(run)
    with run_lock(run):
        m,tasks,jobs = verify_run(run)
        # Docker must be functional before collecting any scored generation.
        sandbox_identity = image_identity(m['config']['sandbox']['image'])
        if not (run/'sandbox.json').exists():
            write_json(run/'sandbox.json',sandbox_identity)
        elif read_json(run/'sandbox.json') != sandbox_identity:
            raise RuntimeError('Evaluation image changed')
        if not (run/'sandbox_validation.json').exists():
            raise RuntimeError('Run validate-sandbox before generation')
        c = m['config']
        client = Ollama(c['ollama_url'],c['request_timeout_seconds'])
        identity = client.identity(c['model'])
        validate_thinking_support(identity,c['think'])
        if (run/'model.json').exists():
            frozen = read_json(run/'model.json')
            if any(frozen[k] != identity[k] for k in ('model_digest','show','version')):
                raise RuntimeError('Ollama/model configuration changed during run')
        else:
            if m['pilot_freeze'] and m['pilot_freeze']['model_digest'] != identity['model_digest']:
                raise RuntimeError('Model digest differs from pilot freeze')
            write_json(run/'model.json',identity)
        if not (run/'warmup.body').exists():
            request=client.chat_body(c,[{'role':'user','content':'Return only a Python function named warmup that returns its argument x.'}],0)
            if not (run/'warmup-request.json').exists():
                write_json(run/'warmup-request.json',request)
            elif read_json(run/'warmup-request.json') != request:
                raise RuntimeError('Warm-up request changed')
            with ResourceMonitor() as monitor:
                warm_body=client.request_bytes('/api/chat',request)
            atomic_bytes(run/'warmup.body',warm_body)
            write_json(run/'warmup-resources.json',monitor.summary())
        if (run/'warmup-resources.json').exists():
            resources=read_json(run/'warmup-resources.json')
            if not resources['counters_available']:
                raise RuntimeError('Cannot verify hardware resource pressure during warm-up')
            if resources['unacceptable_pressure']:
                raise RuntimeError('Warm-up caused unacceptable hardware resource pressure')
        else:
            raise RuntimeError('Warm-up resource telemetry missing; start a new documented pilot')
        warm = json.loads((run/'warmup.body').read_bytes())
        validate_warmup(warm,c['think'])
        for i,j in enumerate(jobs):
            # Detect floating-tag mutation before every model request, including resumes.
            if client.digest(c['model']) != identity['model_digest']:
                raise RuntimeError('Model tag digest changed')
            r = capture_job(run,m,tasks[j['task_id']],j,client)
            logs=sorted((run/'raw'/j['job_id']).glob('attempt-*.json'))
            if any(read_json(p).get('resources',{}).get('unacceptable_pressure') for p in logs):
                raise RuntimeError('Unacceptable resource pressure observed; raw generation retained, run halted')
            print(f'{i+1}/{len(jobs)} {j["job_id"]}: {"captured" if r else "infrastructure_unavailable"}',flush=True)
            if r is None:
                raise RuntimeError('Fixed transport retries exhausted; run remains incomplete')
    return completeness(run)

def completeness(run, evaluation=None):
    m,tasks,jobs = verify_run(run,require_source=False)
    run=Path(run)
    expected={j['job_id'] for j in jobs}
    actual={p.parent.name for p in (run/'raw').glob('*/record.json')}
    extra=actual-expected
    if extra:
        raise RuntimeError(f'Unexpected completed records: {extra}')
    counts={}
    for j in jobs:
        counts.setdefault(j['condition_id'],{'expected':0,'generated':0,'evaluated':0,'infrastructure_missing':0})
        x=counts[j['condition_id']];x['expected']+=1
        if j['job_id'] in actual:
            x['generated']+=1
        if evaluation:
            p=run/'evaluations'/evaluation/f'{j["job_id"]}.json'
            if p.exists() and read_json(p).get('correct') in (0,1): x['evaluated']+=1
        x['infrastructure_missing']=x['expected']-x['evaluated'] if evaluation else x['expected']-x['generated']
    return dict(run_id=m['run_id'],stage=m['stage'],expected=len(jobs),generated=len(actual),
                complete_generation=actual==expected,by_condition=counts)

def freeze_pilot(run, evaluation):
    run=Path(run)
    with run_lock(run):
        m,tasks,jobs=verify_run(run)
        if m['stage']!='pilot': raise ValueError('Only a pilot can be frozen')
        status=completeness(run,evaluation)
        if not status['complete_generation'] or any(v['evaluated']!=v['expected'] for v in status['by_condition'].values()):
            raise RuntimeError('Pilot must have every generation and evaluation completed')
        if not (run/'sandbox_validation.json').exists(): raise RuntimeError('Sandbox validation missing')
        recs=[read_json(run/'raw'/j['job_id']/'record.json') for j in jobs]
        # Technical summary deliberately omits correctness comparisons.
        seconds=sum(r['generation_duration'] for r in recs)
        freeze=dict(created_at=now(),config_hash=m['config_hash'],source_hash=m['source_hash'],
            model_digest=read_json(run/'model.json')['model_digest'], pilot_run=m['run_id'],
            pilot_manifest_sha256=sha_file(run/'manifest.json'),evaluation=evaluation,
            extraction_version=VERSION,completed=len(recs),total_generation_seconds=seconds,
            projected_main_generation_hours=seconds/len(recs)*m['benchmark']['task_count']*10*m['config']['repetitions']/3600,
            invalid_format=sum(r['extraction_status']=='invalid' for r in recs),truncated=sum(r['truncated'] for r in recs),
            think_requested=m['config']['think'],thinking_observed=sum(r['thinking_present'] for r in recs),
            decision='Retain exact prespecified decoding, extraction, conditions, and repetition count.')
        write_json(run/'freeze.json',freeze)
    return freeze
