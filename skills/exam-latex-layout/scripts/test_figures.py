#!/usr/bin/env python3
"""Synthetic smoke tests and optional regression against the approved chapter-3 project."""
import argparse, json, platform, tempfile
from pathlib import Path
import cv2, numpy as np, scipy, skimage, PIL
from enhance_figures import enhance, read_mono
from refine_line_width import refine
from evaluate_figures import compare, montage
from clean_figure import clean


def fixtures():
    # Self-authored shapes with meaningful width differences, endpoints, dashes and dots.
    for kind in ('waveform','block','curve'):
        g=np.full((210,480),248,np.uint8)
        cv2.arrowedLine(g,(20,165),(455,165),20,1,tipLength=.025)
        cv2.arrowedLine(g,(70,185),(70,20),20,1,tipLength=.06)
        if kind=='waveform':
            cv2.polylines(g,[np.array([[70,165],[70,70],[180,70],[180,165],[310,165]])],False,15,3)
            cv2.line(g,(100,70),(140,70),15,5)
        elif kind=='block':
            cv2.rectangle(g,(110,75),(250,125),15,3); cv2.arrowedLine(g,(250,100),(400,100),20,2,tipLength=.05)
            cv2.putText(g,'z^-1',(130,107),cv2.FONT_HERSHEY_SIMPLEX,.65,15,1,cv2.LINE_AA)
        else:
            t=np.arange(75,420); yy=150-70*np.exp(-((t-245)/75)**2)
            cv2.polylines(g,[np.column_stack((t,yy)).astype(np.int32)],False,10,2)
        for x in range(240,410,17): cv2.line(g,(x,52),(x+8,52),40,1)
        for x in (120,210,300): cv2.circle(g,(x,147),2,20,-1)
        cv2.putText(g,'x[n]',(78,37),cv2.FONT_HERSHEY_SIMPLEX,.6,10,1,cv2.LINE_AA)
        bg=np.linspace(-12,0,g.shape[1]); g=np.clip(g.astype(float)+bg,0,255).astype(np.uint8)
        yield kind,g


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--reference-dir',type=Path)
    p.add_argument('--report',type=Path); p.add_argument('--examples',type=Path); a=p.parse_args()
    if a.report and a.report.exists(): p.error('Use a new report path')
    if a.examples and a.examples.exists(): p.error('Use a new examples directory')
    if a.examples: a.examples.mkdir(parents=True)
    report={'versions':{'python':platform.python_version(),'numpy':np.__version__,'opencv':cv2.__version__,'scipy':scipy.__version__,'skimage':skimage.__version__,'pillow':PIL.__version__},'synthetic':[],'real':[]}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        color=np.full((30,40,3),255,np.uint8); color[8:20,8:30]=[0,0,255]; cv2.imwrite(str(tmp/'color.png'),color)
        try: read_mono(tmp/'color.png'); report['color_rejected']=False
        except ValueError: report['color_rejected']=True
        for name,raw in fixtures():
            src=tmp/'raw.png'; cv2.imwrite(str(src),raw)
            c1=tmp/'clean1.png'; c2=tmp/'clean2.png'; clean(src,c1,crop=False); clean(src,c2,crop=False)
            gray=enhance(raw); e1=enhance(raw,'chapter3'); e2=enhance(raw,'chapter3')
            r1,i=refine(e1); r2,j=refine(e2)
            info=compare(e1,r1)
            ok=bool(np.array_equal(e1,e2) and np.array_equal(r1,r2) and i==j and c1.read_bytes()==c2.read_bytes() and np.array_equal(gray,enhance(raw)) and not info['shape_change_warning'])
            report['synthetic'].append({'name':name,'repeat_pass':ok,'line_stats':i,'comparison':info})
            if a.examples:
                cv2.imwrite(str(a.examples/(name+'-raw.png')),raw); cv2.imwrite(str(a.examples/(name+'-gray.png')),gray); montage(e1,r1,a.examples/(name+'-comparison.png'))
        if a.reference_dir:
            root=a.reference_dir; names=sorted(p.name for p in (root/'raw').glob('*.png'))
            if not names: raise ValueError('Missing reference raw PNGs')
            for name in names:
                raw=read_mono(root/'raw'/name); base=cv2.imread(str(root/'baseline_enhanced'/name),0); expected=cv2.imread(str(root/'figs'/name),0)
                e1=enhance(raw,'chapter3'); e2=enhance(raw,'chapter3'); r1,i=refine(e1); r2,j=refine(e2)
                report['real'].append({'name':name,'enhancement_matches':bool(np.array_equal(e1,base)),'refinement_matches':bool(np.array_equal(r1,expected)),'repeat_pass':bool(np.array_equal(e1,e2) and np.array_equal(r1,r2) and i==j)})
    report['pass']=bool(report['color_rejected'] and all(x['repeat_pass'] for x in report['synthetic']) and all(x['repeat_pass'] and x['enhancement_matches'] and x['refinement_matches'] for x in report['real']))
    report['note']='Automated checks only; visual semantic review required.'
    if a.report:
        a.report.parent.mkdir(parents=True,exist_ok=True); a.report.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'pass':report['pass'],'versions':report['versions'],'synthetic':len(report['synthetic']),'real':len(report['real']),'real_matches':sum(x['enhancement_matches'] and x['refinement_matches'] for x in report['real'])},indent=2))
    raise SystemExit(0 if report['pass'] else 1)
if __name__=='__main__': main()
