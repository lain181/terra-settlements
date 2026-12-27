#!/usr/bin/env python3
"""Read only real saved Minecraft region/entity NBT using the supplied MCA reader."""
import collections,json,os,pathlib,sys
DEP=pathlib.Path(os.environ.get('TERRA_DEPS',pathlib.Path(__file__).resolve().parents[2]/'alpina7-deps'))
sys.path.insert(0,str(DEP))
from mca_reader import chunk,block
from collections import Counter
home={0:'cottage',1:'longhouse',2:'workshop',3:'hall',4:'farm',5:'mill',6:'watchtower',7:'market',8:'dock',9:'lighthouse',10:'barn',11:'square',12:'road'}
pal=['valley','alpine','taiga','highland','atlantic','coast','desert','savanna','jungle','snow','marsh','badlands','birch','cherry','darkwood','mushroom']
def rx(u,v,r):return [u,-v,-u,v][r]
def rz(u,v,r):return [v,u,-v,-u][r]
def get(start,*names):
 for n in names:
  if n in start:return start[n]
 return {}
p=pathlib.Path(sys.argv[1]).resolve();world=p/'smoke-world/dimensions/minecraft/overworld'
reg=str(world/'region');ent=str(world/'entities')
pts=json.loads((p/'points.json').read_text())
for what,px,pz in pts:
 starts=[]
 for cx in range(px//16-1,px//16+2):
  for cz in range(pz//16-1,pz//16+2):
   c=chunk(reg,cx,cz)
   if not c:continue
   for id,st in get(get(c,'structures','Structures'),'starts','Starts').items():
    if id==f'terra_settlements:{what}':starts.append((cx,cz,st))
 assert len(starts)==1,(what,px,pz,starts)
 cx,cz,start=starts[0];pieces=get(start,'Children','children')
 rs=Counter(home[pp['Role']] for pp in pieces);assert pieces
 center=next(pp for pp in pieces if pp['Role']==11)
 x,y,z=center['X'],center['Y'],center['Z']
 valid_roads={'minecraft:stone_bricks','minecraft:gravel','minecraft:coarse_dirt','minecraft:packed_mud','minecraft:cobblestone','minecraft:mossy_cobblestone','minecraft:andesite','minecraft:tuff','minecraft:sandstone','minecraft:cut_sandstone','minecraft:terracotta','minecraft:red_sandstone','minecraft:cut_red_sandstone','minecraft:stone_bricks','minecraft:mud_bricks','minecraft:cobbled_deepslate'}
 road={}
 for pp in pieces:
  if pp['Role']!=12:continue
  cc=pp['Cells']
  for i in range(0,len(cc),4):
   xx,yy,zz,sty=cc[i:i+4]
   road[xx,zz]=yy
 reachable=set();todo=[(x,z)]
 while todo:
  a=todo.pop()
  if a in reachable or a not in road:continue
  reachable.add(a); ex,ez=a
  for k in [(ex-1,ez),(ex+1,ez),(ex,ez-1),(ex,ez+1)]:
   if k in road and abs(road[k]-road[a])<=1:todo.append(k)
 full_road=actual_road=0
 for (xx,zz),yy in road.items():
  c=chunk(reg,xx//16,zz//16)
  if c and c.get('Status') in ('full','minecraft:full'):
   full_road+=1
   actual_road+=block(reg,xx,yy,zz)[0] in valid_roads
 resident_buildings=verified_doors=connected_doors=beds=jobs=loot=0
 for pp in pieces:
  if pp['Role'] not in [0,1,2]:continue
  resident_buildings+=pp['Resident']
  xx,yy,zz,rot=pp['X'],pp['Y'],pp['Z'],pp['Rot']
  door=[block(reg,xx,yy+i,zz) for i in [1,2]]
  if door[0][0].endswith('_door') and door[1][0]==door[0][0]:verified_doors+=1
  front=(xx+rx(0,-1,rot),zz+rz(0,-1,rot))
  connected_doors+=front in reachable and abs(road[front]-yy)<=1
  a=pp['W']//2;v=max(2,pp['D']-4)
  beds+=block(reg,xx+rx(-a+1,v,rot),yy+1,zz+rz(-a+1,v,rot))[0].endswith('_bed')
  jobs+=block(reg,xx+rx(a-1,2,rot),yy+1,zz+rz(a-1,2,rot))[0] in {'minecraft:stonecutter','minecraft:crafting_table'}
 bounds=[min(a['BB'][0] for a in pieces),min(a['BB'][2] for a in pieces),max(a['BB'][3] for a in pieces),max(a['BB'][5] for a in pieces)]
 mobs=Counter();uuid=set();full=0
 for i in range(bounds[0]//16,bounds[2]//16+1):
  for j in range(bounds[1]//16,bounds[3]//16+1):
   c=chunk(reg,i,j)
   full+=bool(c and c.get('Status') in ('full','minecraft:full'))
   for be in (c or {}).get('block_entities',[]):
    if str(be.get('LootTable','')).startswith('terra_settlements:'):loot+=1
   for e in get(chunk(ent,i,j) or {},'Entities','entities') or []:
    id=e.get('id');mobs[id]+=1
    if id=='minecraft:villager':uuid.add(tuple(e.get('UUID',e.get('uuid',[]))))
 print(json.dumps(dict(id=what,center=[x,y,z],palette=pal[center['Palette']],bbox_xz=bounds,pieces=rs,roads=len(road),connected_road_cells=len(reachable),full_road_cells=full_road,saved_road_material=actual_road,full_chunks=full,planned_resident_buildings=resident_buildings,verified_doors=verified_doors,reachable_doors=connected_doors,verified_beds=beds,verified_workstations=jobs,loot_chests=loot,villagers=mobs['minecraft:villager'],villager_uuids=len(uuid)),ensure_ascii=False))
