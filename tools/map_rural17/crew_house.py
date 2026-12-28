"""Reproduce the exact residential gallery from LostInMC's original Abandoned Village
Returned to Glory Litematica release. No tile entities or texture files are output."""
import argparse,gzip,hashlib,json,pathlib
from extract import ROOT,HERE,ASSETS,props_rotated,EMPTY
from mca_reader import NBT
SHA='2cdea04759312be7910fd0081b53302a693391597c891c37786eec12cc9869df'
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('source_litematic');f=pathlib.Path(a.parse_args().source_litematic)
 digest=hashlib.sha256(f.read_bytes()).hexdigest();assert digest==SHA,'wrong upstream litematic'
 root=NBT(gzip.decompress(f.read_bytes())).root();region=next(iter(root['Regions'].values()));W,H,L=[abs(region['Size'][k]) for k in ('x','y','z')]
 palette=region['BlockStatePalette'];bits=max(2,(len(palette)-1).bit_length());words=region['BlockStates']+(0,);mask=(1<<bits)-1
 def read(u,h,v):
  x=163+v;y=4+h;z=125-u;off,b=divmod(((y*L+z)*W+x)*bits,64);spec=palette[((words[off]>>b)|(words[off+1]<<(64-b)))&mask]
  ns,name=spec['Name'].split(':');p=props_rotated(spec.get('Properties',{}),1)
  if ns=='enchanted-vertical-slabs' and name.startswith('vertical_') and name.endswith('_slab'):
   # Preserve upright timber faces inside a pure vanilla pack; they are not whole blocks.
   wood=name[9:-5];return wood+'_trapdoor',{'half':'bottom','facing':p['facing'],'open':'true','powered':'false','waterlogged':'false'},False
  assert ns=='minecraft'
  return {'chain':'iron_chain','grass':'short_grass'}.get(name,name),p,True
 def included(u,h,v):
  if -1<=v<=5:return -3<=u<=6
  if 6<=v<=13:return -2<=u<=6
  return False
 cells={};raw={};substitutions=[]
 for h in range(12):
  for v in range(-1,14):
   for u in range(-3,7):
    if not included(u,h,v):continue
    n,p,original=read(u,h,v)
    if n in EMPTY or n in {'tall_grass','short_grass','rose_bush','large_fern'}:continue
    if n in {'stone','sand','gravel','dirt','coarse_dirt','grass_block','dirt_path'} and not(h==0 and -1<=v<=12):continue
    if n.endswith('_door'):p={**p,'open':'false'}
    cells[u,h,v]=(n,p)
    if original:raw[u,h,v]=(n,p)
    else:substitutions.append([u,h,v,n])
 # This source lot crosses a small step. Keep the actual stone/oak floor textures
 # from one level below the cells that used to open onto the sunken kitchen floor,
 # so leveling for generated terrain doesn't bury the crew's lower room.
 for v in range(14):
  for u in range(-2,6):
   floor=(-2<=u<=2 and 0<=v<=5 or 2<u<=5 and 0<=v<=5 or -1<=u<=5 and 6<=v<=12)
   if floor and (u,0,v) not in cells:
    n,p,_=read(u,-1,v)
    if n not in {'oak_planks','stone_bricks','cobblestone','mossy_cobblestone','mud_bricks','cracked_stone_bricks'}:n,p=('cobblestone',{})
    cells[u,0,v]=(n,p)
 for u in (-1,0,1):
  for v in (-2,-1):
   if (u,0,v) not in cells:cells[u,0,v]=('cobblestone',{})
   if u==0:
    for y in (1,2):cells.pop((u,y,v),None)
 # A narrow, supported permanent ladder off the ground floor gives the independent
 # loft access even in towns whose terrain does not meet the neighboring upper patio.
 for y in (1,2,3,4):
  cells[3,y,10]=('ladder',dict(facing='south',waterlogged='false'))
  cells[3,y,9]=('stripped_oak_wood',dict(axis='y'))
 # Independent visual review: remove the nonstructural iron ridge crest and its
 # masonry posts. Both original continuous ridges underneath remain intact.
 for pos,(n,ps) in list(cells.items()):
  u,h,v=pos
  if n=='iron_bars' and h>=7:del cells[pos]
  elif n=='stone_brick_wall' and ((u==0 and h==7 and 1<=v<=7) or (v==9 and h==8 and 0<=u<=4)):del cells[pos]
 # The timber cube on the original chimney is too large at house scale.
 # Keep the existing masonry flue and its shoulders; finish just its top.
 for pos in [(2,10,5),(1,10,6),(2,10,6),(3,10,6),(2,10,7)]:cells.pop(pos,None)
 cells[2,9,6]=('stone_brick_wall',dict(up='true',north='none',south='none',east='none',west='none',waterlogged='false'))
 cells[2,10,6]=('stone_brick_slab',dict(type='bottom',waterlogged='false'))
 # True gable light: two panes replace the two upright shutter blocks in the
 # authored opening. The outlook is from the actual shared loft, just above
 # its bedside lantern on the retained barrel. Nothing is painted onto a wall.
 for h in (5,6):
  assert cells[-1,h,9][0]=='oak_trapdoor'
  cells[-1,h,9]=('glass_pane',dict(north='true',south='true',east='false',west='false',waterlogged='false'))
  cells[-2,h,8]=('spruce_trapdoor',dict(half='bottom',facing='west',open='true',powered='false',waterlogged='false'))
 cells[-2,4,9]=('stone_brick_slab',dict(type='top',waterlogged='false'))
 assert cells[0,5,9][0]=='lantern' and (0,6,9) not in cells and cells[0,4,10][0].endswith('_bed')
 data={'id':'v17_rural_workmens_gallery','source':'LostInMC, Abandoned Village Returned to Glory. Residential gallery selected/adapted by Terra Settlements. Attribution and terms: META-INF/licenses/LostInMC-Workmens-Gallery.txt','roles':[1,29,0],'families':['VALLEY','BIRCH','ATLANTIC','HIGHLAND','COAST','DARKWOOD'],'contexts':['hamlet','village','edge'],'w':13,'d':14,'height':max(h for u,h,v in cells)+1,'spawn':[0,1,2],'floor_mask':[list(p) for p in sorted((u,v) for u,h,v in cells if h==0)]}
 assert all((0,h,2) not in cells for h in (1,2))
 pal=[];idx={};rows=[]
 for pos,(n,p) in sorted(cells.items(),key=lambda z:(z[0][1],z[0][2],z[0][0])):
  k=(n,tuple(sorted(p.items())))
  if k not in idx:idx[k]=len(pal);pal.append({'Name':'minecraft:'+n,**({'Properties':dict(k[1])} if p else {})})
  rows.extend([*pos,idx[k]])
 data.update(palette=pal,blocks=rows)
 (ASSETS/(data['id']+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
 report={'id':data['id'],'archive_sha256':digest,'source_inclusive_litematica_indices_xyz':[162,4,119,176,15,128],'entrance_xyz':[163,5,125],'quarter_turns_clockwise':1,'unchanged_after_rotation_and_door_normalization':sum(raw.get(x)==s for x,s in cells.items()),'final_blocks':len(cells),'original_vertical_slab_to_vanilla_upright_trapdoor':substitutions,'source_region_position':region['Position'],'source_region_size':region['Size']}
 (HERE/'crew-house-cut.json').write_text(json.dumps(report,indent=2)+'\n');print(data['id'],report)
if __name__=='__main__':main()
