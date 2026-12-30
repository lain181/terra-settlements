"""Reproduce curated residential adaptations from sources; no world/entity/block-entity NBT is packaged."""
from __future__ import annotations
from pathlib import Path
from collections import Counter
import argparse,zipfile,hashlib,gzip,json,sys,tempfile
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools'))
from mca_reader import NBT,block
ASSETS=ROOT/'src/main/resources/assets/terra_settlements/blueprints'
DIRS=('north','east','south','west')
SKIP={'air','cave_air','void_air','structure_void','water','lava','fire','soul_fire','short_grass','grass','tall_grass','fern','large_fern','short_dry_grass','tall_dry_grass','leaf_litter','hanging_roots','vines','vine','sugar_cane','glow_lichen','grass_block','dirt','coarse_dirt','rooted_dirt','podzol','moss_block','sand','dirt_path','gravel','stone','tuff','granite','andesite','diorite','tall_seagrass','seagrass','bush','dry_bush','leaf_litter','dead_bush','lilac','poppy','dandelion','rose_bush','lily_of_the_valley','azure_bluet','oxeye_daisy','peony','pink_petals','wildflowers','moss_carpet','structure_block','barrier','light','command_block','jigsaw','spawner','tnt','nether_portal','end_portal'}
POLICY='No entities, block-entity data, inventories, commands, sign text, dropped items or loot tables copied.'
SRC1='MIT: Fantasy Town! v1 by rombik (rombik1970) and credited contributors olladii, DionisLis, SinusKukruza. See META-INF/licenses/Fantasy-Town.txt.'
SRC2='MIT: Trek B0.6.2.1 by hotsuop and Hugger; cropped/adapted from the cottage on cottage_island. See META-INF/licenses/Trek.txt.'
SRC3='MIT: Medieval Port City 3.0.21, ForgiaDeiBuilder / Millenniar / sandto55. See META-INF/licenses/Medieval-Port-City.txt.'
SOURCES={'fantasy':('sha256','6f6a863516b361a8da6adc65b9a7ba86bfbeb891c67e76ecf4ce11e3e9109541'),
 'trek':('sha512','b26d81168e2d2dcee46bf7662a37515732e3c09be74a0dfcc87ea3c7e3690d56ae3221081019453e83ceb9599f9878d53b0956da72fbe61b798b75f304adfa16'),
 'port':('sha256','fa7127b8c1a92ef5d1adbca1f3d166a1674e429696e8f5ab2f96059e967824eb')}
