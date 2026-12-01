#!/usr/bin/env python3
"""Normalize gray paper in a monochrome scanned figure and preserve ink as alpha."""
import argparse
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def clean(src, dst, pad=8, crop=True):
    im = Image.open(src)
    # Existing transparency should be composited on white before estimating the paper.
    rgba = im.convert('RGBA')
    canvas = Image.new('RGBA', im.size, 'white'); canvas.alpha_composite(rgba)
    rgb = np.asarray(canvas.convert('RGB')).astype(np.int16)
    # Reject meaningful chromatic data: this routine is for monochrome line art only.
    if float(np.mean(np.ptp(rgb, axis=2) > 28)) > .02:
        raise ValueError('Color figure: keep original. Monochrome paper normalization is not appropriate.')
    g = np.asarray(canvas.convert('L'))
    k = max(19, int(min(g.shape)*.13)//2*2+1)
    bg = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    bg = cv2.GaussianBlur(bg,(0,0),max(3,k/5))
    corrected = np.minimum(255, g.astype(np.float32)*255/np.maximum(bg,185))
    ink = np.round(np.clip((248-corrected)*255/230,0,255)).astype(np.uint8)
    # Do not erode/open foreground. Keep faint ink; crop only the zero-alpha border.
    ys,xs = np.where(ink>0)
    if not len(xs):
        raise ValueError('No foreground detected; inspect input before proceeding.')
    bbox = (0,0,g.shape[1],g.shape[0])
    if crop:
        bbox=(max(0,int(xs.min())-pad),max(0,int(ys.min())-pad),min(g.shape[1],int(xs.max())+pad+1),min(g.shape[0],int(ys.max())+pad+1))
    x0,y0,x1,y1=bbox
    alpha=ink[y0:y1,x0:x1]
    out=np.zeros((*alpha.shape,4),dtype=np.uint8); out[:,:,:3]=20; out[:,:,3]=alpha
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out,'RGBA').save(dst,optimize=True)
    # Dark stroke preservation is a measurable lower-level check, not a replacement for inspection.
    dark=g<90
    retained=float(np.count_nonzero((ink>120)&dark)/max(1,np.count_nonzero(dark))) if dark.any() else None
    print(f'{src.name}: {im.size} -> {(x1-x0,y1-y0)}, dark-pixel retention={retained}, transparent={np.mean(alpha==0):.3f}')
    return {'bbox':bbox,'dark_retained':retained,'transparent_fraction':float(np.mean(alpha==0))}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--pad',type=int,default=8);p.add_argument('--no-crop',action='store_true');a=p.parse_args()
    if a.input.resolve()==a.output.resolve():p.error('preserve the input; choose a different output')
    if a.output.suffix.lower()!='.png':p.error('output must be PNG')
    clean(a.input,a.output,a.pad,not a.no_crop)


if __name__=='__main__': main()
