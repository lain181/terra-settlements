"""Keep the four 0.24 façades legible, give their empty/repetitive spaces working routes."""
from geometry import *
def cathedral():
 m=thaw(old.cathedral)
 # A west organ loft is set BEHIND the rose, not over it. South tower's actual
 # stairs link from the porch, through each landing, to the bells (formerly sealed).
 m.fill(9,13,1,4,2,2,None);m.fill(9,10,1,4,3,3,None)
 m.walkstair(14,7,0,39,4,mat='polished_diorite_stairs',plinth=ash)
 m.floor_at(11,17,5,9,38,ash)
 # Restore sightlines through the spiral where the older tower storeys intersect.
 m.walkstair(14,7,0,39,4,mat='polished_diorite_stairs',plinth=ash)
 m.ladder(11,8,1,39,'west',ash);m.floor_at(11,16,7,10,38,ash);m.ladder(11,8,1,39,'west',ash)
 m.floor_at(-7,7,5,9,9,wood)
 for x in range(-7,8):
  if x%3!=1:m.put(x,10,9,'dark_oak_fence',east='true',west='true')
  m.put(x,8,9,beam,axis='x')
 # A pipe organ in two great towers with a lower positive chest and open keyboard.
 for x in range(-6,7):
  if abs(x)<=1:continue
  h=4+(abs(x)-2)%4*2
  m.pillar(x,6,10,10+h,'waxed_exposed_cut_copper' if abs(x)%3==0 else 'andesite_wall')
  m.put(x,10+h+1,6,'polished_andesite_slab',type='bottom');m.put(x,10,7,wood)
 m.reading(-2,10,8,'north');m.reading(2,10,8,'north')
 # Organist's stair tucked into the other tower; fanned door into loft.
 m.walkstair(-14,7,0,9,3,mat='dark_oak_stairs',plinth=wood)
 m.floor_at(-14,-7,7,10,9,wood);m.fill(-9,-7,10,13,7,9,None)
 m.walkstair(-14,7,0,9,3,mat='dark_oak_stairs',plinth=wood)
 # Scale chancel to the player. A side door opens onto an unblocked circumambulatory;
 # the choir stalls sit parallel, not a row of chairs looking at the exterior wall.
 for s in (-1,1):
  for z in range(41,49):
   m.stair(s*6,1,z,'east' if s>0 else 'west','dark_oak_stairs');m.put(s*7,2,z,wood)
   if z in (41,45,48):m.put(s*7,3,z,'chiseled_bookshelf',facing='east' if s<0 else 'west',slot_0_occupied='true',slot_3_occupied='true')
 for z in (16,45):m.opening(-16,z,1,2,6,'polished_diorite',side=True)
 m.floor_at(-20,-16,43,47);m.floor_at(-20,-16,14,18)
 for x in (-5,5):m.put(x,3,54,'ochre_froglight');m.put(x,4,54,'white_candle',candles='3',lit='true')
 return m

def palace():
 m=thaw(old.palace)
 # Before: look into the dome, but above ground the two wings are almost empty.
 # Wrapped compartment walls preserve the existing public stair and ring walk.
 for side in (-1,1):
  for floor in [8,15]:
   x=side*16
   for z in range(15,32):
    if z in (18,19,25,26):continue
    for y in range(floor+1,floor+5):m.put(x,y,z,'dark_oak_planks' if y==floor+1 or z in (15,23,31) else 'white_terracotta')
   for z in (16,30):
    m.rack(side*23,z,floor+1,'bookshelf',2,2)
   if side>0:m.register(20,floor+1,28)
   else:
    for z in (24,27):
     for x in (-21,-20,-19):m.stair(x,floor+1,z,'north','dark_oak_stairs')
    m.reading(-20,floor+1,30,'north')
 # Distinct public emblems are stone mosaics flush with the two wing thresholds.
 for s in [-1,1]:
  for x in range(9,15):
   for z in range(7,12):
    if (x==12 and z!=7) or abs(x-12)==abs(z-10) and z>8:m.put(x*s,0,z,bronze)
  for z in [12,26]:
   m.put(s*24,3,z,'chiseled_bookshelf',facing='east' if s<0 else 'west',slot_0_occupied='true');m.put(s*24,4,z,beam)
 # A rear members' entrance opposite the public rotunda. Frame unlike three identical public façades.
 for z in (34,35):m.opening(0,z,1,3,6,'polished_diorite')
 for x in (-3,3):m.put(x,7,34,stone);m.lamp(x,6,33);m.put(x,7,33,stone)
 return m

