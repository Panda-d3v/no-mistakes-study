import argparse
import json
import sys
from pathlib import Path
from .storage import write_json


def main(argv=None):
    p=argparse.ArgumentParser(description='NO MISTAKES!!! controlled experiment')
    subs=p.add_subparsers(dest='command',required=True)
    q=subs.add_parser('doctor',help='Read-only infrastructure checks; optionally save a report')
    q.add_argument('--config',default='configs/main.yaml');q.add_argument('--out')
    q=subs.add_parser('prepare');q.add_argument('--config',default='configs/main.yaml')
    q.add_argument('--run',required=True);q.add_argument('--stage',choices=['pilot','main'],default='pilot');q.add_argument('--pilot')
    for cmd in ['generate','validate-sandbox','completeness','evaluate','freeze','analyze','restore-extracted']:
        q=subs.add_parser(cmd);q.add_argument('--run',required=True)
        if cmd in ('evaluate','freeze','analyze'):q.add_argument('--evaluation',required=True)
        if cmd=='validate-sandbox':q.add_argument('--evaluation')
        if cmd in ('evaluate','validate-sandbox'):q.add_argument('--image')
        if cmd=='completeness':q.add_argument('--evaluation')
        if cmd=='analyze':q.add_argument('--out',required=True)
    a=p.parse_args(argv)
    try:
        if a.command=='doctor':result=doctor(a.config,a.out)
        elif a.command=='prepare':
            from .generate import prepare
            result=prepare(a.config,a.run,a.stage,a.pilot)
        elif a.command=='restore-extracted':
            from .extract import restore_extracted
            result=restore_extracted(a.run)
        elif a.command=='generate':
            from .generate import generate
            result=generate(a.run)
        elif a.command=='validate-sandbox':
            from .evaluate import validate_sandbox
            result=validate_sandbox(a.run,a.evaluation,a.image)
        elif a.command=='completeness':
            from .generate import completeness
            result=completeness(a.run,a.evaluation)
        elif a.command=='evaluate':
            from .evaluate import evaluate
            result=evaluate(a.run,a.evaluation,a.image)
        elif a.command=='freeze':
            from .generate import freeze_pilot
            result=freeze_pilot(a.run,a.evaluation)
        elif a.command=='analyze':
            from .analyze import analyze
            result=analyze(a.run,a.evaluation,a.out)
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0 if a.command!='doctor' or result['ready'] else 2
    except Exception as e:
        print(f'{type(e).__name__}: {e}',file=sys.stderr)
        return 1


def doctor(config_path,out=None):
    from .config import load_config
    from .environment import snapshot
    from .ollama_client import Ollama
    from .evaluate import image_identity
    c=load_config(config_path)
    r=dict(environment=snapshot(),config=c,checks={},ready=False)
    try:
        r['checks']['ollama']=dict(ok=True,identity=Ollama(c['ollama_url'],3).identity(c['model']))
    except Exception as e:r['checks']['ollama']=dict(ok=False,error=str(e))
    try:
        r['checks']['sandbox_image']=dict(ok=True,identity=image_identity(c['sandbox']['image']))
    except Exception as e:r['checks']['sandbox_image']=dict(ok=False,error=str(e))
    r['checks']['evalplus']=dict(ok=r['environment']['packages']['evalplus']=='0.3.1',version=r['environment']['packages']['evalplus'])
    r['ready']=all(x['ok'] for x in r['checks'].values())
    r['limitations']='Readiness is provisional until sandbox selftest and pilot verify resource pressure, VRAM, requested thinking-mode behavior and actual throughput.'
    if out:write_json(Path(out),r)
    return r

if __name__=='__main__':raise SystemExit(main())
