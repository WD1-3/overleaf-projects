#!/usr/bin/env python3
"""Inspect same-canvas candidates. Metrics flag changes; they never certify semantics."""
import argparse, hashlib, json, platform
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def compare(a,b):
    if a.shape!=b.shape: raise ValueError('Compare same-canvas images; inspect differing scales visually.')
    x,y=a<128,b<128; lost=x&~y; added=y&~x
    n=max(int(x.sum()),1)
    return {'shape':list(a.shape),'input_pixel_sha256':digest(a),'output_pixel_sha256':digest(b),
            'identical':bool(np.array_equal(a,b)),'lost_fraction':float(lost.sum()/n),
            'added_fraction':float(added.sum()/n),'mask_change_fraction':float((lost.sum()+added.sum())/n),
            'review_required':True,'shape_change_warning':bool((lost.sum()+added.sum())/n>.14)}


def montage(a,b,path):
    if a.shape!=b.shape: raise ValueError('same dimensions required')
    h,w=a.shape; canvas=Image.new('RGB',(w,3*(h+23)),'white'); d=ImageDraw.Draw(canvas)
    x,y=a<128,b<128; overlay=np.repeat(np.minimum(a,b)[:,:,None],3,axis=2)
    overlay[x&~y]=[205,55,55]; overlay[y&~x]=[40,105,205]
    for i,(lab,img) in enumerate([('Baseline',a),('Candidate',b),('Mask changes: red lost, blue added',overlay)]):
        d.text((5,i*(h+23)+3),lab,fill='black'); canvas.paste(Image.fromarray(img),(0,i*(h+23)+23))
    canvas.save(path)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('baseline',type=Path); p.add_argument('candidate',type=Path)
    p.add_argument('--comparison',type=Path); p.add_argument('--report',type=Path); a=p.parse_args()
    paths=[v.resolve() for v in (a.baseline,a.candidate,a.comparison,a.report) if v is not None]
    if len(set(paths))!=len(paths) or any(v.exists() for v in (a.comparison,a.report) if v): p.error('Use distinct input and new output paths')
    x=cv2.imread(str(a.baseline),cv2.IMREAD_GRAYSCALE); y=cv2.imread(str(a.candidate),cv2.IMREAD_GRAYSCALE)
    if x is None or y is None: p.error('Image read failed')
    info=compare(x,y); info.update({'python':platform.python_version(),'opencv':cv2.__version__,'numpy':np.__version__})
    for v in (a.comparison,a.report):
        if v: v.parent.mkdir(parents=True,exist_ok=True)
    if a.comparison: montage(x,y,a.comparison)
    if a.report: a.report.write_text(json.dumps(info,indent=2),encoding='utf-8')
    print(json.dumps(info,indent=2))
if __name__=='__main__': main()
