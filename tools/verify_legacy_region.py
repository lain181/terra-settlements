#!/usr/bin/env python3
"""Compare persistent structure-piece identity and actual original occupied materials from
a copied 0.17 world before and after loading the settled area in the 0.18 server.
No NBT is written by this test to either world. Dynamic neighbour state isn't static."""
from pathlib import Path
import argparse,sys,json,hashlib,collections,zipfile
sys.path.insert(0,str(Path(__file__).parent/'architecture_replay'))
import city_saved as S
p=argparse.ArgumentParser();p.add_argument('old_world',type=Path);p.add_argument('new_world',type=Path);p.add_argument('old_jar',type=Path);p.add_argument('out',type=Path);p.add_argument('--x',type=int,default=4248);p.add_argument('--z',type=int,default=6664);p.add_argument('--what',default='city');a=p.parse_args()
def examine(world):
 reg=str(world/'dimensions/minecraft/overworld/region');n=S.chunk(reg,a.x//16,a.z//16)
 assert n and n.get('Status') in ('full','minecraft:full'),'old-witness center not fully loaded'
 s=n['structures']['starts']['terra_settlements:'+a.what];ps=s['Children'];cache={};out={};pal=collections.Counter()
 for j,p in enumerate(ps):
  if not p.get('BlueprintId'):continue
  # The old ZIP owns precise primitives and rotation. Compare material, not sign data, leaves decay, crop age.
  vox=S.exact_clearances(reg,p,a.old_jar,cache) or {}
  for q,nm in vox.items():
   if nm.endswith(('_leaves','_sapling')) or nm in ('wheat','carrots','potatoes','snow','cave_vines','air','water','stripped_oak_log'):continue
   if nm in S.AIR:continue
   out[q]=S.name(reg,*q);pal[p['BlueprintId']]+=1
 blob=json.dumps(ps,sort_keys=True,separators=(',',':'),default=lambda t:bytes(t).hex()).encode()
 return hashlib.sha256(blob).hexdigest(),len(ps),out,pal
old,l,ob,os=examine(a.old_world);new,m,nb,ns=examine(a.new_world)
diff=collections.Counter((v,nb.get(k)) for k,v in ob.items() if v!=nb.get(k))
rep={'old_world_native_jar':'0.17','target_world_native_jar':'0.19','at':[a.x,a.z],'starts_identity_sha256_before':old,'starts_identity_sha256_after':new,'piece_count_before_after':[l,m],'stable_saved_materials_checked':len(ob),'changes':[[*k,n] for k,n in diff.items()],'old_distinct_blueprints':len(os),'archive_id_sets_unchanged':set(os)==set(ns),'limits':'Persistent structure starts and material at durable occupied old blueprint cells. Not a bytewise whole-world comparison.'}
a.out.write_text(json.dumps(rep,indent=2));print(json.dumps(rep))
assert old==new and l==m and len(ob)>10000 and set(os)==set(ns) and not diff
