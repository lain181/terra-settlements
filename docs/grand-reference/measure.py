"""Reproduce the architecture reference measurements; no player records, entity relays or block payloads exported."""
import os, sys, pathlib, hashlib, zipfile, gzip, json, collections, itertools, math, statistics, shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(os.environ.get('TERRA_REPO',HERE.parent/'integration'));sys.path.insert(0,str(REPO/'tools'))
import mca_reader as mc
assets=REPO/'src/main/resources/assets/terra_settlements/blueprints'
WORLDS={
 'port':('port-reference.zip','fa7127b8c1a92ef5d1adbca1f3d166a1674e429696e8f5ab2f96059e967824eb','Port Medieval City/region/',[(-1,-1)]),
 'fantasy':('fantasy-reference.zip','6f6a863516b361a8da6adc65b9a7ba86bfbeb891c67e76ecf4ce11e3e9109541','Fantastic Village!/dimensions/minecraft/overworld/region/',[(2,2),(3,2),(2,3),(3,3)])}
for tag,(f,h,base,rs) in WORLDS.items():
 if not (HERE/f).exists():continue
 with (HERE/f).open('rb') as i:assert hashlib.file_digest(i,'sha256').hexdigest()==h
 region=HERE/'work'/tag;region.mkdir(exist_ok=True,parents=True)
 with zipfile.ZipFile(HERE/f) as arc:
  for rx,rz in rs:
   n=f'r.{rx}.{rz}.mca'
   if not (region/n).exists():
    with arc.open(base+n) as src,(region/n).open('wb') as dst:shutil.copyfileobj(src,dst)

def tags(n):
 return n.removeprefix('minecraft:')
def exclude(n):
 return n in ('air','void_air','cave_air','structure_void','jigsaw','structure_block','light','barrier')
work_names={'loom','fletching_table','cartography_table','smoker','blast_furnace','smithing_table','grindstone','stonecutter','brewing_stand','lectern','composter','cauldron','water_cauldron','barrel','furnace','crafting_table'}
THIN=('wall','stairs','slab','trapdoor','fence','fence_gate','lantern','chain','button','sign','banner','flower_pot','pane','ladder')
def dat(n):return tags(n['Name']),n.get('Properties',{})
def metric(cells):
 # Occupied counts count non-air, non-editor cells. Outdoors and plant/terrain cells may be present in source box.
 if not cells:return {}
 names=collections.Counter(n for n,pr in cells.values())
 co=list(cells); lo=[min(c[i] for c in co) for i in range(3)];hi=[max(c[i] for c in co) for i in range(3)]
 windows=[p for p,(n,pr) in cells.items() if 'glass' in n]
 doors=[p for p,(n,pr) in cells.items() if n.endswith('_door') and pr.get('half')=='lower']
 beds=[p for p,(n,pr) in cells.items() if n.endswith('_bed') and pr.get('part')=='head']
 profile={str(y):[sum(p[1]==y and v[0].endswith('_stairs') for p,v in cells.items()),sum(p[1]==y and v[0].endswith('_slab') for p,v in cells.items()),sum(p[1]==y and 'glass' in v[0] for p,v in cells.items())] for y in range(lo[1],hi[1]+1)}
 return dict(occupied=len(cells),occupied_bbox_xyz=[lo,hi],types=len(names),width_height_depth=[b-a+1 for a,b in zip(lo,hi)],door_count=len(doors),door_xyz=doors,bed_heads=len(beds),work_or_storage_counts={k:v for k,v in sorted(names.items()) if k in work_names},window_cells=len(windows),windows_by_y=dict(collections.Counter(p[1] for p in windows)),detail_fraction=round(sum(cnt for n,cnt in names.items() if n.endswith(THIN))/len(cells),3),section_stairs_slabs_glass=profile,materials=names.most_common(10))
sources={}
trek=HERE/'trek-reference.zip'; expected='b26d81168e2d2dcee46bf7662a37515732e3c09be74a0dfcc87ea3c7e3690d56ae3221081019453e83ceb9599f9878d53b0956da72fbe61b798b75f304adfa16'
with trek.open('rb') as f:assert hashlib.file_digest(f,'sha512').hexdigest()==expected
selection=set('snow_cottage spruce_cottage church wooden_manor plains_cottage explorer_cabin maison farm beehive_house stelzen_1 stelzen_2 street_vendor_stall trading_post sorcerers_house villager_castle'.split())
with zipfile.ZipFile(trek) as arc:
 for n in arc.namelist():
  if '/structure/overworld/' not in n or not n.endswith('.nbt') or pathlib.PurePosixPath(n).stem not in selection:continue
  raw=arc.read(n); obj=mc.NBT(gzip.decompress(raw)).root(); pal=obj.get('palette',obj.get('palettes',[None])[0]);pals=[dat(p) for p in pal]
  cells={tuple(b['pos']):pals[b['state']] for b in obj['blocks'] if not exclude(pals[b['state']][0])}
  sources[n]={'archive':'Trek B0.6.2.1','raw_nbt_sha256':hashlib.sha256(raw).hexdigest(),'source_blueprint_xyz':obj['size'],'data_version':obj['DataVersion'],**metric(cells)}