def court():
 m=thaw(old.court)
 # Keep the front street cell truly level; flight rises behind the threshold.
 for x in range(-14,15):
  for z in range(6):
   m.fill(x,x,1,6,z,z,None)
   if z: m.pillar(x,z,1,z-1,ash);m.stair(x,z,z,'south','polished_diorite_stairs')
 # The old rectangular plinth was a solid block. Carve a public records room in its
 # rear third: 3-block clear, with windows & an independent, level east-side doorway.
 m.fill(-18,18,1,3,20,32,None)
 for x in (-16,-10,-4,4,10,16):
  for z in (23,29):m.pillar(x,z,1,3,ash)
 for x in (-13,-7,7,13):m.rack(x,22,1,'bookshelf',2,3)
 for x in (-11,-5,5):m.rack(x,30,1,'barrel',2,3,axis='x')
 for z in [22,26,30]:
  for s in [-1,1]:
   for x in range(18,22):
    if z==26:m.fill(s*x,s*x,1,3,z-1,z+1,None)
    else:m.put(s*x,2,z,'glass') if x<21 else None
 m.floor_at(16,21,24,28);m.register(4,1,25)
 # Working judge's conference room under the existing gallery.
 for x in range(-19,-13):
  if x>-17:m.pillar(x,29,6,12,wood)
  else:m.pillar(x,29,10,12,wood)
 m.rack(-19,30,6,'bookshelf',3,4);m.reading(-17,6,32,'east')
 for s in (-1,1):
  m.pillar(9*s,30,7,8,wood);m.put(9*s,9,30,'lantern')
  for x in (4,7):m.put(x*s,7,29,'dark_oak_fence',east='true',west='true')
 # The rear public archivist can reach the dais without leaving the building.
 m.floor_at(-2,2,32,34,5,wood)
 for j in range(1,6):
  z=25+j;m.fill(0,1,j+1,j+3,z,z,None)
  for x in [0,1]:m.stair(x,j,z,'south','polished_andesite_stairs');m.put(x,j-1,z,ash)
 m.fill(0,1,6,8,31,32,None);m.fill(0,1,6,6,27,27,None)
 return m

def exchange():
 m=thaw(old.exchange)
 # Install a real route up to the timekeeper's landing. Preserve the axial passage.
 end=m.walkstair(0,6,8,32,4,mat='dark_oak_stairs',plinth=wood)
 m.floor_at(6,10,8,9,8,wood);m.fill(6,6,9,12,8,9,None);m.fill(-4,-2,9,13,6,7,None);m.fill(-4,-3,9,13,2,5,None)
 m.ladder(3,8,9,33,'east',wood);m.floor_at(1,4,6,9,32,wood);m.ladder(3,8,9,33,'east',wood)
 # A weighing office, two operable loom bays, broad cloth tables, a rear delivery door.
 for x in range(-16,-7):
  if x in (-13,-12):continue
  m.pillar(x,23,1,5,wood if x%3==0 else 'white_terracotta')
 m.reading(-13,1,27);m.rack(-16,25,1,'bookshelf',2,3)
 for x in (8,13):
  m.put(x,1,24,'loom',facing='south');m.put(x,1,25,'loom',facing='south');m.put(x+1,1,25,'barrel',facing='south');m.put(x+1,2,25,'blue_wool' if x==8 else 'ochre_froglight')
 for z in (29,30):m.opening(0,z,1,3,6,'polished_diorite')
 # The hoist is on the same axis as that door. One pulley, one column of bales;
 # not a line of identical, implausible cranes over every window.
 for x in (-18,-12,-6,6,12,18):
  for z in (30,31):
   m.clear(x,25,z);m.clear(x,24,z);m.clear(x,23,z)
 for z in (29,30,31):m.put(0,7,z,beam,axis='z')
 for y in range(3,7):m.put(0,y,31,'iron_chain')
 m.put(0,2,31,'barrel',facing='up');m.put(0,1,31,'spruce_planks')
 m.floor_at(-2,2,30,31,0,ash)
 return m
