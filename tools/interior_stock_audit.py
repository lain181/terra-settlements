#!/usr/bin/env python3
"""Read only actual native save chunks and structure tags. Audit exactly one
new-version stock table per selected inhabited/public shop, actual container at
that address, old catalogue geometry unchanged, and unique UUIDs. No loot
generation, no changes to saves, and no claim that a villager claimed a POI."""
import argparse,collections,json,math,sys
from pathlib import Path
from mca_reader import chunk,block
P=argparse.ArgumentParser(description=__doc__)
P.add_argument('world',type=Path);P.add_argument('x',type=int);P.add_argument('z',type=int);P.add_argument('--type',default='city')
P.add_argument('--old-world',type=Path);P.add_argument('--out',type=Path,required=True)
a=P.parse_args()
def path(w):return str(w/'dimensions/minecraft/overworld/region')
def start(reg):
 d=chunk(reg,a.x//16,a.z//16)
 assert d and d.get('Status') in ('full','minecraft:full'), 'structure center not saved full'
 q=d['structures']['starts']['terra_settlements:'+a.type]
 assert q.get('id')!='INVALID'
 return [p for p in q['Children'] if p.get('BlueprintId')]
reg=path(a.world);lots=start(reg)
old=path(a.old_world) if a.old_world else None
before=start(old) if old else []
identity=lambda p:(p.get('BlueprintId'),p['X'],p['Y'],p['Z'],p['Rot'],p['W'],p['D'],p['Role'],p.get('Resident'))
if old:
 assert sorted(map(identity,before))==sorted(map(identity,lots)), 'different base plan, not an isolated interior comparison'
seen=set();tables=collections.Counter();stocks=[];versions=collections.Counter();stocked=residents=0
wrong=[];checked=0;differences=[];changed=0;changed_id=0;inventory=collections.Counter();changes=collections.Counter()
byChunk={}
for p in lots:
 versions[p.get('LifeVersion',0)]+=1
 residents+=p.get('Resident',0)
 xx,yy,zz,X,Y,Z=p['BB'];here=[]
 for cx in range(xx//16,X//16+1):
  for cz in range(zz//16,Z//16+1):
   n=chunk(reg,cx,cz)
   assert n and n.get('Status') in ('minecraft:full','full'),('non-full',cx,cz)
   for e in n.get('block_entities',[]):
    ex,ey,ez=e.get('x'),e.get('y'),e.get('z')
    if ex is None or not(xx<=ex<=X and yy<=ey<=Y and zz<=ez<=Z):continue
    u,v=ex-p['X'],ez-p['Z'];turn=p['Rot']
    u,v=[(u,v),(v,-u),(-u,-v),(-v,u)][turn]
    # Adjacent row structure padding may overlap; attribution uses actual
    # internal house envelope, not overlapping buffered piece boxes.
    if abs(u)>p['W']//2 or v<0 or v>=p['D']:continue
    pos=(ex,ey,ez);eType=e.get('id','')
    table=e.get('LootTable',e.get('loot_table',''))
    if eType not in ('minecraft:chest','minecraft:barrel'):continue
    inventory[eType]+=1
    if isinstance(table,str) and table.startswith('terra_settlements:chests/life_'):
      if pos in seen:continue
      assert block(reg,*pos)[0] in ('minecraft:chest','minecraft:barrel'),('stock on non-container',pos)
      if e.get('Items',e.get('items',[])):wrong.append(('table with materialized items',pos))
      seen.add(pos);here.append((pos,table,eType))
 if p.get('LifeVersion',0) in (1,2):
  assert len(here)<=1,('multiple new stock in one building',identity(p),here)
 if here:
  stocked+=1
  for pos,t,e in here:
   tables[t.rsplit('/',1)[1]]+=1
   stocks.append({'id':p.get('BlueprintId'),'role':p['Role'],'pos':pos,'table':t,'type':e})
 if old:
  # Only building envelopes are compared, clipped to their actual interior;
  # natural state changes elsewhere (growth, fluid) are outside this check.
  height=Y-yy
  for u in range(-p['W']//2+1,p['W']//2+1):
   for v in range(0,p['D']):
    for h in range(0,min(30,height)):
     dx,dz=[(u,v),(-v,u),(-u,-v),(v,-u)][p['Rot']]
     xyz=p['X']+dx,p['Y']+h,p['Z']+dz
     beforeblock=block(old,*xyz);afterblock=block(reg,*xyz);checked+=1
     if beforeblock!=afterblock:
      changed+=1;changed_id+=beforeblock[0]!=afterblock[0];changes[(beforeblock[0],afterblock[0])]+=1
      if len(differences)<20:differences.append([xyz,beforeblock,afterblock])
assert not wrong,wrong
# Saved entities are recorded separately from region block data. Distinct UUIDs
# are a necessary—not sufficient—condition for acceptable local population.
entity_dir=str(a.world/'dimensions/minecraft/overworld/entities')
minx=min(p['BB'][0] for p in lots)//16;maxx=max(p['BB'][3] for p in lots)//16
minz=min(p['BB'][2] for p in lots)//16;maxz=max(p['BB'][5] for p in lots)//16
uuids=set();villagers=0
for cx in range(minx,maxx+1):
 for cz in range(minz,maxz+1):
  for ent in (chunk(entity_dir,cx,cz) or {}).get('Entities',[]):
   if ent.get('id')!='minecraft:villager':continue
   villagers+=1
   uid=tuple(ent.get('UUID',[]))
   assert len(uid)==4 and uid not in uuids,('duplicated villager UUID',uid)
   uuids.add(uid)
report={'versions':dict(versions),'blueprint_pieces':len(lots),'inhabited':residents,'stocked_lots':stocked,
        'stock_tables':dict(tables),'storage_blocks':dict(inventory),'unique_stock_locations':len(seen),'contents_and_table_conflicts':wrong,
        'isolated_compare_cells':checked,'changed_states':changed,'changed_block_ids':changed_id,'change_types':{str(k):v for k,v in changes.items()},'villagers':villagers,'unique_villager_uuids':len(uuids),'first_block_differences':differences,'stores':stocks}
a.out.write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='stores'},indent=2))
