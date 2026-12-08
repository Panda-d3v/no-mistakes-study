#!/usr/bin/env python3
"""Technical diagnostics from saved artifacts; never reads correctness outcomes."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import json
import statistics
from no_mistakes.storage import read_json, write_json


def describe(values):
    values=[v for v in values if v is not None]
    if not values:
        return None
    return {'n':len(values),'min':min(values),'median':statistics.median(values),
            'mean':statistics.mean(values),'max':max(values)}


def report(run):
    run=Path(run);manifest=read_json(run/'manifest.json')
    records=[read_json(p) for p in (run/'raw').glob('*/record.json')]
    attempts=[read_json(p) for p in (run/'raw').glob('*/attempt-*.json')]
    resource=[a['resources'] for a in attempts if a.get('resources')]
    seconds=sum(r['generation_duration'] for r in records)
    output={'timestamp':datetime.now(timezone.utc).isoformat(),'run':str(run),
        'stage':manifest['stage'],'planned':manifest['expected_jobs'],'captured':len(records),
        'incomplete':manifest['expected_jobs']-len(records),
        'truncated':sum(r['truncated'] for r in records),
        'format_or_syntax_invalid':sum(r['extraction_status']=='invalid' for r in records),
        'interface_invalid':sum(r['signature_compatible'] is False for r in records),
        'thinking_present':sum(r['thinking_present'] for r in records),
        'transport_errors':sum(a['status']=='transport_error' for a in attempts),
        'generation_seconds':describe([r['generation_duration'] for r in records]),
        'output_tokens':describe([r['output_tokens'] for r in records]),
        'request_wall_seconds':describe([a.get('wall_seconds') for a in attempts]),
        'ram_available_min_bytes':min((r['min_ram_available_bytes'] for r in resource if r['min_ram_available_bytes'] is not None),default=None),
        'per_request_swap_growth_bytes':describe([r['max_swap_growth_bytes'] for r in resource]),
        'pressure_events':sum(r['unacceptable_pressure'] for r in resource),
        'requests_missing_resource_counters':len(attempts)-len(resource)+sum(not r['counters_available'] for r in resource),
        'attempts_total':len(attempts),'attempts_without_resource_object':len(attempts)-len(resource),
        'projected_main_model_hours':seconds/len(records)*4920/3600 if records else None,
        'projection_note':'Descriptive projection from available jobs; excludes evaluation and downtime. No correctness outcomes read.'}
    path=run/'warmup-resources.json'
    if path.exists():
        output['warmup_resources']={k:v for k,v in read_json(path).items() if k!='samples'}
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',required=True);parser.add_argument('--out')
    args=parser.parse_args();result=report(args.run)
    if args.out:write_json(args.out,result)
    print(json.dumps(result,indent=2,allow_nan=False))
