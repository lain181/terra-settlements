"""Original curtain modules, gatehouses and residential castles for series 22."""
from houses import A,styles,lots,house
import json,math
class Model:
 def __init__(self,name,w,d,role):
  self.V={};self.floor=set();self.name='v07_22_'+name;self.w=w;self.d=d;self.role=role
 def put(self,x,y,z,b,**args):
  self.V[x,y,z]=(b,tuple(sorted(args.items())))
  if y==0:self.floor.add((x,z))
 def stone(self,x,y,z):
  t=(x*39+y*73-z*49+x*y*z)%37
  return 'cracked_stone_bricks' if t==0 else 'andesite' if t<3 else 'cobblestone' if y<2 and t<15 else 'stone_bricks'
 def masonry(self,x,y,z):self.put(x,y,z,self.stone(x,y,z))
 def save(self):
  pal={};blocks=[]
  for (x,y,z),s in sorted(self.V.items(),key=lambda b:b[0][1]):
   assert abs(x)<=self.w//2+1 and getattr(self,'front',-2)<=z<=self.d+1 and 0<=y<=getattr(self,'ceiling',50),(self.name,x,y,z)
   blocks.extend([x,y,z,pal.setdefault(s,len(pal))])
  return dict(id=self.name,source='Original Terra Settlements 0.22',roles=[self.role],families=['WARD22'],contexts=['ward22'],w=self.w,d=self.d,height=max(k[1] for k in self.V),floor_mask=[list(p) for p in sorted(self.floor)],palette=[dict(Name='minecraft:'+b,Properties=dict(props)) for b,props in pal],blocks=blocks)
 def banner(self,x,y,z,clr='red'):
  self.put(x,y,z,'stripped_dark_oak_log',axis='z')
  self.put(x,y-1,z,clr+'_wall_banner',facing='north')
 def pennant(self,x,y,z,direction=1):
  for h in range(5):self.put(x,y+h,z,'dark_oak_fence')
  for i in range(1,5):
   self.put(x+direction*i,y+4,z,'red_wool' if i!=2 else 'white_wool')
   if i<4:self.put(x+direction*i,y+3,z,'red_wool')
  self.put(x,y+5,z,'lantern')
 def cone(self,x,z,h,r,height):
  # Outflared octagonal eaves ending in a narrow spire.
  for k in range(height):
   radius=max(0,round((r+.35)*(1-k/height)**1.48-.16))
   prev=max(0,round((r+.35)*(1-(k+1)/height)**1.48-.16))
   for u in range(-radius,radius+1):
    for v in range(-radius,radius+1):
     if not octagon(u,v,radius):continue
     if max(abs(u),abs(v))<prev-1:continue
     mat='deepslate_bricks' if k in (0,3,height-3) else 'deepslate_tiles'
     if (u==0 or v==0) and k<height-3 and max(abs(u),abs(v))==radius:mat='waxed_oxidized_cut_copper'
     self.put(x+u,h+k,z+v,mat)
  self.put(x,h+height,z,'waxed_copper_block')
 def turret(self,x,z,r,top,peak=0,access=False,pole=0):
  for u in range(-r,r+1):
   for v in range(-r,r+1):
    if not octagon(u,v,r):continue
    edge=not octagon(u,v,r-1)
    for y in range(top+1):
     if y==0 or y==top or y%6==0 and not edge:self.masonry(x+u,y,z+v)
     if not edge:continue
     b=self.stone(x+u,y,z+v)
     if y in (1,top-2) or y%6==0:b='polished_andesite'
     if (u==0 or v==0) and y%6 in (3,4) and 2<y<top-2:b='yellow_stained_glass' if y%12<6 else 'light_blue_stained_glass'
     if (r>=4 and abs(u)==r-1 and abs(v)==r-1 and y>top-6):b='chiseled_stone_bricks'
     self.put(x+u,y,z+v,b)
    if edge and not peak:
     self.masonry(x+u,top+1,z+v)
     if (u+v)%2==0:
      self.masonry(x+u,top+2,z+v);self.put(x+u,top+3,z+v,'stone_brick_slab')
  if access:
   for y in range(1,top+1):
    self.put(x,y,z+r-1,'ladder',facing='north')
   if not peak:self.masonry(x,top+1,z+r)
  if peak:
   self.cone(x,z,top+1,r,peak)
   if pole:self.pennant(x,top+peak+2,z,pole)
   else:
    self.put(x,top+peak+2,z,'dark_oak_fence');self.put(x,top+peak+3,z,'lantern')
