"""Second-pass art direction. Two historically accreted complexes incorporate
full, licensed, locally extracted author work rather than a guessed facade.
Rights: rombik, Fantasy Town v1, MIT; packaged notice META-INF/licenses/Fantasy-Town.txt.
The authored west church and cloth assessment house are legible, occupied components
within larger ORIGINAL plans. No upstream third-party map blobs enter the build.
"""
from alternatives import *
from geometry import A,json

def author_wing(m,name,dx,dz,rot=0):
 j=json.loads((A/('v17_fantasy_'+name+'.json')).read_text());fac=['north','east','south','west'];n=0
 for x,y,z,k in zip(*[iter(j['blocks'])]*4):
  st=j['palette'][k];prop=st.get('Properties',{}).copy()
  if rot:
   for _ in range(rot):x,z=-z,x
   if prop.get('axis') in ('x','z') and rot%2:prop['axis']='z' if prop['axis']=='x' else 'x'
   if prop.get('facing') in fac:prop['facing']=fac[(fac.index(prop['facing'])+rot)%4]
   dirs={fac[(i+rot)%4]:prop[d] for i,d in enumerate(fac) if d in prop};prop={k:v for k,v in prop.items() if k not in fac};prop.update(dirs)
   if 'rotation' in prop:prop['rotation']=str((int(prop['rotation'])+4*rot)%16)
  m.put(x+dx,y,z+dz,st['Name'][10:],**prop);n+=1
 return n

