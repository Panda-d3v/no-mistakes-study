#!/usr/bin/env python3
"""Run with the project's pinned environment, even when system Python is newer."""
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
VENV=ROOT/'.venv'
PYTHON=VENV/'bin/python'
if PYTHON.exists() and Path(sys.prefix).resolve()!=VENV.resolve():
    os.execv(str(PYTHON),[str(PYTHON),str(Path(__file__).resolve()),*sys.argv[1:]])
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'src'))
try:
    from no_mistakes.incremental import main
except ModuleNotFoundError as error:
    raise SystemExit(f'Missing project dependency: {error.name}. Follow the installation instructions in README.md.')

if __name__=='__main__':
    raise SystemExit(main())
