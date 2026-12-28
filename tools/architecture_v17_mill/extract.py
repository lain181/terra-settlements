"""Reproduce the two separately attributed houses imported from LostInMC's
public Abandoned Village Returned to Glory Litematica. Takes only closed
building footprints and vanilla block states; never entities, inventory NBT,
sign text, commands or the whole world. Python 3 standard library only."""
import argparse, gzip, hashlib, json, pathlib, sys
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
DIGEST='2cdea04759312be7910fd0081b53302a693391597c891c37786eec12cc9869df'
SOURCE='LostInMC (world/schematic author Lurzari): Abandoned Village Returned to Glory. Integrated house cut with selective terrain adaptation. See META-INF/licenses/LostInMC-Abandoned-Village.txt'
DIRS=('north','east','south','west')
AIR={'air','cave_air','void_air','structure_void'}
NAT={'stone','dirt','coarse_dirt','gravel','grass_block','dirt_path','andesite','diorite','granite','sand','farmland','water','mud','coal_ore','copper_ore','iron_ore'}
WILD={'short_grass','grass','tall_grass','wheat','dandelion','poppy','lilac','sunflower','fern','large_fern','tall_seagrass','seagrass','azure_bluet','cornflower','oxeye_daisy','allium'}
NAMES={'grass':'short_grass','chain':'iron_chain','grass_path':'dirt_path'}
SPECS={
 'windmill':dict(role=[5], origin=(191,6,32), q=0, box=(182,6,32,199,31,50), spawn=(0,4,8),families=['VALLEY','HIGHLAND','ATLANTIC','COAST','BIRCH','TAIGA'],contexts=['hamlet','village','town','edge']),
 'quay_chart_hall':dict(role=[21],origin=(211,4,112),q=2,box=(200,4,98,218,24,113),spawn=(0,1,3),families=['COAST','ATLANTIC','VALLEY','MARSH'],contexts=['town','city','village','edge']),
}
def turn(u,v,k):
 for i in range(k%4):u,v=-v,u
 return u,v
def rotprops(ps,k):
 fn=lambda s:DIRS[(DIRS.index(s)+k)%4] if s in DIRS else s
 p={fn(a):fn(v) for a,v in ps.items()}
 if p.get('axis') in ('x','z') and k%2:p['axis']={'x':'z','z':'x'}[p['axis']]
 if 'rotation' in p:p['rotation']=str((int(p['rotation'])+4*k)%16)
 if 'occupied' in p:p['occupied']='false'
 return p
def open_raw(source,tools):
 sys.path.insert(0,str(tools));from mca_reader import NBT
 data=source.read_bytes()
 if hashlib.sha256(data).hexdigest()!=DIGEST:raise ValueError('This is not the credited original Litematica.')
 r=next(iter(NBT(gzip.decompress(data)).root()['Regions'].values())); p=r['BlockStatePalette'];W,H,L=[abs(r['Size'][k]) for k in ('x','y','z')]; B=max(2,(len(p)-1).bit_length());M=(1<<B)-1;words=[w&((1<<64)-1) for w in r['BlockStates']]+[0]; assert (W,H,L)==(237,34,237)
 def state(x,y,z):
  i,off=divmod(((y*L+z)*W+x)*B,64); return p[((words[i]>>off)|(words[i+1]<<(64-off)))&M]
 return state
def floor_mill(x,z):
 return (186<=x<=192 and 39<=z<=45) or (193<=x<=196 and 39<=z<=45) or (197<=x<=198 and 40<=z<=44) or (189<=x<=193 and 35<=z<=39) or (190<=x<=192 and 32<=z<=34) or (185<=x<=196 and 46<=z<=47) or (186<=x<=192 and z==48)
def floor_hall(x,z):
 return (207<=x<=215 and 98<=z<=104) or (205<=x<=217 and 103<=z<=111) or (204<=x<=217 and z in (99,100,101,102,112)) or (202<=x<=204 and 105<=z<=109) or (209<=x<=213 and z==113)
