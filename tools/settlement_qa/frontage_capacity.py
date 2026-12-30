#!/usr/bin/env python3
"""Can this *existing* OLD ward take more roofs by ordinary frontage infill?
Read native Anvil pieces, an untouched terrain TSV (with native bearing) and
ward_density.py's report. Never mutates a world or changes that report's mask.
Counts hypothetical plots, NOT generated houses or an in-game result.
"""
import argparse, csv, gzip, hashlib, json, math, sys
from collections import Counter, deque
from pathlib import Path
from typing import NamedTuple
import numpy as np
from PIL import Image, ImageDraw


def hull(points):
    p=sorted(set(points))
    def chain(points):
        s=[]
        for b in points:
            while len(s)>1:
                o,a=s[-2:]
                if (a[0]-o[0])*(b[1]-o[1])>(a[1]-o[1])*(b[0]-o[0]): break
                s.pop()
            s.append(b)
        return s
    return chain(p)[:-1]+chain(p[::-1])[:-1]

class Candidate(NamedTuple):
    door: tuple
    rotation: int
    box: tuple
    lane: tuple
    w: int
    d: int
    gain: int
    span: int

DIR=((0,1),(-1,0),(0,-1),(1,0))  # dx,dz of v>0 inside house
STEPS=((1,0),(-1,0),(0,1),(0,-1))
def load_masks(o):
    root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools/architecture_replay')); import city_saved as S
    baseline=json.loads(o.baseline.read_text()); settings=json.loads((o.run/'inputs.json').read_text());
    assert settings['seed']==baseline['seed'] and settings['sha256']==baseline['jar_sha256'], 'baseline report does not belong to this saved world'
    if (o.survey.parent/'inputs.json').exists():
        assert json.loads((o.survey.parent/'inputs.json').read_text())['seed']==settings['seed'], 'terrain seed mismatch'
    cx,cz=baseline['xz']; reg,pieces,roads,_=S.A.load(o.run,'city',cx,cz)
    with gzip.open(o.survey,'rt')as f: raw=[{k:int(v)for k,v in row.items()} for row in csv.DictReader(f,delimiter='\t')]
    if 'bearing' not in raw[0]:raise ValueError('native survey must include bearing (not guessed)')
    x0,z0=min(s['x'] for s in raw),min(s['z'] for s in raw);nx,nz=max(s['x'] for s in raw)-x0+1,max(s['z'] for s in raw)-z0+1
    shape=(nz,nx); ground=np.zeros(shape,np.int16); wet=np.ones(shape,bool);good=np.zeros(shape,bool); assert len(raw)==nx*nz
    for s in raw:
        idx=s['z']-z0,s['x']-x0;ground[idx]=s['ground'];wet[idx]=s['top']>s['ground'];good[idx]=bool(s['bearing'])
    def pix(x,z): return (z-z0,x-x0)
    def world(Z,X): return [int(X+x0),int(Z+z0)]
    def rect(p):
        rad=p['W']//2; return [(x,z)for u in (-rad,rad)for v in (0,p['D']-1)for x,_,z in [S.A.world(p,u,0,v)]]
    def points(p):
        it=iter(p.get('Cells',[]));return [(x,z) for x,y,z,t in zip(it,it,it,it)]
    def stamp(mask,cells):
        for x,z in cells:
            i,j=pix(x,z)
            if 0<=i<nz and 0<=j<nx:mask[i,j]=1
    def fill_rect(mask,corners):
        xx,zz=zip(*corners);mask[max(0,min(zz)-z0):min(nz,max(zz)-z0+1),max(0,min(xx)-x0):min(nx,max(xx)-x0+1)]=1
    body=np.zeros(shape,bool); ornamental=body.copy(); pub=body.copy(); corners=[]; byrole={}; approaches=body.copy()
    stamp(pub,roads)
    for p in pieces:
        role=p['Role'];built=role not in S.OMIT and (p.get('BlueprintId') or 0<p['W']<120 and 0<p['D']<120)
        if built:
            q=rect(p);corners+=q;fill_rect(body,q)
            if p.get('Resident')==1:
                dx,dz=DIR[p['Rot']&3];stamp(approaches,[(p['X']-k*dx,p['Z']-k*dz) for k in (1,2)])
        elif role==11:
            q=points(p)or[(p['X']+i,p['Z']+j)for i in range(-p['W']//2+1,p['W']//2+1)for j in range(-p['D']//2+1,p['D']//2+1)];stamp(pub,q)
        elif role!=12:
            m=byrole.setdefault(str(role),np.zeros(shape,bool));q=points(p)
            if q:stamp(m,q)
            elif p['W']>0 and p['D']>0:fill_rect(m,rect(p))
            ornamental|=m
    image=Image.new('1',(nx,nz));ImageDraw.Draw(image).polygon([(x-x0,z-z0)for x,z in hull(corners)],fill=1);env=np.asarray(image,dtype=bool);dry=env & ~wet & ~pub
    proj=baseline['historical_ward_projections'][o.axis]; anchors=proj['anchors'];keys=['OLD','CROFT','YARD','EXCHANGE'][:4 if proj['stage']>=3 else 3 if proj['stage']==2 else 2];zz,xx=np.indices(shape);dist=[abs(xx+x0-anchors[k][0])+abs(zz+z0-anchors[k][1])+(7 if k=='CROFT' else 0)for k in keys];old=dry & (np.argmin(dist,axis=0)==0)
    metrics=proj['occupancy']['OLD'];land=int(old.sum()); assert land==metrics['whole_land'],(land,metrics)
    from types import SimpleNamespace
    fields=locals()
    return SimpleNamespace(**{k:fields[k] for k in 'S baseline cx cz reg pieces roads ground wet good env old pub body approaches ornamental byrole metrics land x0 z0 nx nz shape pix world rect fill_rect stamp'.split()})

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--run',type=Path,required=True); a.add_argument('--survey',type=Path,required=True)
    a.add_argument('--baseline',type=Path,required=True); a.add_argument('--axis',type=int,default=1,choices=[0,1]); a.add_argument('--out',type=Path);a.add_argument('--sizes',default='7x13,9x16,7x15,9x14');a.add_argument('--maximum-access',default='1,4,8,12,24');a.add_argument('--preserve',choices=['all','buildings'],default='all');a.add_argument('--grade',default=3,type=int);a.add_argument('--min-old-fraction',type=float,default=.85)
    o=a.parse_args(); sizes={tuple(map(int,s.split('x'))) for s in o.sizes.split(',')}; limits=list(map(int,o.maximum_access.split(',')));assert all(w%2==1 and w>=3 and d>=3 for w,d in sizes)
    m=load_masks(o)
    S,baseline,cx,cz,roads,ground,wet,good,env,old,pub,body,approaches,ornamental,byrole,metrics,land,x0,z0,nx,nz,shape,pix,world=(getattr(m,n)for n in 'S baseline cx cz roads ground wet good env old pub body approaches ornamental byrole metrics land x0 z0 nx nz shape pix world'.split())
    blocked=body|approaches|pub|wet|~good|~env
    if o.preserve=='all':blocked|=ornamental
    official_roof=metrics['whole_covered']; gap=math.ceil(.55*land)-official_roof
    # Multi-source walking graph tied exclusively to actual declared roads whose
    # grade-1 connected component reaches the central plaza. Reserve all cells
    # of each selected connector and reject if shortest route crosses the lot.
    available=~blocked;walk=S.flood_road(roads,(cx,cz)); parent={}; distances={}; fifo=deque()
    for x,z in sorted(walk):
        p=pix(x,z); iy,ix=p
        if 0<=iy<nz and 0<=ix<nx:distances[p]=0;fifo.append(p)
    while fifo:
        p=fifo.popleft();y,x=p;step=distances[p]
        if step>=max(limits):continue
        h=roads.get((x+x0,y+z0),int(ground[y,x]))
        for dx,dz in STEPS:
            q=y+dz,x+dx;t,u=q
            if not (0<=t<nz and 0<=u<nx) or q in distances or not available[q] or abs(int(ground[q])-h)>1:continue
            distances[q]=step+1;parent[q]=p;fifo.append(q)
    # Reject native doors/facades without a walkable ground step. Estimating
    # gain as a FILLED lot is optimistic; prove failures conservatively and
    # report impact of incomplete roof coverage separately.
    def integral(m):return np.pad(m.astype(np.int32).cumsum(0).cumsum(1),((1,0),(1,0)))
    def area(t,box):
        z,x,b,r=box;return int(t[b,r]-t[z,r]-t[b,x]+t[z,x])
    blockInt=integral(blocked);oldInt=integral(old);all_candidates=[]
    for (y,x),step in sorted(distances.items()):
      if step>max(limits):continue
      for rot,(dx,dz) in enumerate(DIR):
        fx,fz=x+dx,y+dz
        if not (0<=fx<nx and 0<=fz<nz) or blocked[fz,fx]:continue
        tip_ground=int(ground[fz,fx]); apr=roads.get((x+x0,y+z0),int(ground[y,x]))
        if abs(apr-tip_ground)>1:continue
        for w,d in sorted(sizes):
            rx=fx+dx*(d-1);rz=fz+dz*(d-1);l=min(fx,rx)-abs(dz)*(w//2);r=max(fx,rx)+abs(dz)*(w//2)+1;t=min(fz,rz)-abs(dx)*(w//2);b=max(fz,rz)+abs(dx)*(w//2)+1;box=(t,l,b,r)
            if not(0<=l<r<=nx and 0<=t<b<=nz)or area(blockInt,box):continue
            gain=area(oldInt,box)
            if gain<w*d*o.min_old_fraction:continue
            surf=ground[t:b,l:r]; span=int(surf.max())-int(surf.min());floor=int(np.median(surf))
            if span>o.grade or max(abs(apr-floor),abs(floor-tip_ground))>1:continue
            q=(y,x);lane=[];valid=True
            while q in parent:
                gy,gx=q
                if t<=gy<b and l<=gx<r:valid=False;break
                lane.append(q);q=parent[q]
            if not valid:continue
            all_candidates.append(Candidate((fz,fx),rot,box,tuple(lane),w,d,gain,span))
    def pack(limit,variant):
        cs=[c for c in all_candidates if len(c.lane)<=limit]; drawn=np.zeros(shape,bool); occupied=np.zeros(shape,bool);chosen=[]
        if variant==0:key=lambda c:(len(c.lane),-c.gain,c.span,c.door,c.rotation)
        elif variant==1:key=lambda c:(-c.gain,len(c.lane),c.span,c.door,c.rotation)
        else:
            rng=np.random.default_rng(413+variant);score=rng.random(len(cs));indices={id(c):i for i,c in enumerate(cs)};key=lambda c:-c.gain*(.45+score[indices[id(c)]])/(1+len(c.lane)/(7+(variant%17)))
        for c in sorted(cs,key=key):
            t,l,b,r=c.box
            if occupied[t:b,l:r].any() or any(drawn[v]for v in c.lane):continue
            occupied[t:b,l:r]=drawn[t:b,l:r]=1
            for v in c.lane:occupied[v]=1
            chosen.append(c)
        return chosen
    results={};trials=18
    for limit in limits:
        opts=(pack(limit,v)for v in range(trials));best=max(opts,key=lambda cs:sum(c.gain for c in cs));g=sum(c.gain for c in best);eligible=[c for c in all_candidates if len(c.lane)<=limit];union=np.zeros(shape,bool)
        for c in eligible:
            t,l,b,r=c.box;union[t:b,l:r]=1
        results[limit]=dict(proposed_lots=len(best),eligible_oriented_poses=len(eligible),unique_eligible_old_cells=int((union&old).sum()),filled_plot_old_cells=g,estimate_if_80pct_of_new_lots_roofed=round(100*(official_roof+g*.8)/land,2),maximum_if_every_chosen_lot_cell_roofed=round(100*(official_roof+g)/land,2),layout=[dict(xz=world(*c.door),rot=c.rotation,wd=[c.w,c.d],approach=len(c.lane),grade_span=c.span)for c in best]);
    out=dict(note='Feasibility experiment, not actual in-game roof coverage nor a globally optimal packing: fixed baseline hull, dry/nonpublic OLD denominator, no replanning/moving lots, protected occupied buildings/doors and all decorations unless explicit sensitivity experiment, connected native road/grade-1 access, 1-cell connectors, no roofs predicted outside candidate lots. Interior, eaves, passability and generator collisions still need native QA. 80% is a sensitivity scenario, not measured.',city=[cx,cz],axis=o.axis,baseline_jar=baseline['jar_sha256'],native_survey_sha256=hashlib.sha256(o.survey.read_bytes()).hexdigest(),preserve=o.preserve,old_land=land,saved_old_roof=official_roof,target_extra_roof=gap,protected_extra_uses_old_by_role={r:int((m&old&~body).sum())for r,m in byrole.items()},old_reservations=dict(native_footprints=int((old&body).sum()),healthy_unoccupied_dry=int((old&available).sum()),old_no_bearing=int((old&~good).sum())),results=results)
    if o.out:o.out.write_text(json.dumps(out,indent=2)+'\n');print({k:{kk:vv for kk,vv in v.items()if kk!='layout'}for k,v in results.items()})
    else:print(json.dumps(out,indent=2))
if __name__=='__main__':main()
