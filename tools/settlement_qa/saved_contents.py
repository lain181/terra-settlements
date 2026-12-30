#!/usr/bin/env python3
"""Compare persistent furniture/container state, not just block geometry. Reports
authored building positions separately from all block entities in the city's extent.
Ticks and live entities are explicitly *not* asserted identical. No world writes."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('left',type=Path);p.add_argument('right',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/'tools/architecture_replay'));import city_saved as S;from mca_reader import chunk
r0,p0,_,_=S.A.load(a.left,'city',*a.xz);r1,_,_,_=S.A.load(a.right,'city',*a.xz)
cs=[(min(q['BB'][0] for q in p0)//16,min(q['BB'][2] for q in p0)//16),(max(q['BB'][3] for q in p0)//16,max(q['BB'][5] for q in p0)//16)]
static=('id','Items','LootTable','LootTableSeed','components','sherds','patterns','front_text','back_text','is_waxed','CustomName','Lock','Book','Page','book','page')
def normal(v):
 if isinstance(v,dict):return {k:normal(i) for k,i in v.items()}
 if isinstance(v,(list,tuple)):return [normal(i) for i in v]
 if isinstance(v,(bytes,bytearray,memoryview)):return bytes(v).hex()
 return v
def contents(reg):
 d={}
 for cx in range(cs[0][0],cs[1][0]+1):
  for cz in range(cs[0][1],cs[1][1]+1):
   ch=chunk(reg,cx,cz)
   assert ch and ch['Status'] in ('full','minecraft:full'),(reg,cx,cz)
   for e in ch.get('block_entities',[]):
    pos=(e['x'],e['y'],e['z']);assert pos not in d
    d[pos]={k:normal(e[k]) for k in static if k in e}
 return d
l,r=contents(r0),contents(r1);cache={};owned=set();src=a.left/'mods/terra-settlements.jar'
for b in p0:
 q=S.exact_clearances(r0,b,src,cache)
 if q:owned.update(q)
def sub(mask):
 L={p:l[p] for p in (l.keys()&mask)};R={p:r[p] for p in (r.keys()&mask)}
 changes=[k for k in sorted(L.keys()|R.keys()) if L.get(k)!=R.get(k)]
 def digest(d):return hashlib.sha256(json.dumps([[list(k),v] for k,v in sorted(d.items())],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
 return dict(before=len(L),after=len(R),before_sha256=digest(L),after_sha256=digest(R),before_types=dict(sorted(collections.Counter(v['id'] for v in L.values()).items())),stable_fields_or_position_changed=len(changes),examples=[dict(pos=k,before=(L.get(k) or {}).get('id'),after=(R.get(k) or {}).get('id'),fields=sorted(f for f in (L.get(k) or {}).keys()|(R.get(k) or {}).keys() if (L.get(k) or {}).get(f)!=(R.get(k) or {}).get(f))) for k in changes[:16]])
report=dict(before_jar=json.loads((a.left/'inputs.json').read_text())['sha256'],after_jar=json.loads((a.right/'inputs.json').read_text())['sha256'],xz=a.xz,extent_chunks=cs,restricted_to_source_owned_voxels=sub(owned),all_full_chunks=sub(l.keys()|r.keys()),checked_keys=static,limits='Checks persisted block entities including sign text, contents/loot table and loot seed. No assertion about mobs, inventories of entities, simulation clocks, random ticks or lighting.')
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print({k:(report[k]['before'],report[k]['after'],report[k]['stable_fields_or_position_changed'])for k in ('restricted_to_source_owned_voxels','all_full_chunks')})
