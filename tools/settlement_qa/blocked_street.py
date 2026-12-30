#!/usr/bin/env python3
"""Attribute *each* actually blocked serialized road column in a real natural save. A
single connected component of walkable cells is not proof every planned cell is clear."""
import argparse,functools,json,sys,zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--out',type=Path,required=True);o=p.parse_args()
sys.path.insert(0,str(o.repo.resolve()/'tools/architecture_replay'));import city_saved as S
reg,ps,roads,_=S.A.load(o.run,'city',*o.xz);source=zipfile.ZipFile(o.run/'mods/terra-settlements.jar')
@functools.lru_cache(None)
def floor(ident):
 return set(map(tuple,json.loads(source.read('assets/terra_settlements/blueprints/'+ident.removesuffix('_mirrored')+'.json'))['floor_mask']))
def blocker(x,y,z):
 saved=[S.name(reg,x,y+h,z) for h in (0,1,2)];claims=[]
 for b in ps:
  ident=b.get('BlueprintId')
  if not ident or not (b['BB'][0]<=x<=b['BB'][3] and b['BB'][2]<=z<=b['BB'][5]):continue
  # Local coordinate inverse exactly matches (including mirrors) the native per-piece placement.
  u,v=S.A.rot(x-b['X'],z-b['Z'],-b['Rot']);u=-u if ident.endswith('_mirrored') else u
  if (u,v) in floor(ident):
   claims.append(dict(model=ident,door=[b['X'],b['Y'],b['Z']],local_floor_xz=[u,v],finished_floor=b['Y'],floor_relation=b['Y']-y))
 return dict(road=[x,y,z],actual_floor_feet_head=saved,overlapping_authored_floors=claims)
bad=[blocker(x,y,z) for (x,z),y in sorted(roads.items()) if not S.walkable(reg,x,y,z)]
o.out.parent.mkdir(parents=True,exist_ok=True);o.out.write_text(json.dumps(dict(jar_sha256=json.loads((o.run/'inputs.json').read_text())['sha256'],planned=len(roads),blocked_count=len(bad),blocked=bad,limit='Walkability uses the exact same 0.25 two-air/openable clearance predicate as city_saved. A floor-mask claim is a real overlap in XZ, not attribution of an unrelated leaf/tree to that house.'),indent=2)+'\n');print(len(bad),'blocked /',len(roads))
