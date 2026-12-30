#!/usr/bin/env python3
"""Original, reference-informed urban buildings for Terra Settlements 0.7.
All geometry is authored here. No imported schematics, third-party textures,
or replicas of a particular protected artist build. Coordinates in blocks.
Street at z=0; each blueprint has central door and accessible occupied rooms.
"""
import sys
from pathlib import Path
import json, math
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authored_blueprints import House,N,E,S,W
OUT=Path(__file__).parent
FAMILIES=['VALLEY','BIRCH','ALPINE','TAIGA','COAST','CHERRY','DARKWOOD']
class Urban(House):
 def __init__(self,id,w,d,roles,contexts=('town','city'),families=FAMILIES):
  super().__init__('v07_'+id,w,d,families,roles); self.contexts=list(contexts)
 def export(self):
  obj=super().to_dict();obj['contexts']=self.contexts;obj['source']='original_reference_urban_v07';(OUT/(self.id+'.json')).write_text(json.dumps(obj,separators=(',',':')));return obj

def floor(h,x0,x1,z0,z1,y=0,wood='spruce_planks',stone='cobblestone'):
 h.floor(x0,x1,z0,z1,wood,stone,y)
 if y==0:
  for x in range(x0,x1+1):
   for z in range(z0,z1+1):
    if x in (x0,x1) or z in (z0,z1):h.at(x,0,z,stone)

def masonry(h,x0,x1,z0,z1,low,high,main='stone_bricks',rough='andesite',base='cobblestone'):
 # Material repairs concentrated in coherent damp lower corners, not pixel noise.
 for x in range(x0,x1+1):
  for z in range(z0,z1+1):
   if x not in (x0,x1) and z not in (z0,z1):continue
   for y in range(low,high+1):
    n=main
    if y==low: n=base
    if y==low+1 and ((z==z0 and x in (x0+1,x0+2)) or (x==x1 and z in (z1-2,z1-1))): n=rough
    h.at(x,y,z,n)

def panel(h,x0,x1,z0,z1,low,high,infill='white_terracotta',beam='stripped_dark_oak_log',frontposts=(),sideposts=(),jetty=False):
 # Joist line is a full-block structural level; infill panels are intentionally
 # calm and relatively large. One-member posts are spaced, not checkerboard.
 h.walls(x0,x1,z0,z1,low,high,infill,beam)
 for x in set(frontposts)|{x0,x1}:
  for y in range(low,high+1):
   h.log(x,y,z0,beam);h.log(x,y,z1,beam)
 for z in set(sideposts)|{z0,z1}:
  for y in range(low,high+1):
   h.log(x0,y,z,beam);h.log(x1,y,z,beam)
 for x in range(x0,x1+1): h.log(x,high,z0,beam,'x');h.log(x,high,z1,beam,'x')
 for z in range(z0+1,z1):h.log(x0,high,z,beam,'z');h.log(x1,high,z,beam,'z')
 if jetty:
  for x in range(x0,x1+1):
   h.log(x,low-1,z0,beam,'z' if (x-x0)%2==0 else 'x')
  for x in set(frontposts)|{x0,x1}:
   h.stair(x,low-2,z0,'dark_oak_stairs',S,'top')

ROOFS={'clay':('bricks','brick_stairs','brick_slab'),'slate':('deepslate_tiles','deepslate_tile_stairs','deepslate_tile_slab'),'wood':('dark_oak_planks','dark_oak_stairs','dark_oak_slab'),'copper':('oxidized_cut_copper','oxidized_cut_copper_stairs','oxidized_cut_copper_slab')}
def roof(h,x0,x1,z0,z1,eave,kind='clay',gable='white_terracotta',beam=None,axis='z',pitch=1.0,front_over=1,side_over=0):
 # A thin stair shell, supported by true gable ends and periodic rafters.
 # No stacked whole-block roof skirt. Party sides stay close to the lot.
 tile,stair,slab=ROOFS[kind]
 def coords(a,y,b):return (a,y,b) if axis=='z' else (b,y,a)
 lo,hi,b0,b1=(x0,x1,z0,z1) if axis=='z' else (z0,z1,x0,x1)
 alo,ahi=lo-side_over,hi+side_over
 for a in range(alo,ahi+1):
  k=min(a-alo,ahi-a)
  centre=(a-alo)==(ahi-a);face=(E if a<(alo+ahi)/2 else W) if axis=='z' else (S if a<(alo+ahi)/2 else N)
  # Distribute any extra steep rise before the ridge; never add a double
  # vertical jump immediately at the centre, where it reads as a wall.
  rise=int(k*pitch+.6) if pitch>=1 else int(k*pitch)
  top=eave+rise
  for b in range(b0-front_over,b1+front_over+1):
   # Continuous backing joins the neighbouring roof courses. Neither
   # framing nor gable plaster is allowed to replace weather-facing tiles.
   if top>eave:h.at(*coords(a,top-1,b),tile)
   if pitch<1:
    units=int(k*pitch*2);prev=int(max(0,k-1)*pitch*2)
    if units%2 and units-prev>=2:h.at(*coords(a,top,b),tile)
    else:h.slab(*coords(a,top,b),slab,'top' if units%2 else 'bottom')
   elif centre:h.slab(*coords(a,top,b),slab)
   else:h.stair(*coords(a,top,b),stair,face)
   prev_rise=int(max(0,k-1)*pitch+.6) if pitch>=1 else int(max(0,k-1)*pitch)
   for yy in range(eave+prev_rise+1,top):h.at(*coords(a,yy,b),tile)
  if lo<=a<=hi:
   for b in (b0,b1):
    # Stop gable one full voxel beneath roof so no beam end or plaster
    # surface is exposed to the weather. It is a real gable wall, not holes.
    for y in range(eave,max(eave,top-1)):h.at(*coords(a,y,b),gable)
    if beam and abs(a-(lo+hi)/2)<0.6:
     for y in range(eave,max(eave,top-1)):h.log(*coords(a,y,b),beam)