def octagon(x,z,r):return max(abs(x),abs(z))<=r and abs(x)+abs(z)<=r*2-(r+1)//2
def wall(rise,tower):
 # Each slice overlaps the previous one along the depth axis only.
 m=Model(('drum_' if tower else 'walk_')+str(rise),11,9+rise,36);p=m.put
 for x in range(-5,6):
  z=4+round(rise*(x+5)/10)
  for v in range(-2,3):
   for y in range(9):
    if y==7:p(x,y,z+v,'polished_andesite')
    elif y==8:p(x,y,z+v,'stone_bricks')
    else:m.masonry(x,y,z+v)
   if abs(v)==2:
    p(x,9,z+v,'stone_bricks')
    if x%3!=0:
     m.masonry(x,10,z+v);p(x,11,z+v,'stone_brick_slab')
  if x in [-4,0,4]:
   for y in range(7):m.masonry(x,y,z-3)
   p(x,7,z-3,'stone_brick_stairs',facing='south',half='bottom')
   if x==0:m.banner(x,6,z-4)
  if x in [-3,3]:
   p(x,8,z+3,'stone_brick_slab',type='top');p(x,9,z+3,'lantern')
 if tower:
  z=4+round(rise/2)
  # A flanking turret rises above the wall walk. Cut the connecting passage.
  m.turret(0,z,4,14,8,True)
  for x in range(-5,6):
   mid=4+round(rise*(x+5)/10)
   for v in [-1,0,1]:
    p(x,8,mid+v,'stone_bricks')
    for y in (9,10,11):m.V.pop((x,y,mid+v),None)
  m.banner(0,13,z-5)
 return m.save()
def bastion():
 m=Model('round',9,9,37);m.turret(0,4,4,15,0,False)
 for u in range(-4,5):
  for v in range(-4,5):
   if not octagon(u,v,4):continue
   if abs(u)<=1 or abs(v)<=1:
    m.put(u,8,4+v,'stone_bricks')
    for y in range(9,12):m.V.pop((u,y,4+v),None)
 for y in range(1,16):
  m.put(2,y,5,'ladder',facing='north');m.masonry(2,y,6)
 for y in (1,2,3):m.V.pop((0,y,8),None)
 return m.save()
def gate():
 m=Model('gate',15,9,38);p=m.put
 for side in (-1,1):
  m.turret(side*5,4,2,15,7,False)
  for x in range(3,8):
   for z in (1,7):
    for y in range(12):m.masonry(x*side,y,z)
  m.banner(side*5,11,0)
  for y in range(8,12):
   for x in range(3,8):
    for z in range(3,6):
     if y==8:p(side*x,y,z,'spruce_planks')
     else:m.V.pop((x*side,y,z),None)
  for y in range(1,4):
   m.V.pop((side*5,y,7),None);m.V.pop((side*5,y,6),None)
  for y in range(1,15):
   p(5*side,y,3,'ladder',facing='south');m.masonry(5*side,y,2)
 for x in range(-2,3):
  for z in range(1,8):
   for y in range(8-max(0,abs(x)-1),13):
    if y in (8,12) or y<8 or z in [1,7]:m.masonry(x,y,z)
   if z in (1,7):
    p(x,13,z,'stone_bricks')
    if x%2==0:p(x,14,z,'chiseled_stone_bricks')
   if z==2:p(x,7-max(0,abs(x)-1),z,'iron_bars')
  if x%2==0:p(x,10,1,'yellow_stained_glass')
 p(0,12,0,'chiseled_stone_bricks');p(0,11,0,'lantern',hanging='true')
 return m.save()
