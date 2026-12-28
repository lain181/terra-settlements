"""Reproduce the block-only artisan cuts from rombik's Fantasy Town v1 archive.
Run: python tools/licensed_fantasy/import.py PATH_TO_SOURCE_ZIP
Nothing from player data, entities, block entities, loot or commands is imported.
"""
from pathlib import Path
import argparse, sys, json, zipfile, shutil, tempfile, hashlib, collections
ROOT=Path(__file__).resolve().parents[2]; ASSET=ROOT/'src/main/resources/assets/terra_settlements/blueprints';sys.path.insert(0,str(ROOT/'tools'))
import mca_reader as mc
SHA='6f6a863516b361a8da6adc65b9a7ba86bfbeb891c67e76ecf4ce11e3e9109541'
# rectangles (x0,z0,x1,z1), actual floor, source approach, quarter turns, maximum elevation
MODELS={
 'posting_inn':([15],[(1494,1415,1509,1429)],63,(1501,1417),0,88),
 'forge_court':([16],[(1550,1360,1568,1373),(1556,1372,1565,1384)],65,(1552,1367),1,86),
 'cloth_exchange':([26,14],[(1540,1311,1551,1323),(1550,1313,1558,1321),(1536,1320,1557,1332),(1539,1330,1553,1341)],66,(1539,1326),1,90),
 'bell_chapel':([23],[(1567,1230,1590,1244),(1566,1234,1570,1240)],67,(1567,1237),1,106),
}
DIR=['north','east','south','west']
NAT={'air','cave_air','void_air','dirt','coarse_dirt','rooted_dirt','grass_block','gravel','dirt_path','stone','tuff','granite','grass','tall_grass','short_grass','snow','water','clay','lily_pad','dandelion','poppy','rose_bush','peony','lilac','bush','sugar_cane','moss_carpet','tall_dry_grass','fern','large_fern','short_dry_grass','moss_block','leaf_litter','hanging_roots','brown_mushroom','red_mushroom','lily_of_the_valley','azure_bluet','oxeye_daisy','cornflower','orange_tulip','blue_orchid','allium','vine'}
EXCLUDE={'barrier','light','command_block','chain_command_block','repeating_command_block','jigsaw','structure_void','structure_block','bedrock','tnt','nether_portal','fire','soul_fire','trial_spawner','spawner','redstone_wire','tripwire','tripwire_hook','observer','repeater','comparator','piston','sticky_piston','sculk_shrieker'}
def rotate(k,q):
 def turn(s):return DIR[(DIR.index(s)+q)%4] if s in DIR else s
 p={turn(a):turn(str(b)) for a,b in k.items()}
 if p.get('axis') in ('x','z') and q%2:p['axis']={'x':'z','z':'x'}[p['axis']]
 if 'rotation' in p:p['rotation']=str((int(p['rotation'])+q*4)%16)
 if 'occupied' in p:p['occupied']='false'
 if 'powered' in p:p['powered']='false'
 if 'waterlogged' in p:p['waterlogged']='false'
 return p
