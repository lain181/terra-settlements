#!/usr/bin/env python3
"""Check that the only authored geometric changes are a documented material-only
cathedral derivative and that adjacent new merchant-house actual cells did not change.
Both inputs must be fresh saved FULL worlds with one exact production JAR each."""
import argparse,collections,hashlib,json,sys,zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('first',type=Path);p.add_argument('revised',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/'tools/architecture_replay'));import city_saved as S
from mca_reader import block
def run(path):
 reg,ps,roads,_=S.A.load(path,'city',13784,21784);mods=list((path/'mods').glob('*[Ss]ettlements*.jar'))
 assert len(mods)==1
 z=zipfile.ZipFile(mods[0]);bykey={(h['X'],h['Y'],h['Z'],h['Rot'],h['Role']):h for h in ps if 'BlueprintId' in h}
 return (reg,bykey,roads,hashlib.sha256(mods[0].read_bytes()).hexdigest(),z)
f,r=run(a.first),run(a.revised);assert f[2]==r[2], 'Street graph changed'
assert set(f[1])==set(r[1]),'Blueprint plan changed'
legacy='assets/terra_settlements/blueprints/v07_24_atelier_cathedral.json'
assert f[4].read(legacy)==r[4].read(legacy),'Historical asset bytes changed'
out={'first_sha':f[3],'revised_sha':r[3],'roads':len(f[2]),'piece_count':len(f[1]),'pieces_with_changed_id':[],'actual_merchant_cells_checked':0,'actual_merchant_cell_differences':[]}
def model(z,h):
 n='assets/terra_settlements/blueprints/'+h['BlueprintId']+'.json';return json.loads(z.read(n))
for key,h in f[1].items():
 k=r[1][key];assert all(h[v]==k[v] for v in ('W','D','BB','GradeCells','Resident') if v in h),('shell envelope differs',key)
 changed=h['BlueprintId']!=k['BlueprintId']
 if changed:
  out['pieces_with_changed_id'].append({'coordinates':key,'before':h['BlueprintId'],'after':k['BlueprintId']})
  assert (h['BlueprintId'],k['BlueprintId'])==('v07_24_atelier_cathedral','v07_24_atelier_cathedral_dry')
  old,new=model(f[4],h),model(r[4],k)
  assert all(old[v]==new[v] for v in ('w','d','height','roles','contexts','families','floor_mask'))
  def states(b):
   cells=b['blocks'];return {tuple(cells[i:i+3]):b['palette'][cells[i+3]] for i in range(0,len(cells),4)}
  x,y=states(old),states(new);assert set(x)==set(y),'cathedral geometry changed'
  swaps={q:(x[q]['Name'],n['Name']) for q,n in y.items() if x[q]!=n}
  out['cathedral']={'geometry_cells':len(x),'material_swaps':len(swaps),'map':dict(collections.Counter(' -> '.join(v) for v in swaps.values())),'target_source':list((-7,20,4))}
  assert all(v==('minecraft:calcite','minecraft:smooth_quartz') for v in swaps.values()),('unexpected replacement',swaps)
  at=S.A.world(k,-7,20,4);out['cathedral']['observed_crack_world']=at;out['cathedral']['observed_crack_before']=S.name(f[0],*at);out['cathedral']['observed_crack_after']=S.name(r[0],*at)
 if h['BlueprintId'].startswith('v26_'):
  assert h['BlueprintId']==k['BlueprintId']
  bp=model(f[4],h)
  assert bp==model(r[4],k),('merchant source changed',h['BlueprintId'])
  # Verify all covered actual columns and their immediate floor/air clearance, not just model solid cells.
  cols=collections.defaultdict(list);b=bp['blocks'];d=[]
  for i in range(0,len(b),4):u,y,v,t=b[i:i+4];cols[u,v].append(y)
  for u,v in bp['floor_mask']:cols[u,v].append(0)
  for (u,v),yy in sorted(cols.items()):
   for y in range(min(0,min(yy)),max(4,max(yy)+2)):
    q=S.A.world(k,u,y,v);assert S.full(f[0],q[0],q[2]) and S.full(r[0],q[0],q[2]),('non-FULL actual comparison',q)
    old,new=block(f[0],*q),block(r[0],*q);out['actual_merchant_cells_checked']+=1
    if old!=new:
     d.append([q,old,new])
  if d:out['actual_merchant_cell_differences'].append({'piece':key,'count':len(d),'examples':d[:25]})
assert len(out['pieces_with_changed_id'])==1,('expected exactly one material derivative',out['pieces_with_changed_id'])
a.out.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v if k!='actual_merchant_cell_differences' else [(w['piece'],w['count']) for w in v] for k,v in out.items()},indent=2))
