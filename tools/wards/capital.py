"""Original lowland city series. +z is inward, y=0 is the pavement surface."""
from citadels import Model,octagon
from houses import A,json,math
stone='stone_bricks';chalk='calcite';cut='polished_diorite';trim='chiseled_quartz_block';cap='polished_diorite_slab'
red='bricks';tile='brick_stairs';wood='dark_oak_planks';beam='stripped_dark_oak_log'
copper='waxed_oxidized_cut_copper';gold='waxed_copper_block';slate='deepslate_tiles'
light='ochre_froglight';ice='light_blue_stained_glass';amber='yellow_stained_glass';blue='blue_stained_glass';ruby='red_stained_glass'
class Guild(Model):
 def __init__(self,name,w,d,role):
  super().__init__(name,w,d,role)
  self.name='v07_23_'+name
  for x in range(-w//2+1,w//2+1):
   for z in range(d):self.put(x,0,z,cut if (x+z)%4 else 'polished_andesite')
 def save(self):
  b=super().save();b.update(source='Original Terra Settlements 0.23',families=['CITY23'],contexts=['city23'])
  return b
 def hole(self,x,y,z):self.V.pop((x,y,z),None)
 def stair(self,x,y,z,facing,mat='polished_diorite_stairs',top=False):
  self.put(x,y,z,mat,facing=facing,half='top' if top else 'bottom')
 def pilaster(self,x,z,h,base=0):
  for y in range(base+1,h+1):self.put(x,y,z,trim if y in [base+2,h-1] else cut if y in [base+1,h] else chalk)
 def arch(self,x,y,z,r,h,frame=chalk):
  for u in range(-r,r+1):
   spring=h-max(0,abs(u)-1)
   for dy in range(1,h+1):
    if dy>=spring or abs(u)==r:self.put(x+u,y+dy,z,frame if dy!=h or u else trim)
    else:self.hole(x+u,y+dy,z)
   if 0<abs(u)<r:self.stair(x+u,y+spring-1,z,'east' if u>0 else 'west',top=True)
 def spire(self,x,y,z,r,h):
  for j in range(h):
   a=max(0,round((r+.15)*(1-j/h)**1.32))
   for u in range(-a,a+1):
    for v in range(-a,a+1):
     if octagon(u,v,a) and (abs(u)+abs(v)>=a-1 or j==0):
      b=gold if j in (0,h-2) else copper if u==0 or v==0 or j==3 else slate
      self.put(x+u,y+j,z+v,b)
  self.put(x,y+h,z,'gold_block');self.put(x,y+h+1,z,'dark_oak_fence');self.put(x,y+h+2,z,'lantern')
 def lancet(self,x,y,z,height,side=False):
  for u in range(-1,2):
   for j in range(height-abs(u)):
    b=amber if (j+u)%6==0 else ice if u else blue
    if j in (0,height-abs(u)-1):b=cut
    self.put(x if side else x+u,y+j,z+u if side else z,b)
 def rose(self,x,y,z,r,side=False):
  for u in range(-r-1,r+2):
   for v in range(-r-1,r+2):
    d=math.hypot(u,v)
    if d>r+.65:continue
    b=trim if d>=r-.18 else cut if d>r-1 or u*v==0 or abs(u)==abs(v) else [blue,ice,ruby,amber][int(d+abs(u))%4]
    if d<1.1:b=amber
    self.put(x if side else x+u,y+v,z+u if side else z,b)
 def chandelier(self,x,y,z):
  for h in range(y-3,y):self.put(x,h,z,'iron_chain')
  self.put(x,y-4,z,gold)
  for a,b in [(-1,0),(1,0),(0,-1),(0,1)]:
   self.put(x+a,y-4,z+b,'dark_oak_fence')
   self.put(x+a,y-5,z+b,'lantern',hanging='true')
 def flag(self,x,y,z):
  for q in range(5):self.put(x,y+q,z,'dark_oak_fence')
  for q in range(1,5):
   self.put(x+q,y+4,z,'green_wool' if q!=2 else 'white_wool')
   if q<4:self.put(x+q,y+3,z,'green_wool')
  self.put(x,y+5,z,'lantern')
 def flight(self,x,y,z,h):
  for u in range(x,x+2):
   for j in range(1,h+1):
    for k in range(1,4):self.hole(u,y+j+k,z+j)
    self.stair(u,y+j,z+j,'south','dark_oak_stairs')
    if j>1:self.put(u,y+j-1,z+j,wood)
   for dy in (1,2):
    self.hole(u,y+dy,z);self.hole(u,y+h+dy,z+h+1)

def cathedral():
 m=Guild('cathedral',33,38,23);p=m.put
 # Nave and side aisles, cut-back choir and transept arms.
 def edge(z):return 15 if 16<=z<=24 else 12 if z<=30 else 12-(z-30)
 for z in range(2,38):
  a=edge(z)
  for x in range(-a,a+1):
   for y in range(1,17):
    if z in [2,37] or abs(x)==a or (z in [16,24] and abs(x)>=12):
     p(x,y,z,stone if y<3 else cut if y in (3,14,16) else chalk)
   if z in (2,37) and abs(x)<=6:
    for y in range(17,33-abs(x)):p(x,y,z,cut if y==24 else chalk)
   if abs(x)<=1 and z<32:p(x,1,z,'red_carpet')
   if 7<=abs(x)<=a:
    y=21-(abs(x)-7)
    m.stair(x,y,z,'west' if x>0 else 'east',tile)
   if abs(x)==6:
    for y in range(16,26):p(x,y,z,trim if y in (16,24) else chalk)
   if abs(x)<=7:
    if abs(x)==0:p(x,33,z,copper)
    else:m.stair(x,33-abs(x),z,'west' if x>0 else 'east',tile)
  for sign in [-1,1]:
   if z in [7,12,16,24,29,33]:
    m.pilaster(6*sign,z,23)
    for u in range(1,6):
     p(sign*(6-u),24+u,z,cut)
     p(sign*(6-u),23+u,z,chalk)
   if z in [10,14,19,22,27,31]:m.lancet(sign*6,17,z,7,True)
   if z in [10,14,27]:
    m.lancet(sign*12,4,z,10,True)
    for v in [-1,0,1]:
     m.stair(sign*13,3,z+v,'west' if sign>0 else 'east',top=True)
     p(sign*13,14-abs(v),z+v,copper)
   if z in [7,12,16,24,29]:
    # Flying buttresses step across the aisle roofs to separate piers.
    m.pilaster(sign*14,z,18)
    for u in range(7,15):
     p(sign*u,31-u,z,cut);p(sign*u,30-u,z,chalk)
    m.spire(sign*14,18,z,1,5)
   if z in [8,10,12,14,25,27,29]:
    for u in range(2,6):m.stair(sign*u,1,z,'north','dark_oak_stairs')
 # Crossing with its own copper lantern and transept windows.
 for sign in [-1,1]:
  for x in range(7,17):
   for v in range(-5,6):
    if x==15:
     for y in range(14,24-abs(v)):p(x*sign,y,20+v,chalk)
    p(sign*x,24-abs(v),20+v,red if v else copper)
  m.rose(15*sign,14,20,4,True)
  for v in (18,22):m.lancet(15*sign,2,v,8,True)
  for v in range(17,24):
   p(16*sign,10,v,cap,type='top')
   p(16*sign,21-abs(20-v),v,copper)
  for v in [17,20,23]:m.pilaster(16*sign,v,9)
  for v in (16,24):m.pilaster(16*sign,v,21);m.spire(16*sign,22,v,0,3)
 m.spire(0,33,20,4,11)
 # Westwork with recessed portals, bell openings and a tracery wheel.
 for x in range(-7,8):
  for z in (0,1):
   for y in range(1,26-abs(x)//2):p(x,y,z,chalk if y not in [3,11,24] else cut)
  p(x,26-abs(x),-1,copper)
 p(0,26,0,cut)
 for z in (0,1,2):m.arch(0,0,z,4,10)
 for x in (-6,-4,4,6):m.pilaster(x,-1,22 if abs(x)==6 else 11)
 for u in range(-4,5):
  for y in range(11,16-abs(u)):p(u,y,-1,chalk)
  p(u,16-abs(u),-1,copper)
 for z in (0,1,2):m.rose(0,19,z,5)
 for x in range(-6,7):
  for y in range(25,33-abs(x)):p(x,y,1,chalk)
  p(x,33-abs(x),1,cut)
 m.lancet(0,25,1,6)
 for sign in (-1,1):
  tx=sign*10
  for x in range(tx-4,tx+5):
   for z in range(0,9):
    for y in range(1,34):
     w=4 if y<26 else 3
     if max(abs(x-tx),abs(z-4))==w:
      p(x,y,z,cut if y in (1,2,10,17,25,32) else chalk)
     if y in [10,18,26,33] and max(abs(x-tx),abs(z-4))<=w:p(x,y,z,cut)
  for dx in (-4,4):
   for zz in (0,8):
    m.pilaster(tx+dx,zz,28);m.spire(tx+dx,29,zz,1,6)
  for y,h in [(3,7),(11,7),(18,7),(27,6)]:
   m.lancet(tx,y,1 if y>26 else 0,h)
   m.lancet(tx+sign*(3 if y>26 else 4),y,4,h,True)
  for dx in [-3,3]:
   m.pilaster(tx+dx,-1,25);m.spire(tx+dx,26,-1,1,5)
  for y in [10,17,25]:
   for dx in range(-4,5):p(tx+dx,y,-1,cap,type='top')
  # Recess the belfry lights behind moulded cornices on all four faces.
  for y in [10,17,25]:
   for dz in range(-4,5):
    p(tx+sign*5,y,4+dz,cap,type='top')
    p(tx+dz,y,9,cap,type='top')
  for y in [3,11,18]:
   for j in range(-2,3):
    p(tx+j,y+6-abs(j),-1,cut if j else trim)
    p(tx+sign*5,y+6-abs(j),4+j,cut if j else trim)
   for j in [-2,2]:
    for q in range(y,y+5):
     p(tx+j,q,-1,cut if q==y else chalk)
     p(tx+sign*5,q,4+j,cut if q==y else chalk)
  m.spire(tx,34,4,4,14)
  for y in range(1,34):p(tx,y,6,'ladder',facing='north');p(tx,y,7,stone)
  for y in range(1,5):
   for x in range(6,9):m.hole(sign*x,y,5)
  for z in [12,16,24,29]:
   p(sign*7,9,z,beam);p(sign*7,8,z,'lantern',hanging='true')
  for x in (sign*3,sign*5):
   p(x,3,-1,cut);p(x,4,-1,'lantern')
 for z in [12,21,29]:
  m.chandelier(0,29,z)
  for y in range(29,33):p(0,y,z,'iron_chain')
 for u in range(-4,5):
  for z in range(32,37):p(u,1,z,cut)
  p(u,2,35,wood)
  if u%2==0:p(u,3,35,'lantern')
 for u in [-3,0,3]:m.lancet(u,5,37,10)
 p(0,2,33,'lectern')
 return m.save()

def civic(name):
 palace=name=='palace';court=name=='court';guild=name=='exchange'
 w,d,h,role={'palace':(35,27,18,32),'court':(29,23,13,31),'exchange':(29,21,13,24)}[name]
 m=Guild(name,w,d,role);p=m.put;a=w//2-1;rear=d-2
 # Two-storey gallery, inlaid floors and a sheltered passage behind it.
 for x in range(-a,a+1):
  for z in range(1,rear+1):
   for y in range(1,h+1):
    if y in (7,13,h):
     p(x,y,z,wood if 4<z<rear and abs(x)<a else cut)
    if abs(x)==a or z in [1,4,rear]:
     b=cut if y in (1,7,13,h) else chalk if y<8 or not guild else red
     if y not in (1,7,13,h):
      if abs(x)==a and z%4 in (1,2) and z>=5 or z in (1,4,rear) and x%4 in (1,3):
       if y in [3,4,5,9,10,11,15,16]:b=ice
       if y in [6,12,17]:b=amber
     p(x,y,z,b)
   if z>=5 and abs(x)<a:
    p(x,0,z,'polished_andesite' if (x+z)%2 else cut)
    if abs(x)<=1 and z<rear-1:p(x,1,z,'green_carpet' if not court else 'red_carpet')
 # The four-block bays are structural, and can be crossed on foot.
 for x in range(-a+2,a-1,4):
  m.arch(x,0,1,2,7)
  for y in range(8,h):
   if y not in [12,13,17]:
    for u in [-1,0,1]:p(x+u,y,1,amber if y in (11,16) else ice if u else cut)
  p(x,7,0,trim);p(x,6,0,'lantern',hanging='true')
  for z in [1,rear]:
   for y in [8,13,h]:p(x,y,z,trim)
  for z in [7,rear-4]:
   if 4<=abs(x)<a-3:m.pilaster(x,z,6);m.pilaster(x,z,12,7)
 for x in range(-a,a+1,4):
  m.pilaster(x,0,h)
  for z in (0,rear):
   for y in (7,13,h):p(x,y,z,trim)
  if not court:
   for y in range(h+1,h+4):p(x,y,0,chalk)
   m.spire(x,h+4,0,0,2)
 for x in range(-a,a+1):
  for y in (7,13,h):p(x,y,0,cut)
  if not court:p(x,h+1,1,'polished_diorite_slab')
  for z in range(1,rear+1):
   r=min(a-abs(x),z-1,rear-z,6)
   # Continuous timber decking under the hip roofs. Glazed ridge lights.
   if r:p(x,h+r,z,wood)
   if r==0:p(x,h+1,z,copper)
   elif r==6:
    p(x,h+7,z,copper if abs(x)%5==2 or z%5==2 else ice)
   else:
    face=('west' if x>0 else 'east') if a-abs(x)==r else ('south' if z-1==r else 'north')
    m.stair(x,h+1+r,z,face,tile)
  if x%4==0 and abs(x)<a-2 and not court:
   for u in range(-1,2):
    for z in range(2,6):
     for y in range(h+2,h+6-abs(u)):
      p(x+u,y,z,ice if u==0 and y<h+5 else chalk)
     p(x+u,h+6-abs(u),z,copper)
 for sign in [-1,1]:
  for z in range(4,rear,4):
   m.pilaster(sign*(a+1),z,h)
   if not court:p(sign*(a+1),h+1,z,'stone_brick_slab')
  # Repeated sill and drip mould courses around the return façades.
  for z in range(1,rear+1):
   for y in (7,13,h):
    p(sign*(a+1),y,z,trim if z%4==0 else cap,**({} if z%4==0 else {'type':'top'}))
   if z>=5 and z%4 in [1,2]:
    for y in ([2,8,14] if palace else [2,8]):
     m.stair(sign*(a+1),y,z,'east' if sign<0 else 'west',top=True)
     p(sign*(a+1),y+4,z,copper if (z+1)%8<4 else cut)
  for z in [rear-1,5]:
   for y in range(1,7):
    for u in range(3,8):
     if y<=3 and z!=5:p(sign*u,y,z,'bookshelf')
  for x in (sign*6,sign*9):
   for z in range(9,rear-5,3):
    m.stair(x,1,z,'east' if sign<0 else 'west','dark_oak_stairs')
    p(x,8,z,'bookshelf' if not court else 'dark_oak_planks')
  for z in [7,13,rear-3]:
   p(3*sign,6,z,'iron_chain');p(3*sign,5,z,'lantern',hanging='true')
   p(3*sign,12,z,'iron_chain');p(3*sign,11,z,'lantern',hanging='true')
  x=sign*(a-3)
  m.flight(x if sign<0 else x-1,0,7,7)
  if palace:m.flight(sign*8-(1 if sign>0 else 0),7,8,6)
 for z in (0,1,4):m.arch(0,0,z,3,7)
 for x in range(-a+2,a-1,4):
  if abs(x)<4:continue
  for u in [-1,0,1]:
   p(x+u,8,0,cap,type='bottom')
   p(x+u,12,0,copper if u else trim)
  if guild:
   for u in (-1,0,1):
    p(x+u,5,-1,'green_wool' if u else 'white_wool')
    m.stair(x+u,5,-2,'south','brick_stairs')
   for u in [-1,1]:
    p(x+u,4,-1,beam);p(x+2*u,5,-1,beam);p(x+2*u,5,0,cut)
   p(x,4,-1,'lantern',hanging='true')
 # Tribunal with a deep pediment, six columns and a domed skylight.
 if court:
  for x in range(-10,11):
   for z in [-1,0]:
    for y in range(14,20-abs(x)//2):p(x,y,z,chalk)
    p(x,20-abs(x)//2,z,copper)
   for z in [-2,-1,0,1]:p(x,13,z,cut)
   if x in (-9,-6,-3,3,6,9):
    m.pilaster(x,-2,13);p(x,12,-2,trim)
   p(x,14,-2,cap,type='top')
  m.rose(0,16,-1,2)
  for y in range(19,29):
   r=6 if y<23 else round(6*math.sqrt(max(0,1-((y-22)/7)**2)))
   for x in range(-r,r+1):
    for v in range(-r,r+1):
     if not octagon(x,v,r):continue
     if y>22 or not octagon(x,v,r-1):p(x,y,12+v,copper if y>=23 else cut if y==22 else ice if (x+v)%2 else chalk)
  m.spire(0,29,12,2,3)
  for x in range(-5,6):p(x,1,rear-4,wood);p(x,2,rear-3,wood)
  for x in (-3,0,3):p(x,3,rear-3,'lectern')
  for x in [-8,8]:
   m.banner(x,11,0,'green')
  for z in (9,11,13):
   for x in (-4,-3,3,4):m.stair(x,1,z,'north','dark_oak_stairs')
 else:
  # Main civic tower with a clock dial and a pierced copper lantern.
  tx=0 if palace else -6;top=32 if palace else 27
  for u in range(-4,5):
   for v in range(-4,5):
    for y in range(h+1,top+1):
     if max(abs(u),abs(v))==4 or y==top:
      p(tx+u,y,5+v,cut if y in [h+1,top-5,top] else chalk if y<top-4 or (u+v)%2==0 else amber)
    if abs(u)==4 and abs(v)==4:m.spire(tx+u,top+1,5+v,1,4)
  for u in range(-4,5):
   for v in range(-4,5):
    q=math.hypot(u,v)
    if q<4.2:p(tx+u,top-9+v,0,slate if q>=3.5 or u==0 and v>=0 or v==0 and 0<=u<=2 else gold if q>2.8 else chalk)
  m.spire(tx,top+1,5,4,9 if palace else 7)
  if palace:
   for sign in (-1,1):
    cx=sign*13
    for u in range(-3,4):
     for v in range(-3,4):
      for y in range(18,24):
       if max(abs(u),abs(v))==3 or y==23:p(cx+u,y,v+5,cut if y in [18,23] else chalk if u%2==0 else ice)
    m.spire(cx,24,5,3,7)
   for x in range(-5,6):
    for z in [-2,-1,0]:p(x,7,z,cut)
    p(x,8,-2,'dark_oak_fence',east='true',west='true')
   for x in [-5,5]:m.pilaster(x,-2,7)
   for x in [-4,4]:m.banner(x,13,-1,'green')
   for x in [-5,5]:
    for z in [-1,0]:p(x,8,z,'dark_oak_fence',north='true',south='true')
   for z in (10,16,21):
    for x in (-5,5):
     m.chandelier(x,19,z)
     p(x,18,z,trim)
   for x in (-12,-8,8,12):m.banner(x,17,-1,'green')
   for x in range(-4,5):p(x,14,rear-4,wood);p(x,15,rear-4,'green_carpet')
  else:
   # The guild carries the city's colours and a hoist below its gable.
   for x in range(4,13):
    for z in [0,1]:
     for y in range(h+1,h+10-abs(x-8)):
      p(x,y,z,red if x%3 else chalk)
    p(x,h+10-abs(x-8),0,copper)
   for z in (0,1):m.rose(8,h+4,z,2)
   for z in [-2,-1,0]:p(8,h+8,z,beam,axis='z')
   p(8,h+7,-2,'iron_chain');p(8,h+6,-2,'lantern',hanging='true')
   for x in [-9,9]:
    for z in range(7,14):
     p(x,1,z,'barrel',facing='up');p(x,2,z,'green_wool' if z%2 else 'white_wool')
 for x in (-2,2):
  p(x,1,rear-2,'bookshelf');p(x,2,rear-2,'lantern')
 return m.save()

def fountain():
 m=Guild('fountain',11,11,34);p=m.put
 for x in range(-5,6):
  for v in range(-5,6):
   r=math.hypot(x,v)
   if r<4.6:p(x,1,5+v,cut if r>3.45 else 'water')
   if r<2.4:p(x,2,5+v,'polished_diorite_slab')
 for y in range(1,7):p(0,y,5,trim if y%2 else cut)
 for x,z in [(-4,1),(4,1),(-4,9),(4,9)]:
  for y in [1,2,3]:p(x,y,z,'dark_oak_fence')
  p(x,4,z,'lantern')
 m.spire(0,7,5,1,3)
 return m.save()

def cottage(i):
 w=9 if i%2 else 7;d=10 if i%3 else 9;a=w//2
 m=Guild('croft_'+str(i),w,d,29);p=m.put
 wall=['calcite','white_terracotta','stripped_oak_log','smooth_sandstone'][i%4]
 accent=['green','red','yellow','blue'][i%4]
 for x in range(-a,a+1):
  for z in range(d):
   p(x,0,z,wood)
   if abs(x)<a and 0<z<d-1:continue
   for y in range(1,5):
    b=beam if y==4 or x%3==0 and z in (0,d-1) or abs(x)==a and z%4==0 else stone if y==1 else wall
    if y in (2,3) and (abs(x)==2 and z in (0,d-1) or abs(x)==a and z in (2,6)):b='glass'
    p(x,y,z,b)
 for x in range(-a-1,a+2):
  y=5+a-abs(x)
  for z in range(-1,d+1):
   if z in (0,d-1):
    for j in range(5,y):p(x,j,z,wall if x else beam)
   if x:m.stair(x,y,z,'east' if x<0 else 'west',tile if i%3 else 'dark_oak_stairs')
   else:p(x,y,z,'brick_slab')
 for y in [1,2]:p(0,y,0,'dark_oak_door',facing='north',half='lower' if y==1 else 'upper',hinge='left')
 for x in range(-1,2):p(x,3,-1,'dark_oak_slab',type='bottom')
 for x in (-2,2):
  p(x,1,-1,'dark_oak_planks');p(x,2,-1,'potted_fern' if x<0 else 'potted_poppy')
 for y in range(1,4):p(-a,y,-1,'dark_oak_fence')
 p(a,1,-1,'barrel');p(a,2,-1,'lantern')
 for z,part in [(3,'foot'),(4,'head')]:p(1-a,1,z,accent+'_bed',part=part,facing='south')
 for y in range(1,9):p(a-1,y,d-3,red)
 p(a-1,9,d-3,'brick_wall');p(a-1,10,d-3,'stone_brick_slab')
 p(a-1,1,d-4,'smoker');p(a-1,1,3,'crafting_table');p(1,1,d-2,'chest',facing='north')
 p(0,1,d-2,'barrel');p(0,2,d-2,'lantern')
 model=m.save();model['spawn']=[0,1,1]
 return model
def orchard(i):
 m=Guild('orchard_'+str(i),5,5,39);p=m.put
 for x in range(-2,3):
  for z in range(5):
   p(x,0,z,'grass_block' if z or abs(x)==2 else 'polished_andesite')
   if z==4 or abs(x)==2 and z>=2:
    p(x,1,z,'flowering_azalea_leaves' if (x+z+i)%4==0 else 'oak_leaves',persistent='true')
 for y in range(1,6+i):p(0,y,2,'oak_log')
 for y in range(3+i,8+i):
  for x in range(-2,3):
   for v in range(-2,3):
    if x*x+v*v+(y-5-i)**2>6 or x==v==0 and y<6+i:continue
    if y==3+i and abs(x)+abs(v)>1:continue
    p(x,y,2+v,'flowering_azalea_leaves' if (x+v+y+2*i)%5==0 else 'oak_leaves',persistent='true')
 for x in (-1,0,1):m.stair(x,1,1,'south','dark_oak_stairs')
 for x in [-2,2]:
  p(x,1,1,'dark_oak_planks')
  p(x,2,1,'potted_fern' if x<0 else 'lantern')
 return m.save()
def generate():
 models=[cathedral(),civic('palace'),civic('court'),civic('exchange'),fountain(),orchard(0),orchard(1),*[cottage(i) for i in range(8)]]
 files=[f for f in json.loads((A/'index.json').read_text()) if not f.startswith('v07_23_')]
 known={'minecraft:red_stained_glass'}|{s['Name'] for fname in files for s in json.loads((A/fname).read_text())['palette']}
 for m in models:
  print(m['id'],m['height'],len(m['blocks'])//4)
  assert m['height']<=50 and all(s['Name'] in known for s in m['palette']),[s for s in m['palette'] if s['Name'] not in known]
  name=m['id']+'.json';files.append(name);(A/name).write_text(json.dumps(m,separators=(',',':')))
 (A/'index.json').write_text(json.dumps(files,indent=2)+'\n')
if __name__=='__main__':generate()
