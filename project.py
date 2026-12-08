#!/usr/bin/env python3
"""Project-local Ollama lifecycle and an audited adapter for the frozen collector."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / '.venv/bin/python'
if PYTHON.exists() and Path(sys.prefix).resolve() != (ROOT / '.venv').resolve():
    os.execv(str(PYTHON), [str(PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])
sys.path.insert(0, str(ROOT / 'src'))

import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import signal
import socket
import subprocess
import time
import uuid
from unittest.mock import patch

import psutil
from no_mistakes import incremental as inc
from no_mistakes.environment import now
from no_mistakes.ollama_client import Ollama, RuntimeChanged, TransportFailure
from no_mistakes.storage import atomic_bytes, read_json, write_json, run_lock

RUNTIME = ROOT / '.runtime'
VERSION = '0.40.11'
URL = 'http://127.0.0.1:11435'
EXE = RUNTIME / f'ollama-{VERSION}/ollama'
STATE = RUNTIME / 'server.json'
AMENDMENT = ROOT / 'protocol/amendment-7-project-runtime.md'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def parameter_lines(text, prefix=''):
    lines = [line for line in text.splitlines() if line.startswith(prefix) and line.strip()]
    names = [line[len(prefix):].split(None, 1)[0] for line in lines]
    if len(names) != len(set(names)):
        raise RuntimeChanged('Repeated model parameter names cannot be reordered safely')
    return Counter(lines)


def same_show(saved, observed):
    """Only order of unique PARAMETER lines may vary; every value stays exact."""
    if saved.keys() != observed.keys():
        return False
    for key in saved:
        old, new = saved[key], observed[key]
        if old == new:
            continue
        if key == 'parameters' and isinstance(old, str) and isinstance(new, str):
            if parameter_lines(old) == parameter_lines(new):
                continue
        if key == 'modelfile' and isinstance(old, str) and isinstance(new, str):
            old_rest = ''.join(x for x in old.splitlines(keepends=True) if not x.startswith('PARAMETER '))
            new_rest = ''.join(x for x in new.splitlines(keepends=True) if not x.startswith('PARAMETER '))
            if old_rest == new_rest and parameter_lines(old, 'PARAMETER ') == parameter_lines(new, 'PARAMETER '):
                continue
        return False
    return True


def check_identity(saved, observed):
    for key in ('model_name', 'model_digest', 'version'):
        if saved[key] != observed[key]:
            raise RuntimeChanged(f'Project runtime {key} differs from the saved experiment')
    if not same_show(saved['show'], observed['show']):
        raise RuntimeChanged('Project runtime model configuration differs from the saved experiment')


def verify_installation():
    receipt = read_json(RUNTIME / 'installation.json')
    if receipt['version'] != VERSION or receipt['url'] != URL:
        raise RuntimeError('Unexpected project runtime installation')
    folder = EXE.parent
    for name, expected in receipt['resources'].items():
        path = folder / name
        if path.is_symlink():
            actual = {'symlink': str(path.readlink())}
        else:
            actual = {'sha256': sha(path)}
        if actual != expected:
            raise RuntimeError(f'Project runtime file changed: {name}')
    return receipt


def project_listener():
    """Recover an orphan only when the listener's process and environment match."""
    result = subprocess.run(['lsof', '-nP', '-a', '-iTCP:11435', '-sTCP:LISTEN', '-Fp'],
                            capture_output=True, text=True, timeout=5)
    if result.returncode:
        return None
    pids = {int(line[1:]) for line in result.stdout.splitlines()
            if line.startswith('p') and line[1:].isdigit()}
    if len(pids) != 1:
        return None
    try:
        process = psutil.Process(pids.pop())
        if (Path(process.exe()).resolve() != EXE.resolve()
                or process.cmdline() != [str(EXE), 'serve']
                or Path(process.cwd()).resolve() != ROOT.resolve()
                or process.uids().real != os.getuid()
                or process.uids().effective != os.getuid()
                or os.getpgid(process.pid) != process.pid
                or process.status() == psutil.STATUS_ZOMBIE):
            return None
        receipt = verify_installation()
        expected = dict(OLLAMA_HOST='127.0.0.1:11435', OLLAMA_MODELS=receipt['models'],
                        OLLAMA_CONTEXT_LENGTH='65536', OLLAMA_NOPRUNE='true')
        observed = {key: value for key, value in process.environ().items()
                    if key.startswith('OLLAMA_')}
        if observed != expected:
            return None
        return process
    except (psutil.Error, ProcessLookupError):
        return None


def save_process_state(process):
    pending = RUNTIME / f'.server-{uuid.uuid4().hex}.json'
    pending.write_text(json.dumps(dict(pid=process.pid, created=process.create_time(),
                                      executable=str(EXE), url=URL)) + '\n')
    os.replace(pending, STATE)