def make(stem,sp,raw,out):
 ox,fy,oz=sp['origin']; q=sp['q']; x0,y0,z0,x1,y1,z1=sp['box']; source={}; original={};cells={};changes=Counter(); 
 def mapped(x,y,z):
  u,v=turn(x-ox,z-oz,q);return u,y-fy,v
 def put(x,y,z,n,p=None):cells[mapped(x,y,z)]=(n,p or {})
 def at(x,y,z):return cells.get(mapped(x,y,z))
 mill=stem=='windmill';floor=floor_mill if mill else floor_hall
 for y in range(y0,y1+1):
  for z in range(z0,z1+1):
   for x in range(x0,x1+1):
    rawstate=raw(x,y,z);ns,n=rawstate['Name'].split(':',1);p=dict(rawstate.get('Properties',{}))
    if n in AIR:continue
    if n in {'command_block','jigsaw','spawner','tnt','structure_block','bedrock','nether_portal','end_portal'}:raise ValueError(n)
    if mill:
     blade=x==199 and 34<=z<=50 and 15<=y<=31
     body=184<=x<=198 and 37<=z<=46
     porch=188<=x<=193 and 32<=z<=38 and y<=11
     # Complete the source's side-return stair and the shared landing for
     # both south doors. These are parts of the original mill, not a reconstruction.
     return_stair=(185<=x<=196 and 46<=z<=47 or 186<=x<=192 and z==48) and y<=11
     stock=182<=x<=186 and 39<=z<=45 and y<=11 and n in {'hay_block','barrel','composter'}
     if not(blade or body or porch or stock or return_stair or floor(x,z) and y==fy):continue
    else:
     core=203<=x<=218 and 98<=z<=113
     cargo=200<=x<=204 and 103<=z<=111 and n in {'hay_block','pumpkin','barrel','chest','stripped_oak_log','oak_planks','jungle_planks'}
     if not(core or cargo):continue
     if y==fy and not(floor(x,z) or n in {'hay_block','pumpkin','barrel','chest'} or 202<=x<=217 and 103<=z<=111):continue
    if n in WILD or n.endswith('_leaves'):continue
    # The original cartographer tower has two uncut *stone* blocks in its mast
    # at Y11/12; bare stone here carries its real 11-block ladder (not terrain).
    ladder_backing=not mill and n=='stone' and (x,z)==(211,107) and y in (11,12)
    if n in NAT and not(ladder_backing or floor(x,z) and ((mill and y<=9) or (not mill and y==fy))):continue
    orig=(n,rotprops(p,q)); original[mapped(x,y,z)]=orig
    if ns!='minecraft':
     if ns!='enchanted-vertical-slabs' or n!='vertical_stone_slab':raise ValueError((ns,n))
     n='stone_brick_wall';p={'up':'true','north':'none','east':'none','south':'none','west':'none','waterlogged':'false'}; changes['three-dimensional source decorative vertical half-block replaced by vanilla stone wall']+=1
    n=NAMES.get(n,n)
    if n in NAT and not ladder_backing:
     n=('dirt_path' if mill and y==6 and 185<=x<=186 and 46<=z<=47 else 'cobblestone') if mill else 'oak_planks';p={};changes['natural ground inside the structural footprint replaced with footing']+=1
    if n.endswith('_door'):
     p['open']='false';p['powered']='false'
    if n.endswith('_bed'):p['occupied']='false'
    if n=='campfire':p['lit']='false'
    p=rotprops(p,q)
    put(x,y,z,n,p);source[mapped(x,y,z)]=(n,p)
 if mill:
  # Source approach from the road is already an exact three-step flight,
  # Y=7/8/9 at Z=33/34/35 and level stone threshold Y=9 to the north door.
  # Keep the actual stairs (no shift upwards or shortening of blades).
  for z in range(32,40):
   for x in range(190,193):
    if not at(x,6,z):put(x,6,z,'cobblestone');changes['stone path or step foundations']+=1
  for z in range(39,46):
   for x in range(186,199):
    if floor(x,z) and not at(x,6,z):put(x,6,z,'cobblestone');changes['structural footing']+=1
  # The map's local retaining slope supports the attached tower. Close its
  # cut face under the original working floor, not the actual cellar rooms.
  for x in range(193,199):
   for z in range(39,46):
    if not floor(x,z):continue
    for y in range(6,10):
     if not at(x,y,z):put(x,y,z,'mossy_cobblestone' if (x+y+z)%6==0 else 'cobblestone');changes['tower plinth on native hillside']+=1
  # Support the ORIGINAL sheaves/hay stack cut at the lightly sloped foot.
  for (u,y,v),(n,p) in list(cells.items()):
   if y==1 and n in {'hay_block','barrel','composter'} and (u,0,v) not in cells:cells[u,0,v]=('coarse_dirt',{});changes['stock footing']+=1
  # Validate the wheel is complete, not an amputated quadrant of a neighbor.
  rot=[(pos,entry) for pos,entry in cells.items() if pos[0]==8 and pos[1]>=9 and entry[0] in ('oak_trapdoor','oak_fence','acacia_wood')]
  c=Counter(x[1][0] for x in rot);assert c=={'oak_trapdoor':52,'oak_fence':32,'acacia_wood':1},c
  assert [min(x[0][1] for x in rot),max(x[0][1] for x in rot)]==[9,25]
  assert at(191,10,39)[0]=='jungle_door'
  for xx,yy in ((187,7),(188,8),(189,9)):
   for zz in (46,47):assert at(xx,yy,zz)[0].endswith('_stairs')
  assert all(at(191,h,45)[0]=='jungle_door' for h in (10,11)) and at(195,11,45)[0]=='jungle_door'
 else:
  # Native storage volume straddles the original harbour boardwalk. Keep the
  # building's own loading platform and braces, not its neighbor's jetty.
  for z in range(98,114):
   for x in range(201,219):
    if floor(x,z) and not at(x,4,z):put(x,4,z,'oak_planks');changes['support inside loading deck']+=1
  for (u,y,v),(n,p) in list(cells.items()):
   if y==1 and n in {'hay_block','barrel','pumpkin'} and (u,0,v) not in cells:cells[u,0,v]=('oak_planks',{});changes['cargo footing']+=1
  for x in range(210,213):
   for z in (112,113,114):
    if not at(x,4,z):put(x,4,z,'oak_planks');changes['short dock approach']+=1
  # The source harbor is below its street. At a generated grade the bottom tier
  # must rest ON the load deck rather than forming part of it. Preserve all tuple
  # relationships between the original bales/pumpkins. Drop the isolated crop
  # at the cut boundary from the neighbor's vegetable plot.
  assert cells.pop((8,0,14))[0]=='pumpkin'
  changes['one stray neighboring crop removed']+=1
  cargo={pos:val for pos,val in cells.items() if val[0] in ('hay_block','pumpkin')}
  for u,h,v in cargo: assert (u,h+1,v) not in cells or (u,h+1,v) in cargo
  for pos in cargo:del cells[pos]
  for (u,h,v),val in cargo.items():
   cells[u,h+1,v]=val
   if h==0:cells[u,0,v]=('oak_planks',{})
  changes['grouped stock raised intact onto the boardwalk']+=len(cargo)
  assert at(211,24,107)[0]=='iron_bars'; assert at(207,5,106)[0]=='cartography_table' and at(207,5,107)[0]=='cartography_table'; assert any(n=='bell' for n,_ in cells.values())
 for u in (-1,0,1):
  for v in (-1,-2):
   if (u,0,v) not in cells:cells[u,0,v]=('cobblestone' if mill else 'oak_planks',{});changes['road interface']+=1
 assert tuple(sp['spawn']) not in cells and tuple([sp['spawn'][0],sp['spawn'][1]+1,sp['spawn'][2]]) not in cells,sp
 mask=sorted((u,v) for u,y,v in cells if y==0);pal=[];ix={};rows=[]
 for pos,(n,p) in sorted(cells.items(),key=lambda z:(z[0][1],z[0][2],z[0][0])):
  k=n,tuple(sorted(p.items()))
  if k not in ix:ix[k]=len(pal);pal.append({'Name':'minecraft:'+n,**({'Properties':dict(k[1])} if p else {})})
  rows.extend([*pos,ix[k]])
 assert min(v for u,h,v in cells)>=-3
 ident='v17_map_'+stem
 data=dict(id=ident,source=SOURCE,roles=sp['role'],families=sp['families'],contexts=sp['contexts'],w=max(7,max(abs(u) for u,h,v in cells)*2+1),d=max(5,max(v for u,h,v in cells)+1),height=max(h for u,h,v in cells)+1,spawn=sp['spawn'],floor_mask=mask,palette=pal,blocks=rows)
 path=out/(ident+'.json');path.write_text(json.dumps(data,separators=(',',':'))+'\n')
 count=Counter(n for n,ps in cells.values())
 return dict(id=ident,blueprint_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_inclusive_xyz_box=sp['box'],road_anchor_xyz=sp['origin'],quarter_turns=sp['q'],exact_native_door_xyz=([191,10,39] if mill else [207,5,101]),original_same_position_visible_states=sum(original.get(p)==v for p,v in cells.items()),source_and_final_same_after_version_and_ground_adaptation=sum(source.get(p)==v for p,v in cells.items()),final_blocks=len(cells),footprint_width_depth=[max(u for u,h,v in cells)-min(u for u,h,v in cells)+1,max(v for u,h,v in cells)-min(v for u,h,v in cells)+1],runtime_descriptor_width_depth_height=[data['w'],data['d'],data['height']],floor_mask=len(mask),changes=dict(changes),verified_role_blocks={n:count[n] for n in ('cartography_table','bell','hay_block','barrel','chest','furnace','smoker','crafting_table','ladder') if count[n]},full_sails=({'oak_trapdoor':52,'oak_fence':32,'acacia_wood_hub':1} if mill else None))
def run():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source_litematic',type=pathlib.Path);ap.add_argument('--tools',type=pathlib.Path,default=HERE.parent);ap.add_argument('--out',type=pathlib.Path,required=True);args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
 rd=open_raw(args.source_litematic,args.tools);m=[make(k,sp,rd,args.out) for k,sp in SPECS.items()]
 (args.out/'source-cuts.json').write_text(json.dumps({'credited_map_sha256':DIGEST,'pieces':m},indent=2)+'\n');print(*[(s['id'],s['blueprint_sha256'],s['final_blocks']) for s in m],sep='\n')
if __name__=='__main__':run()