def window(h,x,y,z,height=2,out=-1,side='front',wood='spruce',sill='stone_brick_slab',head=None,shutters=False):
 h.win(x,y,z,1,height,side,out,sill=sill,head=head,shutters=shutters,wood=wood)

def paired(h,x,y,z,out=-1,sill='spruce_slab'):
 for u in (x,x+2):window(h,u,y,z,2,out,sill=sill)

def entry(h,wood='dark_oak',step='stone_brick_stairs',lamp=True):
 h.door(0,1,0,wood);h.stair(0,0,-1,step,S)
 if lamp:
  h.log(1,3,-1,'stripped_spruce_log','z');h.lamp(1,2,-1,True)

def back_entry(h,x,z,wood='spruce'):
 h.door(x,1,z,wood,S);h.stair(x,0,z+1,'stone_brick_stairs',N)

def table(h,x,y,z,wood='spruce'):
 h.at(x,y,z,wood+'_fence',north=False,east=False,south=False,west=False,waterlogged=False)
 h.at(x,y+1,z,wood+'_pressure_plate',powered=False)

def bench(h,x,y,z,wood='spruce',facing=N):h.stair(x,y,z,wood+'_stairs',facing)

def shelf(h,x,y,z,wood='spruce'):
 h.slab(x,y,z,wood+'_slab','top')

def lamp_ceiling(h,x,y,z,beam='stripped_spruce_log'):
 h.log(x,y+1,z,beam,'x');h.lamp(x,y,z,True)

def chimney(h,x,z,base,top,brick='bricks'):
 h.box(x,base,z,x,top,z,brick)
 h.at(x,top+1,z,'brick_wall' if brick=='bricks' else 'stone_brick_wall',north='none',south='none',east='none',west='none',up=True,waterlogged=False)

def yard(h,x0,x1,z0,z1,pathx=0):
 for z in range(z0,z1+1):
  for x in range(x0+1,x1):
   h.at(x,0,z,'gravel' if x==pathx else 'coarse_dirt');h.at(x,-1,z,'dirt')
 for x in (x0,x1):
  for z in range(z0,z1+1):
   h.at(x,0,z,'cobblestone');h.at(x,-1,z,'cobblestone')
   h.at(x,1,z,'cobblestone_wall',up=True,north='low' if z>z0 else 'none',south='low' if z<z1 else 'none',east='none',west='none',waterlogged=False)