def managed_process():
    if not STATE.exists():
        return project_listener()
    state = read_json(STATE)
    try:
        process = psutil.Process(state['pid'])
        if abs(process.create_time() - state['created']) > 0.01:
            return project_listener()
        if Path(process.exe()).resolve() != EXE.resolve() or process.cmdline()[1:] != ['serve']:
            raise RuntimeError('Saved PID is not the project Ollama server; refusing to stop it')
        if process.status() == psutil.STATUS_ZOMBIE:
            return None
        return process
    except psutil.NoSuchProcess:
        return project_listener()


def stop_server():
    process = managed_process()
    if process is not None:
        # The server's runners inherit this private process group. Leave the normal app alone.
        if os.getpgid(process.pid) != process.pid:
            raise RuntimeError('Project server has an unexpected process group')
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=15)
        except psutil.TimeoutExpired:
            raise RuntimeError('Project runtime did not stop; inspect .runtime/server.log') from None
    STATE.unlink(missing_ok=True)


def start_server():
    receipt = verify_installation()
    existing = managed_process()
    if existing is not None:
        if Ollama(URL, 3).request('/api/version') != {'version': VERSION}:
            raise RuntimeChanged('The managed runtime is not Ollama 0.40.11')
        state = read_json(STATE) if STATE.exists() else None
        recovered = (state is None or state['pid'] != existing.pid
                     or abs(state['created'] - existing.create_time()) > 0.01)
        if recovered:
            save_process_state(existing)
            print('Recovered tracking for the existing project Ollama server.', flush=True)
        return recovered
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', 11435)) == 0:
            raise RuntimeError('Port 11435 is occupied by another process; it will not be reused or stopped')
    env = {k: v for k, v in os.environ.items() if not k.startswith('OLLAMA_')}
    env.update(OLLAMA_HOST='127.0.0.1:11435', OLLAMA_MODELS=receipt['models'],
               OLLAMA_CONTEXT_LENGTH='65536', OLLAMA_NOPRUNE='true')
    with (RUNTIME / 'server.log').open('ab') as log:
        child = subprocess.Popen([str(EXE), 'serve'], cwd=ROOT, env=env,
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                 start_new_session=True)
    process = psutil.Process(child.pid)
    save_process_state(process)
    try:
        for _ in range(40):
            if child.poll() is not None:
                raise RuntimeError('Project runtime exited; inspect .runtime/server.log')
            try:
                version = Ollama(URL, 1).request('/api/version')
            except TransportFailure:
                time.sleep(0.25)
                continue
            if version != {'version': VERSION}:
                raise RuntimeChanged('Project runtime returned the wrong version')
            return True
        raise RuntimeError('Project runtime startup timed out; inspect .runtime/server.log')
    except BaseException:
        stop_server()
        raise


@contextmanager
def runtime():
    with run_lock(RUNTIME, '.manager.lock'), inc.graceful_termination():
        started = start_server()
        try:
            yield
        finally:
            if started:
                stop_server()


