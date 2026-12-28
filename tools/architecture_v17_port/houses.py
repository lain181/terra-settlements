"""Lossless block-state crop of ForgiaDeiBuilder / Millenniar's waterfront row.
Only manually bounded architecture and public redistribution metadata are saved.
"""
import argparse,json,hashlib,sys,tempfile,zipfile,shutil
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; ASSET=ROOT/'src/main/resources/assets/terra_settlements/blueprints'
sys.path.insert(0,str(ROOT/'tools'))
import mca_reader as mc
SHA='fa7127b8c1a92ef5d1adbca1f3d166a1674e429696e8f5ab2f96059e967824eb'
DIR=('north','east','south','west')
# Quay front follows its source shoreline; a rectangular clipboard would include
# adjacent city roofs behind this stepped parade. Each line is inclusive.
BANDS=[(-32,-31,-371,-360),(-30,-28,-371,-360),(-27,-26,-372,-360),(-25,-24,-373,-362),(-23,-23,-373,-362),(-22,-22,-374,-362),(-21,-20,-375,-363),(-19,-18,-376,-363),(-17,-15,-377,-363),(-14,-14,-377,-363),(-13,-12,-377,-366),(-11,-10,-377,-366),(-9,-8,-377,-369),(-7,-7,-377,-370)]
def turn(s,q):return DIR[(DIR.index(s)+q)%4] if s in DIR else s
def rotate(raw,q):
 def val(k,v):
  if k=='axis' and q%2:return {'x':'z','z':'x','y':'y'}[v]
  if k=='rotation':return str((int(v)+4*q)%16)
  if k=='occupied' or k=='waterlogged':return 'false'
  return turn(v,q)
 return {turn(k,q):val(k,v) for k,v in raw.items()}
def crop(reg):
 out={};removed=Counter()
 for z0,z1,x0,x1 in BANDS:
  for z in range(z0,z1+1):
   for x in range(x0,x1+1):
    for y in range(62,78):
     n,p=mc.block(reg,x,y,z);n=n.split(':')[1]
     if n in {'air','cave_air','sand','sandstone','dirt','coarse_dirt','gravel','dirt_path','stone','andesite','diorite','granite','water','short_grass','grass_block','seagrass','tall_seagrass','water_cauldron','torchflower_crop'}:continue
     if n.endswith('_leaves') or n in {'tall_grass','grass','sugar_cane','kelp','large_fern'}:continue
     # Truncate neither the rooms nor their contents. No entity/block-entity
     # data (inventories, signs, scripts or player contents) are exported.
     out[(x,y,z)]=(n,p)
 return out
def normal(src,ox=-374,oy=62,oz=-16,q=1):
 t={}
 for (x,y,z),(n,p) in src.items():
  X,Z=x-ox,z-oz
  for _ in range(q):X,Z=-Z,X
  t[X,y-oy,Z]=(('iron_chain' if n=='chain' else n),rotate(p,q))
 return t
