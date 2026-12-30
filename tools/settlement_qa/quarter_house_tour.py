#!/usr/bin/env python3
"""Propose reproducible player-height views for EVERY new house family which really
generated. No /place, teleports into model displays or synthetic ground. This is
not the renderer: forts/inside_views.py then validates point with native shapes."""
import argparse,collections,functools,json,math,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--prefix',default='v26_');p.add_argument('--out',type=Path,required=True);o=p.parse_args()
sys.path.insert(0,str(o.repo.resolve()/'tools/architecture_replay'));import city_saved as S
reg,pieces,roads,_=S.A.load(o.run,'city',*o.xz)
family=collections.defaultdict(list)
for h in pieces:
 name=h.get('BlueprintId','').removesuffix('_mirrored')
 if h.get('Resident')==1 and name.startswith(o.prefix):family[name].append(h)
labels={};views=[]
def choice(h,u,v,indoor):
 # Scan the nearest 2-block patch first. No remote "nicer" viewpoint or camera above the neighbouring huts.
 # A half-slab may shift true feet height; the native-shape pass can adjust this later and logs the actual exact pose.
 opts=[]
 a=h['W']//2;d=h['D']
 for du in range(-2,3):
  for dv in range(-2,3):
   iu,iv=u+du,v+dv
   if indoor and not (-a<iu<a and 0<=iv<d):continue
   if not indoor and -a<=iu<=a and 0<=iv<d:continue
   x,_,z=S.A.world(h,iu,0,iv)
   for dh in (0,-1,1,-2,2):
    yy=h['Y']+dh
    if not S.walkable(reg,x,yy,z):continue
    if any(S.name(reg,x,yy+k,z).endswith(('_door','_trapdoor','_banner','_gate')) for k in (1,2)):continue
    opts.append((du*du+dv*dv+abs(dh)*2,-int((x,z) in roads),x,yy+1,z))
 return min(opts)[2:] if opts else None
for name,hs in sorted(family.items()):
 h=min(hs,key=lambda t:(math.dist((t['X'],t['Z']),o.xz),t['X'],t['Z']));a=h['W']//2;d=h['D']
 # Street, non-front end/adjacent alley, service-side rear, and a view looking into the inhabited floor.
 # If a dense block has no standable rear/side, report it as such; never create a "show yard".
 specs=[('street',(min(3,a),-9),(0,4,min(2,d-1))),('side',(a+4,min(4,d-1)),(0,3,min(7,d-1))),('rear',(-2,d+5),(0,3,d-2)),('inside',(0,2),(0,1.9,max(3,d-2)))]
 for kind,(u,v),(tu,th,tv) in specs:
  name2=f'{name}-{kind}';near=choice(h,u,v,kind=='inside')
  labels[name2]=dict(model=name,role=h['Role'],door=[h['X'],h['Y'],h['Z']],found_instances=len(hs),probe=kind,feet_candidate=near)
  if not near:continue
  tx,ty,tz=S.A.world(h,tu,th,tv)
  views.append(dict(name=name2,feet=near,target=[tx+.5,ty,tz+.5],far=26 if kind!='inside' else 17,height=26,fov=77 if kind!='inside' else 81,w=576,h=368))
o.out.parent.mkdir(parents=True,exist_ok=True);o.out.write_text(json.dumps(views,indent=2)+'\n');o.out.with_suffix('.audit.json').write_text(json.dumps(labels,indent=2)+'\n');print({k:len(v) for k,v in family.items()},'eligible camera starts',len(views),'of',len(labels))
