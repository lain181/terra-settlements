"""Import the two small port artisans and the striped harbor market row from Medieval Port City; MIT. Reads block states only, never world/entity/block-entity data in the output."""
import argparse,json,pathlib
from slice import open_source,ROOT
args=argparse.ArgumentParser(description=__doc__);args.add_argument("upstream_zip",help="Upstream file 6117736, SHA-256 verified before reading"); state,_source_lifetime=open_source(args.parse_args().upstream_zip)
ASSETS=ROOT/'src/main/resources/assets/terra_settlements/blueprints'
HERE=pathlib.Path(__file__).resolve().parent
DIRECTIONS=('north','east','south','west')
def rotate(props,q):
 def turn(s):return DIRECTIONS[(DIRECTIONS.index(s)+q)%4] if s in DIRECTIONS else s
 out={turn(k):turn(v) for k,v in props.items()}
 if 'axis' in out and q%2:out['axis']={'x':'z','z':'x'}.get(out['axis'],out['axis'])
 if 'rotation' in out:out['rotation']=str((int(out['rotation'])+4*q)%16)
 if 'occupied' in out:out['occupied']='false'
 return out
MODELS=[
 ('harbor_smokery',20,(-314,63,-110,-307,69,-100),(-310,-102),2),
 ('coppersmith_cottage',16,(-302,63,-116,-292,70,-109),(-300,-112),1),
 ('quayside_market_row',14,(-333,63,-44,-319,73,-38),(-326,-39),2)]
meta=[]
for suffix,role,(xl,yl,zl,xr,yr,zr),(ox,oz),q in MODELS:
 ID='v16_mit_port_'+suffix; palette=[]; pindex={}; cells={};consumed=0;coords={}
 def xy(x,z):
  u,v=x-ox,z-oz
  for _ in range(q):u,v=-v,u
  return u,v
 for y in range(yl,yr+1):
  for z in range(zl,zr+1):
   for x in range(xl,xr+1):
    raw=state(x,y,z);name=raw['Name'];n=name.split(':')[-1]
    if role==14:
     if n in {'gravel','coarse_dirt','andesite','stone','dirt_path','flowering_azalea','azalea'} or (z==-38 and y<70):continue
     if n=='brown_shulker_box':name='minecraft:dark_oak_planks';raw={'Name':name}
     if n=='tripwire':raw={'Name':'minecraft:spruce_slab','Properties':{'type':'top','waterlogged':'false'}};name=raw['Name']
     # Leave empty block containers, never carry a shulker inventory or connections.
    if n in {'air','cave_air','void_air','water','short_grass','grass_block','dirt','sand','sandstone'} or n.endswith('_leaves'):continue
    if role!=14 and n=='spruce_log':continue
    u,v=xy(x,z);h=y-yl
    props=rotate(raw.get('Properties',{}),q)
    if n=='chain':name='minecraft:iron_chain'
    key=(u,h,v);cells[key]={'Name':name,**({'Properties':props} if props else {})};consumed+=1

 if role==14:
  def put(u,h,v,n,**ps):cells[u,h,v]={'Name':'minecraft:'+n,**({'Properties':ps} if ps else {})}
  # The source lives against an embankment. Give all three stalls their own foundation,
  # a common street alcove and independent upper wharf access instead of copying terrain.
  for u in range(-6,7):
   for v in range(0,5 if u<=-2 else 4):
    if (u,0,v) not in cells or cells[(u,0,v)]['Name'] in ('minecraft:chest','minecraft:crafting_table'):put(u,0,v,'spruce_planks')
   for y in (1,2,3):
    if (u,y,0) not in cells:put(u,y,0,'stripped_birch_wood',axis='y')
   put(u,4,-1,'spruce_planks')
   if u in (-6,-2,2,6):put(u,3,-1,'spruce_stairs',facing='south',half='top',shape='straight',waterlogged='false')
  # Open passage between the three rooms while keeping corner columns and lintels.
  for u in (-2,2):
   for h in (1,2):cells.pop((u,h,1),None)
  for h,half in ((1,'lower'),(2,'upper')):put(0,h,0,'spruce_door',facing='north',half=half,hinge='left',open='false',powered='false')
  for u in (-5,-3,3,5):
   put(u,2,0,'white_stained_glass_pane',east='true',west='true',north='false',south='false',waterlogged='false')
  for j in range(4):
   u=-6+j
   for h in range(j+1):put(u,h,-2,'stone_bricks' if h==0 else 'spruce_planks')
   put(u,j+1,-2,'spruce_stairs',facing='east',half='bottom',shape='straight',waterlogged='false')
  put(-2,4,-2,'spruce_planks')
  # Source scullery has a stacked bunk on a narrow step. Keep two proper floor beds.
  for pos in list(cells):
   if cells[pos]['Name'].endswith('_bed') and pos[1]>1:del cells[pos]
 # Add an approach aligned at the source doorstep; preserve its source lantern where present.
 for u in range(-1,2):
  for v in (-2,-1):
   if (u,0,v) not in cells:cells[u,0,v]={'Name':'minecraft:cobblestone'}
   for h in (1,2):
    if u==0:cells.pop((u,h,v),None)
 # Boundary of building's original foundation, plus working porch; exclude overhanging eaves.
 floor={(u,v) for (u,h,v) in cells if h==0}
 spawn=next(([0,1,v] for v in (1,2,3,4) if (0,0,v) in cells and (0,1,v) not in cells and (0,2,v) not in cells),None)
 assert spawn
 for pos,v in sorted(cells.items(),key=lambda kv:(kv[0][1],kv[0][2],kv[0][0])):
  k=json.dumps(v,sort_keys=True);pindex.setdefault(k,len(pindex))
  if len(palette)<=pindex[k]:palette.append(v)
  coords[pos]=pindex[k]
 rows=[val for pos,k in coords.items() for val in (*pos,k)]
 w=max(7,2*max(abs(u) for u,h,v in cells)+1); d=max(v for u,h,v in cells)+1
 data={'id':ID,'source':'MIT: Medieval Port City 3.0.21, ForgiaDeiBuilder / Millenniar / sandto55; adapted by Terra Settlements, see META-INF/licenses/Medieval-Port-City.txt','roles':[role],'families':['COAST','ATLANTIC'],'contexts':['town','village','city'],'w':w,'d':d,'height':max(h for u,h,v in cells)+1,'spawn':spawn,'floor_mask':[list(x) for x in sorted(floor)],'palette':palette,'blocks':rows}
 (ASSETS/(ID+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
 meta.append({'id':ID,'source_bbox_inclusive':[xl,yl,zl,xr,yr,zr],'source_xz_entrance':[ox,oz],'floor_y':yl,'quarter_turns_clockwise':q,'blocks_extracted_before_apron':consumed,'blocks_final':len(cells),'source_file_id':6117736,'native_job':{20:'smoker',16:'blast_furnace',14:'barrel'}[role]})
 print(ID,len(cells),w,d,spawn)
(HERE/'source-cuts.json').write_text(json.dumps(meta,indent=2)+'\n')
