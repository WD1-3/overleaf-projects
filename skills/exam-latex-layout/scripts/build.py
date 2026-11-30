#!/usr/bin/env python3
"""Build a locked manuscript with clean independent XeLaTeX runs and compare pages."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(root):
    # Include every source and figure, exclude build artifacts and reports.
    suffixes = {'.tex', '.cls', '.sty', '.bib', '.png', '.jpg', '.jpeg', '.svg', '.eps'}
    return {p.relative_to(root).as_posix(): sha(p.read_bytes())
            for p in sorted(root.rglob('*')) if p.is_file() and
            (p.suffix.lower() in suffixes or (p.suffix.lower() == '.pdf' and 'figs' in p.relative_to(root).parts))}


def inspect_pdf(pdf):
    import fitz
    with fitz.open(pdf) as doc:
        return {'pages': len(doc), 'text_sha256': sha('\n'.join(p.get_text() for p in doc).encode()),
                'page_render_sha256': [sha(p.get_pixmap(matrix=fitz.Matrix(1.3, 1.3), alpha=False).samples) for p in doc],
                'bookmarks': len(doc.get_toc()),
                'empty_text_pages': [i + 1 for i,p in enumerate(doc) if not p.get_text().strip()]}


def build(root, target, repeat):
    root = root.resolve(); target = target.resolve()
    if not (root / 'main.tex').is_file():
        raise RuntimeError('main.tex is missing in ' + str(root))
    if not shutil.which('xelatex'):
        raise RuntimeError('XeLaTeX not found. Install the template dependencies.')
    initial = snapshot(root)
    result = {'source_count': len(initial), 'runs': [], 'source_unchanged': False}
    with tempfile.TemporaryDirectory(prefix='exam-latex-') as tmp:
        for i in range(repeat):
            out = Path(tmp) / str(i); out.mkdir()
            for n in range(2):
                cmd = ['xelatex', '-no-shell-escape', '-halt-on-error', '-interaction=nonstopmode',
                       '-file-line-error', '-output-directory=' + str(out), 'main.tex']
                proc = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
                if proc.returncode:
                    raise RuntimeError('XeLaTeX failed:\n' + proc.stdout.decode(errors='replace')[-6000:])
            log = (out / 'main.log').read_text(errors='replace')
            warnings = [line.strip() for line in log.splitlines() if 'Missing character:' in line or 'Overfull \\' in line]
            overflows = [w for w in warnings if 'Overfull' in w and (not re.search(r'([\d.]+)pt too (?:wide|high)', w) or float(re.search(r'([\d.]+)pt too (?:wide|high)', w).group(1)) > 1)]
            missing = [w for w in warnings if 'Missing character:' in w]
            info = inspect_pdf(out / 'main.pdf')
            info.update({'missing_glyphs': missing, 'overflows_above_1pt': overflows, 'all_box_warnings': warnings})
            result['runs'].append(info)
            if i == repeat - 1:
                final_pdf = out / 'main.pdf'
        result['source_unchanged'] = initial == snapshot(root)
        result['identical_text_and_renders'] = all(r['pages'] == result['runs'][0]['pages'] and r['text_sha256'] == result['runs'][0]['text_sha256'] and r['page_render_sha256'] == result['runs'][0]['page_render_sha256'] for r in result['runs'])
        result['pass'] = bool(result['source_unchanged'] and result['identical_text_and_renders'] and all(not r['missing_glyphs'] and not r['overflows_above_1pt'] for r in result['runs']))
        if result['pass']:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(final_pdf, target)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('workdir', type=Path); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--repeat', type=int, default=2, choices=[1,2,3]); p.add_argument('--report', type=Path)
    args = p.parse_args()
    report = build(args.workdir, args.output, args.repeat)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k != 'runs'}, ensure_ascii=False))
    for i, r in enumerate(report['runs']):
        print('run', i+1, 'pages', r['pages'], 'missing', len(r['missing_glyphs']), 'overflows', len(r['overflows_above_1pt']))
        for w in r['all_box_warnings']:
            print(w)
    raise SystemExit(0 if report['pass'] else 1)


if __name__ == '__main__':
    main()