def merchant():
 # Southampton/English merchant type: long street-to-service plot, recessed
 # selling bay and stone cellar store, timber solar above, rear stock court.
 h=Urban('merchant_hall_and_stock_court',9,19,[14],families=FAMILIES+['ATLANTIC'])
 x0,x1,z0,z1=-4,4,0,15
 floor(h,x0,x1,z0,z1);masonry(h,x0,x1,z0,z1,1,4,main='stone_bricks')
 # Original frontage: low sales counter sheltered by timber frame. Door
 # remains separate; 2-wide commercial opening is not a bedroom window.
 h.box(-3,2,0,-1,3,0,None)
 for x in (-3,-2,-1):h.at(x,1,0,'spruce_planks');h.trap(x,2,0,'spruce',N,open=True);h.log(x,4,0,'stripped_oak_log','x')
 # Lower living area at rear, no windows in party side walls.
 window(h,2,2,0,2,sill='stone_brick_slab');window(h,-2,2,15,2,1);window(h,2,2,15,2,1)
 for face,out in ((-4,-1),(4,1)):
  for z in (5,11):window(h,face,2,z,1,out,'side',sill='stone_brick_slab')
 floor(h,x0,x1,-1,z1,5);panel(h,x0,x1,-1,z1,6,9,'white_terracotta','stripped_dark_oak_log',(-1,1),(4,9,13),True)
 # Narrow tall upper windows framed by structural bays. Extra floor height
 # allows lintel, smaller panes and bench under the window.
 window(h,-3,6,-1,2,sill='spruce_slab',shutters=False);window(h,3,6,-1,2,sill='spruce_slab')
 window(h,-2,6,15,2,1,sill='spruce_slab');window(h,2,6,15,2,1,sill='spruce_slab')
 for z in (4,12):window(h,-4,6,z,2,-1,'side',sill='spruce_slab')
 # Tall, moderate gable cap with restrained light opening and a visible king post.
 roof(h,x0,x1,-1,z1,10,'clay','white_terracotta','stripped_dark_oak_log',pitch=1.3)
 window(h,0,11,-1,1,sill='spruce_slab');h.log(0,12,-1,'stripped_dark_oak_log')
 entry(h);back_entry(h,0,z1)
 # Dry goods awning extends one thin course over the dedicated counter.
 # The old frontage remains open at the upper sales opening.
 for x in (-3,-2,-1):
  h.box(x,2,0,x,2,0,None);h.slab(x,4,-2,'dark_oak_slab','top')
  h.at(x,5,-2,'brown_carpet' if x==-2 else 'white_carpet')
 # Workshop counter, account table and storage at rear. Entry & stair path
 # along right side remains continuous; upper floor is a real living solar.
 h.at(-3,1,2,'cartography_table');h.at(-3,1,3,'lectern',facing=E,has_book=False,powered=False)
 h.at(-3,1,11,'barrel',facing=E,open=False);h.chest(-3,1,13,E)
 h.at(-2,1,13,'barrel',facing=N,open=False);h.at(2,1,13,'crafting_table')
 h.stairrun(3,3,steps=5);h.bed(-2,6,12,'white',S);h.bed(1,6,12,'brown',S);h.chest(-3,6,11,E)
 table(h,-2,6,3);bench(h,-2,6,2,facing=S);bench(h,-2,6,4,facing=N)
 h.at(3,6,12,'bookshelf');lamp_ceiling(h,0,8,7,'stripped_dark_oak_log')
 chimney(h,3,13,1,15);yard(h,-4,4,16,18)
 h.at(-2,0,17,'stone_bricks');h.at(-2,1,17,'barrel',facing=N,open=False)
 return h

def alsace():
 # Colmar/Ludlow-inspired tall jetty: slender plot and roof, asymmetrical
 # façade, one carried storey plus second storey setback. Three living levels.
 h=Urban('alsatian_jetty_townhouse',9,14,[13])
 floor(h,-4,4,0,12);masonry(h,-4,4,0,12,1,3,'cobblestone','andesite','cobblestone')
 for x in(-4,4):h.box(x,1,0,x,3,0,'stone_bricks')
 window(h,-2,2,0,1,sill='stone_brick_slab');window(h,2,2,0,1,sill='stone_brick_slab')
 floor(h,-4,4,-1,12,4);panel(h,-4,4,-1,12,5,7,'yellow_terracotta','stripped_dark_oak_log',(-1,1),(4,9),True)
 window(h,-3,5,-1,2,sill='spruce_slab',shutters=True);window(h,3,5,-1,2,sill='spruce_slab')
 window(h,-2,5,12,2,1,sill='spruce_slab');window(h,2,5,12,2,1,sill='spruce_slab')
 # No second jetty – smaller highest floor with one front bay pair.
 floor(h,-4,4,-1,12,8);panel(h,-4,4,-1,12,9,11,'terracotta','stripped_dark_oak_log',(0,),(5,9),False)
 for x in range(-4,5):
  h.at(x,8,-1,'spruce_planks' if x not in (-4,0,4) else 'stripped_dark_oak_log',**({'axis':'z'} if x in (-4,0,4) else {}))
 paired(h,-2,9,-1,sill='spruce_slab');window(h,2,9,12,2,1,sill='spruce_slab')
 for side,out in ((-4,-1),(4,1)):
  for z in (3,8):window(h,side,5,z,2,out,'side',sill='spruce_slab')
  for z in (3,8):window(h,side,9,z,2,out,'side',sill='spruce_slab')
  window(h,side,2,7,1,out,'side',sill='stone_brick_slab')
 # Gable with open loft vent. Half-frame braces: two thin directional stair
 # console details only beneath real horizontal beam, not decorative X-grid.
 roof(h,-4,4,-1,12,12,'clay','terracotta','stripped_dark_oak_log',pitch=1.25)
 window(h,0,13,-1,2,sill='spruce_slab');h.log(0,15,-1,'stripped_dark_oak_log')
 entry(h);back_entry(h,0,12)
 h.stairrun(-3,3);h.stairrun(3,7,4)
 h.at(-2,1,10,'crafting_table');h.at(3,1,11,'furnace',facing=N,lit=False);h.chest(-3,1,11,E)
 table(h,1,5,3);bench(h,1,5,2,facing=S);bench(h,1,5,4,facing=N)
 h.bed(-2,5,10,'white',S);h.chest(-3,5,9,E);h.bed(1,9,10,'blue',S);h.chest(-2,9,9,E)
 lamp_ceiling(h,0,7,6);lamp_ceiling(h,0,11,6)
 chimney(h,3,5,1,16)
 for x in range(-2,1):h.at(x,0,13,'stone_bricks');h.at(x,-1,13,'cobblestone')
 h.at(-2,1,13,'barrel',facing=S,open=False)
 return h

