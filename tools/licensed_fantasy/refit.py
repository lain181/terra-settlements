"""Block-level fit to the mod's town palette; no replacement building generator."""
S='minecraft:'
def adapt(key,b):
 def put(u,h,v,n,**p):b[u,h,v]={'Name':S+n,**({'Properties':p} if p else {})}
 def clear(u,h,v):b.pop((u,h,v),None)
 def door(u,h,v,face='south',hinge='right'):
  for y,k in [(h,'lower'),(h+1,'upper')]:put(u,y,v,'spruce_door',half=k,hinge=hinge,open='false',powered='false',facing=face)
 def glass(u,y,v,dir='x'):
  put(u,y,v,'glass_pane',east=str(dir=='x').lower(),west=str(dir=='x').lower(),north=str(dir=='z').lower(),south=str(dir=='z').lower(),waterlogged='false')
 def slab(u,y,v,material='spruce',half='bottom'):
  put(u,y,v,material+'_slab',type=half,waterlogged='false')
 def tread(u,y,v,direction,mat='stone_brick',half='bottom'):
  put(u,y,v,mat+'_stairs',facing=direction,shape='straight',half=half,waterlogged='false')
 def lint(u,y,v,axis='x'):put(u,y,v,'stripped_spruce_log',axis=axis)
 def shutter(u,h,v,facing):put(u,h,v,'spruce_trapdoor',facing=facing,half='bottom',open='true',powered='false',waterlogged='false')
 def planks(u,h,v,x='spruce'):put(u,h,v,x+'_planks')
 def add_work(u,h,v,name,facing):
  put(u,h,v,name,facing=facing,**({'open':'false'} if name=='barrel' else {}))
 # Keep creator roof geometry; change only the material of complete roof tiles; restore normal historic materials.
 # Jars before this update had the same roof outline but used a literal pumpkin/gold/honey mosaic in random cells.
 inn={'warped_wart_block','warped_planks','stripped_warped_hyphae','prismarine','cyan_wool'}
 forge={'resin_bricks','resin_block','orange_concrete','orange_wool','raw_gold_block','pumpkin','magma_block','honeycomb_block'}
 exchange={'green_terracotta','green_concrete','green_wool','lime_terracotta'}
 for (u,y,v),s in list(b.items()):
  n=s['Name'][10:];p=s.get('Properties',{})
  # Demote the aggressive pin/sword pickets so that the timber ridges, finials and working chimneys read instead.
  if key!='bell_chapel' and y>=9 and (n in ('iron_bars','gray_candle','light_gray_candle') or n in ('stone_brick_wall','dark_oak_fence') and y>=12):
   clear(u,y,v);continue
  if key=='bell_chapel' and y>=8 and n in ('iron_bars','light_gray_candle') or (key=='bell_chapel' and y>=30):
   clear(u,y,v);continue
  if key=='posting_inn' and n in inn and y>=5:
   put(u,y,v,'deepslate_bricks' if y%5==1 else 'deepslate_tiles');continue
  if key=='posting_inn' and n in ('prismarine_stairs','warped_stairs') and y>=5:
   put(u,y,v,'deepslate_tile_stairs',**p);continue
  if key=='posting_inn' and n=='warped_trapdoor' and y>=5:put(u,y,v,'dark_oak_trapdoor',**p);continue
  if key=='forge_court' and n in forge and y>=5:
   put(u,y,v,'bricks' if y%4!=3 else 'terracotta');continue
  if key=='cloth_exchange' and n in exchange and y>=7:
   put(u,y,v,'waxed_weathered_cut_copper' if y%6!=1 else 'waxed_oxidized_cut_copper');continue
  if key=='cloth_exchange' and y>=6 and n in ('cobweb','iron_chain') and not any(b.get((u,h,v),{}).get('Name','').endswith(('_lantern',':lantern')) for h in range(y-3,y)):clear(u,y,v);continue
  if key=='cloth_exchange' and y>=9 and n in ('warped_fence','warped_trapdoor'):
   put(u,y,v,n.replace('warped','dark_oak'),**p);continue
  if key=='bell_chapel' and n in ('black_wool','coal_block','obsidian','cracked_deepslate_tiles','deepslate','cobbled_deepslate') and y>=7:
   put(u,y,v,'deepslate_tiles' if y%5!=4 else 'deepslate_bricks');continue
  # The source plaster was white plank/calcite/diorite noise. Real plaster panels have uninterrupted colour fields;
  # retain cut-stone quoins, frame, shadow and any real stained glass.
  if key!='bell_chapel' and y>=5 and n in ('pale_oak_planks','diorite','calcite'):
   put(u,y,v,'smooth_sandstone');continue
  # Adjacent shrubs weren't imported; strip the path-side fence segments which previously connected to that foliage.
  if key=='bell_chapel' and n in ('spruce_fence','oak_fence','dark_oak_fence') and y<=3 and v<=1 and abs(u)>=5:clear(u,y,v)
  if key=='cloth_exchange' and y==1 and v<0 and n.endswith('_fence'):clear(u,y,v)
 if key=='posting_inn':
  # Both oriel casements admit light rather than looking like blank trapdoor shutters from street level.
  for u in (-4,5):
   for y in (2,3,6,7):
    glass(u,y,-1)
   for x in (u-1,u+1):
    for y in (6,7):
     shutter(x,y,-2,'south')
   for x in range(u-1,u+2):slab(x,5,-2,'spruce','top')
  # Working service door opens from the authentic kitchen stair aisle, not through the original kitchen range.
  for v in (9,10,11,12,13,14,15):
   for h in (1,2):clear(-1,h,v)
   if v>=12:put(-1,0,v,'andesite')
  door(-1,1,11)
  for u in (-4,-3,3,4):
   for y in (2,3):glass(u,y,11)
   slab(u,1,12,'spruce','top')
  for u in (-5,-2,2,5):
   for h in (2,3):shutter(u,h,12,'north')
  for u in range(-2,1):lint(u,3,11)
  # Small dray apron below the back opening; grocery barrels sit aside the egress.
  for u in range(-3,2):
   for v in range(12,16):put(u,0,v,'andesite' if v%4 else 'stone_bricks')
  add_work(0,1,14,'barrel','south');add_work(1,1,14,'barrel','south')
  # Route the flue from the built-in paired smokers at 1,10 through the roof, with dressed coping above.
  for y in range(2,13):put(1,y,10,'bricks')
  for y in (10,11):put(2,y,10,'bricks')
  put(1,13,10,'brick_wall',up='true',north='none',south='none',east='none',west='none',waterlogged='false')
  # Painted pub sign as an actual cloth pennon and bracket, no entity NBT or text.
  lint(-3,4,0,'z');slab(-3,4,-1,'dark_oak','top')
  put(-3,3,-1,'red_wall_banner',facing='north')
  put(-3,3,0,'stripped_spruce_log',axis='y')
 if key=='forge_court':
  # Put functional items in the *open* smithy on the front edge rather than burying them in the ground.
  for u in range(-15,-5):
   for v in range(6,12):
    if b.get((u,0,v),{}).get('Name','').split(':')[-1] in ('gravel','iron_ore','copper_ore','anvil','deepslate_iron_ore','cauldron','water_cauldron','raw_copper_block','magma_block'):
     put(u,0,v,'polished_andesite' if (u+v)%5 else 'andesite')
  put(-12,1,8,'anvil',facing='east');put(-12,1,9,'smithing_table');put(-8,1,10,'water_cauldron',level='3')
  # Keep a generous 3-block cart opening; one substantial post actually holds the outer roof sill.
  for u in (-15,-7):
   for y in range(1,5):lint(u,y,6,'y')
   put(u,0,6,'stone_bricks')
  for u in (-14,-13,-12,-11,-10,-9,-8):lint(u,4,6)
  # The original forge flues into a brick stack in the service wing.
  for y in range(2,14):put(-10,y,12,'bricks')
  put(-10,14,12,'brick_wall',up='true',north='none',south='none',east='none',west='none',waterlogged='false')
  # Workroom already has two opposing real doors and a private service gate at right.
  for u in (-2,2):
   for y in (2,3):glass(u,y,0)
  for u in (-1,0,1):
   for h in (6,7):glass(u,h,0)
   slab(u,5,-1,'spruce','top')
  for u in (-2,2):shutter(u,6,-1,'south')
 if key=='cloth_exchange':
  # The market's double-counter connects to the merchant's room; no second inaccessible façade.
  for u in range(6,11):
   for y in (2,3):clear(u,y,3)
   put(u,1,3,'stripped_oak_log',axis='x');slab(u,1,2,'spruce','top')
   slab(u,4,2,'spruce','bottom')
  for u in (6,10):
   put(u,2,2,'spruce_fence',east='false',west='false',north='false',south='false',waterlogged='false')
   put(u,3,2,'spruce_fence',east='false',west='false',north='false',south='false',waterlogged='false')
  put(7,2,3,'light_blue_carpet');put(9,2,3,'red_carpet')
  # Keep the street eyes clear of the old plank balcony, and preserve the original posts supporting it.
  for u in (-1,0,1):
   for y in (6,7):glass(u,y,-1)
   clear(u,5,-3)
  # Restore ladder onto actual supported lintel (source block below central loft was a partial decorative stair).
  put(3,12,11,'stripped_spruce_log',axis='y')
 if key=='bell_chapel':
  # Keep the indigenous chapel tower; original 7-block single fence/candle needle is replaced with a modest finial.
  for h in (30,31,32):put(0,h,4,'deepslate_tile_wall',up='true',north='none',south='none',east='none',west='none',waterlogged='false')
  # Missing structural backs for upper loft ladder and wall torch in the source.
  put(3,12,2,'stone_bricks');put(0,15,22,'stone_bricks')
  # The nave's vestry exit between the original choir and outer wall. Align both thresholds to proper landings.
  for u in range(4,8):
   for v in range(15,18):
    if u>=6:put(u,0,v,'stone_bricks')
  door(6,1,16,'east')
  for u in (4,5,7):
   for h in (1,2):clear(u,h,16)
 if key=='posting_inn':
  # Covered coach entry between the two native bed bays. It stays open in the day so the lobby reads from the road.
  for u in (-2,2):
   for y in range(1,4):lint(u,y,1,'y')
   put(u,0,1,'stone_bricks')
  for u in range(-2,3):
   for v in (1,2):slab(u,4,v,'dark_oak')
   lint(u,3,1)
  for u in (0,1):
   for h in (1,2):b[u,h,3]['Properties']['open']='true'
  # Street seats sit below the casements; a short hitching rail is beside (never across) the door.
  for u in (3,4,5):tread(u,1,-2,'south','spruce');put(u,0,-2,'andesite')
  for u in (-6,-5,-4):
   put(u,1,-3,'spruce_fence',east=str(u!=-4).lower(),west=str(u!=-6).lower(),north='false',south='false',waterlogged='false')
   put(u,0,-3,'andesite')
 if key=='bell_chapel':
  for u in (-2,2):
   put(u,1,-1,'polished_tuff');put(u,2,-1,'tuff_brick_wall',up='true',east='none',west='none',north='none',south='none',waterlogged='false')
   put(u,3,-1,'chiseled_tuff_bricks')
  tread(-1,4,-1,'west','tuff_brick','top');tread(1,4,-1,'east','tuff_brick','top')
  put(0,5,-1,'chiseled_tuff_bricks')
 def climb(u,from_v,rise):
  for i in range(1,rise+1):
   v=from_v+i
   for h in range(1,i):put(u,h,v,'spruce_planks')
   tread(u,i,v,'south','spruce')
   for h in (i+1,i+2,i+3):clear(u,h,v)
  for v in (from_v,from_v-1):
   for h in (1,2):clear(u,h,v)
  put(u,rise,from_v+rise+1,'spruce_planks')
  for h in (rise+1,rise+2):clear(u,h,from_v+rise+1)
 if key=='posting_inn':
  # Restore an ascending 1:1 stair and two blocks of headroom under the original stairwell trapdoors.
  climb(-4,4,4)
  for u in (-4,-3,-2,-1):
   put(u,4,9,'spruce_planks')
   for y in (5,6):clear(u,y,9)
  # Service gate in the back of the counter, opposite the public bar.
  for u,v in [(-1,7),(-1,8),(-1,9),(0,9),(1,9),(2,9)]:
   for y in (1,2):clear(u,y,v)
   planks(u,0,v)
 if key=='forge_court':
  # A visible run of paving joins the original west side doorway to the open smithing yard.
  for u in range(-13,2):
   for v in (-1,0):
    if (u,0,v) not in b:put(u,0,v,'andesite')
  for u in (-11,-10):
   for v in range(7):
    if (u,0,v) not in b:put(u,0,v,'andesite')
  # A real side ladder in the map is insufficient for guest AI; provide the family stair to the original sleeping floor.
  climb(3,3,5)
  for u in (3,2,1,0):
   put(u,5,9,'spruce_planks')
   for y in (6,7):clear(u,y,9)
 if key=='cloth_exchange':
  # Some stacked original looms served as ceiling and wall texture, not as usable workstations.
  # Replace those display-only duplicate looms with bolts of cloth. Three original working looms remain.
  for u,y,v,cloth in [(10,3,9,'light_blue_wool'),(11,3,9,'blue_wool'),(11,1,9,'light_gray_wool'),(2,1,14,'white_wool')]:
   put(u,y,v,cloth)
 if key=='posting_inn':
  # The source guest bays are one block lower than the main loft. A conventional stair to the gallery
  # and two short downward steps join both small flanking rooms without jumping or chaining trapdoors.
  climb(-4,3,5)
  for u in range(-5,7):
   planks(u,5,9)
   for y in (6,7):clear(u,y,9)
  for u in (-5,6):
   for v in range(5,9):
    planks(u,5,v)
    for y in (6,7):clear(u,y,v)
   tread(u,5,4,'south','spruce')
   for y in (6,7):clear(u,y,4)
   for v in range(4):
    planks(u,4,v)
    for y in (5,6):clear(u,y,v)
  for v in (5,6,7,8):
   planks(0,5,v)
   for y in (6,7):clear(0,y,v)
  # From the taproom range to a full freestanding stack *above* the apex, not a red patch in the slate.
  for y in range(12,17):
   put(1,y,10,'bricks')
   if y<15:put(2,y,10,'bricks')
  for u in (1,2):put(u,16,10,'bricks')
  for u in (1,2):put(u,17,10,'brick_wall',waterlogged='false',up='true',north='none',south='none',east='none',west='none')
 if key=='forge_court':
  for u in (-1,0,1):
   planks(u,5,10)
   for h in (6,7):clear(u,h,10)
  tread(-11,1,10,'south','polished_andesite')
  for h in (2,3):clear(-11,h,10)
 if key=='cloth_exchange':
  # Primary textile counter directly under the main street gable, not hidden on a side wing.
  # Three bolts behind the counter, lit by daylight; no banners obscuring either window.
  for u,colour in zip((-3,-2,-1),('blue','white','red')):
   for v in (1,2,3):
    for h in (1,2,3):clear(u,h,v)
   put(u,0,1,'andesite');slab(u,1,1,'dark_oak','top')
   planks(u,1,2);put(u,2,2,colour+'_carpet');put(u,1,3,colour+'_wool')
   put(u,4,0,'spruce_trapdoor',facing='south',half='top',open='false',powered='false',waterlogged='false')
   lint(u,4,1)
  for u in (1,2,3):
   for y in (2,3):glass(u,y,2)
  shutter(3,2,1,'south')
  # Two real casements through the curved timber-fronted bays, preserving the ring beams.
  for u in (-10,-9,-8):
   for h in (2,3,8,9):glass(u,h,1)
  for u in (-11,-7):
   for h in (2,3,8,9):glass(u,h,2,'z')
  for u in (-10,-9,-8):
   for h in (1,7):slab(u,h,0,'spruce','top')
  for u in (7,8,9):
   for h in (3,4,8,9):
    upper=17 if h>=7 else 18;glass(u,h,upper)
  # Present samples to the actual street; clear unused signs represented by backing junk on the threshold.
  for pos in [(0,2,1),(0,3,1)]:clear(*pos)
 if key=='forge_court':
  put(-11,1,11,'blast_furnace',facing='north',lit='false')
  put(-11,2,11,'polished_blackstone_bricks')
  put(-10,1,11,'campfire',facing='north',lit='true',signal_fire='false',waterlogged='false')
  # The smith's public street entrance sits between the house door and the arcade. Center a compact
  # lot on the shared approach instead of reserving 35 blocks for a physically 24-block-wide structure.
  for u in (-6,-5,-4):
   for v in range(-2,6):
    if (u,0,v) not in b:put(u,0,v,'andesite')
  for u in range(-11,-4):
   for v in (4,5):
    if (u,0,v) not in b:put(u,0,v,'andesite')
 if key=='cloth_exchange':
  clear(2,2,1) # source wall torch hung on a panel that now opens to the counter
 if key=='forge_court':
  # Stand on the stone working strip in front of the levelled furnace, not on the old upper-furnace step.
  for v in (7,8,9,10):
   put(-11,0,v,'polished_andesite')
   for y in (1,2):clear(-11,y,v)
 if key=='posting_inn':
  # The standing 2-gable house is the licensed author's: keep it intact. An added coaching court
  # beside it turns the plot into a working posting inn, not a row of guest rooms beside a road.
  # Two 3-block-wide, 4-deep horse bays open directly to one shared forecourt; an independent
  # 3-block-wide lane continues down the side to the kitchen door/meal barrels at the back.
  for u in range(-16,-6):
   for v in range(-2,16):
    if (u,0,v) not in b:
     surface='gravel' if -9<=u<=-7 or v<4 else 'coarse_dirt'
     if u<=-10 and 3<=v<=9:surface='packed_mud'
     put(u,0,v,surface)
  for u in range(-9,2):
   for v in (13,14,15):
    if (u,0,v) not in b:put(u,0,v,'gravel')
  # Shared sett approach connects the public road, the full-width open carriage gate and the inn lobby.
  for u in range(-13,2):
   for v in (-3,-2):
    if -7<=u<=0 and v==-3 and (u,1,v) in b:clear(u,1,v)
    if (u,0,v) not in b:put(u,0,v,'andesite')
  def fence(u,y,v,links):
   put(u,y,v,'spruce_fence',**{d:str(d in links).lower() for d in ('north','east','south','west')},waterlogged='false')
  # A low open-fronted weather shelter carried on posts with stone shoes, no opaque facade.
  for u in (-16,-13,-10):
   for v in (4,9):
    put(u,1,v,'stone_bricks')
    for h in range(2,5 if v==4 else 6):lint(u,h,v,'y')
  for u in range(-16,-9):
   lint(u,4,4);lint(u,5,9)
   # Half-block roof profile rises 1.5 blocks in six, distinctly quieter than the inn's high slate.
   for v in range(3,11):
    if v<5:y,half=4,'top'
    elif v<7:y,half=5,'bottom'
    elif v<9:y,half=5,'top'
    else:y,half=6,'bottom'
    slab(u,y,v,'spruce',half)
  # Load-bearing rafters across the width of the stalls, edge boards shade the bay openings.
  for u in (-16,-13,-10):
   for v in range(5,9):lint(u,4 if v<=6 else 5,v,'z')
  # Separate the bays with a stockman's rail; do not close their fronts or the field-side exit.
  for u in (-16,-13,-10):
   for v in (6,7,8):fence(u,1,v,{'north','south'})
  for u in (-15,-14,-12,-11):fence(u,1,9,{'west','east'})
  put(-15,1,8,'hay_block',axis='x');put(-12,1,8,'hay_block',axis='z')
  put(-11,1,8,'water_cauldron',level='3')
  # Manger on the entrance side is recognizable on foot; a real wagon can still turn through the court.
  put(-16,1,1,'hay_block',axis='x');put(-15,1,1,'water_cauldron',level='3')
  for u,v in ((-16,-1),(-7,1)):
   put(u,0,v,'stone_bricks');put(u,1,v,'cobblestone_wall',up='true',east='none',west='none',north='none',south='none',waterlogged='false')
   lint(u,2,v,'y');put(u,3,v,'lantern',hanging='false',waterlogged='false')
  for v in (10,11,12,13):fence(-16,1,v,{'north','south'})
  # Enough clear area for a horse 1.4 blocks wide, even underneath both front crossbeams.
  for u in (-15,-14,-12,-11):
   for v in (4,5,6,7):
    for h in (1,2,3):clear(u,h,v)
