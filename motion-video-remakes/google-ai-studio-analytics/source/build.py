"""Render the independent study from its source files, without reference media."""
import os
from pathlib import Path
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parent


def run(script, folder=ROOT):
    print('Rendering', script, flush=True)
    sp.run([sys.executable, '-B', script], cwd=folder, check=True,
           env={**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'})


if __name__ == '__main__':
    run('build.py', ROOT / 'database')
    run('dashboard/draw.py')
    run('score/prism.py')
    run('render.py')
    print(ROOT / 'Studio.mp4')
