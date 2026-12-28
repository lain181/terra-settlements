"""Conservative passable-floor test on the *exact bytes* used by the mod.

One usable bed and an authentic work/utility block have to be accessible to every
house from the street, without jumping/scaffolding. All three of the fletcher's
upstairs beds must be reachable by its actual directional stairs.
"""
import json,sys,hashlib
from pathlib import Path
from houses import ROOT,ASSET
sys.path.insert(0,str(ROOT/'tools/architecture_v16'))
from verify import navigable,STEP
EXPECTED={'v17_lost_guild_fletcher':('fletching_table',3),'v17_lost_lane_house':('furnace',1),'v17_mpc_sailmakers_row':('loom',1)}
def test(key):
 path=ASSET/(key+'.json');j=json.loads(path.read_text())
 cells={(x,y,z):(j['palette'][i]['Name'][10:],j['palette'][i].get('Properties',{})) for x,y,z,i in zip(*[iter(j['blocks'])]*4)}
 assert len(cells)*4==len(j['blocks'])
 assert all(b['Name'].split(':')[0]=='minecraft' for b in j['palette'])
 nav=navigable(cells);job,atleast=EXPECTED[key];reachable=[];beds=[]
 assert tuple(j['spawn']) in nav
 for (x,y,z),(n,p) in cells.items():
  if not any((x+dx,y,z+dz) in nav for dx,dz in STEP.values()):continue
  if n==job:reachable.append((x,y,z))
  if n.endswith('_bed') and p.get('part')=='foot':beds.append((x,y,z))
 assert reachable and len(beds)>=atleast,(key,reachable,beds)
 if key.endswith('fletcher'):assert all(y>1 for x,y,z in beds) and len(reachable)==2
 print(key,hashlib.sha256(path.read_bytes()).hexdigest(),len(cells),'blocks;',len(nav),'navigable cells;',job,reachable,'reachable beds',beds)
if __name__=='__main__':
 for key in EXPECTED:test(key)
