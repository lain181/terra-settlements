#!/usr/bin/env python3
"""Saved native architecture detail measurements, no generated images or mock blocks."""
import collections,json,sys,pathlib,statistics
from mca_reader import chunk,block
AIR={'minecraft:air','minecraft:cave_air','minecraft:void_air','minecraft:water','minecraft:lava'}
NATURAL={'minecraft:dirt','minecraft:grass_block','minecraft:stone','minecraft:sand','minecraft:gravel','minecraft:podzol','minecraft:rooted_dirt','minecraft:coarse_dirt','minecraft:clay','minecraft:red_sand','minecraft:deepslate'}
def rotate(u,v,r):return [(u,v),(-v,u),(-u,-v),(v,-u)][r&3]
def family(n):
 for name in ('stairs','slab','fence_gate','fence','wall','trapdoor','door','pane','carpet','button','sign','banner','wall_torch','torch','lantern','ladder','pot','glass','chain','bars','rail'):
  if n.endswith('_'+name) or n.endswith(':'+name) or name=='pot' and 'potted_' in n:return name
 return ''
root=pathlib.Path(sys.argv[1]).resolve();reg=str(root/'smoke-world/dimensions/minecraft/overworld/region')
for what,px,pz in json.loads((root/'points.json').read_text()):
 starts=[]
 for cx in range(px//16-1,px//16+2):
  for cz in range(pz//16-1,pz//16+2):
   s=(chunk(reg,cx,cz) or {}).get('structures',{}).get('starts',{}).get('terra_settlements:'+what)
   if s and s.get('id')!='INVALID':starts.append(s)
 assert len(starts)==1
 pieces=[p for p in starts[0]['Children'] if p.get('Detail')];details=[];global_ids=collections.Counter();states=collections.Counter()
 for p in pieces:
  x,y,z,r,w,d=[p[k] for k in ('X','Y','Z','Rot','W','D')];a=w//2;ids=collections.Counter();facade=collections.Counter();family_counts=collections.Counter()
  bb=p['BB']; maxh=min(bb[4]-y,36)
  for u in range(-a-2,a+3):
   for v in range(-3,d+2):
    xx,zz=rotate(u,v,r)
    for h in range(1,maxh+1):
     n,s=block(reg,x+xx,y+h,z+zz)
     if n in AIR or n in NATURAL or n.endswith('_leaves'):continue
     ids[n]+=1;global_ids[n]+=1
     f=family(n)
     if f:
      family_counts[f]+=1
      if f=='stairs':states['stairs_'+s.get('half','?')]+=1;states['stairs_shape_'+s.get('shape','?')]+=1
     if h<=6 and (v<=0 or v>=d-1 or abs(u)>=a):facade[n]+=1
  details.append(dict(role=p['Role'],pos=[x,y,z],crafted=bool(p.get('CraftVersion')),block_ids=len(ids),street_ids=len(facade),street_shape_families=len({family(n) for n in facade if family(n)}),detail_share=sum(family_counts.values())/max(1,sum(ids.values())),shape_counts=family_counts))
 print(json.dumps(dict(id=what,buildings=len(details),crafted=sum(p['crafted'] for p in details),mean_block_ids=round(statistics.mean(p['block_ids'] for p in details),2),mean_street_block_ids=round(statistics.mean(p['street_ids'] for p in details),2),mean_street_shape_families=round(statistics.mean(p['street_shape_families'] for p in details),2),mean_detail_share=round(statistics.mean(p['detail_share'] for p in details),4),stairs_states=states,distinct_block_ids=len(global_ids),roles=details),ensure_ascii=False))
