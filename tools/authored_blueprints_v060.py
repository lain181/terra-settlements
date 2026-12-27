#!/usr/bin/env python3
"""Distinct original morphology for Terra Settlements 0.6.
Rural assets use low mass, working courts and regional farm architecture;
urban assets fit narrow street frontage with no party-side projections.
"""
from pathlib import Path
import json
from authored_blueprints_v060_base import House,weather_and_plinth,roof_course_variation,shallow_roof,N,E,S,W,planter
ROOT=Path(__file__).parent
class ContextHouse(House):
    def __init__(self,id,w,d,families,roles,contexts):
        super().__init__(id,w,d,families,roles);self.contexts=contexts
    def export(self):
        obj=super().export()
        obj['contexts']=self.contexts
        (ROOT/(self.id+'.json')).write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False))
        return obj

def rural_yard(h,x0,x1,z0,z1,wood='oak',gate_x=None):
    """Working open court, not a fully flattened plank rectangle.
    Fence rails have their real connections and leave one approach gap.
    """
    cells={(x,z) for x in range(x0,x1+1) for z in range(z0,z1+1) if x in(x0,x1) or z in(z0,z1)}
    if gate_x is not None:cells.discard((gate_x,z0));cells.discard((gate_x+1,z0))
    for x,z in sorted(cells):
        h.at(x,0,z,'coarse_dirt');h.at(x,-1,z,'dirt')
        directions=[d for d,dx,dz in ((N,0,-1),(E,1,0),(S,0,1),(W,-1,0)) if (x+dx,z+dz) in cells]
        h.fence(x,1,z,wood,*directions)
def path(h,coords,base='gravel'):
    for x,z in coords:h.at(x,0,z,base);h.at(x,-1,z,'dirt')
def stone_wall(h,coords,material='cobblestone_wall'):
    cells=set(coords)
    for x,z in cells:
        h.at(x,0,z,'cobblestone');h.at(x,-1,z,'cobblestone')
        p={d:'low' if (x+dx,z+dz) in cells else 'none' for d,dx,dz in ((N,0,-1),(E,1,0),(S,0,1),(W,-1,0))}
        h.at(x,1,z,material,up=True,waterlogged=False,**p)
def flower_box(h,x0,z,wood='spruce'):
    for x in(x0,x0+1):
        h.at(x,0,z,'stone_bricks')
        h.at(x,1,z,wood+'_planks');h.pot(x,2,z,'poppy' if x==x0 else 'fern')
        h.trap(x,1,z-1,wood,N,open=True)