def flemish():
 # Flemish/Low Countries stepped masonry street gable. Narrow seven-block
 # frontage, higher brick gable screen over actual roof, no timber grille.
 h=Urban('stepped_brick_burgher',7,13,[13],families=['VALLEY','BIRCH','COAST','TAIGA','ALPINE','ATLANTIC','DARKWOOD'])
 floor(h,-3,3,0,11);masonry(h,-3,3,0,11,1,3,'bricks','granite','stone_bricks')
 window(h,-2,2,0,1,sill='stone_brick_slab');window(h,2,2,0,1,sill='stone_brick_slab')
 floor(h,-3,3,0,11,4);masonry(h,-3,3,0,11,5,7,'bricks','bricks','bricks')
 for x in range(-3,4):
  h.at(x,4,0,'polished_andesite');h.at(x,4,11,'bricks')
 for z in range(1,11):
  h.at(-3,4,z,'bricks');h.at(3,4,z,'bricks')
 for side,out in ((-3,-1),(3,1)):
  window(h,side,5,7,2,out,'side',sill='stone_brick_slab')
  window(h,side,2,5,1,out,'side',sill='stone_brick_slab')
 for x in (-2,2):window(h,x,5,0,2,sill='stone_brick_slab',head='stone_brick_stairs')
 window(h,-1,5,11,2,1,sill='stone_brick_slab');window(h,1,5,11,2,1,sill='stone_brick_slab')
 # actual stepped parapet front, dark slate roof terminating behind screen.
 roof(h,-3,3,1,11,8,'slate','bricks',front_over=0)
 for x in range(-3,4):
  peak=9+(3-abs(x));h.box(x,8,0,x,peak,0,'bricks');h.slab(x,peak+1,0,'stone_brick_slab')
 window(h,0,9,0,2,sill='stone_brick_slab');h.at(0,12,0,'stone_bricks')
 h.at(0,13,0,'stone_brick_wall',north='none',south='none',east='none',west='none',up=True,waterlogged=False)
 entry(h);back_entry(h,0,11)
 h.stairrun(-2,2);h.at(2,1,8,'crafting_table');h.at(2,1,9,'furnace',facing=N,lit=False);h.chest(2,1,10,W)
 h.bed(1,5,8,'red',S);h.chest(-2,5,9,E);table(h,1,5,2);bench(h,1,5,3,facing=N)
 chimney(h,2,7,1,12);h.at(-2,0,12,'gravel');h.pot(-2,1,12,'fern')
 return h

def workers():
 # Modest two-floor artisan family home for edge lots. Short side wing and
 # rear yard give an irregular silhouette; main footprint under 9×12.
 h=Urban('workers_house_back_kitchen',9,12,[29,13],('edge','town','city','village','hamlet'))
 floor(h,-4,1,0,8);floor(h,1,4,4,8)
 masonry(h,-4,1,0,8,1,3,'stone_bricks','andesite','cobblestone')
 h.walls(1,4,4,8,1,3,'spruce_planks','stripped_spruce_log')
 h.box(1,1,5,1,2,6,None);h.door(1,1,5,'spruce',E)
 window(h,-2,2,0,1,sill='stone_brick_slab');window(h,-4,2,4,1,-1,'side',sill='stone_brick_slab');window(h,3,2,4,1,sill='spruce_slab')
 # Partial occupied half-timber top, two levels; side lean-to roof remains low.
 floor(h,-4,1,0,8,4);panel(h,-4,1,0,8,5,7,'light_gray_terracotta','stripped_spruce_log',(-1,),(4,),False)
 window(h,-3,5,0,2,sill='spruce_slab');window(h,0,5,0,2,sill='spruce_slab')
 window(h,-2,5,8,2,1,sill='spruce_slab')
 roof(h,-4,1,0,8,8,'wood','light_gray_terracotta','stripped_spruce_log',side_over=0)
 # Separate service roof falling into open yard on right of house.
 for x in range(2,6):
  t=11-(x-2); y=t//2
  for z in range(3,10):h.slab(x,y,z,'dark_oak_slab','top' if t%2 else 'bottom')
  for z in (4,8):
   for yy in range(4,y):h.at(x,yy,z,'spruce_planks')
 entry(h,wood='spruce',lamp=False);h.log(-1,3,-1,'stripped_spruce_log','z');h.lamp(-1,2,-1,True)
 h.stairrun(-3,2);h.bed(-2,5,6,'white',S);h.chest(-3,5,7,E)
 h.at(3,1,7,'smoker',facing=W,lit=False);h.at(3,1,6,'crafting_table');h.chest(2,1,7,W)
 # Attached back kitchen and direct rear outward door; side paved yard.
 back_entry(h,-1,8);chimney(h,3,8,1,7,'stone_bricks')
 for x in range(1,4):h.at(x,0,-1,'gravel');h.at(x,-1,-1,'dirt')
 for z in (0,1,2):h.at(3,0,z,'gravel');h.at(3,-1,z,'dirt')
 h.at(4,0,1,'cobblestone');h.pot(4,1,1,'fern');h.at(4,0,2,'stone_bricks');h.at(4,1,2,'composter',level=2)
 return h

