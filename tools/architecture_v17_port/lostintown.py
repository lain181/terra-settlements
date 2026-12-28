"""List only two individual original village buildings inside Terra Settlements.
The optional original world comes from LostInMC, not from this repository.
No original file, items, block entities, players, commands or raw map are packaged.
"""
from pathlib import Path
import gzip,sys,hashlib,argparse
from collections import Counter
import numpy as np
from houses import ROOT,ASSET,export,normal,DIR
from mca_reader import NBT
SHA='2cdea04759312be7910fd0081b53302a693391597c891c37786eec12cc9869df'
CROPS={
 'v17_lost_guild_fletcher':((144,6,45,154,22,59),(152,6,53),3,[13,14],['VALLEY','BIRCH','HIGHLAND']),
 'v17_lost_lane_house':((151,10,87,159,22,95),(153,10,91),1,[13],['VALLEY','BIRCH','HIGHLAND'])
}
def read(archive):
 assert hashlib.file_digest(open(archive,'rb'),'sha256').hexdigest()==SHA
 a=NBT(gzip.open(archive,'rb').read()).root();r=next(iter(a['Regions'].values()));p=r['BlockStatePalette']
 w,h,l=[abs(r['Size'][k]) for k in ('x','y','z')]
 bits=max(2,(len(p)-1).bit_length());words=np.array(r['BlockStates']+(0,),dtype=np.uint64)
 i=np.arange(w*h*l,dtype=np.uint64)*bits;off,s=np.divmod(i,64)
 ix=(((words[off]>>s)|(words[off+1]<<(64-s)))&((1<<bits)-1)).reshape(h,l,w)
 return p,ix
def cells(archive,key):
 pal,ix=read(archive);(xmin,ymin,zmin,xmax,ymax,zmax),base,q,*_=CROPS[key];v={}
 for y in range(ymin,ymax+1):
  for z in range(zmin,zmax+1):
   for x in range(xmin,xmax+1):
    b=pal[ix[y,z,x]];ns,_,n=b['Name'].partition(':');props=dict(b.get('Properties',{}))
    if ns!='minecraft':raise ValueError(('nonvanilla block requires explicit migration',ns,n,x,y,z))
    if n in ('air','void_air','cave_air'):continue
    if n=='grass':n='short_grass'
    v[x,y,z]=(n,props)
 return v
def largest(d):
 out={};todo=set(d);groups=[]
 while todo:
  one=[todo.pop()];kg=set()
  for a in one:
   kg.add(a);x,y,z=a
   for v in ((x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)):
    if v in todo:todo.remove(v);one.append(v)
  groups.append(kg)
 return {k:d[k] for k in max(groups,key=len)}
def prepared(archive,key):
 v=cells(archive,key);bbox,base,q,roles,fams=CROPS[key];low=base[1];fletcher=key.endswith('fletcher')
 natural={'stone','dirt','coarse_dirt','grass_block','gravel','dirt_path','granite','andesite','diorite','water','short_grass','tall_grass','fern','rose_bush','lilac','sunflower','wheat','farmland','vine','poppy','dandelion','oak_leaves','acacia_leaves','dark_oak_leaves'}
 d={}
 for (x,y,z),(n,p) in v.items():
  interior=(146<=x<=152 and 46<=z<=58) if fletcher else (153<=x<=157 and 89<=z<=93)
  if y==low and interior and n in natural:
   d[x,y,z]=('spruce_planks' if fletcher else 'oak_planks',{});continue
  if y<=low+1 and not interior and n in natural:continue
  if n in {'dirt_path','water','short_grass','tall_grass','fern','rose_bush','lilac','sunflower','wheat','farmland'}:continue
  if n=='chain':n='iron_chain'
  # Map lamp blocks hung over streets and a neighbouring hillside watchwall
  # were outside the structure; remove just those severed posts at its contour.
  if fletcher:
   if z in (45,59) and y<low+3:continue
   if x==144 and (z<48 or z>56) and y<=low+4:continue
   if x>=153 and (z<47 or z>57) and y<low+4:continue
  else:
   if z==87 and y<low+3:continue
   if z==95 and y<low+2:continue
  d[x,y,z]=(n,p)
 d=largest(d)
 def put(x,y,z,n,**p):d[x,y,z]=(n,p)
 if fletcher:
  # Source has its own intact pavement elsewhere in the town. Reinstate only the
  # earth and crafted flooring under these two particular doors and their rooms.
  for z in range(48,57):
   for x in range(146,153):
    if (x,low,z) not in d:put(x,low,z,'oak_planks')
  for z in (51,52,53):
   for x in (152,153):
    if (x,low,z) not in d:put(x,low,z,'andesite')
 else:
  # One original cottage stood on a raised terrace. The house itself is intact.
  # On a free-standing lot carry its front porch and back step down to the local grade.
  for z in range(89,94):
   for x in range(153,158):
    if (x,low,z) not in d:put(x,low,z,'oak_planks')
  for z in (90,91,92):
   for x in (151,152,158):
    if (x,low,z) not in d:put(x,low,z,'stone_bricks')
 for (x,y,z),(n,p) in list(d.items()):
  if y==low+1 and n in ('oak_log','stone_bricks','mossy_stone_bricks','cobblestone','mossy_cobblestone','stripped_oak_wood','oak_wood','mud_bricks') and (x,low,z) not in d:put(x,low,z,'stone_bricks')
 m=normal(d,*base,q)
 # Independent critique in player view: keep an unmistakeable entrance for the
 # two different uses, and the domestic cot visible from the compact rear door.
 for pos,(n,props) in list(m.items()):
  x,y,z=pos
  if n=='iron_bars' and y>6:del m[pos]  # remove the author's thin ridge pins on both houses
  elif not fletcher and ('pumpkin' in n or y>=9 and (n=='campfire' or n.endswith('_trapdoor'))):
   del m[pos] # decorative originals turned a chimney-pot into a conspicuous square lid
  elif not fletcher and z<=-1 and y==1 and n.endswith('_fence_gate'):del m[pos]
 if fletcher:
  # Move one of the source's *actual* fletching tables under its workshop awning;
  # the neighbouring front door opens directly to the stairs and living loft.
  m[-3,1,-1]=m.pop((-1,1,5));m[-3,0,-1]=('stone_bricks',{})
  # Narrow four-riser oak stair. The exact original upper beds remain where placed.
  for level,x in enumerate(range(-3,1),1):
   for j in range(1,level):m[x,j,3]=('oak_planks',{})
   m[x,level,3]=('oak_stairs',dict(facing='east',half='bottom',shape='straight',waterlogged='false'))
   for y in (level+1,level+2,level+3):m.pop((x,y,3),None)
  # Clear the standing person's head under the landing, not the street lintel.
  m.pop((-3,4,3),None)
 return m
def build(archive,key):
 *_rest,roles,fams=CROPS[key]
 return export(prepared(archive,key),key,'LostInMC: Abandoned Village Returned to Glory (2025), adapted individual building; https://www.youtube.com/@lostinminecraft_ ; META-INF/licenses/LostInMC-village-buildings.txt.',roles,fams,None)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('map');p.add_argument('ids',nargs='*');a=p.parse_args()
 for k in a.ids or CROPS:build(a.map,k)