def croft():
    h=ContextHouse('rural_highland_croft_and_byre',13,15,['HIGHLAND','ATLANTIC','COAST','TAIGA','SNOW'],[29],['hamlet','village','edge'])
    # Horizontal stone longhouse with actual byre at east end, shared thick
    # low sod/wood roof, detached-looking but physically integrated. Broad
    # street frontage only one storey, small slit windows, walled farmyard.
    h.floor(-6,6,0,8,'spruce_planks','cobblestone')
    h.walls(-6,6,0,8,1,3,'cobblestone')
    for x,z in((-6,0),(6,0),(-6,8),(6,8)):
        h.box(x,1,z,x,3,z,'stone_bricks')
    for x in(-4,-2,3,5):
        h.win(x,2,0,1,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True,wood='spruce')
    h.win(-6,2,3,1,1,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(6,2,4,1,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.door(0,1,0,'dark_oak')
    h.log(0,3,0,'stripped_spruce_log','x');h.stair(0,0,-1,'stone_brick_stairs',S)
    # Interior byre is a real separate working zone rather than a palette
    # swap. Two-block passage and rear animal gate into court.
    h.box(2,1,1,2,3,7,'spruce_planks');h.box(2,1,4,2,2,5,None)
    h.door(4,1,8,'spruce',S)
    h.at(5,1,5,'hay_block',axis='y');h.at(5,1,6,'cauldron')
    h.at(4,1,2,'barrel',facing=N,open=False)
    h.at(-4,1,6,'crafting_table');h.at(-5,1,6,'furnace',facing=N,lit=False)
    h.bed(-4,1,2,'white',S);h.chest(-5,1,7,E)
    h.chimney(-5,6,7,'stone_bricks','stone_brick_wall')
    # Thick but low pitched longitudinal roof on long wall, dark brown wood
    # shingles with continuous ridge and local sod/weathered moss patches.
    h.gable(-6,6,0,8,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','cobblestone',axis='u',trim='spruce_stairs')
    # A restrained weathered repair band near sheltered eave only. Damp
    # moss remains down at stone footing, not a bright lone ridge patch.
    for x in(2,3,4):
        for z in(0,1):
            for y in range(4,8):
                name,p=h.b.get((x,y,z),('',{}))
                if name=='dark_oak_stairs':h.at(x,y,z,'spruce_stairs',**p)
    h.stair(-1,3,-1,'spruce_stairs',S,'top');h.stair(1,3,-1,'spruce_stairs',S,'top')
    h.slab(-1,3,-2,'spruce_slab','bottom');h.slab(0,3,-2,'spruce_slab','bottom');h.slab(1,3,-2,'spruce_slab','bottom')
    h.at(-1,0,-2,'stone_bricks');h.fence(-1,1,-2,'spruce');h.fence(-1,2,-2,'spruce')
    h.at(1,0,-2,'stone_bricks');h.fence(1,1,-2,'spruce');h.fence(1,2,-2,'spruce')
    h.log(1,3,-1,'stripped_spruce_log','z');h.lamp(1,2,-1,True)
    # Actual animal court rear and front-side paved/bounded useful space.
    stone_wall(h,[(x,14) for x in range(-6,7)]+[(-6,z) for z in range(9,15)]+[(6,z) for z in range(9,15)])
    path(h,[(x,z) for x in(3,4) for z in range(9,13)])
    h.at(5,0,12,'coarse_dirt');h.at(5,1,12,'hay_block',axis='y')
    h.at(-5,0,11,'cobblestone');h.at(-5,1,11,'barrel',facing=E,open=False)
    h.at(-4,0,-1,'stone_bricks');h.pot(-4,1,-1,'fern')
    weather_and_plinth(h)
    return h

def farmhouse():
    h=ContextHouse('rural_valley_farmhouse_and_orchard_court',15,17,['VALLEY','BIRCH','TAIGA','ALPINE','CHERRY','COAST','SAVANNA'],[29],['hamlet','village','edge'])
    beam='stripped_spruce_log';floor='spruce_planks';stone='stone_bricks';plaster='white_terracotta';brick='bricks'
    # Low, broad asymmetrical farmstead, upper half-storey sleeping loft
    # only above main house. Side service annex sits behind orchard court.
    h.floor(-7,2,0,13,floor,'cobblestone');h.floor(2,7,6,14,floor,'cobblestone')
    h.walls(-7,2,0,13,1,3,'cobblestone')
    h.door(0,1,0,'spruce')
    for x in(-5,-3,1):h.win(x,2,0,1,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.at(0,2,-1,None) # leave the central door threshold two full blocks clear
    for z in(3,8,11):h.win(-7,2,z,1,1,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.floor(-7,2,0,13,floor,y=4);h.walls(-7,2,0,13,5,6,plaster,beam)
    # Modest row of narrow windows; broad projecting roof reads as farmhouse,
    # not urban multi-storey tower. Actual loft bedroom with reachable stair.
    for x in(-5,-2,1):h.win(x,5,0,1,1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.win(-7,5,4,1,1,'side',-1,sill='spruce_slab',head='spruce_stairs')
    shallow_roof(h,-7,2,0,13,7,'dark_oak_planks','dark_oak_stairs','dark_oak_slab',plaster,'spruce_slab',over=1)
    h.walls(2,7,6,14,1,3,'spruce_planks',beam)
    h.box(2,1,8,2,2,9,None);h.door(2,1,8,'spruce',E)
    h.win(4,2,6,2,1,sill='spruce_slab',head='spruce_stairs')
    h.win(7,2,10,1,1,'side',1,sill='spruce_slab',head='spruce_stairs')
    h.gable(3,7,6,14,4,brick,'brick_stairs','brick_slab','spruce_planks',axis='u',trim='dark_oak_stairs')
    # Simple porch from full supported timbers and roof overhang.
    for x in(-1,0,1):h.slab(x,3,-2,'dark_oak_slab','bottom')
    for x in(-1,1):
        h.at(x,0,-2,stone);h.fence(x,1,-2,'spruce');h.fence(x,2,-2,'spruce')
    h.log(1,3,-1,beam,'z');h.lamp(1,2,-1,True)
    h.stair(0,0,-1,'stone_brick_stairs',S)
    # Working courtyard deliberately left open: hay/wood stores, gravel
    # approach, small fenced herb garden commonly absent from urban plots.
    rural_yard(h,3,7,0,5,'spruce',gate_x=4)
    for x,z in((4,2),(5,2),(6,2),(4,3),(5,3),(6,3)):
        h.at(x,0,z,'coarse_dirt')
        if x==4:h.pot(x,1,z,'poppy')
        elif x==5:h.pot(x,1,z,'fern')
    path(h,[(0,-2),(0,-3),(4,1),(4,4),(4,5)])
    h.at(6,0,4,'cobblestone');h.at(6,1,4,'composter',level=3)
    for x,z in((4,15),(5,15),(6,15)):h.log(x,0,z,beam,'x');h.log(x,1,z,beam,'x')
    h.slab(4,2,15,'spruce_slab');h.slab(5,2,15,'spruce_slab');h.slab(6,2,15,'spruce_slab')
    h.at(6,1,10,'barrel',facing=W,open=False);h.chest(6,1,13,W)
    h.at(-4,1,10,'crafting_table');h.at(-5,1,10,'furnace',facing=N,lit=False)
    h.chimney(-6,11,11,'bricks','brick_wall')
    h.stairrun(-5,4)
    h.bed(-4,5,11,'red',S);h.bed(0,5,10,'white',S)
    h.chest(-5,5,2,S);h.chest(-5,1,12,E)
    h.at(5,1,12,'composter',level=2)
    weather_and_plinth(h);roof_course_variation(h,'wood')
    return h

def granary_barn():
    h=ContextHouse('rural_raised_storage_barn_and_loading_yard',13,15,['VALLEY','BIRCH','ALPINE','TAIGA','COAST','HIGHLAND','CHERRY','SNOW'],[10,28,21],['hamlet','village','town','edge'])
    timber='stripped_spruce_log';stone='stone_bricks';floor='spruce_planks'
    # Long low storage barn with genuine lofty open central loading aisle,
    # stalls to sides, raised floor/stone piers and separate loft storage.
    h.floor(-6,6,0,10,floor,'cobblestone')
    h.walls(-6,6,0,10,1,6,'spruce_planks',timber)
    # Rough stone raised footing under timber walls; stair entry rather
    # than a visually arbitrary enormous slab foundation.
    for x in(-6,6):
        for z in range(0,11,3):
            h.at(x,0,z,'cobblestone');h.at(x,-1,z,'stone_bricks')
            for y in range(1,5):h.log(x,y,z,timber)
    for x in range(-6,7):
        h.log(x,4,0,timber,'x');h.log(x,4,10,timber,'x')
    h.door(0,1,0,'spruce');h.door(1,1,0,'spruce')
    for x in(-4,4):h.win(x,2,0,1,1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    for z in(3,7):h.win(-6,2,z,1,1,'side',-1,sill='spruce_slab',head='spruce_stairs')
    h.win(6,2,4,1,1,'side',1,sill='spruce_slab',head='spruce_stairs')
    h.door(0,1,10,'spruce',S);h.door(1,1,10,'spruce',S)
    # Storage loft accessible by one genuine stair. High bay remains open
    # above central through-route so storage silhouette has narrative logic.
    h.floor(-5,-1,1,8,floor,y=4);h.floor(2,5,1,8,floor,y=4)
    h.stairrun(-4,2)
    for x in(-4,3,4):
        h.at(x,5,7,'hay_block',axis='y')
    h.chest(-2,5,6,S);h.at(-3,5,6,'barrel',facing=E,open=False)
    h.chest(-5,1,8,E);h.at(-5,1,6,'barrel',facing=E,open=False)
    for x,z in((4,4),(5,4),(4,7),(5,7)):h.at(x,1,z,'hay_block',axis='y')
    h.at(3,1,8,'composter',level=4)
    # Thick shallow roof with continuous wood ridge and an actual front loft
    # shutter/hoist, unlike residential façade with large glass windows.
    shallow_roof(h,-6,6,0,10,7,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','spruce_planks','spruce_slab',over=1)
    h.box(-1,5,0,1,6,0,None);h.trap(0,5,0,'spruce',N,open=True)
    h.log(0,7,-1,timber,'z');h.log(0,7,-2,timber,'z')
    h.at(0,6,-2,'iron_chain',axis='y',waterlogged=False);h.at(0,5,-2,'iron_chain',axis='y',waterlogged=False)
    h.at(0,4,-2,'iron_chain',axis='y',waterlogged=False)
    h.at(0,3,-2,'barrel',facing=N,open=False)
    # Loading canopy supported by real beams, center road apron stays free
    # beneath, raised double stairs and open front drive.
    for x in range(-3,4):h.slab(x,4,-1,'spruce_slab','bottom')
    for x in(-3,3):
        h.at(x,0,-1,stone)
        for y in(1,2,3):h.log(x,y,-1,timber)
    h.stair(0,0,-1,'stone_brick_stairs',S);h.stair(1,0,-1,'stone_brick_stairs',S)
    # rear fenced storage yard with useful hay piles, not villa balcony.
    rural_yard(h,-6,6,11,14,'spruce',gate_x=0)
    path(h,[(x,z) for x in(0,1) for z in range(11,15)])
    for x,z in((-4,12),(-3,12),(4,12),(5,12)):
        h.at(x,0,z,'coarse_dirt');h.at(x,1,z,'hay_block',axis='y')
    weather_and_plinth(h);roof_course_variation(h,'wood')
    return h

def row_roof(h,x0,x1,z0,z1,eave,material,stairs,slab,wall,pitch=1,trim=None):
    """Party-side flush roof. Only street/rear eaves project; no lateral
    decorative geometry protrudes into an adjacent narrow frontage."""
    for x in range(x0,x1+1):
        dist=min(x-x0,x1-x);y=eave+dist*pitch
        for z in range(z0-1,z1+2):
            isridge=(x-(x0+x1)/2)==0
            if isridge:h.at(x,y,z,material);h.slab(x,y+1,z,slab)
            else:h.stair(x,y,z,trim or stairs if z in(z0-1,z1+1) else stairs,E if x<(x0+x1)/2 else W)
            if dist>0:
                for yy in range(y-pitch,y):h.at(x,yy,z,material)
        for z in(z0,z1):
            for yy in range(eave,max(eave,y-pitch)):h.at(x,yy,z,wall)
def urban_rowhouse():
    h=ContextHouse('city_narrow_jetty_rowhouse',9,15,['VALLEY','BIRCH','ALPINE','COAST','TAIGA','CHERRY','SAVANNA'],[13],['town','city'])
    # A narrow, deep urban plot, floor-to-floor verticality. Side masonry
    # party walls deliberately flush and windowless, two street bays.
    beam='stripped_dark_oak_log';stone='stone_bricks';floor='spruce_planks';plaster='white_terracotta'
    h.floor(-4,4,0,12,floor,'cobblestone')
    h.walls(-4,4,0,12,1,3,stone)
    h.door(0,1,0,'dark_oak')
    h.win(-3,2,0,1,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(2,2,0,1,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    # Two occupied upper jetties with real brackets, façade only; deep
    # rooms connected by side stairs; party walls not padded out laterally.
    h.floor(-4,4,-1,12,floor,y=4);h.walls(-4,4,-1,12,5,7,plaster,beam,beam)
    h.floor(-4,4,-2,12,floor,y=8);h.walls(-4,4,-2,12,9,11,'light_gray_terracotta',beam,beam)
    for x in(-4,-1,2,4):
        h.log(x,4,-1,beam,'z');h.stair(x,3,-1,'dark_oak_stairs',S,'top')
        h.log(x,8,-2,beam,'z');h.stair(x,7,-2,'dark_oak_stairs',S,'top')
    for y,z in((5,-1),(9,-2)):
        h.win(-3,y,z,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
        h.win(1,y,z,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
        for yy in range(y,y+3):h.log(0,yy,z,beam)
        h.win(-2,y,12,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    # Strong masonry party walls and true narrow gabled silhouette, no
    # sidehouse roof projection colliding with adjacent row lots.
    for x in(-4,4):
      for z in range(1,12):
        for y in(1,2,3,5,6,7,9,10,11):h.at(x,y,z,'stone_bricks' if y<4 else 'light_gray_terracotta')
    row_roof(h,-4,4,-2,12,12,'bricks','brick_stairs','brick_slab',plaster,trim='dark_oak_stairs')
    h.pane(0,14,-2);h.log(-1,13,-2,beam)
    # Narrow entrance, actual bracket light and supported sill flower box,
    # no broad detached yard fighting the street frontage.
    h.log(1,3,-1,beam,'z');h.lamp(1,2,-1,True)
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.at(-3,0,-1,stone);h.pot(-3,1,-1,'poppy')
    h.stairrun(-3,3);h.stairrun(-2,8,4)
    h.at(2,1,9,'crafting_table');h.at(2,1,10,'furnace',facing=N,lit=False);h.chest(3,1,11,W)
    h.bed(1,5,10,'red',S);h.chest(-1,5,11,E)
    h.bed(1,9,10,'white',S);h.chest(-2,9,2,S)
    h.chimney(3,11,15,'bricks','brick_wall')
    # tiny service rear court (not garden estate) behind common compact plot.
    path(h,[(0,13),(0,14),(1,13),(1,14)],'stone_bricks')
    h.door(0,1,12,'dark_oak',S)
    h.at(3,0,13,'stone_bricks');h.at(3,1,13,'barrel',facing=W,open=False)
    weather_and_plinth(h);roof_course_variation(h,'clay')
    return h

def urban_trade():
    h=ContextHouse('city_arcaded_trading_house',11,15,['VALLEY','BIRCH','ALPINE','COAST','CHERRY','TAIGA','SAVANNA'],[14],['town','city'])
    # Urban mixed-use house: ground arcade shop, upstairs two rooms, lower
    # rear merchant store wing. One intentionally recessed street shop bay.
    stone='stone_bricks';floor='spruce_planks';beam='stripped_dark_oak_log';plaster='white_terracotta'
    h.floor(-5,5,0,12,floor,'cobblestone')
    h.walls(-5,5,0,12,1,3,stone)
    h.door(0,1,0,'dark_oak')
    # Recessed active shop bay: pane behind the sheltered counter at v1,
    # visible timber lintel, no glued cyan pane on cube's frontal plane.
    h.box(-4,2,0,-1,3,0,None)
    for x in range(-4,0):
        h.at(x,1,0,'spruce_planks');h.pane(x,2,1);h.pane(x,3,1)
    h.log(-5,1,0,beam);h.log(-5,2,0,beam);h.log(-5,3,0,beam)
    h.log(1,1,0,beam);h.log(1,2,0,beam);h.log(1,3,0,beam)
    h.win(3,2,0,1,2,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    # Two floors and one taller steep roof, asymmetric street oriel and
    # shaded selling frontage. Side walls flush for attached city rows.
    h.floor(-5,5,-1,12,floor,y=4);h.walls(-5,5,-1,12,5,7,plaster,beam,beam)
    for x in(-5,-2,2,5):
        h.stair(x,3,-1,'dark_oak_stairs',S,'top');h.log(x,4,-1,beam,'z')
    h.floor(-4,-1,-2,-1,floor,y=4)
    h.box(-4,5,-2,-1,7,-2,plaster)
    for x in(-4,-1):
        for y in(5,6,7):h.log(x,y,-2,beam)
    h.box(-3,5,-1,-2,7,-1,None);h.pane(-3,5,-2);h.pane(-2,5,-2);h.pane(-3,6,-2);h.pane(-2,6,-2)
    for x in(-4,-3,-2,-1):h.stair(x,3,-2,'dark_oak_stairs',S,'top');h.slab(x,8,-2,'dark_oak_slab')
    h.win(1,5,-1,2,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    h.win(-2,5,12,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    row_roof(h,-5,5,-1,12,8,'deepslate_tiles','deepslate_tile_stairs','deepslate_tile_slab',plaster,trim='dark_oak_stairs')
    h.pane(0,10,-1);h.pane(0,11,-1)
    # Actual canvas canopy: full support at posts and striped carpet,
    # compact location within road-facing apron (not a detached villa).
    for x in range(-4,0):
        h.slab(x,3,-3,'dark_oak_slab','top');h.at(x,4,-3,'red_carpet' if x%2==0 else 'white_carpet')
    for x in(-4,-1):
        h.at(x,0,-3,stone);h.fence(x,1,-3,'dark_oak');h.fence(x,2,-3,'dark_oak');h.at(x,3,-3,'dark_oak_planks')
    h.at(-3,0,-1,'stone_bricks');h.at(-3,1,-1,'barrel',facing=N,open=False)
    h.at(-2,0,-1,'stone_bricks');h.at(-2,1,-1,'decorated_pot')
    h.log(1,4,-1,beam,'z');h.lamp(1,3,-1,True)
    h.stair(0,0,-1,'stone_brick_stairs',S)
    # Actual cartography/clerical trading counter, stock cellar, bedroom.
    h.at(-3,1,5,'cartography_table');h.at(-3,1,6,'lectern',facing=N,has_book=False,powered=False)
    h.chest(-4,1,11,E);h.at(3,1,10,'barrel',facing=N,open=False)
    h.stairrun(4,3)
    h.bed(2,5,10,'red',S);h.chest(-3,5,10,E)
    h.chimney(-4,11,12,'stone_bricks','stone_brick_wall')
    # Rear attached loading court, actual secondary door and stock under
    # lean-to sheltered canopy, no yard full of generic decorative clutter.
    h.door(0,1,12,'dark_oak',S)
    path(h,[(x,z) for x in(-1,0,1) for z in(13,14)],'stone_bricks')
    h.at(3,0,13,'stone_bricks');h.at(3,1,13,'barrel',facing=W,open=False)
    weather_and_plinth(h);roof_course_variation(h,'slate')
    return h

def urban_forge():
    h=ContextHouse('city_stone_forge_and_upper_rooms',11,13,['VALLEY','BIRCH','ALPINE','TAIGA','HIGHLAND','COAST','CHERRY'],[16],['town','city'])
    # Dense working street lot, not detached farmer/fisher house. Stone
    # ground storey reveals real open forge/workbench and tall vent stack;
    # rear upper sleeping room rises above a shallow front forging hall.
    floor='spruce_planks';stone='deepslate_bricks';beam='stripped_dark_oak_log';plaster='light_gray_terracotta'
    h.floor(-5,5,0,12,floor,'cobbled_deepslate');h.walls(-5,5,0,12,1,3,stone)
    h.door(0,1,0,'dark_oak')
    # Broad actual work opening on right, deep shadow against stone.
    h.box(2,1,0,4,3,0,None)
    for x in(1,5):h.box(x,1,0,x,3,0,'polished_deepslate')
    h.log(2,4,0,beam,'x');h.log(3,4,0,beam,'x');h.log(4,4,0,beam,'x')
    h.win(-4,2,0,2,1,sill='deepslate_brick_slab',head='deepslate_brick_stairs')
    # Rear upper mass occupies deep plot. Front forging room partly
    # double-height, separately roofed lower street shed.
    h.floor(-5,5,5,12,floor,y=4);h.walls(-5,5,5,12,5,7,plaster,beam,beam)
    for x in(-3,0,3):h.win(x,5,5,1,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    h.win(-2,5,12,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    row_roof(h,-5,5,5,12,8,'bricks','brick_stairs','brick_slab',plaster,trim='dark_oak_stairs')
    # Front lower roof is a single lean-to from rear stone wall into street.
    for z in range(-1,5):
      units=8+z
      y=units//2;half='top' if units%2 else 'bottom'
      for x in range(-5,6):
        h.slab(x,y,z,'deepslate_tile_slab',half)
        if z>0:h.at(x,y-1,z,'deepslate_tiles')
    h.chimney(4,8,14,'bricks','brick_wall')
    # Exterior from eye level purpose obvious: anvil and fuel cluster under
    # roof, with tool workbench positioned in clear open bay.
    h.at(3,1,2,'anvil',facing=N);h.at(4,1,3,'blast_furnace',facing=N,lit=False)
    h.at(3,1,4,'smithing_table');h.at(2,1,4,'grindstone',face='floor',facing=N)
    h.at(4,1,5,'cauldron');h.at(3,1,7,'barrel',facing=N,open=False)
    h.at(-4,1,11,'crafting_table');h.chest(-3,1,11,E)
    h.stairrun(-3,5)
    h.bed(1,5,10,'red',S);h.chest(3,5,10,W)
    h.stair(0,0,-1,'deepslate_brick_stairs',S)
    h.at(4,0,-1,stone);h.at(4,1,-1,'barrel',facing=N,open=False)
    h.log(1,4,-1,beam,'z');h.lamp(1,3,-1,True)
    weather_and_plinth(h,rough='cobbled_deepslate',dress='deepslate_bricks',moss='cobbled_deepslate',weather='cracked_deepslate_bricks')
    roof_course_variation(h,'clay')
    return h


def compact_cottage():
    h=ContextHouse('hamlet_compact_cottage_and_tool_shed',9,11,['VALLEY','BIRCH','ALPINE','TAIGA','HIGHLAND','COAST','CHERRY','SNOW','SAVANNA'],[29],['hamlet','village','edge'])
    # Small low irregular rural footprint for clustered hamlet lanes.
    # Single occupied room, rear side tool/supper shed and modest garden.
    h.floor(-4,1,0,9,'spruce_planks','cobblestone')
    h.floor(1,4,4,10,'spruce_planks','cobblestone')
    h.walls(-4,1,0,9,1,3,'white_terracotta','stripped_spruce_log')
    h.walls(1,4,4,10,1,3,'spruce_planks','stripped_spruce_log')
    for x,z in((-4,0),(1,0),(-4,9),(1,9)):
        h.at(x,1,z,'stone_bricks')
    h.door(0,1,0,'spruce')
    h.win(-3,2,0,1,1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.win(-4,2,4,1,1,'side',-1,sill='spruce_slab',head='spruce_stairs')
    h.win(-2,2,9,1,1,out=1,sill='spruce_slab',head='spruce_stairs')
    h.box(1,1,6,1,2,7,None);h.door(1,1,6,'spruce',E)
    h.win(3,2,4,1,1,sill='spruce_slab',head='spruce_stairs')
    h.gable(-4,1,0,9,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','white_terracotta',trim='spruce_stairs')
    h.gable(2,4,4,10,4,'bricks','brick_stairs','brick_slab','spruce_planks',axis='u',trim='dark_oak_stairs')
    # Real narrow covered threshold, beam and masonry stair.
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.log(1,3,-1,'stripped_spruce_log','z');h.lamp(1,2,-1,True)
    h.at(-3,0,-1,'stone_bricks');h.pot(-3,1,-1,'poppy')
    # Tiny rural tool court with flowers, woodpile, low trellis, not a city
    # row: frontage has a pocket of open land rather than occupied jetty.
    rural_yard(h,2,4,0,3,'spruce',gate_x=2)
    h.at(3,0,2,'coarse_dirt');h.pot(3,1,2,'fern')
    h.at(3,0,3,'coarse_dirt');h.at(3,1,3,'composter',level=2)
    h.at(3,1,8,'barrel',facing=W,open=False)
    h.chest(3,1,9,W)
    h.at(-3,1,7,'crafting_table');h.at(-3,1,8,'furnace',facing=N,lit=False)
    h.bed(-2,1,3,'white',S);h.chest(-3,1,6,E)
    h.chimney(-3,8,7,'stone_bricks','stone_brick_wall')
    weather_and_plinth(h);roof_course_variation(h,'wood')
    return h

def urban_stepped_row():
    h=ContextHouse('city_stepped_gable_masonry_rowhouse',9,13,['VALLEY','BIRCH','COAST','ALPINE','CHERRY','TAIGA','SAVANNA'],[13],['town','city'])
    # Contrasting compact city dwelling: dressed brick/masonry walls,
    # modest two-story street frontage, authentic stepped gable conceals
    # roof ends. Party walls remain flush, no detached villa-type yard.
    stone='stone_bricks';brick='bricks';floor='spruce_planks';beam='stripped_dark_oak_log'
    h.floor(-4,4,0,11,floor,'cobblestone');h.walls(-4,4,0,11,1,3,stone)
    h.door(0,1,0,'dark_oak')
    h.win(-3,2,0,1,2,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(2,2,0,1,2,sill='stone_brick_slab',head='stone_brick_stairs')
    h.floor(-4,4,0,11,floor,y=4);h.walls(-4,4,0,11,5,7,'bricks')
    # Brick pilasters and modest stone sill/lintel reveal instead of
    # ubiquitous dark timber grid.
    for x in(-4,0,4):
        h.box(x,5,0,x,7,0,'stone_bricks')
    for x in(-2,2):h.win(x,5,0,1,2,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(-2,5,11,2,2,out=1,sill='stone_brick_slab',head='stone_brick_stairs')
    for x in range(-4,5):h.at(x,4,0,'polished_andesite')
    row_roof(h,-4,4,1,11,8,'deepslate_tiles','deepslate_tile_stairs','deepslate_tile_slab','bricks',trim='deepslate_tile_stairs')
    # Stepped street gable extends over roof front, same structural brick
    # with actual stone slab cap courses, no pasted decoration.
    for x in range(-4,5):
        peak=9+(4-abs(x))//2
        for y in range(8,peak+1):h.at(x,y,0,'bricks')
        h.slab(x,peak+1,0,'stone_brick_slab','bottom')
    h.pane(0,9,0);h.slab(0,8,-1,'stone_brick_slab','top')
    # Solid street threshold, bracket lantern, restrained planter.
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.log(1,3,-1,beam,'z');h.lamp(1,2,-1,True)
    h.at(-2,0,-1,stone);h.pot(-2,1,-1,'fern')
    h.stairrun(-3,4)
    h.at(2,1,8,'crafting_table');h.at(2,1,9,'furnace',facing=N,lit=False)
    h.chest(3,1,10,W);h.bed(1,5,9,'red',S);h.chest(-2,5,10,E)
    h.chimney(3,10,13,'bricks','brick_wall')
    h.door(0,1,11,'dark_oak',S)
    path(h,[(0,12),(1,12)],'stone_bricks')
    weather_and_plinth(h);roof_course_variation(h,'slate')
    return h
if __name__=='__main__':
    for fn in(croft,farmhouse,granary_barn,urban_rowhouse,urban_trade,urban_forge,compact_cottage,urban_stepped_row):
        h=fn();out=h.export();print(h.id,h.contexts,h.w,h.d,out['height'],len(h.b),len(h.mask))
