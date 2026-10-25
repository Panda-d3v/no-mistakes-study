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
from .ollama_client import Ollama, TransportFailure, StreamProtocolError, RuntimeChanged, parse_response
from .streaming import capture_stream
from .prompts import render, digest
from .storage import atomic_bytes, write_json, read_json, sha_file, run_lock


def source_hash():
    root = Path(__file__).resolve().parent
    project = root.parent.parent
    paths = list(root.glob('*.py')) + list((project/'sandbox').glob('*'))
    paths += [project/'pyproject.toml', project/'requirements.lock',project/'experiment.py']
    return digest({str(p.relative_to(project)):sha_file(p) for p in sorted(paths) if p.is_file()})

def prepare(config_path, run, stage='pilot', pilot=None, repetitions=None):
    run = Path(run)
    c = load_config(config_path)
    if stage not in ('pilot','main','incremental'):
        raise ValueError(stage)
    if repetitions is not None:
        if stage!='incremental':raise ValueError('Repetition override requires the amended incremental study')
        c['repetitions']=repetitions
        from .config import validate
        validate(c)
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
    if freeze and freeze.get('benchmark_sha256') != benchmark['sha256']:
        raise RuntimeError('Benchmark differs from pilot freeze')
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


def verify_record(run, manifest, task, job, record):
    """Check actual artifacts, not only mutually agreeing recorded checksums."""
    run = Path(run)
    if any(record.get(k) != job[k] for k in ('job_id','task_id','condition_id','repetition','seed')):
        raise RuntimeError('Generation record does not match scheduled job')
    if record.get('run_id') != manifest['run_id'] or record.get('model_name') != manifest['config']['model']:
        raise RuntimeError('Generation run/model mismatch')
    if record.get('think_requested') is not manifest['config']['think']:
        raise RuntimeError('Generation thinking mode mismatch')
    if record.get('model_digest') != read_json(run/'model.json')['model_digest']:
        raise RuntimeError('Generation model digest mismatch')
    folder = run/'raw'/job['job_id']
    request = read_json(folder/'request.json')
    expected = Ollama().chat_body(manifest['config'],render(task['prompt'],job['condition_id']),job['seed'])
    if request != expected or sha_file(folder/'request.json') != record['request_sha256']:
        raise RuntimeError('Request checksum/content mismatch')
    if record['prompt_hash'] != digest(expected['messages']):
        raise RuntimeError('Prompt checksum mismatch')
    if record['raw_response_path'] != str((folder/'response.body').relative_to(run)):
        raise RuntimeError('Unexpected raw response path')
    if sha_file(folder/'response.body') != record['raw_response_sha256']:
        raise RuntimeError('Raw response checksum mismatch')
    if manifest['config']['stream']:
        if record.get('response_encoding')!='ollama-ndjson-v1':
            raise RuntimeError('Streaming record encoding missing')
        for path_key,hash_key in [('raw_stream_path','raw_stream_sha256'),('stream_events_path','stream_events_sha256')]:
            path=run/record[path_key]
            if path.parent!=folder or sha_file(path)!=record[hash_key]:
                raise RuntimeError('Stream artifact checksum/path mismatch')
        if record['raw_stream_sha256']!=record['raw_response_sha256']:
            raise RuntimeError('Raw stream differs from selected response bytes')
    if record['extracted_code_path']:
        path = run/'extracted'/f'{job["job_id"]}.py'
        if record['extracted_code_path'] != str(path.relative_to(run)) or sha_file(path) != record['extracted_code_sha256']:
            raise RuntimeError('Extracted solution checksum mismatch')


def verified_sandbox(run, identity):
    evidence = read_json(Path(run)/'sandbox_validation.json')
    if evidence.get('image') != identity or evidence.get('result',{}).get('ok') is not True:
        raise RuntimeError('Successful sandbox validation for this image is required')
    return evidence

