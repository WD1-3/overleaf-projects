#!/usr/bin/env python3
"""Render the reviewed Markdown without changing it; requires Pandoc + XeLaTeX.

Example:
  python build_pdf.py --output /absolute/path/首组试练.pdf --workdir /tmp/print-build
The native XeTeX line-breaker handles CJK, so the template needs no xeCJK package.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def run(args, **kwargs):
    return subprocess.run(args, check=True, text=True, capture_output=True, **kwargs)


def raw(text):
    return {"t": "RawBlock", "c": ["latex", text]}


def inline_text(inlines):
    pieces = []
    for obj in inlines:
        if obj["t"] == "Str":
            pieces.append(obj["c"])
        elif obj["t"] in ("Space", "SoftBreak", "LineBreak"):
            pieces.append(" ")
        elif obj["t"] == "Math":
            pieces.append(obj["c"][1])
    return "".join(pieces)


def prepare_ast(ast):
    """Keep each exercise/answer together; open major sections on new pages."""
    output = []
    section = "intro"
    item_open = False
    for block in ast["blocks"]:
        if block["t"] in ("Header", "HorizontalRule") and item_open:
            output.append(raw(r"\end{keepitem}"))
            item_open = False
        if block["t"] == "HorizontalRule":
            continue
        if block["t"] == "Header":
            level, _, inlines = block["c"]
            title = inline_text(inlines)
            if level == 2 and title in ("练习", "答案与简析", "来源与改编说明"):
                section = {"练习": "practice", "答案与简析": "answers", "来源与改编说明": "sources"}[title]
                output.append(raw(r"\clearpage"))
            if (section == "practice" and level == 4) or (section == "answers" and level == 3):
                output.append(raw(r"\begin{keepitem}"))
                item_open = True
            elif section == "practice" and level == 3:
                output.append(raw(r"\Needspace{9\baselineskip}"))
        if block["t"] == "Table":
            # Pandoc column widths: ID 9%, source 36%, adaptation 55%.
            block["c"][2] = [
                [{"t": "AlignLeft"}, {"t": "ColWidth", "c": width}]
                for width in (0.09, 0.36, 0.55)
            ]
            output.extend([
                raw(r"\begingroup\fontsize{9.2}{14}\selectfont\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.18}"),
                block,
                raw(r"\endgroup"),
            ])
        else:
            output.append(block)
    if item_open:
        output.append(raw(r"\end{keepitem}"))
    ast["blocks"] = output
    return ast


def main():
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=here / "特殊值与特殊情形.md")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workdir", type=Path, required=True)
    args = p.parse_args()
    args.source = args.source.resolve()
    args.output = args.output.resolve()
    args.workdir = args.workdir.resolve()
    args.workdir.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source_bytes = args.source.read_bytes()
    ast = json.loads(run(["pandoc", str(args.source), "-f", "markdown+tex_math_single_backslash", "-t", "json"]).stdout)
    body = run(["pandoc", "-f", "json", "-t", "latex"], input=json.dumps(prepare_ast(ast), ensure_ascii=False)).stdout
    template = (here / "print-template.tex").read_text()
    tex = args.workdir / "special-values-print.tex"
    tex.write_text(template.replace("% CONTENT", body))

    env = os.environ.copy()
    # Some container installations have packages but no ls-R database. This
    # explicit local search only affects this process and never changes TeX files.
    if not subprocess.run(["kpsewhich", "fontspec.sty"], capture_output=True).stdout.strip():
        env["TEXMF"] = "{/usr/share/texmf,/usr/share/texlive/texmf-dist}"
    fmtarg = []
    if not subprocess.run(["kpsewhich", "-engine=xetex", "xelatex.fmt"], env=env, capture_output=True).stdout.strip():
        fmt = args.workdir / "xelatex.fmt"
        if not fmt.exists():
            result = run([
                "xetex", "-ini", "-etex", "-interaction=nonstopmode", "-halt-on-error",
                "-jobname=xelatex", "-progname=xelatex", f"-output-directory={args.workdir}",
                r"\input xelatex.ini",
            ], env=env, cwd=args.workdir)
            (args.workdir / "format-build.txt").write_text(result.stdout + result.stderr)
        fmtarg = [f"-fmt={fmt}"]
    command = ["xelatex", *fmtarg, "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={args.workdir}", str(tex)]
    for i in range(2):
        try:
            result = run(command, env=env, cwd=args.workdir)
        except subprocess.CalledProcessError as e:
            (args.workdir / f"compile-{i+1}.txt").write_text(e.stdout + e.stderr)
            raise
        (args.workdir / f"compile-{i+1}.txt").write_text(result.stdout + result.stderr)
    shutil.copy2(tex.with_suffix(".pdf"), args.output)
    if args.source.read_bytes() != source_bytes:
        raise RuntimeError("Source changed during build; rebuild from the reviewed Markdown.")
    manifest = {
        "source": str(args.source.resolve()),
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "output": str(args.output.resolve()),
        "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "layout": "A4; 11pt; black on white; whole exercise blocks; separate answer section",
    }
    (args.workdir / "build-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
