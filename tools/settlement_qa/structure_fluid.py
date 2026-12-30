#!/usr/bin/env python3
"""Read all known above-ground authored cells and detect actual water/lava where
a solid/fixture was specified. Distinguishes true sources, falling water, and
washed-out furnishings. No runtime edits and no assumption about ticking order."""
import argparse,collections,json,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/'tools/architecture_replay'));import city_saved as S
reg,ps,_,_=S.A.load(a.run,'city',*a.xz);src=a.run/'mods/terra-settlements.jar';found=[];cache={};n=0;aliases=[];per=collections.Counter()
for b in ps:
 if not b.get('BlueprintId'):continue
 vox=S.exact_clearances(reg,b,src,cache)
 if vox is None:aliases.append(b['BlueprintId']);continue
 for pos,source in vox.items():
  n+=1;actual,state=S.A.b(reg,pos)
  if actual not in ('water','lava') or source==actual:continue
  per[b['BlueprintId']]+=1
  found.append(dict(xyz=pos,model=b['BlueprintId'],door=[b['X'],b['Y'],b['Z']],specified=source,actual=actual,level=state.get('level','0')))
result=dict(jar_sha256=json.loads((a.run/'inputs.json').read_text())['sha256'],xz=a.xz,above_ground_source_samples=n,fully_replaced_by_fluid=len(found),models=dict(sorted(per.items())),source_blocks_replaced_with_liquid_sources=[x for x in found if x['level']=='0'],all_replacements=found,aliases_without_individual_source=sorted(set(aliases)),limit='Checks coordinates specified by exact populated authored source models (y>=1); does not claim that every fluid cell in open air is wrong or that every block inside a recipe/garden is mapped.')
# Immutable sentinel from the failing historical seed: the candidate's actual city, not a synthetic blueprint test.
if tuple(a.xz)==(13784,21784):
 c=next((b for b in ps if b.get('BlueprintId','').startswith('v07_24_atelier_cathedral')),None)
 if c:
  srcpt=S.A.world(c,-7,20,4);owned=S.exact_clearances(reg,c,src,cache) or {};px,py,pz=srcpt
  fluids=collections.Counter()
  for x in range(px-6,px+9):
   for z in range(pz-13,pz+7):
    for y in range(py-20,py+3):
     val=S.name(reg,x,y,z)
     if val in ('water','lava'):fluids[val]+=1
  carpet={p for p,v in owned.items() if v=='red_carpet' and p[1]==c['Y']+1}
  result['cathedral_aisle_sentinel']=dict(id=c.get('BlueprintId'),source_xyz=srcpt,source_specified=owned.get(srcpt),source_saved=S.A.b(reg,srcpt),actual_fluids_in_15x20x23_sample=dict(fluids),specified_main_floor_red_carpet=len(carpet),preserved_main_floor_red_carpet=sum(S.name(reg,*p)=='red_carpet' for p in carpet))
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(result['fully_replaced_by_fluid'],result['models'],result['source_blocks_replaced_with_liquid_sources'])