def capture_job(run, manifest, task, job, client, sleep=time.sleep, renew_transport_budget=False):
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
        verify_record(run,manifest,task,job,record)
        return record
    c = manifest['config']
    # Known protocol/runtime failures require review, never a fresh draw on resume.
    logs=[read_json(p) for p in sorted(folder.glob('attempt-*.json'))
          if re.fullmatch(r'attempt-\d+\.json',p.name)]
    if any(a.get('status')=='runtime_changed' for a in logs):
        raise RuntimeChanged('A runtime change was observed for this output; artifacts retained for review')
    if any(a.get('status')=='protocol_error' for a in logs):
        raise StreamProtocolError('A protocol error was observed for this output; artifacts retained for review')
    if any((a.get('resources') or {}).get('unacceptable_pressure') for a in logs):
        raise RuntimeError('A prior attempt exceeded the resource policy; retained for review before continuing')
    client.check_runtime()
    body_path = folder/'response.body'
    if not body_path.exists():
        delays = c['retry_delays_seconds']
        existing=[int(p.name.split('-')[1].split('.')[0]) for p in folder.glob('attempt-*')
                  if re.match(r'attempt-\d+\.',p.name)]
        limit=max(existing,default=-1)+1+len(delays)+1 if renew_transport_budget else len(delays)+1
        calls=0
        for attempt in range(limit):
            log_path = folder/f'attempt-{attempt:02d}.json'
            stream_path=folder/f'attempt-{attempt:02d}.stream.body'
            events_path=folder/f'attempt-{attempt:02d}.stream-events.jsonl'
            telemetry_path=folder/f'attempt-{attempt:02d}.resources.jsonl'
            if c['stream'] and stream_path.exists():
                # A crash consumes the attempt, but a saved terminal packet is never resampled.
                try:
                    saved=stream_path.read_bytes();parse_response(saved,True)
                except TransportFailure as e:
                    if not log_path.exists():
                        write_json(log_path,dict(status='interrupted_stream',error=str(e),recovered_at=now(),
                            resources=ResourceMonitor.recover(telemetry_path) if telemetry_path.exists() else None))
                else:
                    atomic_bytes(body_path,saved)
                    if not log_path.exists():
                        write_json(log_path,dict(status='response_recovered',recovered_at=now(),
                            resources=ResourceMonitor.recover(telemetry_path) if telemetry_path.exists() else None,
                            resources_missing_after_crash=not telemetry_path.exists()))
                    break
            if log_path.exists():
                continue
            if telemetry_path.exists():
                # Killed before any response byte arrived. This attempt still happened.
                write_json(log_path,dict(status='interrupted_before_response',recovered_at=now(),
                                        resources=ResourceMonitor.recover(telemetry_path)))
                continue
            if calls>=len(delays)+1:break
            t = time.monotonic()
            stamp = now()
            calls+=1
            try:
                with ResourceMonitor(progress_label=job['job_id'],telemetry_path=telemetry_path) as monitor:
                    before=client.check_runtime()
                    if before is not None:write_json(folder/f'attempt-{attempt:02d}.runtime-before.json',before)
                    body = (capture_stream(client,request,stream_path,events_path,job['job_id'])
                            if c['stream'] else client.request_bytes('/api/chat',request))
            except TransportFailure as e:
                # A terminal done:true already received is a completed generation even
                # if the connection subsequently fails. Preserve it without another draw.
                if c['stream'] and stream_path.exists():
                    try:
                        body=stream_path.read_bytes();parse_response(body,True)
                    except TransportFailure:
                        pass
                    else:
                        atomic_bytes(body_path,body)
                        _check_after(client,folder,attempt,log_path,monitor,stamp,t)
                        write_json(log_path,dict(started_at=stamp,wall_seconds=time.monotonic()-t,
                            status='response_captured',transport_tail_error=str(e),resources=monitor.summary()))
                        break
                write_json(log_path,dict(started_at=stamp,wall_seconds=time.monotonic()-t,
                                         status='transport_error',error=str(e),resources=monitor.summary()))
                if monitor.summary()['unacceptable_pressure']:
                    raise RuntimeError('Transport failure with unacceptable resource pressure; run halted') from e
                if calls <= len(delays):
                    sleep(delays[calls-1])
                continue
            except RuntimeChanged as e:
                write_json(log_path,dict(status='runtime_changed',error=str(e),started_at=stamp,resources=monitor.summary()))
                raise
            except StreamProtocolError as e:
                write_json(log_path,dict(started_at=stamp,wall_seconds=time.monotonic()-t,
                    status='protocol_error',error=str(e),resources=monitor.summary()))
                raise
            # Store exact HTTP response before any parsing, validation, or extraction.
            atomic_bytes(body_path,body)
            _check_after(client,folder,attempt,log_path,monitor,stamp,t)
            write_json(log_path,dict(started_at=stamp,wall_seconds=time.monotonic()-t,status='response_captured',resources=monitor.summary()))
            break
    if not body_path.exists():
        return None  # Infrastructure missingness; not an incorrect generation.
    try:
        response = parse_response(body_path.read_bytes(),c['stream'])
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
        code_length=len(code) if code is not None else 0, timestamp=response.get('created_at'))
    if c['stream']:
        matches=[p for p in sorted(folder.glob('attempt-*.stream.body')) if sha_file(p)==record['raw_response_sha256']]
        if len(matches)!=1:raise RuntimeError('Cannot identify unique selected raw stream')
        stream_path=matches[0]
        events_path=stream_path.with_name(stream_path.name.replace('.stream.body','.stream-events.jsonl'))
        record.update(response_encoding='ollama-ndjson-v1',raw_stream_path=str(stream_path.relative_to(run)),
            raw_stream_sha256=sha_file(stream_path),stream_events_path=str(events_path.relative_to(run)),
            stream_events_sha256=sha_file(events_path))
    write_json(folder/'record.json',record)
    return record


