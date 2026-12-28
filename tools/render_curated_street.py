#!/usr/bin/env python3
"""Photograph actually generated approved lots from a walkable road (block-derived render).
Requires the Terra Settlements native QA replay's city_saved.py and its installed,
legitimately obtained official client textures. No models are pasted into the view.
"""
import argparse,sys,json,math,collections
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('out',type=Path);p.add_argument('--replay',type=Path,required=True);p.add_argument('--type',default='city');p.add_argument('--approved',type=Path,default=Path(__file__).resolve().parents[1]/'src/main/resources/assets/terra_settlements/architecture-approved.tsv');p.add_argument('--max-views',type=int,default=4);p.add_argument('--width',type=int,default=920);args=p.parse_args()
sys.path.insert(0,str(args.replay.resolve()));import city_saved as S
ids=set(l.split()[0] for l in args.approved.read_text().splitlines() if l.strip() and not l.startswith('#'))
reg,ps,roads,_=S.A.load(args.run,args.type,None,None);square=next(p for p in ps if p['Role']==11);cx,cz=square['X'],square['Z']
ok=S.flood_road({a:y for a,y in roads.items() if S.walkable(reg,a[0],y,a[1])},(cx,cz))
def blocked(eye,target):
 dx,dy,dz=(target[i]-eye[i] for i in range(3));dist=math.dist(eye,target);last=None;blockers=0
 for i in range(1,math.floor((dist-1.6)*2)):
  q=tuple(math.floor(eye[j]+v*i*.5/dist) for j,v in enumerate((dx,dy,dz)))
  if q==last:continue
  last=q;n=S.name(reg,*q)
  if not S.A.passable(n) and not ('glass' in n or n.endswith('_door')):blockers+=1
 return min(4,blockers)
chosen={}
for item in ps:
 id=item.get('BlueprintId','')
 if id not in ids:continue
 aw=item['W']//2;cy=item['Y'];x0,_,z0=S.A.world(item,0,0,0);d0=item['D']
 best=None
 for u in range(-23,24,2):
  for v in range(-29,-6,2):
   x,_,z=S.A.world(item,u,0,v)
   if (x,z) not in ok or abs(roads[x,z]-cy)>4:continue
   eye=x+.5,roads[x,z]+2.62,z+.5;dist=math.hypot(u,v)
   if dist<max(8,aw*.72) or dist>36:continue
   landmarks=[(0,1.8,-1,5),(0,3.8,0,2),(-aw*.55,3.1,0,1.5),(aw*.55,3.1,0,1.5),(0,min(8,item['BB'][4]-cy-2),1,.8)]
   occ=0
   for lx,ly,lz,weight in landmarks:
    xx,yy,zz=S.A.world(item,lx,ly,lz);occ+=blocked(eye,(xx+.5,yy,zz+.5))*weight
   score=occ*7+abs(dist-max(13,aw*1.35))*.32 + abs(abs(u)/max(1,-v)-.48)*3 + abs(eye[1]-cy-2.62)
   if best is None or score<best[0]:best=(score,eye,u,v,occ)
 if best is None:continue
 if id not in chosen or best[0]<chosen[id][0]:chosen[id]=(*best,item)
# A compact user-readable set, front door on an actual street next to adjacent houses.
# Prefer new roofs when only one or two can be shown, but never fake a selection.
order=sorted(chosen,key=lambda k:(k.startswith('v07_16_'),chosen[k][0],k))[:args.max_views]
if not order:raise SystemExit('No actually placed approved house visible from a real road in this start.')
records=[];views=[];args.out.mkdir(parents=True,exist_ok=True)
for id in order:
 score,eye,u,v,occ,item=chosen[id];x,_,z=S.A.world(item,0,0,1);y=item['Y']+min(5.2,max(3.2,(item['BB'][4]-item['Y'])*.29));dx,dz=x+.5-eye[0],z+.5-eye[2];dd=math.hypot(dx,dz)
 views.append([id,math.floor(eye[0])-cx,math.floor(eye[2])-cz,dx/dd,dz/dd,(y-eye[1])/dd,max(34,min(55,item['D']+math.ceil(dd)+3)),83])
 records.append(dict(id=id,entry=[item['X'],item['Y'],item['Z']],eye=eye,occlusion_penalty=occ,role=S.ROLES[item['Role']]))
S.render_views(args.run,args.out,args.type,custom=views,width=args.width)
(args.out/'approved-street-views.json').write_text(json.dumps(records,indent=2))