def apothecary():
 # Narrow shop and enclosed upper chamber with offset covered herb terrace.
 # Infill palette differs logically from merchants: limewash, muted ochre,
 # roof fired clay. Rear courtyard supports work rather than random planters.
 h=Urban('apothecary_shop_and_herb_court',11,16,[27],('town','city','village'))
 floor(h,-5,1,0,13);floor(h,1,5,7,13)
 masonry(h,-5,1,0,13,1,3,'stone_bricks','cracked_stone_bricks','cobblestone')
 h.walls(1,5,7,13,1,3,'white_terracotta','stripped_oak_log');h.box(1,1,9,1,2,10,None);h.door(1,1,9,'oak',E)
 h.box(-4,2,0,-2,2,0,None)
 for x in (-4,-3,-2): h.pane(x,2,0);h.slab(x,1,-1,'spruce_slab','top')
 floor(h,-5,1,-1,13,4);panel(h,-5,1,-1,13,5,7,'white_terracotta','stripped_oak_log',(-2,),(4,8,11),True)
 window(h,-4,5,-1,2,sill='spruce_slab');window(h,0,5,-1,2,sill='spruce_slab');window(h,-3,5,13,2,1,sill='spruce_slab')
 for z in (4,9):window(h,-5,5,z,2,-1,'side',sill='spruce_slab')
 roof(h,-5,1,-1,13,8,'slate','white_terracotta','stripped_oak_log',pitch=1)
 window(h,-2,9,-1,1,sill='spruce_slab')
 # One-storey apothecary preparation annex; single lean-to with steeper
 # termination, supported by full walls, opposite open cultivated court.
 for x in range(2,7):
  t=12-(x-2);y=t//2
  for z in range(6,15):h.slab(x,y,z,'deepslate_tile_slab','top' if t%2 else 'bottom')
  if x<=5:
   for z in (7,13):
    for yy in range(4,y):h.at(x,yy,z,'white_terracotta')
 window(h,3,2,7,1,sill='stone_brick_slab');h.door(4,1,7,'spruce');h.stair(4,0,6,'stone_brick_stairs',S)
 # Raised herb beds, walled court, storage shelves and potion workstations.
 for x in (3,4):
  for z in (2,3,4):
   h.at(x,0,z,'coarse_dirt');h.at(x,-1,z,'dirt');h.pot(x,1,z,'fern' if z==2 else 'dandelion' if z==3 else 'poppy')
 yard(h,2,5,0,6,3)
 h.at(-4,1,2,'barrel',facing=E,open=False);h.at(-4,1,3,'cartography_table');h.chest(-4,1,6,E)
 h.at(4,1,11,'cauldron');h.at(4,1,12,'brewing_stand');h.at(3,1,12,'barrel',facing=N,open=False)
 h.stairrun(-4,7);h.bed(-1,5,11,'red',S);h.chest(-4,5,11,E);h.at(-4,5,3,'bookshelf');table(h,-2,5,3)
 entry(h,wood='oak');back_entry(h,0,13);chimney(h,-4,12,1,12)
 return h

def weaver():
 # Modest merchant-workshop house with long, narrow upper weaving room;
 # regular small side windows along room, not repeated decorative façade.
 h=Urban('weavers_workshop_and_drying_yard',9,16,[26],('town','city','village'))
 floor(h,-4,4,0,12);masonry(h,-4,4,0,12,1,3,'stone_bricks','andesite','cobblestone')
 window(h,-2,2,0,1,sill='stone_brick_slab');window(h,2,2,0,1,sill='stone_brick_slab')
 floor(h,-4,4,-1,12,4);panel(h,-4,4,-1,12,5,7,'white_terracotta','stripped_oak_log',(0,),(3,7,10),True)
 # Just two paired windows front: historically the lit working loft uses
 # a series of narrower openings, oriented to the actual loom benches.
 paired(h,-3,5,-1,sill='spruce_slab');window(h,2,5,-1,2,sill='spruce_slab')
 for z in (2,5,8,11):window(h,4,5,z,2,1,'side',sill='spruce_slab')
 window(h,-2,5,12,2,1,sill='spruce_slab');window(h,2,5,12,2,1,sill='spruce_slab')
 # Long ridge perpendicular to street, subdued wood/shingle roof.
 roof(h,-4,4,-1,12,8,'wood','white_terracotta','stripped_oak_log',pitch=1)
 window(h,0,10,-1,1,sill='spruce_slab');entry(h,wood='oak');back_entry(h,0,12)
 h.stairrun(-3,3);h.bed(1,1,10,'white',S);h.chest(-3,1,11,E)
 h.at(3,5,2,'loom',facing=W);h.at(3,5,5,'loom',facing=W);h.at(3,5,8,'loom',facing=W)
 h.at(-3,5,11,'white_wool');h.at(-2,5,11,'brown_wool');h.chest(-3,5,10,E)
 h.at(-3,1,9,'crafting_table');h.at(3,1,10,'barrel',facing=W,open=False);lamp_ceiling(h,0,7,7)
 yard(h,-4,4,13,15);h.at(-2,0,14,'stone_bricks');h.at(-2,1,14,'barrel',facing=N,open=False)
 chimney(h,-3,10,1,12,'stone_bricks')
 return h

