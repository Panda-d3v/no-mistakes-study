#!/usr/bin/env python3
"""Explicit pilot-only runtime continuation; never changes original run manifests."""
import argparse
from pathlib import Path
from no_mistakes.environment import now
from no_mistakes.evaluate import image_identity
from no_mistakes.generate import (verify_run,verify_record,verified_sandbox,capture_job,
                                  validate_thinking_support,validate_warmup,completeness)
from no_mistakes.ollama_client import Ollama,parse_response
from no_mistakes.resources import ResourceMonitor
from no_mistakes.storage import read_json,write_json,sha_file,atomic_bytes,run_lock
from no_mistakes.streaming import capture_stream


class PinnedPilotClient(Ollama):
    def __init__(self,config,identity,evidence):
        super().__init__(config['ollama_url'],config['request_timeout_seconds'])
        self.expected=identity;self.evidence=evidence;self.model=config['model']

    def check_runtime(self):
        version=self.request('/api/version')
        model_digest=self.digest(self.model)
        if version!=self.expected['version'] or model_digest!=self.expected['model_digest']:
            raise RuntimeError('Runtime/model changed again; pilot continuation halted')
        return dict(version=version,model_digest=model_digest)

    def iter_response_bytes(self,path,body):
        number=0
        while (self.evidence/f'request-runtime-{number:03d}.json').exists():number+=1
        event=dict(started_at=now(),before=self.check_runtime(),status='started')
        try:
            yield from super().iter_response_bytes(path,body)
            event['after']=self.check_runtime();event['status']='completed'
        except BaseException as error:
            event.update(status='interrupted',error=f'{type(error).__name__}: {error}')
            raise
        finally:
            event['finished_at']=now()
            write_json(self.evidence/f'request-runtime-{number:03d}.json',event)


def validate_transition(manifest,old,new,from_version,to_version):
    if manifest['stage']!='pilot':raise RuntimeError('Runtime continuation is restricted to the unscored technical pilot stage')
    if old['version']!={'version':from_version} or new['version']!={'version':to_version}:
        raise RuntimeError('Explicit old/new server versions do not match observed identities')
    if old['model_digest']!=new['model_digest']:
        raise RuntimeError('Model substitution is forbidden')
    if from_version==to_version:raise RuntimeError('No runtime transition to adopt')


def continue_pilot(run,from_version,to_version,reason):
    run=Path(run)
    with run_lock(run):
        m,tasks,jobs=verify_run(run)
        if (run/'freeze.json').exists():raise RuntimeError('Cannot amend a frozen pilot')
        old=read_json(run/'model.json')
        raw_client=Ollama(m['config']['ollama_url'],m['config']['request_timeout_seconds'])
        new=raw_client.identity(m['config']['model'])
        validate_transition(m,old,new,from_version,to_version)
        validate_thinking_support(new,m['config']['think'])
        sandbox=image_identity(m['config']['sandbox']['image']);verified_sandbox(run,sandbox)
        completed=[];pending=[]
        for job in jobs:
            record_path=run/'raw'/job['job_id']/'record.json'
            if record_path.exists():
                verify_record(run,m,tasks[job['task_id']],job,read_json(record_path));completed.append(job['job_id'])
            else:pending.append(job)
        evidence=run/'runtime-continuation'
        evidence.mkdir(exist_ok=True)
        if (evidence/'manifest.json').exists():
            saved=read_json(evidence/'manifest.json')
            if saved['script_sha256']!=sha_file(__file__) or saved['new_identity']!=new:
                raise RuntimeError('Continuation implementation/runtime changed')
        else:
            write_json(evidence/'manifest.json',dict(created_at=now(),reason=reason,
                protocol_amendment='protocol/amendment-4-pilot-runtime-update.md',
                script_sha256=sha_file(__file__),original_manifest_sha256=sha_file(run/'manifest.json'),
                original_model_identity_sha256=sha_file(run/'model.json'),source_hash=m['source_hash'],
                config_hash=m['config_hash'],old_identity=old,new_identity=new,
                completed_before_continuation=completed,pending_jobs=[j['job_id'] for j in pending],
                note='Original provenance is unchanged. This explicit runtime exception applies only to pilot collection; main freeze requires separate review.'))
        client=PinnedPilotClient(m['config'],new,evidence)
        request=client.chat_body(m['config'],[{'role':'user','content':'Return only a Python function named warmup that returns its argument x.'}],0)
        if not (evidence/'warmup-request.json').exists():write_json(evidence/'warmup-request.json',request)
        elif read_json(evidence/'warmup-request.json')!=request:raise RuntimeError('Warm-up request changed')
        if not (evidence/'warmup.body').exists():
            if (evidence/'warmup.stream.body').exists():
                if not (evidence/'warmup-resources.json').exists():raise RuntimeError('Original warm-up telemetry missing')
                body=capture_stream(client,request,evidence/'warmup.stream.body',evidence/'warmup-events.jsonl','updated-runtime warm-up')
            else:
                try:
                    with ResourceMonitor(progress_label='updated-runtime warm-up') as monitor:
                        body=capture_stream(client,request,evidence/'warmup.stream.body',evidence/'warmup-events.jsonl','updated-runtime warm-up')
                finally:
                    write_json(evidence/'warmup-resources.json',monitor.summary())
            atomic_bytes(evidence/'warmup.body',body)
        resources=read_json(evidence/'warmup-resources.json')
        if not resources['counters_available'] or resources['unacceptable_pressure']:
            raise RuntimeError('Updated-runtime warm-up resource gate failed')
        validate_warmup(parse_response((evidence/'warmup.body').read_bytes(),True),m['config']['think'])
        for job in pending:
            client.check_runtime()
            record=capture_job(run,m,tasks[job['task_id']],job,client)
            if record is None:raise RuntimeError('Original fixed attempt budget exhausted; no missing sample scored incorrect')
            logs=[read_json(p) for p in (run/'raw'/job['job_id']).glob('attempt-*.json')]
            if any(a.get('resources',{}).get('unacceptable_pressure') for a in logs):
                raise RuntimeError('Resource gate failed; returned output preserved')
            client.check_runtime()
            print(f'{len(completed)+pending.index(job)+1}/{len(jobs)} {job["job_id"]}: captured under {to_version}',flush=True)
        result=completeness(run)
        if not (evidence/'completion.json').exists():write_json(evidence/'completion.json',dict(completed_at=now(),status=result,final_runtime=client.check_runtime()))
        return result


if __name__=='__main__':
    import json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',required=True);p.add_argument('--from-version',required=True)
    p.add_argument('--to-version',required=True);p.add_argument('--reason',required=True)
    a=p.parse_args()
    print(json.dumps(continue_pilot(a.run,a.from_version,a.to_version,a.reason),indent=2))
