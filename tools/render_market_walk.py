#!/usr/bin/env python3
"""Find an actual camera where several different reviewed doors face the same street.
No staged models. Emits top distinct positions, physical coordinates and visible lots."""
import argparse, sys, json, math
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('out',type=Path);p.add_argument('--replay',type=Path,required=True);p.add_argument('--width',type=int,default=950);a=p.parse_args()
sys.path.insert(0,str(a.replay.resolve()));import city_saved as S
ids=set(l.split()[0] for l in (Path(__file__).resolve().parents[1]/'src/main/resources/assets/terra_settlements/architecture-approved.tsv').read_text().splitlines() if l.strip() and not l.startswith('#'))
reg,ps,roads,_=S.A.load(a.run,'city',None,None);c=next(p for p in ps if p['Role']==11);cx,cz=c['X'],c['Z']
ok=S.flood_road({q:y for q,y in roads.items() if S.walkable(reg,q[0],y,q[1])},(cx,cz))
B=[p for p in ps if p.get('BlueprintId') in ids]
def sees(eye,target):
 dx,dy,dz=(target[i]-eye[i] for i in range(3));dist=math.dist(eye,target);last=None
 for i in range(2,max(2,math.floor((dist-1.6)*1.6))):
  q=tuple(math.floor(eye[j]+v*i/(1.6*dist)) for j,v in enumerate((dx,dy,dz)))
  if q==last:continue
  last=q;n=S.name(reg,*q)
  if not S.A.passable(n) and not ('glass' in n or n.endswith('_door')):return False
 return True
candidates=[]
for x,z in sorted(ok):
 if math.hypot(x-cx,z-cz)>62 or (x*37+z*13)%13!=0 or z%3!=0:continue
 eye=x+.5,roads[x,z]+2.62,z+.5;v=[]
 for b in B:
  dx,dz=b['X']+.5-eye[0],b['Z']+.5-eye[2];dd=math.hypot(dx,dz)
  if not 6<=dd<=42:continue
  fx,fz=S.A.rot(0,-1,b['Rot'])
  if (-fx*dx-fz*dz)/dd<-.03:continue
  samples=[(0,2.1,-.8,2),(0,4.4,0,1.3),(-b['W']*.22,4.2,0,.7),(b['W']*.22,4.2,0,.7)]
  visible=sum(w for u,y,vv,w in samples if sees(eye,tuple(t+(.5 if i!=1 else 0) for i,t in enumerate(S.A.world(b,u,y,vv)))))
  if visible<1.6:continue
  v.append((math.atan2(dz,dx),dd,visible,b))
 if len(v)<2:continue
 for j in range(32):
  an=math.tau*j/32
  seen=[(d,r,b,abs(math.remainder(t-an,math.tau))) for t,d,r,b in v if abs(math.remainder(t-an,math.tau))<math.radians(33)]
  if len({b['BlueprintId'] for _,_,b,_ in seen})<2:continue
  types=len({b['BlueprintId'] for _,_,b,_ in seen})
  angles=[math.remainder(t-an,math.tau) for t,d,r,b in v if abs(math.remainder(t-an,math.tau))<math.radians(33)]
  lhs=min(angles);rhs=max(angles)
  if min(i[0] for i in seen)>23:continue
  s=sum(1+.26*r-abs(d-18)*.025 for d,r,b,ad in seen)+types*1.6+(rhs-lhs)*2.1+(1.5 if lhs<-.08 and rhs>.08 else 0)-math.hypot(x-cx,z-cz)*.018
  candidates.append((s,x,z,an,[(b['BlueprintId'],b['X'],b['Y'],b['Z']) for d,r,b,ad in seen]))
views=[];meta=[]
for s,x,z,an,seen in sorted(candidates,reverse=True):
 if any(math.hypot(x-m['eye'][0],z-m['eye'][2])<19 for m in meta):continue
 tag='market-walk-'+str(len(views)+1);views.append([tag,x-cx,z-cz,math.cos(an),math.sin(an),.12,45,82])
 meta.append({'name':tag,'eye':[x+.5,roads[x,z]+2.62,z+.5],'facades_with_sightlines':seen})
 if len(views)>=3:break
if not views:raise SystemExit('No qualifying multi-façade viewpoint')
a.out.mkdir(parents=True,exist_ok=True)
S.render_views(a.run,a.out,'city',custom=views,width=a.width)
(a.out/'street-sightlines.json').write_text(json.dumps(meta,indent=2))
