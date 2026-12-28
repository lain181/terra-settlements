#!/usr/bin/env python3
"""Select SAME truly walkable XYZ and bearing in two natural city saves.
Score transparent street center and visible side elevations in both. Does not
require new models for vista A; vista B explicitly weights observation nearby.
No world/fixture edits. Also prints score, test range and candidates."""
import sys,pathlib,math,json,argparse,functools
import city_saved as S
from pathlib import Path
a=argparse.ArgumentParser();a.add_argument('before',type=Path);a.add_argument('after',type=Path);a.add_argument('out',type=Path);q=a.parse_args()
world=[];newcenters=[];cc=(0,0)
for wi,run in enumerate((q.before,q.after)):
 reg,ps,rs,C=S.A.load(run,'city',None,None);c=next(p for p in ps if p['Role']==11);cc=c['X'],c['Z'];cy=c['Y']
 rw={pt:y for pt,y in rs.items() if S.walkable(reg,pt[0],y,pt[1])};graph=S.flood_road(rw,cc);mass=set()
 for p in ps:
  if p['Role'] in S.OMIT:continue
  for u in range(-(p['W']//2),p['W']//2+1):
   for v in range(p['D']):
    xx,_,zz=S.A.world(p,u,0,v);mass.add((xx,zz))
  if wi and S.is_new(p.get('BlueprintId','')):newcenters.append((p['X'],p['Z']))
 world.append((reg,rw,graph,mass))
common={pt for pt in world[0][2]&world[1][2] if world[0][1][pt]==world[1][1][pt] and math.dist(pt,cc)<73}
candidates=sorted(pt for pt in common if not ((pt[0]+2*pt[1])%3))
@functools.lru_cache(maxsize=120000)
def mask(w,x,y,z):
 reg,rw,rg,mass=world[w];q=x,z;n=S.name(reg,x,y+2,z)
 return (q in rg, q in mass,not(S.A.passable(n) or n.endswith('_pane') or n in {'glass','water'}))
rads=[math.radians(v) for v in (0,-11,11,-35,35,-60,60)]
@functools.lru_cache(None)
def shape(ia,oi):
 k=ia*math.pi/16+rads[oi];dx,dz=math.cos(k),math.sin(k);return [(round(dx*i),round(dz*i)) for i in range(1,40)]
def scan(w,x,y,z,ia):
 vals=[]
 for n in range(7):
  road=0;hasm=False
  for i,(ox,oz) in enumerate(shape(ia,n),1):
   g,m,b=mask(w,x+ox,y,z+oz)
   if i<=12:road+=g
   if b:hasm=m;break
  vals.append((i,road,hasm))
 if min(o[0] for o in vals[:3])<5:return -100
 central=min(30,vals[0][0]);sh=(min(26,vals[1][0])+min(26,vals[2][0]))/2
 sides=0
 for ii in (3,4,5,6):
  dis,_,house=vals[ii]
  if house and 3<dis<31:sides+=max(0,1-abs(dis-12)/20)
  elif dis<3:sides-=.5
 road=vals[0][1]
 return central*.23+sh*.13+2.5*sides+road*.45
cand=[]
for x,z in candidates:
 y=world[0][1][x,z]
 for ia in range(32):
  s1=scan(0,x,y,z,ia);s2=scan(1,x,y,z,ia)
  if min(s1,s2)<0:continue
  rad=ia*math.pi/16;dx,dz=math.cos(rad),math.sin(rad);new=0
  for px,pz in newcenters:
   X,Z=px-x,pz-z;de=X*dx+Z*dz;cross=X*(-dz)+Z*dx
   if 4<de<27 and abs(cross)<.6*de:
    dist=math.hypot(X,Z);tt=round((math.atan2(Z,X)/(math.pi/16))%32)%32
    hit=next((i for i,(ox,oz) in enumerate(shape(tt,0),1) if mask(1,x+ox,y,z+oz)[2]),40)
    if hit>dist-7:new+=1
  score=min(s1,s2)+.15*(s1+s2)-.03*abs(math.dist((x,z),cc)-27)
  cand.append((score,new,x,z,ia))
cand.sort(reverse=True)
if not cand:raise RuntimeError('No matched walkable street positions for both saves')
best=cand[0];alts=[v for v in cand if math.dist(v[2:4],best[2:4])>17 and min((v[4]-best[4])%32,(best[4]-v[4])%32)>=3];best2=max(alts or cand,key=lambda v:v[0]+2.8*min(2,v[1]))
plan=[]
for lbl,pk in [('matched-lane',best),('matched-shops',best2)]:
 score,new,x,z,ia=pk;theta=ia*math.pi/16;plan.append([lbl,x-cc[0],z-cc[1],round(math.cos(theta),5),round(math.sin(theta),5),0.16,47,83]);print(lbl,x,z,'score',round(score,1),'new_facing',new)
print('candidate viewpoints',len(candidates),'same road XYZ cells',len(common),'bearing tests',len(cand));q.out.write_text(json.dumps(plan,indent=2))
