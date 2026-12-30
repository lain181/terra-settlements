#!/usr/bin/env python3
"""Read the actual saved villager entities + POIs, not projected role/piece counts.
Does not interact with villagers. A saved assignment is not proof of AI routing."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--out',type=Path,required=True);o=p.parse_args()
sys.path.insert(0,str(o.repo.resolve()/'tools/architecture_replay'));import city_saved as S;from mca_reader import chunk
r,ps,_,_=S.A.load(o.run,'city',*o.xz);r=Path(r).parent;mins=[min(p['BB'][n]for p in ps)//16 for n in (0,2)];maxs=[max(p['BB'][n]for p in ps)//16 for n in (3,5)];vills=[];pois=collections.Counter();claimed=collections.Counter()
for i in range(mins[0],maxs[0]+1):
 for j in range(mins[1],maxs[1]+1):
  assert (chunk(str(r/'region'),i,j) or {}).get('Status') in ('full','minecraft:full'),(i,j)
  e=chunk(str(r/'entities'),i,j) or {}
  vills.extend(a for a in e.get('Entities',[]) if a.get('id')=='minecraft:villager')
  sections=(chunk(str(r/'poi'),i,j) or {}).get('Sections',{})
  for sec in sections.values():
   for rec in sec.get('Records',[]):
    t=rec['type'];pois[t]+=1
    if rec.get('free_tickets',1)==0:claimed[t]+=1
ids=[tuple(v['UUID']) for v in vills];mem=collections.Counter();prof=collections.Counter()
for v in vills:
 prof[v.get('VillagerData',{}).get('profession','UNKNOWN')]+=1
 mem.update(v.get('Brain',{}).get('memories',{}).keys())
report=dict(jar_sha256=json.loads((o.run/'inputs.json').read_text())['sha256'],xz=o.xz,extent_chunks=[*mins,*maxs],resident_marked_houses=sum(p.get('Resident')==1 for p in ps),villager_entities=len(vills),unique_entity_uuids=len(set(ids)),living_positive_health=sum(v.get('Health',0)>0 and v.get('DeathTime',0)==0 for v in vills),uuid_set_digest=hashlib.sha256(json.dumps(sorted(set(ids)),separators=(',',':')).encode()).hexdigest(),saved_professions=dict(sorted(prof.items())),saved_brain_memory_counts=dict(sorted(mem.items())),registered_pois=dict(sorted(pois.items())),fully_occupied_tickets=dict(sorted(claimed.items())),limit='Real stop-time Anvil entity/POI snapshot, not one-to-one household assignment, walking simulation, autonomous work demonstration or permanent population count.')
o.out.parent.mkdir(parents=True,exist_ok=True);o.out.write_text(json.dumps(report,indent=2)+'\n');print({k:report[k] for k in ('resident_marked_houses','villager_entities','living_positive_health','saved_professions')})