def state(n,**p):return {'Name':'minecraft:'+n,**({'Properties':dict(sorted(p.items()))} if p else {})}
def jsonstr(s):return json.dumps(s,sort_keys=True,separators=(',',':'))
class House:
 def __init__(self,id,source,origin,rot,size,roles,fam,context,door):
  self.id=id; self.source=source;self.origin=origin;self.rot=rot;self.size=size;self.roles=roles;self.fam=fam;self.context=context;self.door=door
  self.cells={};self.raw={};self.adapt=Counter();self.drops=Counter();self.visited=0;self.proof={}
 def tr(self,pos):
  x,y,z=[a-b for a,b in zip(pos,self.origin)]
  for _ in range(self.rot):x,z=-z,x
  return x,y,z
 def capture(self,pos,n,p,keep_earth=False):
  self.visited+=1;n=n.split(':')[-1]
  if n in SKIP and not (keep_earth and n in ('stone','andesite','tuff','granite','cobblestone','podzol','moss_block','dirt','grass_block','dirt_path','coarse_dirt','gravel')) or n.endswith(('_leaves','sign','banner')):self.drops[n]+=1;return
  # The source supplies state only. Explicit safe migrations to 26.3 plus no occupied beds or powered switches.
  if n=='chain':n='iron_chain'
  if n=='grass':n='short_grass'
  if n in ('tripwire','tripwire_hook','observer','repeater','comparator','redstone_wire','dispenser','suspicious_gravel','suspicious_sand','piston','sticky_piston'):self.drops[n]+=1;return
  if n.endswith('shulker_box'):n='barrel';p={'facing':'up','open':'false'}
  p=dict(p);d=lambda s:DIRS[(DIRS.index(s)+self.rot)%4] if s in DIRS else s;p={d(k):d(str(v)) for k,v in p.items()}
  if p.get('axis') in ('x','z') and self.rot%2:p['axis']={'x':'z','z':'x'}[p['axis']]
  if 'rotation' in p:p['rotation']=str((int(p['rotation'])+4*self.rot)%16)
  for k in ('occupied','powered','waterlogged'):
   if k in p:p[k]='false'
  local=self.tr(pos); s=state(n,**p);self.cells[local]=s;self.raw[local]=s
 def change(self,reason,pos,n=None,**p):
  if n:
   s=state(n,**p)
   if self.cells.get(pos)==s:return
   self.cells[pos]=s
  elif self.cells.pop(pos,None) is None:return
  self.adapt[reason]+=1
 def world(self,reason,pos,n=None,**p):self.change(reason,self.tr(pos),n,**p)
 def pave(self,pos,n):self.change('support',pos,n)
 def body(self,pos):
  x,y,z=pos
  return all((x,y+i,z) not in self.cells for i in [0,1]) and (x,y-1,z) in self.cells
 def write(self,out):
  w,d=self.size; maxY=max(y for x,y,z in self.cells); minmax=lambda i:[min(v[i] for v in self.cells),max(v[i] for v in self.cells)]
  assert all(abs(x)<=w//2+2 and -3<=z<=d+1 and -3<=y<50 for x,y,z in self.cells),(self.id,[minmax(i) for i in range(3)])
  assert self.cells[self.tr(self.door)]['Name'].endswith('_door') and self.body(self.spawn),(self.id,self.tr(self.door),self.spawn)
  pal=[];idx={};rows=[]
  for pos,val in sorted(self.cells.items(),key=lambda item:(item[0][1],item[0][2],item[0][0])):
   k=jsonstr(val)
   if k not in idx:idx[k]=len(pal);pal.append(val)
   rows.extend((*pos,idx[k]))
  mask=sorted((x,z) for x,y,z in self.cells if y==0)
  obj={'id':self.id,'source':self.source,'roles':self.roles,'families':self.fam,'contexts':self.context,'w':w,'d':d,'height':maxY+1,'spawn':list(self.spawn),'floor_mask':[list(v) for v in mask],'palette':pal,'blocks':rows};file=out/(self.id+'.json')
  file.write_text(json.dumps(obj,separators=(',',':'))+'\n')
  sha=hashlib.sha256(file.read_bytes()).hexdigest()
  self.proof.update(id=self.id,authored_states_retained=sum(self.raw.get(p)==v for p,v in self.cells.items()),selected_source_nonair=len(self.raw),final_occupied=len(self.cells),manual_adaptations=dict(self.adapt),final_SHA256=sha,exact_bounds_xyz=[minmax(i) for i in range(3)],manifest_whd=[w,maxY+1,d],door=self.tr(self.door),upper_door=getattr(self,'upper',None),spawn=self.spawn,grounded_mask_cells=len(mask),bed_heads=sum(1 for v in self.cells.values() if v['Name'].endswith('_bed') and v.get('Properties',{}).get('part')=='head'))
  return self.proof
def rect(x,z,a,b,c,d):return a<=x<=c and b<=z<=d

def fantasy(reg):
 o=(1497,62,1380);h=House('v25_rombik_dyers_lodging',SRC1,o,0,(19,17),[13,26],['VALLEY','COAST','BIRCH','ATLANTIC'],['town','city'],(1493,63,1383))
 # Two crossing volumes, not a crop of the surround. Exclude the two mature canopies belonging to the bank behind.
 def in_lot(x,z):return rect(x,z,1489,1381,1497,1395) or rect(x,z,1495,1385,1506,1393)
 for y in range(62,82):
  for z in range(1381,1396):
   for x in range(1489,1507):
    if not in_lot(x,z):continue
    n,p=block(reg,x,y,z);n=n.split(':')[-1]
    wall=rect(x,z,1490,1383,1496,1393) or rect(x,z,1496,1386,1505,1392)
    if n=='dark_oak_log' or n=='oak_log' or n=='oak_wood':continue
    if y==62 and not wall:continue
    if not wall and n in ('stone','andesite','tuff','granite','podzol','moss_block','dirt','grass_block','dirt_path','rooted_dirt','gravel','coarse_dirt','single_dry_grass'):continue
    if y==62 and n in ('dirt','grass_block','podzol','dirt_path','gravel','coarse_dirt','rooted_dirt','stone','andesite','granite','tuff'):continue
    h.capture((x,y,z),n,p,keep_earth=wall and y!=62)
 # Keep source floor originally buried at bank level; complete only underside of actual L-shaped walls, not the lot rectangle.
 for z in range(1383,1394):
  for x in range(1490,1506):
   if (rect(x,z,1490,1383,1496,1393) or rect(x,z,1496,1386,1505,1392)) and h.tr((x,62,z)) not in h.cells:h.world('exposed footing',(x,62,z),'stone_bricks')
 for x in range(-5,2):
  for z in range(-2,3):
   if z<0 and x<-2:continue
   if z>0 and x>-3:continue
   if (x,0,z) not in h.cells:h.change('dogleg from lane to door',(x,0,z),'andesite' if z<1 else 'cobblestone')
 # Street-side workroom: a native, reachable loom shares the same shop counter as the original dye cauldron and smoker.
 h.change('dyer working loom',(5,1,11),'loom',facing='north');h.change('dyer bath',(3,1,11),'water_cauldron',level='2')
 # Remove loose woodland objects entirely outside the two roof perimeters.
 h.spawn=(-3,1,6);h.proof.update(source_file_id=8288858,source_rects_xz=[[1489,1381,1497,1395],[1495,1385,1506,1393]],floor_y=62,top_y=81)
 return h

def tide(zfile):
 name='data/trek/structure/overworld/rare/cottage_island.nbt';blob=zfile.read(name);j=NBT(gzip.decompress(blob)).root();o=(39,6,34)
 h=House('v25_trek_tidewatch',SRC2,o,3,(19,17),[13,29],['ALPINE','HIGHLAND','ATLANTIC','COAST','TAIGA'],['village','town','edge'],(32,7,34))
 for b in j['blocks']:
  x,y,z=b['pos'];p=j['palette'][b['state']];n=p['Name'].split(':')[-1];ps=p.get('Properties',{})
  # Preserve only the genuine L-shaped cottage + tower, not its floating island / trees / seabed.
  if y<6 or not (rect(x,z,25,26,38,33) or rect(x,z,25,32,34,38)):continue
  if n=='jigsaw':
   val=b.get('nbt',{}).get('final_state','minecraft:air'); assert '[' not in val,val
   n=val.split(':')[-1];ps={}
  inside=rect(x,z,28,28,36,32) or rect(x,z,28,32,32,36)
  # Texture from the original stone ground-floor walls is masonry even if built from the same material as the island.
  if y==6 and not inside:continue
  if y<=9 and not inside and n in ('cobblestone','mossy_cobblestone','cobblestone_slab','cobblestone_stairs','andesite_slab','mossy_cobblestone_slab','andesite_stairs','grass','grass_block','gravel','dirt_path','grass_block','dirt','coarse_dirt','granite','andesite','stone','moss_block','podzol'):continue
  h.capture((x,y,z),n,ps,keep_earth=y<=9 and inside)
 # Expose an inhabited plinth after removal of the author's sea-stack; do not generate a square stone base.
 for x in range(28,37):
  for z in range(28,37):
   if not (rect(x,z,28,28,36,32) or rect(x,z,28,32,32,36)):continue
   pos=h.tr((x,6,z))
   if pos not in h.cells:h.change('cellar foundation',pos,'cobblestone')
 # Reconnect the original ground-floor door to the street via the return along the corner, then bridge to the west *landing*.
 # Original west door opens onto a balcony; no special terrain cut or window is needed for either route.
 for u in (-1,0,1):
  for v in range(-2,8):
   if (u,0,v) not in h.cells:h.pave((u,0,v),'cobblestone' if (u+v)%5 else 'andesite')
 # New stair is outside the original deep eaves. Bolting it flush to the wall would put heads
 # through the carved brackets; instead cross the rear garden by a short timber landing.
 for i in range(4):
  for u in (5,6):
   v=9+i
   for y in range(0,i+1):h.change('support to stair',(u,y,v),'mossy_cobblestone' if (v+y)%5==0 else 'cobblestone')
   h.change('four upper landing risers',(u,i+1,v),'spruce_stairs',facing='south',half='bottom',shape='straight',waterlogged='false')
 for u in range(0,7):
  for v in (13,14):
   if v==13 and u<5 and u!=0:continue
   h.change('landing walk',(u,4,v),'spruce_planks')
   if (u in (0,3,6) and v==14):
    for y in range(4):h.change('landing posts',(u,y,v),'stripped_spruce_log',axis='y')
   for y in (5,6):h.change('landing headroom',(u,y,v))
 for u in range(3,7):
  for v in (6,7,8):
   if (u,0,v) not in h.cells:h.pave((u,0,v),'andesite')
 for v in (12,13,14):h.change('connection to original upper door',(0,4,v),'spruce_planks')
 # Handrail is on the outside of the landing, not through the original upper door.
 for u in range(1,7):h.change('upper-landing rail',(u,5,14),'spruce_fence',east=str(u<6).lower(),west=str(u>1).lower(),north='false',south='false',waterlogged='false')
 # The walk runs one block inside that rail. The only interruption to the authentic balcony rail
 # is the new single gate; keep the two original gallery brackets on either side.
 for u in range(7):
  h.change('outer gallery walk',(u,4,13),'spruce_planks')
  for y in (5,6):h.change('gallery aisle',(u,y,13))
 h.spawn=(0,1,8);h.upper=h.tr((28,11,34))
 h.proof.update(source_file_entry=name,source_nbt_sha256=hashlib.sha256(blob).hexdigest(),source_full_dimensions=j['size'],selected_bounds_note='L-shaped tower/cottage; no island fill',additional_upper_access='back landing served by a side staircase, terrain-independent')
 return h

def port(reg):
 o=(-346,67,-21);h=House('v25_port_loom_court',SRC3,o,2,(17,17),[13,26,14],['COAST','ATLANTIC','VALLEY','BIRCH'],['town','city'],(-349,68,-31))
 # Upper waterfront craftsmen's row. The outside edge follows the attached roofs east of a shared west wall.
 def parcel(x,z):
  return (rect(x,z,-351,-37,-340,-30) or rect(x,z,-347,-30,-339,-22) or rect(x,z,-346,-22,-340,-20))
 for y in range(67,83):
  for z in range(-38,-19):
   for x in range(-353,-338):
    if not parcel(x,z):continue
    n,p=block(reg,x,y,z);n=n.split(':')[-1]
    wall=rect(x,z,-350,-36,-341,-31) or rect(x,z,-346,-31,-340,-23)
    if n=='jungle_log' or n in ('lava','water','grass_block','dirt','coarse_dirt'):continue
    if y<=70 and not wall and n in ('stone_bricks','cobblestone','mossy_stone_bricks','mossy_cobblestone','stone_brick_slab','stone_slab','stone_brick_stairs','andesite_slab','stone','andesite','diorite','granite','gravel','dirt_path'):continue
    if y<71 and z>-29 and (-347<=x<=-339) and n in ('stone','gravel','dirt','andesite','diorite','granite','sand'):continue
    h.capture((x,y,z),n,p,keep_earth=wall and y>=68 and z<=-30)
 # Expose only the originally buried lower dwellings; retain upper storey and their entrance landing.
 for x in range(-350,-340):
  for z in range(-36,-30):
   pos=h.tr((x,67,z))
   if pos not in h.cells:h.world('exposed footing',(x,67,z),'cobblestone' if x in (-350,-341) or z in (-36,-31) else 'jungle_planks')
 for x in range(-350,-347):
  for z in range(-30,-19):
   h.world('oyster lane, original lower-street grade',(x,67,z),'stone_bricks' if (x+z)%6==0 else 'gravel')
 for z in range(-30,-26):
  for x in range(-347,-344):
   h.world('door access landing',(x,67,z),'andesite')
 # The source south wing is cut INTO the city's steep bank. Turning that closed bank face into
 # a structured, independently entered dye kitchen keeps the upper bedroom at its original level.
 # It is rooms and posts below, not a 3-block retaining prism (nor the original void when moved).
 for u in range(-6,1):
  for v in range(1,10):
   if (u in (-6,0) and v<=2):continue  # clipped front corners and chamfered approach
   h.change('dyehouse floor',(u,0,v),'mud_bricks' if u in (-6,0) or v in (1,9) else 'dark_oak_planks')
   if (u in (-6,0) or v==1 or (v==2 and u in (-5,-1))):
    for y in range(1,4):
     post=(u in (-5,-1) and v in (1,2,9)) or u in (-6,0) and v in (3,7,9)
     if post:h.change('arcade and window posts',(u,y,v),'stripped_dark_oak_log',axis='y')
     elif v==1 or u==-6 or v>=7:
      if y==2 and v in (4,5,8) and u==-6:h.change('recessed service window',(u,y,v),'glass_pane',east='false',west='false',north='true',south='true',waterlogged='false')
      else:h.change('dye kitchen walls',(u,y,v),('granite' if (u+2*v+y)%7==0 else 'bricks') if y==1 else ('terracotta' if y==2 else 'dark_oak_planks'))
     elif u==0 and y==3:h.change('covered passage beam',(u,y,v),'stripped_dark_oak_log',axis='z')
     elif u==0 and y in (1,2):h.change('arcade opening',(u,y,v))
   elif v<=7:
    for y in (1,2):
     h.change('dye kitchen standing room',(u,y,v))
 # Front door under a real upper balcony; modest rail and two posts, no suspended stone at the end of the plot.
 for y,half in ((1,'lower'),(2,'upper')):
  h.change('public shop entrance',(-3,y,1),'dark_oak_door',facing='north',half=half,hinge='right',open='false',powered='false')
 for u in (-4,-3,-2):
  for v in (-1,0):
   h.change('gallery', (u,3,v),'dark_oak_planks')
   if v==-1:h.change('gallery rail',(u,4,v),'dark_oak_fence',east=str(u!=-2).lower(),west=str(u!=-4).lower(),north='false',south='false',waterlogged='false')
 for u in (-4,-2):
  for y in range(3):h.change('gallery timber feet',(u,y,-1),'stripped_dark_oak_log',axis='y')
 # Real winding circulation: three stair treads descend from the elevated original storey.
 for j in range(3):
  v=8-j;u=-4
  for y in range(1,j+1):h.change('under-stair storage carcass',(u,y,v),'dark_oak_planks')
  h.change('internal stair',(u,j+1,v),'dark_oak_stairs',facing='north',half='bottom',shape='straight',waterlogged='false')
  for y in range(j+2,j+4):h.change('stair headroom',(u,y,v))
 for v in (4,5):
  h.change('top stair landing',(-4,3,v),'dark_oak_planks')
  for y in (4,5):h.change('stair headroom',(-4,y,v))
 # Equipment is actually usable off a clear central aisle; no objects stacked in front of doors.
 for u,v,n in [(-5,4,'loom'),(-5,5,'loom'),(-5,6,'barrel'),(-2,3,'cauldron'),(-5,3,'barrel')]:
  h.change('working dyeroom',(u,1,v),n)
 for u,v in [(0,0),(1,0),(2,0),(3,0),(1,1),(2,1),(3,1),(-3,0),(-3,-1),(0,-1),(0,-2)]:
  if (u,0,v) not in h.cells:h.pave((u,0,v),'andesite')
 # Do not keep the strip of the upper street's unrelated floating paving outside this parcel.
 for u,y,v in list(h.cells):
  if u<=-6 and v<=5 and y<=3 and not (u==-6 and v>=3):h.change('exclude neighboring slipway',(u,y,v))
 # A sandstone stair reaches the old upper street directly from the court as in the source city.
 # At its head a timber gallery goes ACROSS the new shop door; the player passes below it at street level.
 for i in range(3):
  v=3-i; u=1
  for y in range(i+1):h.change('courtyard stair support',(u,y,v),'granite' if i==2 else 'bricks')
  h.change('upper street steps',(u,i+1,v),'polished_granite_stairs',facing='north',half='bottom',shape='straight',waterlogged='false')
  for y in range(i+2,i+4):h.change('headroom above courtyard stair',(u,y,v))
 for u in range(-3,2):
  h.change('front gallery deck',(u,3,0),'dark_oak_planks')
  for y in (4,5):h.change('upper door turn',(u,y,0))
 for x in (-1,0,1):h.change('row doorstep',(x,0,4),'gravel')
 h.spawn=(2,1,12);h.proof.update(source_file_id=6117736,source_rects_xz=[[-351,-37,-340,-30],[-347,-30,-339,-22],[-346,-22,-340,-20]],floor_y=67,top_y=82)
 return h

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fantasy',type=Path,required=True);ap.add_argument('--trek',type=Path,required=True);ap.add_argument('--port',type=Path,required=True);ap.add_argument('--output',type=Path,default=ASSETS);ap.add_argument('--record',type=Path,default=Path(__file__).with_name('residence-provenance.json'))
 a=ap.parse_args();a.output.mkdir(exist_ok=True,parents=True);meta=[];sources={}
 for tag,path in [('fantasy',a.fantasy),('trek',a.trek),('port',a.port)]:
  if not path:continue
  alg,expected=SOURCES[tag]
  with open(path,'rb') as f:actual=hashlib.file_digest(f,alg).hexdigest()
  if actual!=expected:raise ValueError(f'not the verified {tag} archive')
  sources[tag]={alg:actual}
  with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as t:
   if tag=='fantasy':
    for name in z.namelist():
     if '/overworld/region/' in name and Path(name).name in ('r.2.2.mca','r.3.2.mca'):(Path(t)/Path(name).name).write_bytes(z.read(name))
    h=fantasy(t)
   elif tag=='trek':h=tide(z)
   elif tag=='port':
    name='Port Medieval City/region/r.-1.-1.mca';(Path(t)/Path(name).name).write_bytes(z.read(name));h=port(t)
   else:continue
   meta.append(h.write(a.output))
 a.record.write_text(json.dumps({'sources':sources,'policy':POLICY,'models':meta},indent=2)+'\n')
if __name__=='__main__':main()