def bakery():
 # Bakery: open lower baking/work room and attached low oven wing, not a
 # reskinned townhouse. Masonry bake-house has its own vented clay roof.
 h=Urban('bakery_oven_wing_and_bread_shop',11,15,[17],('village','town','city'))
 floor(h,-5,1,0,12);floor(h,1,5,4,12)
 masonry(h,-5,1,0,12,1,3,'stone_bricks','andesite','cobblestone')
 masonry(h,1,5,4,12,1,3,'bricks','granite','stone_bricks');h.box(1,1,7,1,2,8,None);h.door(1,1,7,'spruce',E)
 h.box(-4,2,0,-2,2,0,None)
 for x in (-4,-3,-2):h.pane(x,2,0);h.slab(x,1,-1,'spruce_slab','top')
 floor(h,-5,1,-1,12,4);panel(h,-5,1,-1,12,5,7,'light_gray_terracotta','stripped_dark_oak_log',(-2,),(4,8),True)
 window(h,-4,5,-1,2,sill='spruce_slab');window(h,0,5,-1,2,sill='spruce_slab');window(h,-3,5,12,2,1,sill='spruce_slab')
 roof(h,-5,1,-1,12,8,'clay','light_gray_terracotta','stripped_dark_oak_log')
 roof(h,2,5,4,12,4,'slate','bricks',axis='x',pitch=.5,front_over=0)
 window(h,3,2,4,1,sill='stone_brick_slab');h.door(4,1,4,'spruce');h.stair(4,0,3,'stone_brick_stairs',S)
 # Real baking oven masonry volume; functional smokers fronting work aisle.
 for z in range(9,12):h.at(5,1,z,'bricks');h.at(5,2,z,'bricks')
 h.at(4,1,9,'smoker',facing=W,lit=False);h.at(4,1,11,'furnace',facing=W,lit=False);h.box(4,2,9,4,3,11,'bricks');h.chimney(5,10,8,'bricks','brick_wall')
 h.at(3,1,6,'crafting_table');h.at(3,1,11,'barrel',facing=N,open=False)
 h.at(-4,1,3,'barrel',facing=E,open=False);h.at(-4,1,4,'crafting_table');h.chest(-4,1,11,E)
 h.stairrun(-4,6);h.bed(-1,5,10,'brown',S);h.chest(-4,5,11,E)
 entry(h);back_entry(h,0,12)
 for z in range(-1,4):
  for x in range(2,5):h.at(x,0,z,'gravel');h.at(x,-1,z,'dirt')
 h.at(1,0,-1,'gravel');h.at(1,-1,-1,'dirt')
 h.at(5,0,1,'stone_bricks');h.at(5,1,1,'barrel',facing=W,open=False)
 return h