def adapted(data):
 # Keep the actual connected waterfront block; remove the far roof's cantilever and
 # road rubble formally rather than filling gaps in the roof with invented blocks.
 data=dict(data)
 for p,(n,ps) in list(data.items()):
  x,y,z=p
  if n=='cobblestone' and (y>0 or z<0):del data[p]
  elif n in ('piston_head','piston','redstone_block','redstone_torch','comparator','petrified_oak_slab'):
   # Preserve the shape/colour of old furniture and slab states, not redstone puzzles.
   if n=='petrified_oak_slab':data[p]=('oak_slab',ps)
   elif n in ('piston','redstone_block'):data[p]=('spruce_planks',{})
   else:del data[p]
  elif n=='sea_pickle' and not ps.get('waterlogged')=='true':del data[p]
  elif n=='lime_bed' and (y==0 or (y in (2,3) and x in (5,10))):
   del data[p] # inactive middle bunks cannot survive an unsupported extraction
 todo=set(data);groups=[]
 while todo:
  s=[todo.pop()];b=[]
  while s:
   x,y,z=s.pop();b.append((x,y,z))
   for n in ((x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)):
    if n in todo:todo.remove(n);s.append(n)
  groups.append(b)
 main=set(max(groups,key=len));data={p:v for p,v in data.items() if p in main}
 def put(x,y,z,n,**props):data[x,y,z]=(n,props)
 def post(x,z,h):
  put(x,0,z,'cobbled_deepslate')
  for y in range(1,h):put(x,y,z,'stripped_spruce_log',axis='y')
 # A continuous quay replaces the high earthen bank in the source city; it serves 
 # *all* four true raised landing doors, and steps down at the double-door end.
 def band(x):
  if x<=-3:return 8,10,3
  if x<=4:return 8 if x==-2 else 9,12,3
  if x<=8:return 10,13,3
  if x<=10:return 11,14,3
  return 12,15,2
 fence=(dict(waterlogged='false',north='false',south='false',west='false',east='false'))
 for x in range(-6,15):
  za,zb,h=band(x)
  for z in range(za,zb+1):
   if (x,h,z) not in data:put(x,h,z,'spruce_planks')
  if x in (-6,-3,0,4,8,10,11,14):post(x,zb,h)
  put(x,h+1,zb,'spruce_fence',**fence)
 # Seams between the offset landings are passable; steps at the right descend one.
 for z in (12,13,14):
  put(11,3,z,'spruce_stairs',half='bottom',facing='west',shape='straight',waterlogged='false')
 for x in (-9,-8,-7):
  h=x+10
  for z in (8,9):
   for j in range(1,h):put(x,j,z,'spruce_planks')
   put(x,0,z,'cobbled_deepslate')
   put(x,h,z,'spruce_stairs',facing='east',half='bottom',shape='straight',waterlogged='false')
 for x,z,h in ((-6,10,3),(4,12,3),(14,15,2)):
  put(x,h+1,z,'stripped_spruce_log',axis='y')
  put(x,h+2,z,'spruce_slab',type='bottom',waterlogged='false')
 # Back deck cargo remains small; make room for a person beside each original door.
 for x,z in ((-5,10),(8,12)):put(x,4,z,'barrel',facing='up',open='false')
 for (x,y,z),(n,ps) in list(data.items()):
  if n!='spruce_fence' or y not in (3,4) or z<9:continue
  for k,dx,dz in [('north',0,-1),('south',0,1),('east',1,0),('west',-1,0)]:
   if (x+dx,y,z+dz) in data and data[x+dx,y,z+dz][0] in ('spruce_fence','stripped_spruce_log','barrel'):ps[k]='true'
 for x,z in ((3,2),(6,3),(9,5)):
  put(x,1,z,'deepslate_bricks')
  n,props=data.get((x,2,z),('air',{}))
  if 'glass' not in n:put(x,2,z,'glass')
 # Restore the floor within enclosed street-level rooms (a few source lower piers
 # were natural stone). Do not grade a rectangle across the curved frontage.
 from collections import deque
 walls={(x,z) for (x,y,z),(n,pr) in data.items() if y==1 and not (n.endswith('_bed') or n.endswith('_carpet'))}
 seen=set();q=deque([(-12,-5)])
 while q:
  x,z=q.popleft()
  if (x,z) in seen or (x,z) in walls or not (-12<=x<=17 and -5<=z<=16):continue
  seen.add((x,z));q.extend([(x+1,z),(x-1,z),(x,z+1),(x,z-1)])
 for x in range(-9,15):
  for z in range(-2,14):
   if (x,z) not in seen and (x,0,z) not in data:put(x,0,z,'spruce_planks')
 # Point supports below native ground-level corner posts; these hold the sides and floor.
 for (x,y,z),(n,ps) in list(data.items()):
  if y==1 and n in ('oak_wood','deepslate_bricks','cracked_deepslate_bricks','smooth_basalt') and (x,0,z) not in data:
   put(x,0,z,'cobbled_deepslate')
 # Inside the largely preserved row, a door in the old party wall connects the
 # workroom and original adjoining bunk room after separating it from its city.
 # Keep a complete reachable bed and loom at grade, not just a plausible facade.
 for y in (1,2):data.pop((-2,y,2),None)
 for z in (2,3):
  put(-4,0,z,'spruce_planks')
  put(-4,1,z,'lime_bed',facing='south',part='foot' if z==2 else 'head',occupied='false')
  data.pop((-4,2,z),None)
 put(-3,0,1,'spruce_planks');put(-3,1,1,'loom',facing='south')
 for z in (0,1):
  if data.get((-5,4,z),('',None))[0]=='lime_bed':del data[-5,4,z]
 return data
def export(data,slug,src,roles,fams,origin):
 floor={(x,z) for x,y,z in data if y==0}
 for x in range(-1,2):
  for z in (-2,-1):
   if (x,0,z) not in data:data[x,0,z]=('cobblestone',{})
   floor.add((x,z))
 for z in (-3,-2,-1):
  for y in (1,2):data.pop((0,y,z),None)
 p=[];idx={};rows=[]
 for (x,y,z),(n,ps) in sorted(data.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):
  if not (-3<=z):raise ValueError((x,y,z,n))
  k=(n,tuple(sorted(ps.items())))
  if k not in idx:idx[k]=len(p);p.append(dict(Name='minecraft:'+n,**(dict(Properties=ps) if ps else {})))
  rows.extend([x,y,z,idx[k]])
 spawn=next(([x,1,z] for z in range(1,8) for x in (0,-1,1,-2,2) if (x,0,z) in data and (x,1,z) not in data and (x,2,z) not in data),None)
 assert spawn
 j=dict(id=slug,source=src,roles=roles,families=fams,contexts=['town','city'],w=2*max(abs(x) for x,y,z in data)+1,d=max(z for x,y,z in data)+1,height=1+max(y for x,y,z in data),spawn=spawn,floor_mask=[list(x) for x in sorted(floor)],palette=p,blocks=rows)
 path=ASSET/(slug+'.json');path.write_text(json.dumps(j,separators=(',',':'))+'\n')
 print(slug,len(rows)//4,j['w'],j['d'],j['height'],spawn)
 return j
def load(upstream):
 assert hashlib.file_digest(open(upstream,'rb'),'sha256').hexdigest()==SHA
 t=tempfile.TemporaryDirectory();name='r.-1.-1.mca'
 with zipfile.ZipFile(upstream) as ar,ar.open('Port Medieval City/region/'+name) as a,open(Path(t.name)/name,'wb') as b:shutil.copyfileobj(a,b)
 return t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('map');a=p.parse_args()
 t=load(a.map);src=crop(t.name);data=adapted(normal(src))
 from collections import Counter
 print(Counter(n for n,ps in data.values()).most_common())
 export(data,'v17_mpc_sailmakers_row','MIT: Medieval Port City 3.0.21, ForgiaDeiBuilder / Millenniar / sandto55; licensed and adapted by Terra Settlements, META-INF/licenses/Medieval-Port-City.txt.',[13,14],['COAST','ATLANTIC'],(-374,62,-16))
