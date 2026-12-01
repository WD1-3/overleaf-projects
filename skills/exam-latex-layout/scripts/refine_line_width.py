#!/usr/bin/env python3
"""Conservative refinement of enhanced monochrome scans, without redrawing text.
Input: the previous enhanced binary figure. Detect long, locally isolated straight
strokes from the skeleton, measure their ORIGINAL cross sections, regularize only
small width/center variations along stroke interiors. Preserve ends/junctions and
unselected shapes. Keep canvas dimensions; avoid global skeleton reconstruction.
"""
from pathlib import Path
import argparse, json
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, binary_erosion, median_filter
from skimage.morphology import skeletonize


def refine(img, min_length=46, max_width_change=1.6, strength=.82):
    f=(img<128).astype(np.float32)
    sk=skeletonize(f.astype(bool)).astype(np.uint8)
    lines=cv2.HoughLinesP(sk*255,1,np.pi/360,threshold=27,minLineLength=min_length,maxLineGap=4)
    out=f.copy(); used=np.zeros(f.shape,bool)
    h,w=f.shape; count=0; before=[]; after=[]
    if lines is None: return img.copy(), {'segments':0,'changed_fraction':0.0}
    # Long lines first, so a second overlapping Hough detection cannot redraw it.
    lines=sorted(lines[:,0].tolist(),key=lambda x:np.hypot(x[2]-x[0],x[3]-x[1]),reverse=True)
    for x0,y0,x1,y1 in lines:
        L=float(np.hypot(x1-x0,y1-y0)); n=int(L)+1
        u=np.array([(x1-x0)/L,(y1-y0)/L],dtype=np.float32); v=np.array([-u[1],u[0]],dtype=np.float32)
        s=np.linspace(0,L,n,dtype=np.float32)
        q=np.arange(-15,15.01,.25,dtype=np.float32)
        mx=x0+s[:,None]*u[0]+q[None,:]*v[0]; my=y0+s[:,None]*u[1]+q[None,:]*v[1]
        prof=cv2.remap(f,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
        b=prof>=.5
        widths=np.full(n,np.nan); ctrs=np.full(n,np.nan)
        for i in range(n):
            # Only a real, well-isolated single stroke centered near the detection.
            if not b[i,len(q)//2]: continue
            j=len(q)//2; k=j
            while j>0 and b[i,j-1]: j-=1
            while k<len(q)-1 and b[i,k+1]: k+=1
            a,c=q[j]-.125,q[k]+.125
            if c-a<1.1 or c-a>12 or abs((c+a)/2)>3.5: continue
            # Protect close parallel strokes and junctions.
            if b[i,max(0,j-8):max(0,j-1)].any() or b[i,min(k+2,len(q)):min(k+9,len(q))].any(): continue
            widths[i]=c-a; ctrs[i]=(a+c)/2
        good=np.isfinite(widths)
        if good.sum()<max(28,.68*n): continue
        med=float(np.nanmedian(widths)); medc=float(np.nanmedian(ctrs))
        # Exclude width outliers and irregular cross sections; expand exclusion zone.
        good &= np.abs(widths-med)<=max(2.3,.6*med)
        good &= np.abs(ctrs-medc)<=3.2
        good[:8]=False; good[-8:]=False
        good=binary_erosion(good,structure=np.ones(9,dtype=bool),border_value=0)
        if good.sum()<20: continue
        # Fill missing measurements for a smooth centerline only. Actual edits use good.
        valid=np.flatnonzero(np.isfinite(ctrs)); center=np.interp(np.arange(n),valid,ctrs[valid]); width=np.interp(np.arange(n),valid,widths[valid])
        # Preserve line position: smooth local wobble, but never straighten by force.
        smooth_center=gaussian_filter1d(median_filter(center,size=7),2.5)
        newcenter=center+np.clip(smooth_center-center,-.65,.65)*.75
        newwidth=width+strength*np.clip(med-width,-max_width_change,max_width_change)
        # Use a local feather; no edits at segment ends or invalid cross sections.
        weight=gaussian_filter1d(good.astype(float),1.6)*good
        pad=17; xa=max(0,min(x0,x1)-pad); xb=min(w,max(x0,x1)+pad+1); ya=max(0,min(y0,y1)-pad); yb=min(h,max(y0,y1)+pad+1)
        Y,X=np.mgrid[ya:yb,xa:xb]; S=(X-x0)*u[0]+(Y-y0)*u[1]; Q=(X-x0)*v[0]+(Y-y0)*v[1]
        ix=np.clip(S/L*(n-1),0,n-1)
        C=np.interp(ix.ravel(),np.arange(n),newcenter).reshape(ix.shape)
        W=np.interp(ix.ravel(),np.arange(n),newwidth).reshape(ix.shape)
        OC=np.interp(ix.ravel(),np.arange(n),center).reshape(ix.shape)
        OW=np.interp(ix.ravel(),np.arange(n),width).reshape(ix.shape)
        A=np.interp(ix.ravel(),np.arange(n),weight).reshape(ix.shape)
        # Only a band close to the observed stroke is eligible; preserve other content.
        allowed=(S>=0)&(S<=L)&(np.abs(Q-OC)<=OW*.5+1.5)&(~used[ya:yb,xa:xb])&(A>.15)
        if not allowed.any(): continue
        # Skip isolated segments that are already uniform (except tiny center wobble).
        proposed=np.clip(W*.5+.5-np.abs(Q-C),0,1)
        base=out[ya:yb,xa:xb]; base[allowed]=(base*(1-A)+proposed*A)[allowed]
        used[ya:yb,xa:xb] |= allowed
        before.append(float(np.std(width[good]))); after.append(float(np.std(newwidth[good]))); count+=1
    # Slight subpixel antialiasing: preserve solid black/white, only soften pixel stair steps.
    sm=cv2.GaussianBlur(out,(3,3),.45)
    refined=np.clip((sm-.055)/.89,0,1)
    result=np.round((1-refined)*255).astype(np.uint8)
    old=f>0; new=result<128
    lost=int(np.count_nonzero(old&~new)); added=int(np.count_nonzero(~old&new)); ink=int(old.sum())
    info={'segments':count,'changed_fraction':(lost+added)/f.size,'ink_lost_fraction':lost/max(ink,1),'ink_added_fraction':added/max(ink,1), 'mean_profile_width_sd_before':float(np.mean(before)) if before else None,'mean_profile_width_sd_after':float(np.mean(after)) if after else None}
    # High shape-change guard; do not use aggressive results.
    if (lost+added)/max(ink,1)>.14:
        info['fallback']='shape-change guard'; return img.copy(),info
    return result,info



def main():
    from enhance_figures import read_mono
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path); p.add_argument('output',type=Path); p.add_argument('--report',type=Path)
    p.add_argument('--min-length',type=int,default=46); p.add_argument('--max-width-change',type=float,default=1.6)
    p.add_argument('--strength',type=float,default=.82); a=p.parse_args()
    if a.output.suffix.lower()!='.png' or a.output.exists(): p.error('Use a new PNG output; never overwrite an input or candidate.')
    if a.min_length<20 or not 0<=a.max_width_change<=2 or not 0<=a.strength<=1: p.error('Unsafe parameter range')
    if a.report and (a.report.exists() or a.report.resolve() in (a.input.resolve(),a.output.resolve())): p.error('Use a new report path')
    img=read_mono(a.input)
    if np.any((img!=0)&(img!=255)): p.error('Only use a binary monochrome candidate; preserve gray/color information.')
    out,info=refine(img,a.min_length,a.max_width_change,a.strength)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(str(a.output),out): raise OSError('PNG write failed')
    if a.report:
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(info,ensure_ascii=False))
if __name__=='__main__': main()