def _check_after(client,folder,attempt,log_path,monitor,stamp,started):
    """Never retry a completed response when its post-request identity check fails."""
    try:
        after=client.check_runtime()
    except (RuntimeChanged,TransportFailure) as e:
        write_json(log_path,dict(status='runtime_changed' if isinstance(e,RuntimeChanged) else 'runtime_verification_failed',
            error=str(e),started_at=stamp,wall_seconds=time.monotonic()-started,resources=monitor.summary()))
        raise RuntimeError('Post-response runtime check failed; completed bytes retained. '+str(e)) from e
    if after is not None:write_json(folder/f'attempt-{attempt:02d}.runtime-after.json',after)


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
        if m['stage']=='incremental':
            raise RuntimeError('Use python3 experiment.py run for incremental experiments; condition selection is required')
        # Docker must be functional before collecting any scored generation.
        sandbox_identity = image_identity(m['config']['sandbox']['image'])
        if m['pilot_freeze'] and m['pilot_freeze']['sandbox_identity'] != sandbox_identity:
            raise RuntimeError('Sandbox image differs from pilot freeze')
        if not (run/'sandbox.json').exists():
            write_json(run/'sandbox.json',sandbox_identity)
        elif read_json(run/'sandbox.json') != sandbox_identity:
            raise RuntimeError('Evaluation image changed')
        verified_sandbox(run,sandbox_identity)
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
            if m['pilot_freeze'] and any(m['pilot_freeze']['model_identity'][k] != identity[k] for k in ('show','version')):
                raise RuntimeError('Ollama/model configuration differs from pilot freeze')
            write_json(run/'model.json',identity)
        client.pin_runtime(identity)
        if not (run/'warmup.body').exists():
            request=client.chat_body(c,[{'role':'user','content':'Return only a Python function named warmup that returns its argument x.'}],0)
            if not (run/'warmup-request.json').exists():
                write_json(run/'warmup-request.json',request)
            elif read_json(run/'warmup-request.json') != request:
                raise RuntimeError('Warm-up request changed')
            if c['stream'] and (run/'warmup.stream.body').exists():
                if not (run/'warmup-resources.json').exists():
                    raise RuntimeError('Warm-up resource telemetry lost after crash; cannot replace it with recovery-time measurements')
                warm_body=capture_stream(client,request,run/'warmup.stream.body',run/'warmup-stream-events.jsonl','unscored warm-up')
            else:
                try:
                    with ResourceMonitor(progress_label='unscored warm-up') as monitor:
                        warm_body=(capture_stream(client,request,run/'warmup.stream.body',run/'warmup-stream-events.jsonl','unscored warm-up')
                                   if c['stream'] else client.request_bytes('/api/chat',request))
                finally:
                    if not (run/'warmup-resources.json').exists():
                        write_json(run/'warmup-resources.json',monitor.summary())
            atomic_bytes(run/'warmup.body',warm_body)
        if (run/'warmup-resources.json').exists():
            resources=read_json(run/'warmup-resources.json')
            if not resources['counters_available']:
                raise RuntimeError('Cannot verify hardware resource pressure during warm-up')
            if resources['unacceptable_pressure']:
                raise RuntimeError('Warm-up caused unacceptable hardware resource pressure')
        else:
            raise RuntimeError('Warm-up resource telemetry missing; start a new documented pilot')
        warm = parse_response((run/'warmup.body').read_bytes(),c['stream'])
        validate_warmup(warm,c['think'])
        for i,j in enumerate(jobs):
            # Detect floating-tag mutation before every model request, including resumes.
            if client.digest(c['model']) != identity['model_digest']:
                raise RuntimeError('Model tag digest changed')
            r = capture_job(run,m,tasks[j['task_id']],j,client)
            logs=sorted((run/'raw'/j['job_id']).glob('attempt-*.json'))
            if any((read_json(p).get('resources') or {}).get('unacceptable_pressure') for p in logs):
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
        sandbox_identity=read_json(run/'sandbox.json')
        verified_sandbox(run,sandbox_identity)
        validate_warmup(parse_response((run/'warmup.body').read_bytes(),m['config']['stream']),m['config']['think'])
        warmup_resources=read_json(run/'warmup-resources.json')
        if not warmup_resources['counters_available'] or warmup_resources['unacceptable_pressure']:
            raise RuntimeError('Pilot warm-up resource validation failed')
        recs=[read_json(run/'raw'/j['job_id']/'record.json') for j in jobs]
        from .analyze import collect
        _,_,rows=collect(run,evaluation)
        if any(row['correct'] is None for row in rows):
            raise RuntimeError('Pilot evaluation incomplete')
        # Technical summary deliberately omits correctness comparisons.
        seconds=sum(r['generation_duration'] for r in recs)
        attempts=[read_json(p) for p in (run/'raw').glob('*/attempt-*.json') if re.fullmatch(r'attempt-\d+\.json',p.name)]
        resources=[a['resources'] for a in attempts if isinstance(a.get('resources'),dict)]
        if any(r['unacceptable_pressure'] for r in resources):
            raise RuntimeError('Pilot resource pressure requires a documented technical review before freeze')
        if len(resources)!=len(attempts) or any(not r['counters_available'] for r in resources):
            raise RuntimeError('Pilot resource telemetry incomplete')
        freeze=dict(created_at=now(),config_hash=m['config_hash'],source_hash=m['source_hash'],
            model_digest=read_json(run/'model.json')['model_digest'], pilot_run=m['run_id'],
            model_identity=read_json(run/'model.json'),benchmark_sha256=m['benchmark']['sha256'],
            sandbox_identity=sandbox_identity,
            sandbox_validation_sha256=sha_file(run/'sandbox_validation.json'),
            evaluation_manifest_sha256=sha_file(run/'evaluations'/evaluation/'manifest.json'),
            pilot_manifest_sha256=sha_file(run/'manifest.json'),evaluation=evaluation,
            extraction_version=VERSION,completed=len(recs),total_generation_seconds=seconds,
            projected_main_generation_hours=seconds/len(recs)*m['benchmark']['task_count']*10*m['config']['repetitions']/3600,
            invalid_format=sum(r['extraction_status']=='invalid' for r in recs),truncated=sum(r['truncated'] for r in recs),
            invalid_interface=sum(r['signature_compatible'] is False for r in recs),
            mean_generation_seconds=seconds/len(recs),
            transport_failures=sum(a['status']=='transport_error' for a in attempts),
            min_ram_available_bytes=min(r['min_ram_available_bytes'] for r in resources),
            max_per_request_swap_growth_bytes=max(r['max_swap_growth_bytes'] for r in resources),
            resource_policy=warmup_resources.get('resource_policy','original-1GiB-swap-stop'),
            swap_warning_requests=sum(r.get('swap_growth_warning',False) for r in resources),
            think_requested=m['config']['think'],thinking_observed=sum(r['thinking_present'] for r in recs),
            decision='Retain exact prespecified decoding, extraction, conditions, and repetition count.')
        write_json(run/'freeze.json',freeze)
    return freeze
