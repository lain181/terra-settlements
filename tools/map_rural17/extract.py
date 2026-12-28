"""Reproduce the two explicitly credited LostInMC map cuts. Only copied minecraft
block IDs/state strings (never NBT entities, inventories, commands or world data)."""
import argparse, hashlib, json, pathlib, sys, tempfile, zipfile
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[2]; HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from mca_reader import block
ASSETS=ROOT/'src/main/resources/assets/terra_settlements/blueprints'
DIGEST='6579debdb36136a0c370c48a261c41452b7cb18cdf4fab68d11d07b452dc3d14'
DIRS=('north','east','south','west')
SOURCE='LostInMC, Medieval Castle and Village, Java 1.19.3; mapped and adapted by Terra Settlements. Credit, permissions and source: META-INF/licenses/LostInMC-Medieval-Castle-and-Village.txt'
EMPTY={'air','cave_air','void_air','structure_void'};GROUND={'dirt','coarse_dirt','gravel','grass_block','dirt_path','stone','andesite','diorite','granite'}
def rotated(x,z,k):
 for _ in range(k%4):x,z=-z,x
 return x,z
def props_rotated(p,k):
 turn=lambda s:DIRS[(DIRS.index(s)+k)%4] if s in DIRS else s
 p={turn(a):turn(b) for a,b in p.items()}
 if p.get('axis') in ('x','z') and k%2:p['axis']={'x':'z','z':'x'}[p['axis']]
 if 'rotation' in p:p['rotation']=str((int(p['rotation'])+4*k)%16)
 if 'occupied' in p:p['occupied']='false'
 return p
