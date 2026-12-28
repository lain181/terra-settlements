"""Parcel and strict, no-jump directional-stair traversal checks on the actual source-derived JSON."""
import sys,json,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]; ASSET=ROOT/'src/main/resources/assets/terra_settlements/blueprints';sys.path.insert(0,str(ROOT/'tools/architecture_v16'))
# Reuse the game's existing strict traversal fixture; furniture/sills are not treated as walking surfaces.
from verify import navigable
WORK={'smoker','anvil','smithing_table','blast_furnace','loom','lectern'}
nsums=0
for cut in json.loads((Path(__file__).resolve().parent/'cuts.json').read_text()):
 f=ASSET/(cut['id']+'.json'); d=json.loads(f.read_text());a=d['blocks'];assert len(a)==4*cut['final_blocks']
 b={(x,y,z):(d['palette'][p]['Name'].split(':')[-1],d['palette'][p].get('Properties',{})) for x,y,z,p in zip(*[iter(a)]*4)}
 assert len(b)==cut['final_blocks'] and len(b)>1000 and cut['retained_source_positions']>=.83*cut['source_positions_before_fitting'],cut
 nav=navigable(b);assert tuple(d['spawn']) in nav
 assert all((0,y,z) not in b for z in range(-3,0) for y in (1,2))
 beds=0;ws=0
 for (x,y,z),(n,s) in b.items():
  if n in WORK or (n.endswith('_bed') and s.get('part')=='foot'):
   assert any((x+dx,y,z+dz) in nav for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))),(d['id'],n,x,y,z)
   if n.endswith('_bed'):
    beds+=1;dx,dz={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}[s['facing']];nn,ss=b[(x+dx,y,z+dz)];assert nn==n and ss['part']=='head' and ss['facing']==s['facing']
   else:ws+=1
 assert beds==cut['beds'] and ws
 # A user must be able to access the actual source-designed rear rooms, rather than a detached showcase.
 checkpoints={'v17_fantasy_forge_court':[(5,1,14),(5,6,10),(-6,1,10)],'v17_fantasy_cloth_exchange':[(0,1,2),(4,1,6),(0,5,7)],'v17_fantasy_bell_chapel':[(0,1,0),(7,1,16)],'v17_fantasy_posting_inn':[(-1,1,14),(-5,5,0),(6,5,0),(0,6,5)]}
 assert set(checkpoints[d['id']])<=nav,(d['id'],set(checkpoints[d['id']])-nav)
 print(d['id'],hashlib.sha256(f.read_bytes()).hexdigest()[:12],f"{len(b)} blocks, {beds} beds, {ws} workstations, {len(nav)} navigable cells")
 nsums+=1
assert nsums==4
