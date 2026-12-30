#!/usr/bin/env python3
"""Independent heuristic physical route: doorway to occupied room POIs and beds."""
import sys,json,collections
from pathlib import Path
P=Path(__file__).parent
AIR={'air','cave_air','void_air','short_grass','tall_grass','fern','large_fern','bush','dead_bush','leaf_litter','vine','dandelion','poppy','cornflower','oxeye_daisy','allium','snow','seagrass','tall_seagrass'}
def passable(n):
 return n in AIR or n in {'ladder','torch','wall_torch','soul_torch','soul_wall_torch','chain','lantern','soul_lantern'} or n.endswith(('_door','_fence_gate','_wall_sign','_sign','_hanging_sign','_banner','_carpet'))
def support(n):
 return not passable(n) and not n.endswith(('_fence','_wall','_pane','_trapdoor','_bed')) and n not in {'water','lava','chain','iron_bars','flower_pot','chest','torch','lantern','bell','campfire','soul_campfire','cake','anvil','brewing_stand','pointed_dripstone'}

def audit(f):
 x=json.loads(f.read_text());p=x['palette'];a=x['w']//2;d=x['d'];raw=x['blocks']
 data={(u,y,v):(p[j]['Name'].split(':')[-1],p[j].get('Properties',{})) for u,y,v,j in zip(*[iter(raw)]*4)}
 def n(u,y,v):return data.get((u,y,v),('air',{}))[0]
 def stand(u,y,v):
  return -a-2<=u<=a+2 and -3<=v<=d+1 and 1<=y<36 and passable(n(u,y,v)) and passable(n(u,y+1,v)) and support(n(u,y-1,v))
 todo=[(0,1,0)] if stand(0,1,0) else [];seen=set()
 while todo:
  u,h,v=todo.pop()
  if (u,h,v) in seen:continue
  seen.add((u,h,v))
  for du,dv in ((1,0),(-1,0),(0,1),(0,-1)):
   for dy in (0,-1,1):
    q=u+du,h+dy,v+dv
    if q in seen or not stand(*q):continue
    if dy==1 and not passable(n(u,h+2,v)) and not (n(u,h-1,v).endswith('_stairs') or n(q[0],q[1]-1,q[2]).endswith('_stairs')):continue
    if dy==-1 and not passable(n(u+du,h+1,v+dv)):continue
    todo.append(q)
 def reaches(u,h,v):return any((u+x,h+dy,v+z) in seen for x,z in ((1,0),(-1,0),(0,1),(0,-1)) for dy in (-1,0,1))
 def scan(check):
  found=[(u,h,v,n) for (u,h,v),(n,s) in data.items() if h>=1 and abs(u)<=a+1 and -3<=v<=d-1 and check(n,s)]
  return {'total':len(found),'reachable':sum(reaches(*q[:3]) for q in found),'unreachable':[q for q in found if not reaches(*q[:3])]}
 return {'id':x['id'],'door':stand(0,1,0),'spawn':tuple(x['spawn']) in seen,'reachable_positions':len(seen),'beds':scan(lambda n,s:n.endswith('_bed') and s.get('part')=='foot'),'jobs':scan(lambda n,s:n in {'crafting_table','furnace','smoker','barrel','cartography_table','lectern','blast_furnace','smithing_table','grindstone','composter','cauldron','anvil'} and s.get('facing')!=None or n in {'crafting_table','cartography_table','smithing_table','composter','cauldron','anvil'}),'chests':scan(lambda n,s:n=='chest')}
for f in sorted(P.glob('*/*.json')):
 if isinstance((x:=json.loads(f.read_text())),dict) and 'blocks' in x:print(json.dumps(audit(f),ensure_ascii=False))
