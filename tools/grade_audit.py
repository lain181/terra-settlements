#!/usr/bin/env python3
"""Saved-NBT exterior terrain-contact audit. Works with v0.3.0 and v0.3.1."""
import collections,json,sys,pathlib
from mca_reader import chunk,block
NATURAL={'minecraft:dirt','minecraft:grass_block','minecraft:stone','minecraft:sand','minecraft:gravel','minecraft:podzol','minecraft:rooted_dirt','minecraft:coarse_dirt','minecraft:clay','minecraft:red_sand','minecraft:mycelium','minecraft:snow_block','minecraft:deepslate'}
AIR={'minecraft:air','minecraft:cave_air','minecraft:void_air','minecraft:water','minecraft:lava'}
ROLES='cottage longhouse workshop hall farm mill watchtower market dock lighthouse barn square road townhouse merchant inn smithy bakery carpenter pottery fishery warehouse stable chapel guildhall bathhouse weaver apothecary granary edge_cottage field'.split()
def rx(u,v,r):return [u,-v,-u,v][r]
def rz(u,v,r):return [v,u,-v,-u][r]
root=pathlib.Path(sys.argv[1]).resolve(); world=root/'smoke-world/dimensions/minecraft/overworld/region';reg=str(world)
for what,px,pz in json.loads((root/'points.json').read_text()):
 starts=[]
 for cx in range(px//16-1,px//16+2):
  for cz in range(pz//16-1,pz//16+2):
   c=chunk(reg,cx,cz) or {};st=c.get('structures',{}).get('starts',{}).get(f'terra_settlements:{what}')
   if st and st.get('id')!='INVALID':starts.append(st)
 assert len(starts)==1,(what,px,pz,len(starts))
 pieces=starts[0]['Children']; selected=[p for p in pieces if p.get('Detail',0) or (p.get('GradeVersion',0) and p.get('GradeCells'))]; resident=[p for p in selected if p.get('Resident')]
 sums=collections.Counter();details=[];floorYs=[];resident_high=resident_cells=resident_window=resident_unsupported=0;worst=0
 for p in selected:
  x,y,z,r,w,d=p['X'],p['Y'],p['Z'],p['Rot'],p['W'],p['D'];a=w//2;floorYs.append(y)
  local=lambda u,h,v:(x+rx(u,v,r),y+h,z+rz(u,v,r))
  hits=collections.Counter();columns=set();windows=0;maxh=0;unsupported=0
  # Direct neighbors along four walls, exactly 1 outside the footprint.
  perimeter=[(u,-1,u,0) for u in range(-a,a+1)]+[(u,d,u,d-1) for u in range(-a,a+1)]+[(s,v,s-1 if s>0 else s+1,v) for s in (-a-1,a+1) for v in range(d)]
  for u,v,wall_u,wall_v in perimeter:
   for h in range(1,5):
    n=block(reg,*local(u,h,v))[0]
    if n in NATURAL:
     hits[n]+=1;columns.add((u,v));maxh=max(h,maxh)
     wstate=block(reg,*local(wall_u,h,wall_v))[0]
     if 'glass' in wstate:windows+=1
   below=block(reg,*local(wall_u,-1,wall_v))[0]
   if below in AIR:unsupported+=1
  count=sum(hits.values());sums['terrain_blocks']+=count;sums['buried_columns']+=len(columns);sums['buried_buildings']+=bool(count);sums['obscured_windows']+=windows;sums['unsupported_wall_columns']+=unsupported
  worst=max(worst,maxh)
  if p.get('Resident'):
   resident_high+=bool(count);resident_cells+=count;resident_window+=windows;resident_unsupported+=unsupported
  grade=p.get('GradeCells',[]);walk=[grade[i+2] for i in range(0,len(grade),4) if grade[i+3]==1];retain=[grade[i+2] for i in range(0,len(grade),4) if grade[i+3]==2 and grade[i+2]>0]
  sums['graded_buildings']+=bool(p.get('GradeVersion'));sums['walkway_grade_cells']+=len(walk);sums['uphill_cut_cells']+=sum(v>0 for v in walk);sums['retaining_cells']+=len(retain);sums['raised_plinth_cells']+=sum(v<0 for v in walk)
  if count or unsupported:details.append(dict(role=ROLES[p['Role']],xyz=[x,y,z],terrain=count,columns=len(columns),blocked_window_blocks=windows,worst_h=maxh,unsupported=unsupported,materials=dict(hits)))
 result=dict(id=what,center=[px,pz],checked_buildings=len(selected),residential_buildings=len(resident),residential_buried_buildings=resident_high,residential_terrain_blocks=resident_cells,residential_obscured_windows=resident_window,residential_unsupported_wall_columns=resident_unsupported,highest_external_terrain_above_floor=worst,floor_min=min(floorYs,default=0),floor_max=max(floorYs,default=0),**sums,examples=sorted(details,key=lambda a:a['terrain'],reverse=True)[:12]);print(json.dumps(result,ensure_ascii=False))