def castle(version):
 # A paved court, raised great hall with three flights, flanking turrets,
 # and an offset keep (or a pair of martial watchtowers).
 w,d=[(31,29),(25,24),(29,27)][version];a=w//2
 m=Model(['spire','watch','palace'][version],w,d,40);p=m.put
 width=a-6; front=d-14; end=d-2
 for x in range(-a,a+1):
  for z in range(d):
   if abs(x)>a-3 and (z<2 or z>=d-2) and abs(x)>a-1:continue
   p(x,0,z,'polished_andesite' if abs(x) in (2,6) or z==front-3 else m.stone(x,0,z))
 # Arcade and gallery around the approach.
 for sign in [-1,1]:
  for z in range(4,end):
   for x in range(a-3,a+1):
    u=x*sign
    if x==a:
     for y in range(1,9):m.masonry(u,y,z)
     if z%4==0:p(u,9,z,'stone_brick_slab')
    if x==a-3 and z%4==0:
     for y in range(1,7):m.masonry(u,y,z)
     for step in (-1,1):p(u,6,z+step,'stone_brick_stairs',facing='north' if step>0 else 'south',half='top')
    p(u,7,z,'stone_bricks')
    if x==a-3:p(u,8,z,'dark_oak_fence',north='true',south='true')
  for x in range(3,a-1):
   u=x*sign
   for y in range(1,10):
    for z in (2,4):m.masonry(u,y,z)
   p(u,10,2,'stone_bricks')
   if x%2==0:p(u,11,2,'stone_brick_slab')
   if x%4==0:
    p(u,9,1,'chiseled_stone_bricks');m.banner(u,7,1)
  for z in range(6,front-1,3):
   p(sign*4,1,z,'flowering_azalea_leaves',persistent='true')
   p(sign*5,1,z,'azalea_leaves',persistent='true')
   p(sign*6,1,z,'polished_andesite');p(sign*6,2,z,'lantern')
  for y in range(1,8):p(sign*(a-1),y,8,'ladder',facing='west' if sign==1 else 'east')
 # Vaulted entrance and sentry room, with arrow slits.
 for x in range(-3,4):
  for z in range(1,6):
   for y in range(7-abs(x)//2,14):
    if y<=7 or y==13 or z in [1,5] or abs(x)==3:m.masonry(x,y,z)
   if z==1 and x%2==0:
    for y in (9,10,11):p(x,y,z,'yellow_stained_glass')
   if z==1:
    p(x,14,z,'stone_bricks')
    if x%2==0:p(x,15,z,'stone_brick_slab')
   if z==2:p(x,6-abs(x)//2,z,'iron_bars')
  if abs(x)==2:m.banner(x,13,0)
 p(0,13,0,'waxed_copper_block');p(0,12,0,'lantern',hanging='true')
 for x in [-3,3]:
  for y in range(1,8):p(x,y,0,'chiseled_stone_bricks' if y in [1,7] else 'polished_andesite')
 # Grand hall with lit lancet windows and steep, ridged roof.
 floors=[3,2,3][version]; H=floors*6
 for h in range(floors):
  y=h*6
  for x in range(-width,width+1):
   for z in range(front,end+1):
    p(x,y,z,'dark_oak_planks' if h else 'polished_andesite')
    if z not in [front,end] and abs(x)<width:continue
    for j in range(1,7):
     b='stone_bricks' if j==6 or h==0 else 'calcite'
     if x%4==0 or abs(x)==width and z%4==0:b='stripped_spruce_log' if h else 'stone_bricks'
     if j in [2,3,4] and (z in (front,end) and x%4 in [1,3] and abs(x)<width or abs(x)==width and z%4==2):b='yellow_stained_glass' if j==4 else 'light_blue_stained_glass'
     p(x,y+j,z,b)
  for x in range(-width+1,width):
   if x%4==0:
    for j in range(1,7):p(x,y+j,front-1,'polished_andesite' if j in [1,6] else 'stone_bricks')
   elif x%4==2:p(x,y+5,front-1,'stone_brick_stairs',half='top',facing='south')
  for x in (-3,3):
   for z in range(front+4,end-2,3):
    p(x,y+1,z,'dark_oak_planks');p(x,y+2,z,'lantern')
  for x in range(-2,3):
   p(x,y+1,end-2,'bookshelf' if h else 'dark_oak_planks')
  p(0,y+2,end-2,'lectern' if h else 'red_wool')
  for z in range(front+1,end-3):p(0,y+1,z,'red_carpet')
  for x in [-4,4]:m.banner(x,y+5,front-2)
 for x in range(-width-1,width+2):
  for z in range(front-1,end+2):
   rise=min(z-front+1,end+1-z)
   if abs(x)==width:
    for j in range(0,rise):m.masonry(x,H+j,z)
   p(x,H+rise,z,'deepslate_tile_stairs',facing='south' if z<front+6 else 'north',half='bottom')
  p(x,H+8,front+6,'waxed_oxidized_cut_copper_slab')
 for x in range(-width+1,width):
  for z in range(front+1,end):p(x,H,z,'spruce_planks')
 for x in (-1,0,1):
  for z in (front-1,front):
   for y in range(1,5-abs(x)):m.V.pop((x,y,z),None)
 # The middle of each landing stays clear of furniture and banners.
 for h in range(floors-1):
  x=(width-2)*(1 if h==0 else -1)
  for j in range(1,7):
   y=h*6+j;z=front+2+j
   for b in [x,x-1 if x>0 else x+1]:
    p(b,y,z,'spruce_stairs',facing='south',half='bottom')
    for c in range(1,4):m.V.pop((b,y+c,z),None)
 # Non-symmetric skyline.
 for sign in [-1,1]:
  r=3;bx=sign*(a-3)
  m.turret(bx,4,r,(17 if sign>0 else 15)+version,0 if sign<0 and version==1 else 9,True)
  m.banner(bx,13,0)
  for y in range(1,4):
   for dz in (6,7):m.V.pop((bx,y,dz),None)
  for y in range(1,15):
   p(bx,y,2,'ladder',facing='south');m.masonry(bx,y,1)
  for y in range(4,21):m.V.pop((bx,y,6),None)
  top,peak={0:((31,12),(23,10)),1:((21,0),(26,10)),2:((26,11),(29,11))}[version][(sign+1)//2]
  r=4;bx=sign*(a-r);bz=d-5
  m.turret(bx,bz,r,top,peak,True, -sign if top>24 else 0)
  m.banner(bx,top-3,bz-r-1)
  # An arched connection into the tower from every occupied hall storey.
  for h in range(floors):
   for x in range(width-2,a-3):
    for y in range(1,4):
     m.V.pop((sign*x,6*h+y,bz),None)
   for x in range(width-2,a-3):p(sign*x,6*h,bz,'spruce_planks')
  if version!=1:
   m.turret(sign*(width-1),front,2,22 if sign<0 else 21,7)
 # Small ridge dormer and a bell lantern.
 if version!=1:
  m.turret(0,front+6,2,H+10,8,False,1 if version==2 else 0)
  # Keep only the part sitting on the actual roof.
  for x in range(-2,3):
   for z in range(front+4,front+9):
    for y in range(1,H):
     if (x,y,z) in m.V and (y%6!=0):m.V.pop((x,y,z),None)
    for h in range(floors):
     p(x,h*6,z,'dark_oak_planks')
     if x==0:p(x,h*6+1,z,'red_carpet')
 # Recessed buttresses, cornices, torch brackets and heraldry on the outer face.
 for sign in [-1,1]:
  for z in range(9,d-9,4):
   for y in range(1,8):p(sign*a,y,z,'polished_andesite' if y<3 else 'chiseled_stone_bricks')
   p(sign*a,8,z,'stone_brick_slab',type='top')
   p(sign*a,9,z,'lantern')
   for y in range(3,6):p(sign*a,y,z+1,'iron_bars')
  center=sign*(a-4)
  for z,rad,h in ((d-5,4,[31 if sign<0 else 23,21 if sign<0 else 26,26 if sign<0 else 29][version]),):
   for dx in [-2,-1,0,1,2]:
    for y in range(6,h-2,6):
     p(center+dx,y,z-rad-1,'stone_brick_stairs',facing='south',half='top')
     if y>=12:p(center+dx,y+1,z-rad-1,'dark_oak_fence',west='true' if dx>-2 else 'false',east='true' if dx<2 else 'false')
    if abs(dx)==2:
     for y in range(1,h-2):p(center+dx,y,z-rad,'polished_andesite' if y%6==0 else 'chiseled_stone_bricks')
    if abs(dx)==1:
     for y in range(8,h-3,6):
      for l in [0,1,2]:p(center+dx,y+l,z-rad,'yellow_stained_glass')
   for y in range(10,h-1,7):
    for dy in range(3):p(sign*a,y+dy,z-1,'light_blue_stained_glass')
   for dz in [-2,2]:
    for y in range(2,h-1):p(sign*a,y,z+dz,'polished_andesite' if y%6 else 'chiseled_stone_bricks')
  # Low entry shields and lanterns make the court entrance legible at street height.
  p(3*sign,5,-1,'stripped_dark_oak_log',axis='z');p(3*sign,4,-1,'lantern',hanging='true')
  bx=sign*(a-3)
  for y in [5,12]:
   for dx in range(-1,2):
    p(bx+dx,y,0,'stone_brick_stairs',facing='south',half='top')
  for dx in [-1,1]:
   for y in range(7,11):p(bx+dx,y,1,'light_blue_stained_glass')
  for y in range(1,(17 if sign>0 else 15)+version):
   # Ladder from the accessible front door to the high sentry room.
   p(bx,y,2,'ladder',facing='south')
   if y%6==0:p(bx,y,1,'polished_andesite')
 if version==2:
  # A separate copper-capped gate pavilion.
  for y in range(13,20):
   for x in range(-4,5):
    for z in range(0,7):
     if abs(x)==4 or z in [0,6] or y in [13,19]:
      p(x,y,z,'stripped_dark_oak_log' if y in [13,19] or x%4==0 else 'calcite')
      if abs(x) in (1,3) and 14<y<=17 and z==0:p(x,y,z,'light_blue_stained_glass')
  for z in range(-1,8):
   for x in range(-5,6):
    p(x,20+min(5-abs(x),4-abs(z-3)),z,'waxed_oxidized_cut_copper')
  m.pennant(0,25,3,1)
 elif version==0:
  for z in range(0,7):
   for x in range(-4,5):
    rise=min(z,6-z)
    p(x,15+rise,z,'deepslate_tile_stairs',facing='south' if z<=3 else 'north',half='bottom')
    if abs(x)<=3:
     for y in range(14,15+rise):p(x,y,z,'stone_bricks')
  for x in [-3,3]:
   p(x,19,3,'waxed_copper_block');p(x,20,3,'lantern')
 else:
  for x in [-3,3]:
   for y in range(14,18):p(x,y,2,'polished_andesite')
   p(x,18,2,'lantern')
 return m.save()

def stall(kind):
 m=Model('stall_'+str(kind),5,5,39);p=m.put
 clr=['red','green','blue','yellow'][kind]
 for x in range(-2,3):
  for z in range(5):
   p(x,0,z,'polished_andesite' if z==0 else 'spruce_planks')
   if abs(x)==2 and z in (1,3):
    for h in range(1,5):p(x,h,z,'dark_oak_fence')
   p(x,4 if z in (0,4) else 5,z,clr+'_wool' if x%2==0 else 'white_wool')
   if z in (1,3):p(x,4,z,'stripped_dark_oak_log',axis='x')
 for x in range(-1,2):
  p(x,1,1,'barrel',facing='up')
  p(x,2,1,[['flower_pot','potted_fern','potted_poppy'],['melon','pumpkin','hay_block'],['bookshelf','lectern','lantern'],['blue_wool','red_wool','white_wool']][kind][x+1])
  p(x,1,3,'loom' if kind==3 else 'barrel')
 for x in (-2,2):p(x,3,0,'lantern',hanging='true')
 return m.save()

def finish(region,i,row):
 h=house(region,i);a=h['w']//2;d=h['d'];H=lots[i][2]*4;job=lots[i][3]
 walls,wood,trim,roofs,colors=styles[region];flag=colors.split()[i%3];slab=wood+'_slab'
 V={}
 def p(x,y,z,b,**args):V[x,y,z]=(b,tuple(sorted(args.items())))
 for x,y,z,k in zip(*[iter(h['blocks'])]*4):
  if row and abs(x)>a:continue
  s=h['palette'][k];b=s['Name'][10:];args=s['Properties']
  if row and abs(x)==a and b=='glass':b='stone_bricks' if y<4 else walls.split()[0]
  if b=='sandstone_wall':
   for u,v,key in [(0,-1,'north'),(0,1,'south'),(1,0,'east'),(-1,0,'west')]:
    if -a<=x+u<=a and 0<=z+v<d and (abs(x+u)==a or z+v in [0,d-1]):args[key]='low'
  p(x,y,z,b,**args)
 # Underside of the jetty, recessed door, contrasting carved door lintel.
 for side in [-1,1]:
  p(side,3,-1,wood+'_stairs',half='top',facing='west' if side>0 else 'east')
  if a>=3:
   p(side*(a-1),1,0,'polished_andesite' if region!='sun' else 'cut_sandstone')
   for z in range(2,d-1,4):
    if not row:
     p(side*(a+1),4,z,slab,type='top')
     p(side*(a+1),5,z,'potted_fern' if (z//4+i)%2 else 'potted_poppy')
  # Back windows with sill and cornice, separate from the street sign.
  p(side,4,d,slab,type='top');p(side,7,d,slab,type='bottom')
  if (i+side)%3==0:p(side,5,d,'potted_cactus' if region=='sun' else 'potted_cornflower')
 p(0,3,-1,wood+'_log',axis='z')
 if region!='sun' and i%3==1:
  p(0,4,-1,wood+'_log',axis='x')
 if job not in (13,29) and a>=3:
  # An open stall with wares. Keep the three-wide approach and doorway free.
  produce={14:'bookshelf',15:'barrel',16:'anvil',17:'hay_block',18:'crafting_table',19:'flower_pot',20:'barrel',26:flag+'_wool',27:'brewing_stand'}
  p(-a,1,-1,'barrel',facing='up')
  p(-a,2,-1,produce[job])
  p(1-a,1,-1,slab,type='top')
  if a>=4:p(1-a,2,-1,'potted_cactus' if region=='sun' else 'potted_dandelion')
  for x in range(-a+1,0):
   p(x,3,-2,flag+'_wool' if x%2 else 'white_wool')
  # Outer canvas edge is shaded with thin slab brackets.
  p(-a,3,-1,wood+'_log',axis='z')
  if (-a,3,-3) not in V:p(-a,3,-2,wood+'_stairs',facing='south',half='top')
 if a==2:
  p(-1,3,-1,flag+'_wool')
  if i%2==0:p(1,1,-1,'barrel',facing='up');p(1,2,-1,'potted_cactus' if region=='sun' else 'potted_fern')
 # Extra lamps hung under top slabs need a solid underside.
 for (x,y,z),(b,pr) in list(V.items()):
  if b=='lantern' and dict(pr).get('hanging')=='true':
   support=V.get((x,y+1,z),('air',()))[0]
   if support.endswith(('_slab','_stairs')) or support=='air':p(x,y+1,z,wood+'_log',axis='z')
  if b.endswith('_wall_banner') and (x,y,z+1) not in V:p(x,y,z+1,wood+'_log',axis='z')
 # Close the shallow roof's eave at the top of the outer wall.
 if region=='crest':
  for x in range(-a,a+1):
   for z in range(0,d):
    if (abs(x)==a or z==d-1) and V[x,H,z][0].endswith('_slab'):p(x,H,z,wood+'_planks')
 h['id']='v22_'+('row_' if row else '')+region+'_%02d'%i;h['source']='Terra Settlements street series 22'
 h['blocks']=[];pal={}
 for (x,y,z),s in sorted(V.items(),key=lambda e:e[0][1]):
  assert abs(x)<=a+(0 if row else 2) and -3<=z<=d+1
  h['blocks'].extend([x,y,z,pal.setdefault(s,len(pal))])
 h['palette']=[dict(Name='minecraft:'+b,Properties=dict(pr)) for b,pr in pal]
 return h

if __name__=='__main__':
 files=[f for f in json.loads((A/'index.json').read_text()) if not f.startswith(('v07_22_','v22_'))]
 known={s['Name'] for name in files for s in json.loads((A/name).read_text())['palette']};names=set()
 def write(m):
  n=m['id']+'.json';files.append(n);(A/n).write_text(json.dumps(m,separators=(',',':')))
  names.update(s['Name'] for s in m['palette'])
 for i in range(3):write(castle(i))
 for j in range(11):
  for tower in (True,False):write(wall(j,tower))
 write(bastion());write(gate())
 for i in range(4):write(stall(i))
 for theme in styles:
  for i in range(len(lots)):
   write(finish(theme,i,False))
   if i in [0,1,2,5,7,9,11,13,16,17,18,19,20,22,23,24,25,26,27]:write(finish(theme,i,True))
 print('new block types',names-known)
 (A/'index.json').write_text(json.dumps(files,indent=2)+'\n')