def build(reg,stem,origin,q,roles):
 ox,yb,oz=origin; cells={}; source={}; mask=set()
 def read(u,h,v):
  dx,dz=rotated(u,v,-q);n,p=block(reg,ox+dx,yb+h,oz+dz);n=n.split(':')[-1]
  assert n not in {'command_block','jigsaw','spawner','tnt','structure_block'}
  return ({'chain':'iron_chain','grass':'short_grass'}.get(n,n),props_rotated(p,q))
 def copy(pos):
  n,p=read(*pos)
  if n not in EMPTY:cells[pos]=source[pos]=(n,p)
 def set_(u,h,v,n,**props):cells[u,h,v]=(n,props)
 def covers(u,h,v):
  if stem=='hearth_croft':
   if h==0:return -3<=u<=3 and -1<=v<=8 or abs(u)<=4 and v in (-1,8) or abs(u) in (4,5) and 2<=v<=5
   return -4<=u<=4 and -1<=v<=8 and (abs(u)<4 or h>=3 or v in [-1,0,2,3,4,5,7,8])
  # Irregular T-shaped house + hearth yard attached to its wall: differs by floor.
  # The rear wing actually continues to v=12; a rectangular crop at v=7 slices off the roof.
  if h==0:return (-8<=u<=4 and 0<=v<=6) or (-8<=u<=2 and 7<=v<=12) or (5<=u<=7 and 0<=v<=3)
  if -8<=u<=5 and -1<=v<=6:return True
  if -8<=u<=3 and 7<=v<=12:return True
  if 4<=u<=7 and 0<=v<=3 and h<=2:return True
  return False
 for h in range(13):
  for v in range(-2,14):
   for u in range(-9,9):
    if not covers(u,h,v):continue
    n,p=read(u,h,v)
    if n in EMPTY:continue
    if n in {'large_fern','fern','short_grass'} or n.endswith('_leaves') or n in {'oak_log'}:continue
    if h>0 and n in GROUND:continue
    copy((u,h,v))
 # These are level foundation blocks only, no source trees, adjacent structures or lower earth columns.
 # The original LostInMC threshold is open in the forge version; close it on initial worldgen.
 for pos,(n,p) in list(cells.items()):
  if n.endswith('_door'):
   cells[pos]=(n,{**p,'open':'false'})
 for u in (-1,0,1):
  for v in (-2,-1):
   if (u,0,v) not in cells:set_(u,0,v,'cobblestone')
   if u==0:
    for h in (1,2):cells.pop((0,h,v),None)
 if stem=='hearth_croft':
  # Original spruce three-block porch each end, actual beds and lilac boxes.
  # Source had a decorative upright trapdoor in BOTH doorways. Retain the tables
  # beside each bed, but remove their two trip hazards for a two-block-wide interior.
  for v in (1,6):
   for h in (1,2):cells.pop((0,h,v),None)
  # Small working flue: straight out of the original smoker, not a gratuitous second gable.
  for h,blockid in ((2,'cobblestone'),(3,'smoothed'),(4,'cobblestone'),(5,'cobblestone'),(6,'stone_brick_wall'),(7,'stone_brick_slab')):
   if blockid=='smoothed':blockid='stone_bricks'
   if blockid.endswith('_wall'):set_(-2,h,3,blockid,up='true',north='none',south='none',east='none',west='none',waterlogged='false')
   elif blockid.endswith('_slab'):set_(-2,h,3,blockid,type='bottom',waterlogged='false')
   else:set_(-2,h,3,blockid)
  spawn=[0,1,2]
 else:
  # Source has furnaces, master-built forge, coal bin, troughs, and real stonecutters.
  # Replace a single furnace inside the smithy with the actual armorer workstation.
  assert cells[-1,1,5][0]=='furnace'
  n,p=cells[-1,1,5];cells[-1,1,5]=('blast_furnace',p)
  # Keep original balcony and two upper beds. Give the open gap in the loft a fixed
  # ladder rather than depending on a jump between half-block furniture.
  for h in (1,2,3,4):set_(-2,h,4,'ladder',facing='north',waterlogged='false')
  for h in (1,2,3,4):set_(-2,h,5,'spruce_log',axis='y')
  # Maintain the original smith's open flue, source lamp chain and unlit coal hearth.
  spawn=[0,1,2]
 # On the reference map the surrounding built-up soil supports the original threshold
 # and walls; explicitly finish foundations in those columns to sit on variable terrain.
 for (u,h,v),(n,p) in list(cells.items()):
  if h==1 and n not in {'large_fern','short_grass','fern'} and (u,0,v) not in cells:
   set_(u,0,v,'cobblestone')
 for (u,h,v),(n,p) in list(cells.items()):
  if h==0 and n in {'dirt','coarse_dirt','stone','gravel','dirt_path'} and stem=='village_forge' and -7<=u<=3 and 1<=v<=6:
   set_(u,0,v,'cobblestone')
 assert all(p not in cells for p in (tuple(spawn),(spawn[0],spawn[1]+1,spawn[2]))),spawn
 assert all(cells[0,h,0][0].endswith('_door') for h in (1,2))
 pal=[]; idx={}; rows=[]
 for pos,(n,p) in sorted(cells.items(),key=lambda z:(z[0][1],z[0][2],z[0][0])):
  k=(n,tuple(sorted(p.items())))
  if k not in idx:idx[k]=len(pal);pal.append({'Name':'minecraft:'+n,**({'Properties':dict(k[1])} if p else {})})
  rows.extend([*pos,idx[k]])
  u,h,v=pos
  if h==0:mask.add((u,v))
 width=max(7,max(abs(p[0]) for p in cells)*2+1);depth=max(5,max(p[2] for p in cells)+1)
 data=dict(id='v17_rural_'+stem,source=SOURCE,roles=roles,families=['VALLEY','HIGHLAND','ATLANTIC','TAIGA','BIRCH','COAST'],contexts=['hamlet','village','edge'],w=width,d=depth,height=max(h for u,h,v in cells)+1,spawn=spawn,floor_mask=sorted(mask),palette=pal,blocks=rows)
 (ASSETS/(data['id']+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
 print(data['id'],len(cells),'original blocks in final',sum(source.get(p)==v for p,v in cells.items()),width,depth)
 return {'id':data['id'],'source_entrance_floor_xyz':origin,'source_quarter_turns_clockwise':q,'final_blocks':len(cells),'unchanged_map_block_states_relative_to_rotation_and_data_version':sum(source.get(p)==v for p,v in cells.items()),'direct_source_states_before_adaptation':len(source),'beds':sum(n.endswith('_bed') and p.get('part')=='head' for n,p in cells.values()),'functional_blocks':sorted({n for n,p in cells.values() if n in {'furnace','smoker','blast_furnace','crafting_table','stonecutter','barrel','composter'}})}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source_zip');a=ap.parse_args();zip_path=pathlib.Path(a.source_zip)
 if hashlib.sha256(zip_path.read_bytes()).hexdigest()!=DIGEST:raise SystemExit('Wrong source: SHA-256 does not match the attributed release.')
 with zipfile.ZipFile(zip_path) as z,tempfile.TemporaryDirectory() as td:
  f=[s for s in z.namelist() if s.endswith('/region/r.1.-1.mca') and 'DIM' not in s and '/entities/' not in s]; assert len(f)==1
  region=pathlib.Path(td);(region/'r.1.-1.mca').write_bytes(z.read(f[0]))
  r=[build(str(region),'hearth_croft',(545,64,-312),1,[29,0]),build(str(region),'village_forge',(575,62,-280),1,[16,2])]
 (HERE/'source-cuts.json').write_text(json.dumps({'archive_sha256':DIGEST,'pieces':r},indent=2)+'\n')
if __name__=='__main__':main()
