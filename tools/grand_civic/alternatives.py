"""Structural bases for two original city institutions with fundamentally different masses and routes.
The w/d envelope matches its 0.24 counterpart, NOT the built floor mask.
"""
from geometry import *
local='tuff_bricks';pale='polished_tuff';marl='smooth_sandstone';flint='deepslate_bricks';clay='terracotta';lime='white_terracotta';red='bricks';rain='waxed_weathered_cut_copper';ashlar='stone_bricks'
def band(m,x0,x1,z0,z1,y,b):m.wall(x0,x1,z0,z1,y,y,b)
def arcade(m,ax,c,z,y,r=3,h=6,material=marl):m.opening(c if ax=='x' else z,z if ax=='x' else c,y,r,h,material,side=ax=='z')
def lanternpost(m,x,y,z):m.pillar(x,z,y,y+1,'stone_brick_wall');m.put(x,y+2,z,'lantern')
def bay(m,x,z,y,h,side=False,mat='cyan_stained_glass',sur=marl):
 m.opening(x,z,y,2,h,sur,side,mat)
 for i in [-1,1]:m.put(x if side else x+i,y+2,z+i if side else z,'cyan_stained_glass' if mat=='light_blue_stained_glass' else 'light_gray_stained_glass')
 m.put(x,y,z,'cut_sandstone');m.put(x,y+1,z,'cut_sandstone');m.put(x,y+h-1,z,'yellow_stained_glass')
def bench(m,x0,x1,z,y=1,facing='south'):
 for x in range(x0,x1+1):m.stair(x,y,z,facing,'spruce_stairs')
def floor(m,x0,x1,z0,z1,y,a,b):
 for x in range(x0,x1+1):
  for z in range(z0,z1+1):m.put(x,y,z,a if (x-z)%7 else b)
def cross_ties(m,x0,x1,z0,z1,y0,y1,axis='z'):
 for z in range(z0+3,z1,6):
  for x in range(x0+1,x1):
   u,v=(x,z) if axis=='z' else (z,x)
   dy=min(x-x0,x1-x);m.put(u,y0,v,beam,axis='x' if axis=='z' else 'z')
   if x%2==0 and y0+1+dy//2<y1:m.put(u,y0+1+dy//2,v,beam)

def signoria():
 m=Civic('signoria',53,36,32)
 # Italian civic palace, THREE wings around an open court; fourth side is only an open loggia.
 for lo,hi,z0,z1 in [(-23,-13,4,33),(12,23,4,33),(-13,12,23,33),(-13,12,4,9)]:
  floor(m,lo,hi,z0,z1,0,cream,'smooth_sandstone');m.wall(lo,hi,z0,z1,1,17,clay,stone);m.floor_at(lo,hi,z0,z1,9,wood);m.floor_at(lo,hi,z0,z1,18,'brick_slab');band(m,lo,hi,z0,z1,8,cream)
 # Stone paving is restricted to public circulation; air in inner court is genuine sky.
 floor(m,-13,12,9,24,0,'smooth_sandstone',sandstone);m.floor_at(-5,5,0,6,0,cream)
 for z in [4,9]:
  for x in (-9,-3,3,9):m.opening(x,z,1,3,7,cream)
  for x in (-9,-3,3,9):bay(m,x,z,11,4,False,'light_blue_stained_glass',marl)
 # Gate large enough for a procession; side passage crosses the courtyard to the rear square.
 for z in (4,9):m.opening(0,z,1,3,7,cream)
 for z in (23,33):m.opening(0,z,1,3,6,cream)
 for s in (-1,1):
  for z in (7,13,19,25,30):
   bay(m,23*s,z,4,4,True,'light_blue_stained_glass',sandstone);bay(m,23*s,z,11,5,True,'light_blue_stained_glass',sandstone)
   if z<24:m.opening(-13 if s<0 else 12,z,1,2,5,cream,True)
  for z in (13,19):m.stair(21*s,1,z,'north','dark_oak_stairs')
 for x in (-19,-14,-8,0,8,15,20):
  bay(m,x,33,11,5,False,'yellow_stained_glass',cream)
  if abs(x)>4:bay(m,x,33,3,4,False,'light_blue_stained_glass',cream)
 # Brick corbel gallery: read the shadow between oversailing wall walk and civic chambers.
 for x in range(-24,25):
  for z in (3,34):
   m.put(x,19,z,ash);m.put(x,20,z,red)
   if x%3!=1:m.pillar(x,z,21,22,red)
   if x%2==0:m.stair(x,18,z,'south' if z==3 else 'north','brick_stairs',True)
 for z in range(3,35):
  for x in (-24,24):
   m.put(x,19,z,ash);m.put(x,20,z,red)
   if z%3!=1:m.pillar(x,z,21,22,red)
   if z%2==0:m.stair(x,18,z,'east' if x<0 else 'west','brick_stairs',True)
 # Clock tower sits on the council wing rather than on the main portal. Three offsets, finally an open bell canopy.
 cx=-18;cz=10
 m.wall(cx-4,cx+4,cz-4,cz+4,1,42,local,ash)
 for z in [cz-4,cz+4]:m.opening(cx,z,1,2,5,ash)
 for y in (19,29,41):band(m,cx-5,cx+5,cz-5,cz+5,y,cream)
 for dx in range(-3,4):
  for dy in range(-3,4):
   rr=math.hypot(dx,dy)
   if rr<=3.35:m.put(cx+dx,34+dy,cz-5,bronze if rr>2.55 else flint if dx==0 and dy>=0 or dy==0 and dx>0 else ivory)
 for x in (cx-4,cx+4):
  for z in (cz-4,cz+4):m.pillar(x,z,42,49,cream)
 m.floor_at(cx-5,cx+5,cz-5,cz+5,42,ash);m.floor_at(cx-4,cx+4,cz-4,cz+4,49,wood)
 for u in range(-5,6):
  for v in range(-5,6):
   h=50+(5-max(abs(u),abs(v)));m.put(cx+u,h,cz+v,red if u*v else rain)
 m.pillar(cx,cz,55,59,'dark_oak_fence');m.put(cx+1,58,cz,'red_wool');m.put(cx+2,58,cz,'white_wool');m.put(cx+1,57,cz,'red_wool')
 m.ladder(cx-2,cz+3,1,43,'north',local);m.put(cx+1,48,cz,wood);m.put(cx+1,47,cz,'bell',attachment='ceiling',facing='north')
 # Freestanding inner stone stair beside council loggia, with a landing that pierces the wing wall.
 for j in range(1,10):
  for x in (8,9,10):m.stair(x,j,12+j,'south','sandstone_stairs');m.pillar(x,12+j,1,j-1,cream)
 m.floor_at(8,15,22,24,9,cream);m.fill(11,13,10,13,22,23,None);m.fill(8,14,10,13,23,23,None)
 # A cross-court council chamber, vote benches, guild arms and notarial library.
 for x in (-8,-4,4,8):
  bench(m,x-1,x+1,26,10,'south');bench(m,x-1,x+1,30,10,'north');m.put(x,15,32,'green_wool' if x<0 else 'red_wool')
 m.reading(0,10,32);m.rack(20,25,10,'bookshelf',3,6);m.register(17,10,30)
 for x in (-7,-2,3,8):m.pillar(x,23,10,16,beam)
 m.put(0,1,17,ash);m.put(0,2,17,'water_cauldron',level='3')
 for x,z in [(-11,11),(10,22)]:lanternpost(m,x,1,z)
 return m

