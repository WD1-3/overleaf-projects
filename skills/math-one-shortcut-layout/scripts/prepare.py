#!/usr/bin/env python3
"""Prepare the project overlay from verified, pinned base Git blobs."""
import argparse
import hashlib
import subprocess
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
BASE = 'skills/exam-latex-layout/'
REF = 'd22250f0be667453141f4fc55b3e5fb44f318bab'
FILES = {
    'assets/template/elegantnote-local.cls': 'cc942cb28e703d0ca5e3876ebc508d772a8def58',
    'assets/template/lecture-style.tex': '52d2f1403c589d4c32b032528c2a29a02b1ec87a',
    'assets/template/leftbar-theme.tex': '9a861876abc8641fb2a96ed829a0aff79709f2ae',
    'scripts/build.py': '9bb4edb0d54f06f9cc6a5733354a76862dbe449e',
    'scripts/clean_figure.py': 'd2e1f5cbf43b6a6d6d2a4c6b037e102654ee4140',
}

def git_blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()

def base_bytes(repo, rel, expected):
    path = BASE + rel
    try:
        p = subprocess.run(['git', '-C', str(repo), 'show', REF + ':' + path], capture_output=True, check=False)
        data = p.stdout if p.returncode == 0 else (repo / path).read_bytes()
    except FileNotFoundError:
        data = (repo / path).read_bytes()
    if git_blob(data) != expected:
        raise ValueError('Base version mismatch: ' + path + '; obtain the pinned GitHub revision.')
    return data

def prepare(repo, workdir, demo=False):
    planned = {Path(rel).name: base_bytes(repo, rel, sha) for rel, sha in FILES.items()}
    for name in ['main.tex', 'project-style.tex'] + (['content.tex'] if demo else []):
        planned[name] = (SKILL / 'assets' / 'template' / name).read_bytes()
    workdir.mkdir(parents=True, exist_ok=True)
    for name, data in planned.items():
        p = workdir / name
        if p.exists() and p.read_bytes() != data:
            raise FileExistsError('Refusing to overwrite different file: ' + str(p))
    for name, data in planned.items():
        (workdir / name).write_bytes(data)
    return sorted(planned)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--workdir', type=Path, required=True)
    ap.add_argument('--demo', action='store_true')
    args = ap.parse_args()
    print('Prepared:', ', '.join(prepare(args.repo.resolve(), args.workdir.resolve(), args.demo)))
    if not args.demo:
        print('Write verified content.tex; do not copy the demonstration.')

if __name__ == '__main__':
    main()
