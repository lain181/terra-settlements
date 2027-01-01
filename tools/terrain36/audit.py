#!/usr/bin/env python3
"""Check all shipped shapes and actual placed house masks. Output factual, comparable evidence; no simulated screenshots."""
from pathlib import Path
from functools import lru_cache
import sys,math,json,re,struct,collections
P=Path('src/main/resources/assets/terra_settlements/blueprints')
def rot(u,v,r):return ((u,v),(-v,u),(-u,-v),(v,-u))[r%4]
@lru_cache(None)
def model(key):
    k=re.sub('^v07_21_[a-z]+_','',key).removesuffix('_mirrored')
    if not (P/(k+'.json')).is_file():return None
    return json.loads((P/(k+'.json')).read_text())
def project(k,x,z,r,u,v):
    a,b=rot(-u if k.endswith('_mirrored') else u,v,r)
    return x+a,z+b
def hull(points):
    def area(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    pts=sorted(set(points))
    if len(pts)<3:return 0
    def side(x):
        st=[]
        for p in x:
            while len(st)>=2 and area(st[-2],st[-1],p)<=0:st.pop()
            st.append(p)
        return st
    H=side(pts)[:-1]+side(reversed(pts))[:-1]
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(H,H[1:]+H[:1])))/2
def audit(path):
    road={};fields=set();build=[];doors=[];support=set();kind={};skew=[]
    for ln in path.read_text().splitlines():
        c=ln.split();k,x,y,z,r,w,d,res=map(int,c[:8]);name=c[8]
        if k==12:road[x,z]=y;continue
        if k==30:fields.add((x,z));continue
        if name!='-':build.append((k,x,y,z,r,w,d,res,name))
        if res:doors.append((x,z));skew.append((x,y,z,r,name))
    if not road or not doors:raise ValueError(path)
    start=min(road,key=lambda p:abs(p[0])+abs(p[1]));vis={start};queue=[start]
    for x,z in queue:
        for i,j in ((-1,0),(1,0),(0,1),(0,-1)):
            q=(x+i,z+j)
            if q in road and q not in vis and abs(road[x,z]-road[q])<=1:
                vis.add(q);queue.append(q)
    issues=collections.Counter();fill=cut=0;overlap=len(set(road)&fields)
    gfile=path.parent/(path.stem.split('_')[0]+'.bin')
    dem=list(struct.iter_unpack('>hh',gfile.read_bytes())) if gfile.exists() else None
    for x,y,z,r,name in skew:
        q=project(name,x,z,r,0,-1)
        if q not in vis or abs(road[q]-y)>1:issues['unreachable-door']+=1
        m=model(name)
        if m is None:issues['missing-house-blueprint']+=1;continue
        for u,v in m['floor_mask']:
            q=project(name,x,z,r,u,v)
            if q in support:issues['shared-occupied-foundation']+=1
            if q in fields or (q in road and (v>=0 or road[q]!=y)):issues['field-or-road-in-living-area']+=1
            support.add(q)
            if dem:
                a,b=dem[150+q[0]+301*(150+q[1])]
                if a!=b:issues['wet-foundation']+=1
                fill=max(fill,y-a);cut=max(cut,a-y)
    # The designers deliberately make piers extend into water. Count them
    # separately rather than hiding a wet courthouse under a generic exemption.
    # Walls, street furniture, undercrofts and roads have separate engineering rules.
    dry_public=waterside=0
    for role,x,y,z,r,w,d,res,name in build:
        if res or role in (12,30,35,36,37,38,39,47):continue
        m=model(name)
        if m is None:continue  # a procedural piece, not an authored building mask
        if role==8:waterside+=1;continue
        dry_public+=1
        if not dem:continue
        for u,v in m['floor_mask']:
            dx,dz=project(name,x,z,r,u,v)
            g,t=dem[150+dx+301*(150+dz)]
            if g!=t or y-g>4 or g-y>1:issues['public-wet-or-unfit-foundation']+=1
    x0,z0=map(min,zip(*doors));x1,z1=map(max,zip(*doors));hw=x1-x0;hd=z1-z0
    polygon=hull(doors)/(max(1,hw*hd))
    # Weighted site ratio using all occupied foundations, excluding paved/wet land.
    d=[0,0];h=[0,0]
    for v in range(-70,71):
        for u in range(-70,71):
            rr=u*u+v*v
            if rr>=4900 or (u,v) in road:continue
            if dem and dem[150+u+301*(150+v)][0]!=dem[150+u+301*(150+v)][1]:continue
            b=rr>=38*38;d[b]+=1;h[b]+=(u,v) in support
    print(f'{path.stem}: homes={len(doors)} span={hw}x{hd} hull/box={polygon:.3f} inner/outer-residential={h[0]/max(1,d[0]):.3f}/{h[1]/max(1,d[1]):.3f} roads={len(road)}/{len(vis)} doors={len(skew)} dry-public={dry_public} piers={waterside}, max_fill/cut={fill}/{cut}'+' issues='+str(dict(issues)),flush=True)
    return not issues and len(road)==len(vis) and not overlap and fill<=4 and cut<=1
if __name__=='__main__':
    counts=collections.Counter(); roles=set();broken=0
    for name in json.loads((P/'index.json').read_text()):
        m=json.loads((P/name).read_text()); counts['blueprints']+=1;roles.update(m['roles'])
        for u,v in m['floor_mask']:
            if abs(u)>m['w']//2+2 or v< -3 or v>m['d']+1:broken+=1
        for u,y,v,i in zip(*[iter(m['blocks'])]*4):
            if abs(u)>m['w']//2+2 or v< -3 or v>m['d']+1 or not 0<=i<len(m['palette']):broken+=1
    print('geometry:',counts['blueprints'],'blueprints;',len(roles),'declared roles;',broken,'foundation/voxel columns outside bounds')
    result=[audit(Path(f)) for f in sys.argv[1:]]
    if not all(result) or broken:sys.exit(1)
