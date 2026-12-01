#!/usr/bin/env python3
"""Optional monochrome scan enhancement; historical chapter3 recipe is explicit."""
import argparse
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def read_mono(path):
    src = Image.open(path).convert('RGBA')
    white = Image.new('RGBA', src.size, 'white')
    white.alpha_composite(src)
    rgb = np.asarray(white.convert('RGB')).astype(np.int16)
    if np.mean(np.ptp(rgb, axis=2) > 20) > .001:
        raise ValueError('Color detected: preserve original; inspect before any conversion.')
    return np.asarray(white.convert('L'))


def enhance(img, profile='gray', scale=2., denoise=8., clahe=2., block=31, c=12., morphology=None):
    if profile not in ('gray', 'chapter3') or not 1 <= scale <= 4 or denoise < 0 or clahe < 0 or block < 3 or block % 2 == 0:
        raise ValueError('Invalid profile or parameter range')
    if morphology is None:
        morphology = profile == 'chapter3'
    img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if denoise:
        img = cv2.fastNlMeansDenoising(img, None, h=denoise, templateWindowSize=7, searchWindowSize=21)
    k = max(31, (min(img.shape) // 15) | 1)
    bg = cv2.morphologyEx(img, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k,k)))
    norm = np.clip((img.astype(np.float32)+1)/(bg.astype(np.float32)+1)*255*(.98 if profile=='chapter3' else 1.),0,255).astype(np.uint8)
    if clahe:
        norm = cv2.createCLAHE(clipLimit=clahe, tileGridSize=(8,8)).apply(norm)
    if profile == 'gray':
        return norm
    out = cv2.adaptiveThreshold(norm,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,block,c)
    if morphology:
        k2 = cv2.getStructuringElement(cv2.MORPH_RECT,(2,2))
        out = cv2.morphologyEx(out,cv2.MORPH_OPEN,k2)
        out = cv2.morphologyEx(out,cv2.MORPH_CLOSE,k2)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path); p.add_argument('output',type=Path)
    p.add_argument('--profile',choices=['gray','chapter3'],default='gray')
    p.add_argument('--scale',type=float,default=2.); p.add_argument('--denoise',type=float,default=8.)
    p.add_argument('--clahe',type=float,default=2.); p.add_argument('--block',type=int,default=31)
    p.add_argument('--c',type=float,default=12.); p.add_argument('--no-morphology',action='store_true')
    a=p.parse_args()
    if a.output.suffix.lower()!='.png' or a.output.exists(): p.error('Use a new PNG output; never overwrite an input or candidate.')
    out=enhance(read_mono(a.input),a.profile,a.scale,a.denoise,a.clahe,a.block,a.c,False if a.no_morphology else None)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(str(a.output),out): raise OSError('PNG write failed')

if __name__=='__main__': main()