cuts=json.loads((REPO/'tools/licensed_port/source-cuts.json').read_text())
for a in cuts:
 x0,y0,z0,x1,y1,z1=a['source_bbox_inclusive'];strid='port:'+a['id'].removeprefix('v16_mit_port_'); cells={}
 for x,y,z in itertools.product(range(x0,x1+1),range(y0,y1+1),range(z0,z1+1)):
  n,p=mc.block(str(HERE/'work/port'),x,y,z);n=tags(n)
  if not exclude(n):cells[x,y,z]=(n,p)
 sources[strid]={'archive':WORLDS['port'][0],'crop':a['source_bbox_inclusive'],'floor_y':a['floor_y'],**metric(cells)}
for a in json.loads((REPO/'tools/licensed_fantasy/cuts.json').read_text()):
 cells={};regions=a['rectangles']; y0=a['source_floor'];y1=a['source_top'];coords=set((x,z) for x0,z0,x1,z1 in regions for x in range(x0,x1+1) for z in range(z0,z1+1))
 for x,z in coords:
  for y in range(y0,y1+1):
   n,p=mc.block(str(HERE/'work/fantasy'),x,y,z);n=tags(n)
   if not exclude(n):cells[x,y,z]=(n,p)
 sources['fantasy:'+a['id'].removeprefix('v17_fantasy_')]={'archive':WORLDS['fantasy'][0],'crop_rectangles_xz':regions,'crop_floor_ceil':[y0,y1],**metric(cells)}
(HERE/'source-measurements.json').write_text(json.dumps(sources,indent=2))
for k,v in sources.items():print(k.split('/')[-1], v.get('source_blueprint_xyz'),v['width_height_depth'],v['occupied'],v['door_count'],v['bed_heads'],v['window_cells'],v['materials'][:4])

def plan(tag,bounds,levels,placements,out):
 x0,z0,x1,z1=bounds; reg=str(HERE/'work'/tag)
 # Store predominant geometric surface, not copyrighted screenshots, textures, models or block coordinates.
 pal={'water':(79,142,163),'path':(213,184,127),'green':(107,136,97),'wood':(130,87,62),'stone':(119,119,123),'glass':(165,206,206),'roof':(115,72,65),'air':(226,224,208),'other':(138,131,117)}
 surf=np.empty((z1-z0+1,x1-x0+1,3),dtype=np.uint8); elev=np.zeros((z1-z0+1,x1-x0+1),int)
 for z in range(z0,z1+1):
  for x in range(x0,x1+1):
   base=levels[0]
   for y in range(levels[1],levels[0]-1,-1):
    n,_=mc.block(reg,x,y,z);n=tags(n)
    if not exclude(n):base=y;break
   c='other'
   if n in ('water','ice','frosted_ice'):c='water'
   elif n in ('cobblestone','mossy_cobblestone','dirt_path','gravel','coarse_dirt') and base<levels[0]+15:c='path'
   elif any(g in n for g in ('leaves','grass','dirt','moss','plant','vine','flower','fern')):c='green'
   elif 'glass' in n:c='glass'
   elif any(g in n for g in ('brick','terracotta','polished','deepslate')):c='roof'
   elif any(g in n for g in ('spruce','planks','oak','birch','stripped','dark_oak')):c='wood'
   elif any(g in n for g in ('stone','andesite','slate','gravel')):c='stone'
   elif exclude(n):c='air'
   surf[z-z0,x-x0]=pal[c];elev[z-z0,x-x0]=base
 h,w=elev.shape;s=4;im=Image.fromarray(np.uint8(np.clip(surf.astype(float)+(np.clip(elev-np.roll(elev,1,1),-2,2)+np.clip(elev-np.roll(elev,1,0),-2,2))[:,:,None]*5,0,255))).resize((w*s,h*s),Image.Resampling.NEAREST);draw=ImageDraw.Draw(im);font=ImageFont.load_default(size=13)
 for label,(x,z) in placements:
  p=((x-x0)*s,(z-z0)*s);draw.ellipse([p[0]-4,p[1]-4,p[0]+4,p[1]+4],outline='white',width=2);draw.text((p[0]+6,p[1]-9),label,font=font,fill='white',stroke_fill='black',stroke_width=2)
 draw.rectangle([5,h*s-24,78,h*s-3],fill='#282d31');draw.line((10,h*s-13,10+10*s,h*s-13), fill='white',width=2);draw.text((53,h*s-19),'10b',fill='white',font=font)
 im.save(HERE/out);return im
plan('port',[-355,-133,-254,-28],[57,113],[('A',(-310,-102)),('B',(-300,-112)),('C',(-326,-39))],'port-authored-plan.png')
plan('fantasy',[1518,1211,1600,1390],[60,119],[('D',(1539,1326)),('E',(1552,1367)),('F',(1567,1237))],'fantasy-authored-plan.png')