def guildhall():
 # Market-hall archetype: raised upper guild room over an open triple-bay
 # stone arcade, arcade walls on both sides, entry centered. Not a giant
 # decorative house. One large public room, stairs, benches, trading floor.
 h=Urban('arcaded_market_and_guildhall',15,17,[24],('town','city'),FAMILIES+['ATLANTIC','HIGHLAND'])
 floor(h,-7,7,0,14,wood='stone_bricks')
 # Ground floor arcades. Central door required by placement API, inside
 # a narrow vestibule bay; outer arcade bays visibly open for trading.
 for x in (-7,-3,3,7):
  h.box(x,1,0,x,4,0,'stone_bricks')
  h.at(x,1,0,'polished_andesite');h.slab(x,4,-1,'stone_brick_slab','top')
 for x in range(-7,8):h.at(x,4,0,'stone_bricks')
 h.stair(-6,3,0,'stone_brick_stairs',E,'top');h.stair(-4,3,0,'stone_brick_stairs',W,'top');h.stair(4,3,0,'stone_brick_stairs',E,'top');h.stair(6,3,0,'stone_brick_stairs',W,'top')
 for x in (-7,7):
  for z in (0,5,10,14):h.box(x,1,z,x,4,z,'stone_bricks');h.at(x,1,z,'polished_andesite')
  for z in range(15):h.at(x,4,z,'stone_bricks')
  for z in (1,6,11):h.stair(x,3,z,'stone_brick_stairs',S,'top')
  for z in (4,9,13):h.stair(x,3,z,'stone_brick_stairs',N,'top')
 # Back wall and stair enclosure. Ground level still sheltered market, open
 # aisle through width; no stalls across entrance or upstairs path.
 h.box(-7,1,14,7,4,14,'stone_bricks');window(h,-4,2,14,2,1);window(h,4,2,14,2,1)
 h.box(-1,1,0,-1,3,0,'stone_bricks');h.box(1,1,0,1,3,0,'stone_bricks');h.at(0,3,0,'stone_bricks');entry(h,lamp=False)
 # Cloth-covered market tables inside the street arcade provide some
 # conspicuous trade activity at player eye level, without blocking doors.
 for x0,x1,cloth in ((-6,-4,'red_wool'),(4,6,'blue_wool')):
  for x in range(x0,x1+1):h.at(x,3,1,cloth if x!=x0+1 else 'white_wool')
  for x in (x0,x1):
   for y in (1,2):h.fence(x,y,1,'spruce')
 floor(h,-7,7,0,14,5);panel(h,-7,7,0,14,6,9,'white_terracotta','stripped_dark_oak_log',(-3,0,3),(5,10),False)
 for x in(-5,-1,1,5):window(h,x,6,0,2,sill='spruce_slab')
 for x in(-4,0,4):window(h,x,6,14,2,1,sill='spruce_slab')
 for x,out in ((-7,-1),(7,1)):
  for z in (2,7,12):window(h,x,6,z,2,out,'side',sill='spruce_slab')
 roof(h,-7,7,0,14,10,'slate','white_terracotta','stripped_dark_oak_log',axis='x',pitch=.75,front_over=0,side_over=1)
 # Roof ridge follows plaza façade, with central shallow gabled entrance
 # pediment (small volume, supported by main façade, no fantasy tower).
 for x in range(-2,3):
  peak=10+2-abs(x)
  for y in range(10,peak+1):h.at(x,y,0,'white_terracotta')
  h.stair(x,peak+1,-1,'deepslate_tile_stairs',E if x<0 else W) if x else h.slab(x,peak+1,-1,'deepslate_tile_slab')
  h.at(x,peak,-1,'deepslate_tiles')
 window(h,0,10,0,1,sill='spruce_slab')
 # Markets with produce bins on sides; public aisle free; actual central
 # meeting room upstairs with long table and lectern.
 for x in (-5,5):
  for z in (2,7,11):
   h.at(x,1,z,'barrel',facing=E if x<0 else W,open=False);h.trap(x,2,z,'spruce',E if x<0 else W,open=False)
 h.stairrun(-5,8,steps=5);h.at(5,1,12,'cartography_table');h.chest(4,1,13,W)
 for z in range(5,10):
  table(h,0,6,z,'dark_oak');bench(h,-1,6,z,'dark_oak',E);bench(h,1,6,z,'dark_oak',W)
 h.at(0,6,12,'lectern',facing=N,has_book=False,powered=False);h.at(-6,6,12,'bookshelf');h.at(6,6,12,'bookshelf')
 for x,z in ((-3,4),(3,4),(-3,10),(3,10)):lamp_ceiling(h,x,9,z,'stripped_dark_oak_log')
 return h

def compact_shop():
 # Compact street shop, seven-block plot, gabled dormer interrupts a
 # transverse ridge. Its eaves and lower asymmetrical shop are a different
 # silhouette from narrow front-gabled burgher or taller Alsatian house.
 h=Urban('compact_shop_and_dormer_house',7,11,[13,14],('town','city'))
 floor(h,-3,3,0,9);masonry(h,-3,3,0,9,1,3,'stone_bricks','andesite','cobblestone')
 h.box(-2,2,0,-1,2,0,None)
 for x in (-2,-1):h.pane(x,2,0);h.slab(x,1,-1,'spruce_slab','top')
 window(h,2,2,0,1,sill='stone_brick_slab');window(h,2,2,9,1,1,sill='stone_brick_slab')
 floor(h,-3,3,-1,9,4);panel(h,-3,3,-1,9,5,7,'white_terracotta','stripped_oak_log',(0,),(4,),True)
 window(h,-2,5,-1,2,sill='spruce_slab');window(h,2,5,-1,2,sill='spruce_slab');window(h,-1,5,9,2,1,sill='spruce_slab')
 window(h,-3,5,6,2,-1,'side',sill='spruce_slab');window(h,3,5,6,2,1,'side',sill='spruce_slab')
 # Genuine dormer roof enclosed behind main eave, one attic opening.
 roof(h,-3,3,-1,9,8,'clay','white_terracotta','stripped_oak_log',axis='x',pitch=.75,front_over=0,side_over=1)
 h.box(-1,8,-2,1,9,-2,'white_terracotta');h.box(-1,8,-1,-1,9,1,'white_terracotta');h.box(1,8,-1,1,9,1,'white_terracotta')
 h.box(0,8,-1,0,10,1,None);h.pane(0,9,-2);h.slab(0,8,-3,'spruce_slab','top')
 for z in range(-3,3):
  h.stair(-1,10,z,'brick_stairs',E);h.stair(1,10,z,'brick_stairs',W);h.at(0,10,z,'bricks');h.slab(0,11,z,'brick_slab')
 entry(h,wood='oak');back_entry(h,0,9);h.stairrun(-2,2)
 h.at(2,1,3,'cartography_table');h.at(2,1,4,'barrel',facing=W,open=False);h.chest(-2,1,8,E)
 h.bed(1,5,7,'white',S);h.chest(-2,5,7,E);table(h,1,5,2);bench(h,1,5,3,facing=N)
 chimney(h,2,7,1,12);return h

