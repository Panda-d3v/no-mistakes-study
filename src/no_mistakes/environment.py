import importlib.metadata
import os
import platform
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()

def command(args, timeout=15):
    if not shutil.which(args[0]):
        return dict(available=False, error=f'{args[0]} not installed')
    try:
        r = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
        return dict(available=True, returncode=r.returncode, stdout=r.stdout, stderr=r.stderr)
    except (OSError, subprocess.TimeoutExpired) as e:
        return dict(available=True, error=str(e))

def snapshot():
    versions = {}
    for p in ('evalplus','numpy','pandas','matplotlib','PyYAML'):
        try:
            versions[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            versions[p] = None
    memory = None
    try:
        memory = Path('/proc/meminfo').read_text()
    except OSError:
        pass
    return dict(timestamp=now(), python=platform.python_version(), os=platform.platform(),
        cpu=platform.processor(), cpu_count=os.cpu_count(), memory=memory,
        gpu=command(['nvidia-smi','--query-gpu=name,memory.total,memory.free','--format=csv']),
        ollama_cli=command(['ollama','--version']), docker=command(['docker','version']),
        git_commit=command(['git','rev-parse','HEAD']), git_status=command(['git','status','--porcelain']),
        packages=versions, inference_environment={k:v for k,v in os.environ.items()
            if k.startswith('OLLAMA_') or k in ('CUDA_VISIBLE_DEVICES','ROCR_VISIBLE_DEVICES','HIP_VISIBLE_DEVICES')})
