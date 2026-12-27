#!/usr/bin/env python3
"""Dimetric reconstruction from saved FULL chunk blocks; not a screenshot."""
import json,os,pathlib,random,sys
from PIL import Image,ImageDraw,ImageFont
DEP=pathlib.Path(os.environ.get('TERRA_DEPS',pathlib.Path(__file__).resolve().parents[2]/'alpina7-deps'))
sys.path.insert(0,str(DEP))
from mca_reader import chunk,block
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
C={'grass_block':(116,155,82),'snow':(238,246,249),'snow_block':(238,246,249),'ice':(149,186,217),'packed_ice':(137,185,217),'water':(66,126,180),'dirt':(128,93,65),'podzol':(125,94,59),'coarse_dirt':(145,110,79),'packed_mud':(173,138,99),'sand':(213,199,147),'stone':(126,127,124),'cobblestone':(133,132,125),'andesite':(141,145,145),'gravel':(137,131,129),'calcite':(226,223,215),'white_terracotta':(215,195,181),'stone_bricks':(150,145,140),'dark_oak_stairs':(80,60,45),'dark_oak_slab':(84,62,47),'dark_oak_planks':(97,72,48),'spruce_planks':(141,105,66),'spruce_stairs':(114,83,60),'spruce_slab':(114,83,60),'spruce_log':(93,71,55),'stonecutter':(173,171,168),'red_wool':(160,55,48),'blue_wool':(66,99,151),'white_wool':(239,228,210),'lantern':(235,178,82),'sea_lantern':(168,222,215),'wheat':(166,164,50),'carrots':(112,159,61),'beetroots':(110,135,55),'farmland':(110,78,55),'glass':(154,188,198),'brick_stairs':(153,89,72),'brick_slab':(153,89,72),'bricks':(144,83,72),'hay_block':(204,170,54),'barrel':(124,92,55),'chest':(180,126,54)}
def c(b,x,y,z,f):
 b=b.split(':')[-1]
 if b in C:col=C[b]
 elif b.endswith('_leaves'):col=(67,111,60) if b.startswith('spruce') else (87,142,55)
 elif b.endswith('_log') or b.endswith('_wood'):col=(116,89,60)
 elif b.endswith(('_planks','_fence','_stairs','_slab','_door','_trapdoor')):col=(145,108,71)
 elif b.endswith('_terracotta'):col=(191,131,99)
 elif b.endswith('_stained_glass'):col=C['glass']
 elif b.endswith('_wall'):col=(135,131,126)
 elif b.endswith('_ore'):col=C['stone']
 elif b in ('moss_block','fern','moss_carpet'):col=(99,140,67)
 elif b in ('bedrock','tuff','cobbled_deepslate'):col=(94,93,89)
 else:col=(156,143,120)
 noise=((x*18763)^ (y*36627) ^(z*78371))%15-7
 return tuple(max(0,min(255,round((q+noise)*f))) for q in col)
skip={'minecraft:air','minecraft:cave_air','minecraft:void_air','minecraft:short_grass','minecraft:tall_grass','minecraft:fern','minecraft:large_fern','minecraft:seagrass','minecraft:tall_seagrass','minecraft:dead_bush','minecraft:vine','minecraft:snow'}
def render(run, name):
 reg=str(run/'smoke-world/dimensions/minecraft/overworld/region')
 what,px,pz=next(v for v in json.loads((run/'points.json').read_text()) if v[0]==name)
 p=next(s for cx in range(px//16-1,px//16+2) for cz in range(pz//16-1,pz//16+2)
     if (n:=chunk(reg,cx,cz)) for k,s in n.get('structures',{}).get('starts',{}).items() if k==f'terra_settlements:{name}')
 ps=p['Children'];center=next(pp for pp in ps if pp['Role']==11);minx,minz,maxx,maxz=[f(p['BB'][i] for p in ps)+v for i,f,v in [(0,min,-5),(2,min,-5),(3,max,5),(5,max,5)]]
 ymin=max(-55,min(p['BB'][1] for p in ps)-22);ymax=max(p['BB'][4] for p in ps)+18
 tiles={};sx=6;sz=3;sy=5
 for x in range(minx,maxx+1):
  for z in range(minz,maxz+1):
   n=chunk(reg,x//16,z//16)
   if not n or n.get('Status') not in ('full','minecraft:full'):continue
   for y in range(ymax,ymin-1,-1):
    b=block(reg,x,y,z)[0]
    if b not in skip:
     tiles[x,z]=(y,b);break
 assert tiles
 def avatar(x,y,z):return ((x-z)*sx,(x+z)*sz-y*sy)
 X=[];Y=[]
 for (x,z),(y,b) in tiles.items():
  q,w=avatar(x,y,z);X.append(q);Y.extend([w,w+26*sy])
 ox=44-min(X);oy=128-min(Y)
 def proj(x,y,z):
  a,b=avatar(x,y,z);return (a+ox,b+oy)
 img=Image.new('RGB',(max(X)-min(X)+90,max(Y)-min(Y)+194),(20,28,34));draw=ImageDraw.Draw(img)
 # Real visible voxel faces in three directions, including log and wall faces
 # underneath non-solid canopies and eaves. Do not invent solid columns.
 solid={}
 for (x,z),(hi,_) in tiles.items():
  for y in range(max(ymin,hi-28),hi+1):
   b=block(reg,x,y,z)[0]
   if b not in skip:solid[x,y,z]=b
 for x,y,z in sorted(solid,key=lambda a:(a[0]+a[2]+a[1]*.83,a[1],a[0])):
  b=solid[x,y,z]
  if b=='minecraft:water' and ((x,y+1,z) in solid and solid[x,y+1,z]=='minecraft:water'):continue
  if (x+1,y,z) not in solid:
   face=[proj(x+1,y+1,z),proj(x+1,y+1,z+1),proj(x+1,y,z+1),proj(x+1,y,z)]
   draw.polygon(face,fill=c(b,x,y,z,.65))
  if (x,y,z+1) not in solid:
   face=[proj(x,y+1,z+1),proj(x+1,y+1,z+1),proj(x+1,y,z+1),proj(x,y,z+1)]
   draw.polygon(face,fill=c(b,x,y,z,.8))
  if (x,y+1,z) not in solid:
   tile=[proj(x,y+1,z),proj(x+1,y+1,z),proj(x+1,y+1,z+1),proj(x,y+1,z+1)]
   draw.polygon(tile,fill=c(b,x,y,z,1.08))
 f1=ImageFont.truetype(BOLD,29);f2=ImageFont.truetype(FONT,17)
 titles={'village':'Деревня','market_town':'Рыночный городок','city':'Малый город'}
 draw.text((26,23),'Terra Settlements  ·  '+titles.get(what,what),font=f1,fill=(238,236,227))
 draw.text((27,68),f"Сид 12345   |   {center['X']}  {center['Y']}  {center['Z']}   |   {len(tiles):,} реальных колонок",font=f2,fill=(173,198,193))
 draw.text((27,img.height-33),'Изометрия сохранённого мира Minecraft 26.3. Не скриншот.',font=f2,fill=(173,198,193))
 return img
if __name__=='__main__':
 render(pathlib.Path(sys.argv[1]).resolve(),sys.argv[2]).save(sys.argv[3])
