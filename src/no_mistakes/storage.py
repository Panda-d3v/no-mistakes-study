"""Crash-safe, write-once artifacts and a single-writer run lock."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import os
import tempfile
from .prompts import canonical


def sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def sync_directory(path):
    fd=os.open(path,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

def atomic_bytes(path, data: bytes):
    """Publish with link(2), which fails rather than replacing an existing file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, path)
        sync_directory(path.parent)
    finally:
        os.unlink(tmp)

def write_json(path, value):
    atomic_bytes(path, canonical(value) + b"\n")

@contextmanager
def run_lock(run, name='.writer.lock'):
    import fcntl
    path = Path(run) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another process owns this run") from None
        try:
            yield
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