def project_client(run, evidence):
    """Inject only the HTTP endpoint and metadata-order adapter into the original CLI."""
    saved_path = run / 'model.json'
    expected = read_json(saved_path) if saved_path.exists() else None

    class ProjectClient(Ollama):
        def __init__(self, url='http://localhost:11434', timeout=600):
            if url != 'http://localhost:11434':
                raise RuntimeError('Unexpected original endpoint; connection adaptation requires review')
            super().__init__(URL, timeout)
            self.expected = expected

        def identity(self, model):
            observed = super().identity(model)
            raw = json.dumps(observed, sort_keys=True).encode()
            identity_sha = hashlib.sha256(raw).hexdigest()
            path = evidence / f'identity-{identity_sha}.json'
            if not path.exists():
                write_json(path, observed)
            if observed['version'] != {'version': VERSION}:
                raise RuntimeChanged('Project runtime is no longer Ollama 0.40.11')
            if self.expected is None:
                self.expected = observed
            check_identity(self.expected, observed)
            with (evidence / 'checks.jsonl').open('a') as stream:
                stream.write(json.dumps(dict(at=now(), identity_sha256=identity_sha,
                    exact_show_match=observed['show'] == self.expected['show'])) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            # The raw response above is retained. Only display ordering is adapted.
            return {**observed, 'show': self.expected['show']}

    return ProjectClient


def verify_model_files(identity):
    base = Path(read_json(RUNTIME / 'installation.json')['models'])
    seen = {}

    def visit(digest, size=None):
        import re
        if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
            raise RuntimeError('Malformed model blob digest')
        path = base / 'blobs' / digest.replace(':', '-')
        if digest not in seen:
            if sha(path) != digest.split(':')[1]:
                raise RuntimeError(f'Model file checksum mismatch: {digest}')
            seen[digest] = path.stat().st_size
        if size is not None and seen[digest] != size:
            raise RuntimeError(f'Model file size mismatch: {digest}')
        return path

    root = visit('sha256:' + identity['model_digest'])
    manifest = read_json(root)
    for entry in [manifest['config'], *manifest['layers']]:
        visit(entry['digest'], entry['size'])
    return dict(blobs=len(seen), bytes=sum(seen.values()), manifest_sha256=sha(root))


def run_with_runtime(argv, verify=False, warmup=False):
    parser = inc.parser()
    parsed = parser.parse_args(argv)
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+', parsed.experiment):
        raise ValueError('Invalid experiment name')
    run = inc.RUNS / parsed.experiment
    evidence = RUNTIME / 'checks' / uuid.uuid4().hex
    evidence.mkdir(parents=True)
    with runtime():
        atomic_bytes(evidence / 'launcher.py', Path(__file__).read_bytes())
        atomic_bytes(evidence / 'amendment.md', AMENDMENT.read_bytes())
        atomic_bytes(evidence / 'installation.json', (RUNTIME / 'installation.json').read_bytes())
        write_json(evidence / 'connection.json', dict(at=now(), experiment=parsed.experiment,
            original_url='http://localhost:11434', actual_url=URL,
            launcher_sha256=sha(__file__), amendment_sha256=sha(AMENDMENT),
            installation_sha256=sha(RUNTIME / 'installation.json'),
            argv=argv, verification_only=verify, fresh_unscored_warmup=warmup,
            server_environment=dict(OLLAMA_HOST='127.0.0.1:11435',
                OLLAMA_MODELS=read_json(RUNTIME / 'installation.json')['models'],
                OLLAMA_CONTEXT_LENGTH='65536', OLLAMA_NOPRUNE='true')))
        with patch.object(inc, 'Ollama', project_client(run, evidence)):
            if verify:
                m, _, _ = inc.verify_experiment(run, require_source=True)
                inc.check_saved_pressure(run)
                client = inc.connect(run, m)
                client.check_runtime()
                model_files = verify_model_files(read_json(run / 'model.json'))
                if warmup:
                    print('Testing a fresh unscored warm-up in .runtime/…', flush=True)
                    inc.ensure_warmup(evidence, m['config'], client)
                status = inc.progress(run)
                write_json(evidence / 'verified.json', dict(at=now(), model_files=model_files,
                    source_config_benchmark_schedule_verified=True,
                    saved_warmup_and_evaluator_verified=True,
                    fresh_unscored_warmup_verified=warmup, progress=status))
                print(f'Verified Ollama {VERSION}, model files, saved settings, source, and evaluator.')
                inc.print_progress(status)
                print(f'Verification evidence: {evidence.relative_to(ROOT)}')
                return 0
            return inc.main(argv)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv[:1] == ['runtime']:
            p = argparse.ArgumentParser(description='Manage only the Ollama server inside this project.')
            p.add_argument('action', choices=['start', 'stop', 'status'])
            args = p.parse_args(argv[1:])
            if args.action == 'status':
                print(f'Project Ollama {VERSION}: {"running" if managed_process() else "stopped"}.')
                return 0
            with run_lock(RUNTIME, '.manager.lock'):
                if args.action == 'start':
                    start_server()
                    print(f'Project Ollama {VERSION} running at {URL}.')
                elif args.action == 'stop':
                    stop_server()
                    print('Project Ollama stopped.')
            return 0
        if argv[:1] == ['verify']:
            warmup = '--warmup' in argv
            return run_with_runtime(['status', *[a for a in argv[1:] if a != '--warmup']],
                                    verify=True, warmup=warmup)
        if argv in (['--help'], ['-h']):
            p = inc.parser()
            p.description = 'Run the study using project-local Ollama 0.40.11. Your normal app stays unchanged.'
            p.epilog = ('Additional commands: verify --experiment NAME [--warmup]; '
                        'runtime start; runtime stop; runtime status. '
                        'A real run starts and stops its own server automatically.')
            p.print_help()
            return 0
        # Help, dry-runs, reports and status never start a server.
        if argv[:1] != ['run'] or '--dry-run' in argv or '--help' in argv or '-h' in argv:
            return inc.main(argv)
        return run_with_runtime(argv)
    except KeyboardInterrupt:
        print('\nStopped. The project runtime has been cleaned up.')
        return 130
    except (RuntimeError, ValueError, OSError, psutil.Error) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