def assize():
 m=Civic('assize',43,36,31)
 # Northern judicial hall growing from an old open market, with a timber upper courthouse
 # on a colonnade, adjoining brick stair tower and smaller cross gable of the recorder.
 floor(m,-16,16,2,30,0,'andesite','polished_andesite');m.floor_at(-3,3,0,3,0,ash)
 for z in [4,10,16,22,28]:
  for x in (-13,-5,5,13):
   m.pillar(x,z,1,1,ash);m.pillar(x,z,2,5,beam);m.put(x,6,z,'stripped_spruce_log')
   for s in (-1,1):m.stair(x+s,6,z,'east' if s>0 else 'west','dark_oak_stairs',True)
 for x in (-13,13):
  for z in range(3,30):m.put(x,7,z,beam,axis='z')
 m.floor_at(-14,14,3,29,8,wood);m.wall(-14,14,3,29,9,16,lime,wood)
 for x in (-14,-7,0,7,14):
  for z in [3,29]:m.pillar(x,z,9,17,beam)
 for z in (4,10,16,22,28):
  for s in (-1,1):
   m.pillar(s*14,z,9,16,beam);bay(m,s*14,z+2,11,4,True,'cyan_stained_glass',wood)
   # Brackets below the oversailing court chambers.
   m.stair(s*14,7,z,'east' if s<0 else 'west','spruce_stairs',True)
 for z in (3,29):
  for x in (-10,-4,4,10):bay(m,x,z,11,4,False,'light_blue_stained_glass',wood)
 # TWO gables on the long side, perpendicular to a continuous roof, with differing heights.
 m.gable(-14,14,3,29,17,'dark_oak_stairs',lime,rise=.65)
 for x,z0,z1 in [(-7,1,11),(8,16,30)]:
  m.wall(x-5,x+5,z0,z1,14,19,lime);m.gable(x-5,x+5,z0,z1,20,'brick_stairs',lime,rise=1)
  for z in [z0,z1]:
   for dx in [-5,-3,0,3,5]:m.pillar(x+dx,z,15,24-abs(dx),beam)
   bay(m,x,z,17,4,False,'yellow_stained_glass',wood)
 for z in (9,23):
  m.pillar(-3,z,22,29,red);m.pillar(-2,z,22,29,red);m.put(-3,30,z,'brick_wall');m.put(-2,30,z,'brick_wall')
 # A weatherproof records wing to the west remains entered at ground level.
 m.wall(-19,-8,17,31,1,6,tile,stone);m.floor_at(-19,-8,17,31,0,ash);m.floor_at(-19,-8,17,31,7,wood)
 m.opening(-12,17,1,2,4,ash);bay(m,-19,23,2,3,True,'light_blue_stained_glass',ash)
 m.rack(-17,20,1,'bookshelf',3,6);m.rack(-10,26,1,'barrel',2,3);m.reading(-13,1,28)
 # A broad sheltered upper entrance off the side of the old market, not a temple portico.
 for j in range(1,9):
  for x in [15,16,17]:m.stair(x,j,5+j,'south','stone_brick_stairs');m.pillar(x,5+j,1,j-1,stone)
 m.floor_at(14,17,14,17,8,ash);m.floor_at(13,17,4,14,0,ash);m.opening(14,15,9,2,5,wood,side=True)
 for x,z in [(17,13),(17,16)]:m.pillar(x,z,9,13,beam)
 for x in range(14,19):
  for z in range(12,18):m.put(x,15-(x-14)//2,z,slate)
 # Chambers: two facing rows, judge's assize dais at rear, recorder's desk to side.
 for z in (13,16,19,22):bench(m,-9,-3,z,9,'north');bench(m,3,9,z,9,'north')
 m.floor_at(-6,6,25,28,9,oak);bench(m,-5,5,27,10,'south');m.reading(0,10,25)
 m.register(-11,9,24);m.reading(8,1,12);m.rack(10,20,1,'barrel',2,3)
 return m