def run(read):
 metadata=[]
 for suffix,(roles,rects,floor,(ox,oz),q,top) in MODELS.items():
  ID='v17_fantasy_'+suffix; coordinates=sorted({(x,z) for xl,zl,xr,zr in rects for x in range(xl,xr+1) for z in range(zl,zr+1)})
  def xy(x,z):
   u,v=x-ox,z-oz
   for _ in range(q):u,v=-v,u
   return u,v
  blocks={};raws={};strip=collections.Counter();added=collections.Counter()
  def put(pos,name,**props):blocks[pos]={'Name':'minecraft:'+name,**({'Properties':props} if props else {})}
  def srcpos(x,y,z):
   u,v=xy(x,z);return u,y-floor,v
  for x,z in coordinates:
   for y in range(floor,top+1):
    raw,p=read(x,y,z);n=raw.split(':')[-1];pos=srcpos(x,y,z)
    if n in NAT or n in EXCLUDE or n.endswith(('_leaves','_sapling','_tulip','_fungus','_roots')):continue
    if n in {'oak_log','birch_log','dark_oak_log'}:continue # tall natural trunks outside the architecture
    # The source inn adjoins a hillside; separations follow the built walls, not the area's geological volume.
    if suffix=='posting_inn' and ((x<1495 or x>1508) and y<67 or (x in range(1500,1504) and z in range(1415,1418) and y<65)):continue
    if suffix=='forge_court' and ((z>=1373 and not 1558<=x<=1564 and y<=66) or (n=='andesite' and y>67)):continue
    if suffix=='cloth_exchange' and n in ('dark_oak_fence','oak_fence') and y>85:continue
    if n=='lava': n='magma_block';p={}
    if n=='bamboo':continue
    if n=='fire':continue
    if n.endswith('_hanging_sign') or n.endswith('_sign'):
     # Source lettering is never imported. A blank sign is not architectural; leave only signed façades if authored in this mod.
     continue
    pp=rotate(p,q)
    if n.endswith('campfire'):pp['lit']='false' # no fire spread or uncontrolled smoke in the occupied roof space
    put(pos,n,**pp);raws[pos]=blocks[pos]
  def pave(x,z,n='stone_bricks',h=0):
   u,v=xy(x,z);p=(u,h,v)
   if p not in blocks:put(p,n);added['foundation']+=1
  # The map stages foundations on variable-height ground: fit the transferred rooms to the thermal/terrain foundation.
  if suffix=='posting_inn':
   for x in range(1495,1509):
    for z in range(1416,1429):
     if z>=1420 or x not in range(1500,1504):pave(x,z,'spruce_planks' if 1495<x<1508 and 1416<z<1428 else 'stone_bricks')
   for x in (1500,1501,1502,1503):
    for z in range(1416,1421):pave(x,z,'andesite')
  elif suffix=='forge_court':
   for x in range(1552,1567):
    for z in range(1363,1372):pave(x,z,'spruce_planks' if 1552<x<1566 and 1363<z<1371 else 'stone_bricks')
   for x in range(1556,1565):
    for z in range(1372,1384):pave(x,z,'gravel')
  elif suffix=='bell_chapel':
   for x in range(1570,1590):
    for z in range(1231,1244):pave(x,z,'stone_bricks')
   for x in range(1566,1571):
    for z in range(1235,1240):pave(x,z,'polished_andesite')
  elif suffix=='cloth_exchange':
   for x0,z0,x1,z1 in [(1542,1313,1550,1322),(1550,1315,1555,1322),(1541,1322,1555,1330),(1542,1330,1551,1339)]:
    for x in range(x0,x1+1):
     for z in range(z0,z1+1):pave(x,z,'spruce_planks')
   for x in range(1539,1542):pave(x,1326,'stone_bricks')
  for v in range(-2,3):
   for u in (-1,0,1):
    if (u,0,v) not in blocks:put((u,0,v),'andesite');added['approach']+=1
    if u==0 and v<0:
     for h in (1,2):blocks.pop((0,h,v),None)
  # Decorative floor brushes/loose buttons stranded by terrain removal don't belong to the transferred parcel.
  support={ 'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
  def adjacent(p,d):return tuple(t+i for t,i in zip(p,d))
  for pos,val in list(blocks.items()):
   n=val['Name'].split(':')[-1];p=val.get('Properties',{});u,h,v=pos
   if n.endswith(('_carpet','_candle')) or n in {'lantern','soul_lantern','flower_pot','redstone','decorated_pot','candle','chain','iron_chain'} or n.startswith('potted_'):
    side=1 if p.get('hanging')=='true' else -1
    if h==0 and (u,h+side,v) not in blocks:blocks.pop(pos,None);continue
   if n.endswith('_button'):
    f=p.get('face','wall');dx,dz=support.get(p.get('facing','north'),(0,0));key=(u,h-1,v) if f=='floor' else (u,h+1,v) if f=='ceiling' else (u-dx,h,v-dz)
    if key not in blocks:blocks.pop(pos,None)
  def bed2(x,y,z,n='gray_bed',dir='east'):
   # add a modest clerk's berth in a clear existing upstairs room only; never cut an opening for it
   dx,dz=support[dir];points=[(x,y,z),(x+dx,y,z+dz)]
   if any(pos in blocks or (pos[0],y-1,pos[2]) not in blocks or (pos[0],y+1,pos[2]) in blocks for pos in points):return False
   for pos,part in zip(points,['foot','head']):put(pos,n,facing=dir,part=part,occupied='false')
   return True
  if suffix=='cloth_exchange' and not any(a['Name'].endswith('_bed') for a in blocks.values()):
   for u,h,v in sorted(blocks,key=lambda t:(abs(t[0])+abs(t[2]-8),-t[1],t[2])):
    if h in (4,5,6) and abs(u)<9 and 4<=v<=12 and bed2(u,h+1,v):break
  from refit import adapt
  adapt(suffix,blocks)
  spawn=None
  for v in range(1,12):
   for u in (0,-1,1,-2,2):
    if (u,0,v) in blocks and (u,1,v) not in blocks and (u,2,v) not in blocks:spawn=[u,1,v];break
   if spawn:break
  assert spawn and blocks
  if suffix=='forge_court':
   blocks={(x+5,y,z):s for (x,y,z),s in blocks.items()};raws={(x+5,y,z):s for (x,y,z),s in raws.items()};spawn[0]+=5
  pal=[];idx={}
  def i(st):
   k=json.dumps(st,sort_keys=True)
   if k not in idx:idx[k]=len(pal);pal.append(st)
   return idx[k]
  rows=[t for pos,vb in sorted(blocks.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])) for t in (*pos,i(vb))]
  floor_mask=sorted([[u,v] for u,h,v in blocks if h==0]);w=max(5,2*max(abs(u) for u,_,_ in blocks)+1);d=max(v for _,_,v in blocks)+1;height=max(h for _,h,_ in blocks)+1
  assert w<=35 and d<=38 and min(v for _,_,v in blocks)>=-3,(suffix,w,d,min(v for _,_,v in blocks))
  rec=dict(id=ID,source='MIT: Fantasy Town v1 by rombik (in-map credit: rombik1970); block-only adaptation, see META-INF/licenses/Fantasy-Town.txt.',roles=roles,families=['VALLEY','DARKWOOD','HIGHLAND','TAIGA','ATLANTIC'],contexts=['town','city'] if suffix in ('cloth_exchange','bell_chapel') else ['village','town','city'],w=w,d=d,height=height,spawn=spawn,floor_mask=floor_mask,palette=pal,blocks=rows)
  (ASSET/(ID+'.json')).write_text(json.dumps(rec,separators=(',',':'))+'\n')
  unchanged=sum(v==blocks.get(k) for k,v in raws.items());metadata.append(dict(id=ID,source_file=8288858,rectangles=rects,source_floor=floor,source_top=top,source_origin_xz=[ox,oz+5] if suffix=='forge_court' else [ox,oz],clockwise_quarter_turns=q,final_blocks=len(blocks),retained_source_states=unchanged,retained_source_positions=sum(k in blocks for k in raws),source_positions_before_fitting=len(raws),palette=len(pal),beds=sum(st['Name'].endswith('_bed') and st['Properties']['part']=='head' for st in blocks.values())))
  print(ID,w,d,height,len(blocks),'source',unchanged,spawn,metadata[-1]['beds'])
 (Path(__file__).resolve().parent/'cuts.json').write_text(json.dumps(metadata,indent=2)+'\n')
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source_archive',type=Path);source=ap.parse_args().source_archive
 with source.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA,'Unexpected world release'
 with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(source) as arc:
  regions={f'r.{x//512}.{z//512}.mca' for _,boxes,*_ in MODELS.values() for xl,zl,xr,zr in boxes for x in (xl,xr) for z in (zl,zr)}
  for p in arc.namelist():
   if 'dimensions/minecraft/overworld/region/' in p and p.split('/')[-1] in regions:
    with arc.open(p) as inp,(Path(td)/p.split('/')[-1]).open('wb') as out:shutil.copyfileobj(inp,out)
  run(lambda x,y,z:mc.block(td,x,y,z))