def paired_row():
 # Two individual street houses share a masonry party wall and back service
 # passage. Their distinct eaves, gables, floor heights and materials form
 # a small continuous urban frontage, not a single villa block.
 h=Urban('paired_street_houses_merchant_and_tailor',15,15,[13,14,26],('town','city'))
 floor(h,-7,7,0,12)
 masonry(h,-7,1,0,12,1,3,'stone_bricks','andesite','cobblestone')
 masonry(h,1,7,0,12,1,3,'bricks','granite','stone_bricks')
 # Main merchant entrance still fixed at x=0, secondary tailor's at x=5.
 # Separate selling window and support, individual lintels and thresholds.
 h.door(0,1,0,'oak');h.stair(0,0,-1,'stone_brick_stairs',S)
 h.door(5,1,0,'dark_oak');h.stair(5,0,-1,'stone_brick_stairs',S)
 for x in (-5,-4,-3):h.pane(x,2,0);h.slab(x,1,-1,'spruce_slab','top')
 window(h,3,2,0,1,sill='stone_brick_slab')
 window(h,6,2,12,1,1,sill='stone_brick_slab')
 floor(h,-7,1,-1,12,4);panel(h,-7,1,-1,12,5,7,'white_terracotta','stripped_oak_log',(-3,),(4,9),True)
 window(h,-5,5,-1,2,sill='spruce_slab');window(h,-1,5,-1,2,sill='spruce_slab')
 window(h,-4,5,12,2,1,sill='spruce_slab');window(h,-1,5,12,2,1,sill='spruce_slab')
 floor(h,-7,1,-1,12,8);panel(h,-7,1,-1,12,9,11,'terracotta','stripped_dark_oak_log',(-3,),(5,9),False)
 window(h,-5,9,-1,2,sill='spruce_slab');window(h,-1,9,-1,2,sill='spruce_slab')
 for x in range(-7,2):h.log(x,8,-1,'stripped_dark_oak_log','x')
 roof(h,-7,1,-1,12,12,'clay','terracotta','stripped_dark_oak_log',pitch=1.3)
 window(h,-3,13,-1,1,sill='spruce_slab')
 floor(h,1,7,0,12,4);masonry(h,1,7,0,12,5,7,'bricks','bricks','bricks')
 for x in range(2,8):h.at(x,4,0,'polished_andesite')
 window(h,3,5,0,2,sill='stone_brick_slab');window(h,5,5,0,2,sill='stone_brick_slab')
 window(h,4,5,12,2,1,sill='stone_brick_slab')
 roof(h,1,7,1,12,8,'slate','bricks',front_over=0)
 for x in range(1,8):
  peak=9+(3-abs(x-4));h.box(x,8,0,x,peak,0,'bricks');h.slab(x,peak+1,0,'stone_brick_slab')
 window(h,4,9,0,2,sill='stone_brick_slab')
 # Shared fire-resistant party wall up to lower roof, taller house continues
 # above; rear service passage joins two households without an open void.
 h.box(1,1,0,1,11,12,'stone_bricks');h.door(1,1,10,'oak',E)
 h.stairrun(-6,3);h.stairrun(-1,7,4);h.stairrun(6,4)
 h.at(-6,1,2,'cartography_table');h.at(-5,1,3,'barrel',facing=E,open=False)
 h.chest(-6,1,11,E);h.bed(-4,5,10,'white',S);h.bed(-4,9,10,'brown',S);h.chest(-6,5,11,E);h.chest(-6,9,11,E)
 h.at(3,1,8,'loom',facing=E);h.at(3,1,9,'crafting_table');h.chest(6,1,10,W);h.bed(3,5,10,'blue',S)
 h.at(3,5,3,'bookshelf');lamp_ceiling(h,-3,7,6);lamp_ceiling(h,4,7,6)
 chimney(h,-6,9,1,16);chimney(h,6,10,1,12)
 # Both service doors open into a shared work court. Stone boundary at sides.
 back_entry(h,-2,12);back_entry(h,5,12)
 for x in range(-6,7):
  for z in range(13,15):h.at(x,0,z,'gravel');h.at(x,-1,z,'dirt')
 h.log(-1,3,-1,'stripped_spruce_log','z');h.lamp(-1,2,-1,True)
 return h

if __name__=='__main__':
 for fn in (merchant,alsace,flemish,workers,apothecary,weaver,bakery,guildhall,paired_row,compact_shop):
  h=fn();out=h.export();print(h.id,h.roles,h.w,h.d,out['height'],len(h.b),len(h.mask))
