"""Reproducible, original gate commissions. Coordinates are door-facing, street at x=0.
One framed gate house, one small river postern, and a glazed gallery with NO road under it.
None of the reference worlds is copied or redistributed. Run from any directory."""
from pathlib import Path
import json
ASSETS=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints'
PAL='stone_bricks'
class Model:
 def __init__(self,id):self.id=id;self.cells={}
 def p(self,x,y,z,b,**pr):self.cells[x,y,z]=(b,tuple(sorted(pr.items())))
 def cut(self,x,y,z):self.cells.pop((x,y,z),None)
 def stone(self,x,y,z):
  # Small patches of repairs rather than grey random noise on every face.
  return 'andesite' if (x+y//2+2*z)%17==0 else 'cobblestone' if y<3 and (x//2+z//3)%4==0 else PAL
 def mason(self,x,y,z):self.p(x,y,z,self.stone(x,y,z))
 def floor(self,u,U,v,V,y=0,mat='stone_bricks'):
  for x in range(u,U+1):
   for z in range(v,V+1):self.p(x,y,z,mat)
 def roof(self,x0,x1,z0,z1,base,wood=False):
  # Narrow gable ridge runs along X; the eave and ridge are real stair/slab states.
  for z in range(z0,z1+1):
   lift=min(z-z0,z1-z)
   for x in range(x0,x1+1):
    if z*2==z0+z1:self.p(x,base+lift,z,'spruce_slab' if wood else 'deepslate_tile_slab')
    else:self.p(x,base+lift,z,'spruce_stairs' if wood else 'deepslate_tile_stairs',facing='south' if z*2<z0+z1 else 'north')
    if x in (x0+1,x1-1) and z0<z<z1:
     for h in range(lift):self.p(x,base+h,z,'spruce_planks' if wood else 'white_terracotta')
 def tower(self,cx,z0,top):
  for x in range(cx-2,cx+3):
   for z in range(z0,z0+6):
    k=x in (cx-2,cx+2) or z in (z0,z0+5)
    for y in range(top+1):
     if k or y in (0,8,top):
      b=self.stone(x,y,z)
      if y==8 or y==top-2:b='polished_andesite'
      if z in (z0,z0+5) and x==cx and y in (3,4,12,13):b='iron_bars'
      self.p(x,y,z,b)
  for x in range(cx-2,cx+3):
   for z in range(z0,z0+6):
    if x in (cx-2,cx+2) or z in (z0,z0+5):
     self.mason(x,top+1,z)
     if (x+z)%3!=0:self.p(x,top+2,z,'stone_brick_slab')
  # Accessible from the upper gallery, then climb to the lookout hatch.
  for y in range(1,top+1):
   self.mason(cx-2,y,z0+3);self.p(cx-1,y,z0+3,'ladder',facing='east')
 def stairwing(self):
  p=self.p
  self.floor(3,7,5,12);self.floor(3,7,0,4)
  for z in range(3,12):
   for y in range(1,3):self.mason(7,y,z)
   p(7,3,z,'stone_brick_slab')
  for i in range(1,9):
   z=12-i
   for x in (4,5):
    for y in range(0,i):p(x,y,z,'spruce_planks' if y>=6 else self.stone(x,y,z))
    p(x,i,z,'spruce_stairs',facing='north')
    for h in range(1,4):self.cut(x,i+h,z)
   if i>=3:
    p(6,i,z,'stripped_spruce_log',axis='z')
    p(6,i+1,z,'spruce_fence',north='true',south='true')
  self.floor(3,6,2,3,8,'spruce_planks')
  # Stair entrance from the paved central lane, not a ladder on the outside.
  self.floor(3,5,12,12,0,'andesite')
 def deck(self):
  self.floor(-7,7,2,6,8,'spruce_planks')
  for x in range(-7,8):
   for z in (1,7):
    self.p(x,8,z,'stripped_dark_oak_log',axis='x')
    self.p(x,9,z,'stone_brick_wall' if z==1 else 'spruce_fence',**({'east':'low','west':'low'} if z==1 else {'east':'true','west':'true'}))
 def arch(self,half):
  # No floor block is placed in the public lane. The native street supplies it.
  for sign in (-1,1):
   for x in range(half+1,8):
    self.floor(sign*x,sign*x,1,7)
   for z in (2,6):
    for j in range(3):
     x=(half+1+j)*sign
     for y in range(1,9):
      if j==0 or j==2 or y>=6:self.p(x,y,z,'polished_andesite' if (j==0 and y in (1,5,6)) else self.stone(x,y,z))
    for x in range(half+1):
     spring=7-(x>=half)
     for y in range(spring,9):self.mason(x*sign,y,z)
     if x==half:self.p(x*sign,spring-1,z,'stone_brick_stairs',facing='east' if sign==1 else 'west',half='top')
 def export(self,role):
  id='v07_25_fort_'+self.id;palette={};data=[]
  for pos,val in sorted(self.cells.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):
   assert -8<=pos[0]<=8 and 0<=pos[1]<=50 and -2<=pos[2]<=13,(id,pos)
   data.extend([*pos,palette.setdefault(val,len(palette))])
  p=[dict(Name='minecraft:'+n,Properties=dict(props)) for n,props in palette]
  m=dict(id=id,source='Original Terra Settlements: charter gates',roles=[role],families=['FORT25'],contexts=['fort25'],w=15,d=13,height=max(y for x,y,z in self.cells),
   floor_mask=sorted((x,z) for x,y,z in self.cells if y==0),palette=p,blocks=data)
  (ASSETS/(id+'.json')).write_text(json.dumps(m,separators=(',',':'))+'\n')
def make(id):
 m=Model(id);p=m.p
 if id=='market':
  m.arch(2);m.tower(-5,1,16);m.deck()
  # A single high edge tower and a broad, low, jettied weighing room, not
  # four equal turrets. Open truss bays expose a proper upper gallery.
  for x in range(-2,8):
   for z in (1,7):
    for y in range(9,13):
     if z==1 or x in (-2,3,7) or y==12:
      b='stripped_dark_oak_log' if x in (-2,3,7) or y in (9,12) else 'white_terracotta'
      if z==1 and x in (0,1,4,5) and y in (10,11):b='glass_pane'
      p(x,y,z,b,**({'east':'true','west':'true'} if b=='glass_pane' else {'axis':'x'} if b=='stripped_dark_oak_log' and y in (9,12) else {}))
  for x in (-2,3,7):
   for z in (1,7):p(x,8,z,'stripped_dark_oak_log',axis='z')
  m.roof(-3,8,0,8,13)
  # Public bench, small wall bracket and clerk's hatch on the inside pier.
  p(-4,1,9,'spruce_stairs',facing='north');p(-5,1,9,'spruce_stairs',facing='north')
  m.floor(-6,-3,8,9,0,'andesite');p(-6,1,8,'barrel',facing='north')
  p(-3,4,7,'stripped_dark_oak_log',axis='z');p(-3,3,7,'lantern',hanging='true')
 elif id=='postern':
  m.arch(1);m.tower(-5,1,12);m.deck()
  # A smaller, open-sided, weathered timber span; the one tower has a
  # steep slate cap. The eave runs across the lane, not end-on to it.
  for x in [-2,1,6]:
   for z in [1,7]:
    for y in range(9,12):p(x,y,z,'stripped_spruce_log',axis='y')
  for x in range(-2,8):
   for z in (1,7):p(x,12,z,'stripped_spruce_log',axis='x')
  m.roof(-3,8,0,8,13,True)
  m.roof(-8,-2,0,7,15)
  p(-4,3,7,'stripped_spruce_log',axis='z');p(-4,2,7,'lantern',hanging='true')
 else:
  # No fake public road: the former entrance is a solid, inhabited wall
  # gallery looking toward the bank. Daylight from low landward apertures.
  for x in range(-7,8):
   for z in range(1,8):
    for y in range(9):
     if y in (0,8) or z in (1,7) or abs(x)==7:m.mason(x,y,z)
   for z in (1,7):
    if x in (-5,-1,3) and z==7:
     for y in (3,4):p(x,y,z,'iron_bars')
  for y in range(1,4):m.cut(-3,y,7)
  p(-5,1,5,'barrel');p(-6,1,5,'crafting_table')
  m.deck()
  for x in (-6,0,6):
   for z in (1,7):
    for y in range(9,13):p(x,y,z,'stripped_spruce_log',axis='y')
  m.roof(-7,7,0,8,13,True)
 if id=='market':
  # The exterior should read as a deep masonry threshold at eye level,
  # not a hole cut into one flat cube. Outer arch, shaded reveal, inner arch.
  for side in (-1,1):
   for x in (3,4):
    for y in range(1,7):
     p(side*x,y,0,'polished_andesite' if y in (1,5,6) else 'stone_bricks')
    p(side*x,7,0,'stone_brick_stairs',facing='east' if side>0 else 'west',half='top')
    p(side*x,0,0,'andesite')
   p(side*2,6,0,'polished_andesite_stairs',facing='east' if side>0 else 'west',half='top')
   p(side*2,7,0,'polished_andesite');p(side,7,0,'stone_brick_stairs',facing='east' if side>0 else 'west',half='top')
   p(side,8,0,'polished_andesite')
   # Window seat faces the street; exterior masonry is recessed behind an oak sill.
   for x in ((-6,-5) if side<0 else (5,6)):
    for y in (3,4):m.cut(x,y,1);p(x,y,2,'iron_bars',east='true',west='true')
    p(x,2,0,'spruce_stairs',facing='south',half='top');p(x,5,1,'polished_andesite')
  p(0,7,0,'chiseled_stone_bricks');p(0,8,0,'polished_andesite')
  for x in (-7,-3,3,7):
   p(x,5,0,'stripped_dark_oak_log',axis='z');p(x,4,0,'lantern',hanging='true')
 if id=='postern':
  # An economical THREE-wide, low timber-lintelled passage, not a second
  # copy of the stone market arch. Deep reveals behind the beam.
  for z in (1,5):
   for x in range(-2,3):p(x,5,z,'stripped_spruce_log',axis='x')
   for x in (-2,2):
    for y in range(1,5):p(x,y,z,'stripped_spruce_log',axis='y')
    p(x,0,z,'andesite')
    p(x//2,4,z,'spruce_stairs',facing='west' if x<0 else 'east',half='top')
   for x in range(-2,3):p(x,6,z,'stone_bricks')
  for x in (-6,-4):
   p(x,2,0,'andesite_slab',type='top')
   for y in (3,4):m.cut(x,y,1);p(x,y,2,'glass_pane',east='true',west='true')
   p(x,5,0,'stone_brick_stairs',facing='south',half='top')
 m.stairwing()
 # Free the transversal two-high deck. A tower and roof are not excuses
 # for cutting the promenade into isolated display-only segments.
 for x in range(-7,8):
  for z in (3,4):
   if x in (4,5) and z==4:continue
   p(x,8,z,'spruce_planks')
   for y in (9,10,11):m.cut(x,y,z)
 m.export(36 if id=='gallery' else 38)
def wall_bay(rise):
 # A service room carved into rather than scattered in front of the retired
 # customs wall. Keep the existing walk geometry, 2+ blocks of outer masonry,
 # all end joints and the original footing. Never a breach through the wall.
 id='v07_25_fort_bay_'+str(rise);base=json.loads((ASSETS/('v07_22_walk_'+str(rise)+'.json')).read_text())
 palette=base['palette'];it=iter(base['blocks'])
 cells={(x,y,z):(palette[idx]['Name'].split(':')[1],tuple(sorted(palette[idx].get('Properties',{}).items()))) for x,y,z,idx in zip(it,it,it,it)}
 def put(x,y,z,b,**pr):cells[x,y,z]=(b,tuple(sorted(pr.items())))
 for x in range(-3,4):
  z=4+round(rise*(x+5)/10)
  # Local +Z is always the landward/town-facing side, mirrored or rotated.
  # Three deep, usable room; threshold at grade; believable thickness retained.
  if abs(x)<=2:
   for zz in range(z,z+3):
    for y in range(1,5 if abs(x)<=1 else 4):cells.pop((x,y,zz),None)
    put(x,0,zz,'polished_andesite' if (x==0 or zz==z+2) else 'stone_bricks')
   put(x,4 if abs(x)<=1 else 3,z+2,'stone_brick_stairs',half='top',facing='north' if abs(x)<=1 else 'east' if x<0 else 'west')
  else:
   for y in range(1,5):put(x,y,z+2,'polished_andesite' if y in (1,4) else 'stone_bricks')
   put(x,5,z+2,'chiseled_stone_bricks')
 # Keep a clear 2-wide standing apron. Numbered bays: one booth by the
 # market, one hill-cloth inspection bench; not an identical arch every 11 m.
 za=4+round(rise*4/10);put(-1,1,za,'barrel',facing='south')
 za=4+round(rise*6/10);put(1,1,za,'spruce_stairs',facing='north')
 z=4+round(rise/2);put(0,4,z,'stripped_spruce_log',axis='z');put(0,3,z,'lantern',hanging='true')
 pal={};blocks=[]
 for pos,state in sorted(cells.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):blocks.extend([*pos,pal.setdefault(state,len(pal))])
 base.update(id=id,source='Original Terra Settlements: inner customs arcade in existing curtain',families=['FORT25'],contexts=['fort25'],blocks=blocks,palette=[dict(Name='minecraft:'+a,Properties=dict(b)) for a,b in pal])
 (ASSETS/(id+'.json')).write_text(json.dumps(base,separators=(',',':'))+'\n')
if __name__=='__main__':
 for id in ('market','postern','gallery'):make(id)
 for rise in range(11):wall_bay(rise)