def chapel_abbey():
 m=Civic('abbey',43,58,23);author_wing(m,'bell_chapel',0,1)
 m.credit='bell_chapel'
 # The old author chapel remains intact in the west. A much later processional choir sits
 # on a different centre line. A covered crossover + cloister connects both, NOT a cut nave.
 cx=-6
 floor(m,-17,5,26,48,0,'polished_andesite','stone_bricks');m.wall(-17,5,26,48,1,16,'tuff_bricks','stone_bricks')
 m.gable(-17,5,26,48,17,'deepslate_tile_stairs','tuff_bricks',rise=.97)
 # Apse projects beyond the ridge into a visibly lower polygonal east end.
 for z in range(46,57):
  a=max(3,8-max(0,z-50));m.floor_at(cx-a,cx+a,z,z,0,ash)
  for x in range(cx-a,cx+a+1):
   if x in (cx-a,cx+a) or z==56:m.pillar(x,z,1,12,local if z%3 else pale)
   h=13+(a-abs(x-cx))//2;m.pillar(x,z,h-1,h,slate if (x-cx)%4 else copper)
 m.fill(cx-6,cx+6,1,12,48,48,None)
 for x in [cx-4,cx,cx+4]:bay(m,x,56 if x==cx else 54,3,7,False,'cyan_stained_glass',ash)
 for z in [29,35,41,46]:
  for s in (-1,1):
   x=cx+s*11;bay(m,x,z,4,8,True,'cyan_stained_glass',pale)
   for h,spread in [(10,1),(6,2)]:m.pillar(x+s*spread,z+2,1,h,stone);m.put(x+s*spread,h+1,z+2,'stone_brick_slab',type='bottom')
  for s in [-1,1]:
   x=cx+s*8;m.pillar(x,z,1,16,ash)
   for j in range(1,9):m.put(cx+s*(8-j),16+j,z,'polished_tuff');m.put(cx+s*(8-j),15+j,z,'tuff_bricks')
  if z<44:bench(m,-12,-9,z+1,1,'north');bench(m,-3,0,z+1,1,'north')
 # A dissimilar, low covered way joins side door to the actual new choir (dry path into both).
 floor(m,5,10,14,33,0,ash,stone)
 for z in range(14,32):
  for x in range(7,11):m.put(x,6+(10-x)//2,z,slate)
  if z%4==0:m.pillar(10,z,1,5,beam)
 for z in [19,22,27,31]:m.pillar(7,z,1,6,beam)
 m.opening(5,31,1,2,6,pale,True)
 # East cloister wraps an open herb garden. There are an actual refectory, low copper
 # pent roofs, repeated paired lancets, a covered link and three return cornices.
 floor(m,8,20,31,52,0,'stone_bricks',ash)
 for x in range(8,21):
  for z in range(30,53):
   if x in (8,9,10,18,19,20) or z in (30,31,32,49,50,51,52):
    m.put(x,6,z,'waxed_weathered_cut_copper_stairs',facing='east' if x in (8,9) else 'west' if x in (19,20) else 'south' if z<35 else 'north')
   elif 10<x<18 and 32<z<49:m.put(x,0,z,'grass_block')
 for z in (32,36,40,44,48,51):
  for x in (9,19):m.pillar(x,z,1,5,stone);m.put(x,5,z+1,'stone_brick_stairs',facing='south',half='top');m.put(x,5,z-1,'stone_brick_stairs',facing='north',half='top')
 for x in (9,14,19):
  for z in (31,50):m.pillar(x,z,1,5,ash)
 for x,z in [(12,35),(16,37),(12,42),(16,45)]:m.put(x,1,z,'flowering_azalea')
 m.floor_at(6,19,50,56,0,stone);m.wall(7,19,51,56,1,6,local);m.gable(7,19,51,56,7,'spruce_stairs',marl,axis='x',rise=.8);m.opening(13,51,1,2,4,ash);bay(m,13,56,2,3,False,'light_blue_stained_glass',pale);m.reading(11,1,54);m.rack(16,53,1,'bookshelf',2,3)
 # Off-centre new tower at the liturgical joint. Stone crown, open bell stage, four
 # tiny hipped cheeks instead of another copy of the old church's narrow spike.
 tx=-14;tz=26;m.floor_at(-18,-10,22,30,0,stone);m.wall(-18,-10,22,30,1,28,local,stone)
 for z in [22,30]:m.opening(tx,z,1,2,5,ash)
 for x in [-18,-10]:m.opening(x,tz,1,2,5,ash,True)
 for y in (10,20,28):band(m,-18,-10,22,30,y,pale)
 for z in (22,30):bay(m,tx,z,13,5,False,'yellow_stained_glass',pale);m.opening(tx,z,23,2,4,pale)
 for x in (-18,-10):bay(m,x,26,13,5,True,'cyan_stained_glass',pale);m.opening(x,26,23,2,4,pale,True)
 m.floor_at(-18,-10,22,30,22,oak)
 for u in range(-5,6):
  for v in range(-5,6):
   h=29+(5-max(abs(u),abs(v)));m.put(tx+u,h,tz+v,slate if u*v else copper)
 m.cross(tx,tz,35,3);m.ladder(-17,27,1,23,'east',local);m.put(-14,28,26,beam);m.put(-14,27,26,'bell',attachment='ceiling',facing='north')
 # Organ faces choir across ambulatory, playing desk, stalls and altar.
 for x in range(-11,-1):
  h=4+abs((x+7))%5
  m.pillar(x,45,2,h,'andesite_wall' if x%2 else 'waxed_exposed_cut_copper');m.put(x,1,45,wood)
 m.reading(-6,1,43);m.floor_at(-8,-4,52,53,1,ivory);m.put(-6,2,53,'ochre_froglight');m.put(-7,2,53,'white_candle',lit='true',candles='3')
 return m

def merchant_fondaco():
 m=Civic('fondaco',47,31,24);m.credit='cloth_exchange';author_wing(m,'cloth_exchange',-4,15,1)
 # Merchant's assessment house has survived from the site's earlier phase. A later
 # warehouse stands across the court. The upper weighing chamber is shifted south,
 # leaving a recess for handcarts below and a genuinely open strip of sky between wings.
 floor(m,-3,20,1,29,0,'packed_mud','smooth_sandstone');m.floor_at(-4,7,0,4,0,cream)
 m.wall(10,21,6,28,1,10,'bricks',stone);m.floor_at(10,21,6,28,9,oak)
 m.wall(13,21,13,27,10,17,'white_terracotta',beam);m.gable(13,21,13,27,18,'dark_oak_stairs',lime,rise=.85)
 # Receiving porch: unequal double-height and cart-sized openings, rough braces at
 # beam ends, a dry platform for unloading on the exact line of the capstan.
 m.opening(10,19,1,3,7,ash,True);m.opening(10,10,1,2,5,sandstone,True)
 m.opening(16,6,1,3,6,ash);m.opening(16,28,1,3,6,ash)
 for x in range(9,23):
  for z in range(5,14):m.put(x,11+max(0,(6-abs(x-15))//3),z,rain if z%4==0 else copper)
 for z in [14,18,22,26]:
  m.pillar(13,z,10,17,beam);bay(m,21,z,11,4,True,'light_blue_stained_glass',wood)
  if z!=18:bay(m,13,z+1,12,3,True,'cyan_stained_glass',wood)
 for z in (13,27):bay(m,17,z,12,5,False,'cyan_stained_glass',wood)
 m.opening(13,19,10,2,5,wood,True);m.fill(9,10,1,8,17,21,None)
 for x in range(6,15):m.put(x,16,19,beam,axis='x')
 m.put(6,15,19,'grindstone',face='ceiling',facing='east')
 for y in range(4,15):m.put(6,y,19,'iron_chain')
 m.put(6,3,19,'barrel',facing='up');m.put(6,2,19,'spruce_trapdoor',half='top');m.floor_at(7,11,17,21,1,'stripped_spruce_log')
 for x,z in [(11,14),(12,22),(19,23),(17,26),(19,10)]:m.put(x,1,z,'barrel',facing='up');m.put(x,2,z,'brown_wool' if z%2 else 'white_wool')
 m.register(15,1,10);m.reading(19,10,20);m.rack(20,23,10,'bookshelf',3,3)
 # Secure accounting mezzanine is reached by the dock stair, not a fictional door.
 for j in range(1,10):
  for x in (11,12):
   m.stair(x,j,7+j,'south','spruce_stairs');m.put(x,j-1,7+j,beam);m.fill(x,x,j+1,j+5,7+j,7+j,None)
 m.floor_at(11,15,17,19,9,wood);m.fill(13,13,10,13,17,18,None)
 # Street reception gate is a distinct 2-storey loggia. A brick western pier is
 # older than the timber unloading porch; no identical line of decorative stalls.
 for x,z in [(-2,1),(4,1),(9,2),(-2,5),(4,5),(9,6)]:m.floor_at(x,x,z,z,0,ash);m.pillar(x,z,1,6,cream);m.put(x,7,z,beam)
 for z in (1,5):m.opening(1,z,1,3,5,cream)
 for x in range(-3,10):
  for z in range(0,7):
   m.put(x,7,z,wood);m.put(x,13+(3-abs(z-3))//2,z,'bricks' if x%5 else copper)
 m.wall(-2,9,1,6,8,12,lime,beam)
 for x in (1,6):bay(m,x,1,9,3,False,'light_blue_stained_glass',wood);m.opening(x,6,8,2,3,wood)
 m.opening(9,4,8,2,3,wood,True)
 # Side gallery should end in a real stair landing, not a floating carpet.
 m.floor_at(7,11,5,17,7,wood)
 for z in (6,11,16):m.pillar(9,z,1,6,beam)
 for z in range(6,16):m.put(7,8,z,'dark_oak_fence',north='true',south='true')
 for j in [1,2]:m.stair(10,7+j,15+j,'south','spruce_stairs');m.fill(10,10,8+j,11+j,15+j,15+j,None)
 for x in range(-2,11):
  for z in range(25,29):
   if x in (-2,0,5,10) and z==27:m.pillar(x,z,1,5,ash)
   m.put(x,6+(z-25)//2,z,slate)
 m.opening(2,27,1,2,5,ash);m.rack(15,21,1,'barrel',2,3)
 # Physical opening at the gallery/warehouse interface; do not wall up the lower landing.
 m.fill(10,10,8,13,13,15,None);m.fill(11,12,10,13,17,18,None);m.floor_at(8,10,13,15,7,wood)
 return m

def circuit_assize():
 m=assize()
 # Convert most of the rear undercroft into an inhabited court annex, not a row of stilts.
 # A public way remains open alongside it, linking the notice clerk and real stair.
 m.floor_at(-5,12,16,30,0,ash);m.wall(-5,12,17,29,1,7,stone,'tuff_bricks')
 m.opening(2,17,1,3,5,pale);m.opening(9,17,2,2,3,pale,glass='glass');m.opening(0,29,1,3,5,pale)
 for z in [19,26]:m.opening(12,z,1,2,4,ash,side=True);m.rack(-3,z,1,'bookshelf',3,2)
 m.register(6,1,22);m.rack(10,24,1,'barrel',2,3);m.reading(9,1,19)
 for s in (-1,1):
  # Real knee braces and horizontal tie beams: each of the public arcade posts
  # puts the upper hall's load into stone footings. Not 20 straight exposed bollards.
  for z in [4,10,16]:
   x=s*13;m.floor_at(x-1,x+1,z-1,z+1,0,ash);m.pillar(x,z,1,2,pale)
   for dz in [-2,-1,1,2]:m.stair(x,4+abs(dz),z+dz,'north' if dz<0 else 'south','spruce_stairs',True)
   for dz in [-1,0,1]:m.put(s*14,7,z+dz,beam,axis='z')
 # North gable: recessed clerk's oriel, framed announce board and one tree of carved civic arms.
 for x in range(-10,-4):
  m.put(x,9,0,'spruce_planks');m.put(x,13,0,beam,axis='x');
  if x in (-10,-5):m.pillar(x,0,9,14,beam)
  else:m.pillar(x,0,10,12,'glass_pane')
 for x in (-10,-9,-8,-7,-6,-5):m.put(x,14,0,'spruce_slab',type='top');m.put(x,14,1,'spruce_planks');m.stair(x,8,1,'south','spruce_stairs',True)
 for x in range(-6,7):
  m.put(x,7,2,beam,axis='x');m.put(x,16,2,beam,axis='x')
  if x not in (-6,0,6):m.put(x,16+min(abs(x),6-abs(x))//2,2,beam,axis='x')
 # Courtroom screen and a genuinely raised judging bench *facing* the public,
 # leaving the center open for counsel. Three separate functions rather than a bench grid.
 for x in range(-10,11):
  if abs(x)<=2:continue
  m.put(x,9,23,'dark_oak_fence',east='true',west='true');m.put(x,10,23,'dark_oak_slab',type='bottom')
 for x in (-8,-5,5,8):m.floor_at(x-1,x+1,26,28,10,wood);m.stair(x,11,27,'north','dark_oak_stairs')
 for x in range(-9,10):
  if abs(x)>2:m.pillar(x,28,10,12,'dark_oak_planks');m.put(x,13,28,beam,axis='x')
 for x in [-9,-3,3,9]:m.pillar(x,28,13,15,beam)
 for x in (-3,3):m.put(x,12,27,'ochre_froglight');m.put(x,13,27,'dark_oak_trapdoor',half='top')
 bench(m,-10,-6,9,1,'south');m.register(7,1,9);m.pillar(9,9,1,2,beam);m.put(9,3,9,'lantern')
 for x in range(-1,4):m.put(x,3,16,'spruce_planks' if x%2==0 else 'oak_planks');m.put(x,4,16,'spruce_planks');
 for x in (-1,3):m.pillar(x,16,1,5,beam)
 # Replace homogenous high-contrast yellow/blue panes in civic windows with restrained leaded glass.
 for (x,y,z),(b,p) in list(m.V.items()):
  if b in ('cyan_stained_glass','light_blue_stained_glass','yellow_stained_glass'):
   m.put(x,y,z,'light_gray_stained_glass' if y%5==1 else 'glass')
 return m

def court_signoria():
 m=signoria()
 # Narrow the council wing in the west and pull it forward as a separate stone
 # chancery volume (two steep end chimneys distinguish it from the light public arches).
 m.floor_at(11,24,0,8,0,'polished_tuff');m.wall(11,23,0,9,1,12,stone,'tuff_bricks');m.gable(11,23,0,8,13,'brick_stairs',sandstone,axis='x',rise=.75)
 for z in (0,5,9):m.opening(17,z,1,3,6,pale);m.opening(17,z,9,2,3,cream,glass='glass')
 for x in (11,23):m.opening(x,5,2,2,5,ash,True,'light_gray_stained_glass')
 for x in (12,22):m.pillar(x,6,14,20,red);m.put(x,21,6,'brick_wall')
 m.register(20,1,6);m.rack(13,5,1,'bookshelf',2,3)
 # Draw a *visible* second loggia onto both court returns. Galleries turn the corners
 # into sheltered space, leave four real open windows from assembly out over court.
 for x in range(-12,10):
  for z in [21,22]:m.put(x,9,z,'dark_oak_planks');m.put(x,16,z,cream)
 for x in [-11,-6,-1,4,9]:
  m.pillar(x,21,1,8,ash);m.pillar(x,21,10,15,'polished_diorite');m.put(x,16,21,ivory)
  for u in (-1,1):m.stair(x+u,8,21,'west' if u<0 else 'east','sandstone_stairs',True)
 for x in [-8,-3,2,7]:m.opening(x,23,10,2,5,cream,glass='glass')
 # Raised council dais under a timber coffer and stretched crimson canopy. The old freestanding
 # squares are replaced by actual hanging banners with solid wall backing.
 for x in range(-9,10):
  m.clear(x,15,32);m.put(x,14,32,beam,axis='x');m.put(x,13,32,'dark_oak_planks')
  if abs(x)<=5:m.put(x,10,31,wood);m.put(x,10,32,wood)
  if x%3==0:
   m.put(x,15,32,beam);m.put(x,15,31,'red_wall_banner' if x>=0 else 'green_wall_banner',facing='north');m.put(x,16,31,beam,axis='z')
  if abs(x)<=5:m.put(x,16,30,'red_wool')
 for x in (-5,5):m.pillar(x,30,11,15,beam);m.put(x,15,29,'ochre_froglight');m.put(x,16,29,beam)
 for x in (-3,0,3):m.stair(x,11,31,'south','dark_oak_stairs')
 m.reading(1,10,29)
 for z in (6,12,19,25):
  for s in (-1,1):
   m.put(s*24,9,z,cream);m.stair(s*24,8,z,'east' if s<0 else 'west','sandstone_stairs',True)
   m.put(s*24,13,z,'stone_brick_slab',type='top')
 # Facade to the left of the loggia: late-medieval chancery windows, not a blind wall.
 for x in (-20,-15):
  m.opening(x,4,4,2,4,cream,glass='glass');m.opening(x,4,11,2,4,cream,glass='glass')
  for dx in [-2,-1,0,1,2]:m.put(x+dx,10,3,'sandstone_slab',type='top')
 # Discrete arcaded belfry storey; the tower has a lighter waist below an oversailing watch platform.
 for z in (6,14):
  for x in (-20,-16):m.opening(x,z,39,2,4,cream)
 for x in [-22,-14]:
  for z in (8,12):m.opening(x,z,39,2,4,cream,True)
 m.ladder(-20,13,1,43,'north',local)
 for y in (39,41):
  for x in range(-22,-13,2):
   for z in (5,15):m.stair(x,y,z,'south' if z==5 else 'north','stone_brick_stairs',True)
 for (x,y,z),(b,p) in list(m.V.items()):
  if b in ('light_blue_stained_glass','cyan_stained_glass','yellow_stained_glass'):m.put(x,y,z,'glass' if y%4!=3 else 'light_gray_stained_glass')
 return m
