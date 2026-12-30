#!/usr/bin/env python3
"""Cardinal quarter-step walking on saved registered static collision shapes. No jump,
teleport, ladder, crouch or client screenshots. Scope: PUBLIC pavement only; do not
claim this models villagers or every diagonal route. Closed wooden doors are opened.
Usage with tools/architecture_replay/CollisionPalette or a registered-shapes JSON."""
import argparse,collections,functools,gzip,json,math,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--shapes',type=Path,required=True);p.add_argument('--type',default='city');p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();sys.path.insert(0,str(a.repo.resolve()/'tools/architecture_replay'));import native_close_audit as A;from mca_reader import block,chunk
pal=json.load(gzip.open(a.shapes));reg,ps,roads,_=A.load(a.run,a.type,*a.xz);eps=1e-5;unseen=set();style={};grade={};ends=[];rad=.3;player=1.8;names=['TRACK','RUT','CLOSE','LANE','SETTS','FOOTWAY','CIVIC','COURSE','QUAY','THRESHOLD'];land=collections.Counter();stairs=collections.Counter()
for p in ps:
 if p['Role']==12:
  ds=p['Cells'];marks=p.get('StreetV1')
  for i in range(0,len(ds),4):
   x,y,z,t=ds[i:i+4];grade[x,z]=t
   if marks is not None and t<3:style[x,z]=names[marks[i//4]&15]
 if p.get('Resident')==1:
  q=A.world(p,0,0,-1);ends.append((q[0],q[2]))
@functools.lru_cache(maxsize=16384)
def shapes(id,fields):
 props=pal['defaults'].get(id,{})|dict(fields)
 if id!='iron_door' and id.endswith(('_door','_fence_gate')):props['open']='true'
 ix=pal['states'].get(id,{}).get(','.join(k+'='+v for k,v in sorted(props.items())))
 if ix is None:unseen.add(id);return ((0,0,0,1,1,1),)
 return pal['shapes'][ix]
@functools.lru_cache(maxsize=160000)
def column(x,z,by):
 if (chunk(reg,x//16,z//16) or {}).get('Status') not in ('minecraft:full','full'):raise ValueError(f'not full at {x},{z}')
 result=[]
 for y in range(by-1,by+5):
  n,s=block(reg,x,y,z);n=n.split(':')[-1]
  if n in ('air','void_air','cave_air','water'):continue
  for x0,y0,z0,x1,y1,z1 in shapes(n,tuple(sorted(s.items()))):result.append((x+x0,z+z0,x+x1,z+z1,y+y0,y+y1))
 return result
@functools.lru_cache(maxsize=200000)
def floor(qx,qz,by):
 # qx/qz in quarters of a block; sweep the full body footprint even
 # when straddling a chunk boundary or the riser on the next cell.
 X=qx/4;Z=qz/4;rect=[]
 for x in range(math.floor(X-rad),math.floor(X+rad)+1):
  for z in range(math.floor(Z-rad),math.floor(Z+rad)+1):
   for ax,az,bx,bz,lo,hi in column(x,z,by):
    if ax<X+rad-eps and bx>X-rad+eps and az<Z+rad-eps and bz>Z-rad+eps:rect.append((lo,hi))
 for h in sorted({r[1] for r in rect if by-.6<=r[1]<=by+1.65},reverse=True):
  if not any(lo<h+player-eps and hi>h+eps for lo,hi in rect):return h
 return None
walk={}
for (x,z),y in roads.items():
 if grade[x,z]==4:continue
 h=floor(4*x+2,4*z+2,y)
 if h is not None:walk[x,z]=h
 if style.get((x,z)):land[style[x,z]]+=1
 if grade[x,z]<0:stairs['landing' if grade[x,z]==-5 else 'directional']+=1
start=min(walk,key=lambda q:(math.dist(a.xz,q),q));q=collections.deque([start]);seen={start};denied=set()
while q:
 x,z=q.popleft();h=walk[x,z]
 for dx,dz in ((-1,0),(0,1),(1,0),(0,-1)):
  v=x+dx,z+dz
  if v in seen or v not in walk:continue
  edge=tuple(sorted(((x,z),v)))
  if edge in denied:continue
  ny=roads[v];old=h;ok=True
  for k in (1,2,3,4):
   nh=walk[v] if k==4 else floor(x*4+2+dx*k,z*4+2+dz*k,round(roads[x,z]+(ny-roads[x,z])*k/4))
   if nh is None or abs(nh-old)>.6001:ok=False;break
   old=nh
  if ok:seen.add(v);q.append(v)
  else:denied.add(edge)
counts={'method':'Static official 26.3 block collision boxes, 0.60×1.80 body, output sampled every 1/4 block along cardinal public pavement, maximum 0.60 rise or descent; no jump/diagonal/climb; wooden doors open. Surface only, not villager AI. Geometry/lighting not a client screenshot.','xz':a.xz,'start':start,'pavement_cells':len(roads)-sum(t==4 for t in grade.values()),'walkable_centres':len(walk),'reachable_without_jump':len(seen),'resident_thresholds_reached':sum(v in seen for v in ends),'resident_thresholds':len(ends),'unreached_thresholds':[v for v in ends if v not in seen][:20],'unreached_walkable_samples':sorted(set(walk)-seen)[:10],'finish_cells':land,'treads':stairs,'unknown_blocks':sorted(unseen)};a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(counts,indent=2));print(json.dumps(counts,ensure_ascii=False))
