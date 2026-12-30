#!/usr/bin/env python3
"""Original Alpine and forest vernacular designs. Coordinates are authored
from regional morphology, not copied from third-party Minecraft schematics."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authored_blueprints import House,N,E,S,W
ROOT=Path(__file__).parent
WOOD='spruce'
FLOOR='spruce_planks'
BEAM='stripped_spruce_log'
ROCK='cobblestone'
DRESS='stone_bricks'
REG=['ALPINE','SNOW','TAIGA']
RURAL=['hamlet','village','edge']
ALL=['hamlet','village','town','city','edge']

class AlpineHouse(House):
    def __init__(self,id,w,d,families,roles,contexts):
        super().__init__(id,w,d,families,roles); self.contexts=contexts
    def export(self):
        obj=super().to_dict(); obj['contexts']=self.contexts
        obj['source']='original alpine vernacular, Terra Settlements 0.7'
        (ROOT/(self.id+'.json')).write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False))
        return obj

def base(h,x0,x1,z0,z1,wall=ROCK,ytop=3):
    h.floor(x0,x1,z0,z1,FLOOR,ROCK)
    h.walls(x0,x1,z0,z1,1,ytop,wall)
    for x in range(x0,x1+1):
        for z in (z0,z1):h.at(x,0,z,ROCK)
    for z in range(z0+1,z1):
        for x in (x0,x1):h.at(x,0,z,ROCK)
    # Stone jamb courses and narrow weathered basal clusters; no random
    # checkerboard. Corner dress is selected only at the ground course.
    for x,z in [(x0,z0),(x1,z0),(x0,z1),(x1,z1)]:
        h.at(x,1,z,'stone_bricks')
    for x in range(x0+1,min(x0+4,x1)):
        h.at(x,1,z1,'mossy_cobblestone')
        h.at(x,0,z1,'cobblestone')
    for z in range(z0+1,min(z0+3,z1)):
        h.at(x0,1,z,'andesite')
    for x in range(x0,x1+1):
        for z in [z0,z1]: h.at(x,ytop,z,'stone_bricks')
    for z in range(z0+1,z1):
        for x in [x0,x1]: h.at(x,ytop,z,'stone_bricks')

def timber(h,x0,x1,z0,z1,y=4,plaster=None):
    h.floor(x0,x1,z0,z1,FLOOR,y=y)
    # Horizontal log construction (Blockbau), contrast to English
    # vertical half-timbering. Only one visible strong sill/cap band.
    h.walls(x0,x1,z0,z1,y+1,y+3,FLOOR)
    for x in range(x0,x1+1):
        for z in (z0,z1):
            h.log(x,y,z,BEAM,'x'); h.at(x,y+3,z,'spruce_planks')
            if x in (x0,x1): h.log(x,y+1,z,BEAM,'y'); h.log(x,y+2,z,BEAM,'y')
            elif plaster: h.at(x,y+1,z,plaster); h.at(x,y+2,z,plaster)
    for z in range(z0+1,z1):
        for x in (x0,x1):
            h.log(x,y,z,BEAM,'z'); h.at(x,y+3,z,'spruce_planks')
            if plaster:
                h.at(x,y+1,z,plaster);h.at(x,y+2,z,plaster)
    for k in (x0+4,x1-4):
        if x0<k<x1 and plaster:
            for z in (z0,z1):
                for yy in (y+1,y+2): h.log(k,yy,z,BEAM)

def inset(h,x,y,z,side='front',out=-1,high=1,shutter=False,wood='spruce',sill=None):
    for yy in range(y,y+high):h.pane(x,yy,z,side)
    ox=x+(out if side=='side' else 0);oz=z+(out if side=='front' else 0)
    if sill:h.slab(ox,y-1,oz,sill,'top')
    if shutter:
        facing=(N if out==-1 else S) if side=='front' else (W if out==-1 else E)
        for u in (-1,1):
            for yy in range(y,y+high):
                h.trap(ox+(u if side=='front' else 0),yy,oz+(u if side=='side' else 0),wood,facing)

def shallow(h,x0,x1,z0,z1,eave,material='dark_oak_slab',wall='spruce_planks',over=1,front=2,back=1,trim='spruce_slab'):
    """True half-block pitch shallow roof, 26.6deg. Gable fills stop beneath
    actual slabs, overhangs are thin. Alternate bottom and top slab rows;
    contiguous half-block staircase from eave to ridge."""
    X0=x0-over;X1=x1+over
    for x in range(X0,X1+1):
        dist=min(x-X0,X1-x); y=eave+dist//2
        # bottom slab at step 0, top at step 1 etc (slope 1:2).
        typ='top' if dist%2 else 'bottom'
        for z in range(z0-front,z1+back+1):
            h.slab(x,y,z,trim if z in (z0-front,z1+back) else material,typ)
        if x0<=x<=x1:
            for z in (z0,z1):
                h.box(x,eave,z,x,y-1,z,wall)
                # Top slab roof has lower half open; close gable gap with
                # lower slab of same material, visually a full end tile.
                if typ=='top':
                    h.at(x,y,z,wall)
    # ridge ventilation strip at front/rear (thin wood and dark opening).
    cx=(x0+x1)//2; ridge=eave+(X1-X0)//4
    if ridge>=eave+3:
        for zz in (z0,z1):
            h.trap(cx,eave+1,zz,'spruce',N if zz==z0 else S,open=True)
    # Grounded outer rafters are visible only at the eaves; central span
    # is supported at the timber perimeter, not floating above walls.
    for x in (x0,x1):
        for z in (z0-1,z1+1):
            h.log(x,eave-1,z,BEAM,'z')

def gallery(h,x0,x1,z=0,y=4):
    # Balcony projects two cells. A row of timber beam tails and brackets
    # underneath conveys structural logic; no full vertical fake pillars.
    for x in range(x0,x1+1):
        for zz in (z-1,z-2):h.slab(x,y,zz,'spruce_slab','top')
        if x in (x0,x1) or (x-x0)%3==0:
            h.log(x,y,z-2,BEAM,'z');h.log(x,y,z-1,BEAM,'z')
            h.stair(x,y-1,z-1,'spruce_stairs',S,'top')
    # No support over the 2-high main entrance on the ground level.
    h.box(0,1,z-1,0,2,z-1,None)
    cells={(x,z-2) for x in range(x0,x1+1)}|{(x0,z-1),(x1,z-1)}
    for x,zz in sorted(cells):
        di=[d for d,dx,dz in ((N,0,-1),(E,1,0),(S,0,1),(W,-1,0)) if (x+dx,zz+dz) in cells]
        h.fence(x,y+1,zz,'dark_oak',*di)
    for x in (x0,x1):
        # Posts reach exposed beam tails under the broad eave.
        for yy in (y+2,y+3):h.fence(x,yy,z-1)
        h.log(x,y+4,z-1,BEAM,'z')
    # Flower trough on the exterior rail: it replaces a railing element,
    # is supported by the balcony joist, and leaves the door path clear.
    p=x0+2
    if p!=0:
        h.at(p,y+1,z-2,'spruce_planks');h.pot(p,y+2,z-2,'poppy')
        h.trap(p,y+1,z-3,'dark_oak',N,open=True)

def threshold(h,wood='spruce',z=0,x=0):
    h.door(x,1,z,wood);h.stair(x,0,z-1,'stone_brick_stairs',S)
    h.at(x-1,2,z-1,'lantern',hanging=False,waterlogged=False)
    h.slab(x-1,1,z-1,'stone_brick_slab','top')

def upper_stair(h,x,z):
    h.stairrun(x,z)
    # The upper landing is a real slab/floor followed by unobstructed
    # circulation. The first intermediate y=4 floor removals are intentional.
    h.at(x,4,z+4,FLOOR)

def stove(h,x,z,top):
    h.chimney(x,z,top,'stone_bricks','stone_brick_wall')
    h.at(x+1,1,z,'furnace',facing=N,lit=False)
    h.at(x+1,1,z-1,'crafting_table')

def kitchen(h,x,z):
    h.at(x,1,z,'crafting_table');h.at(x,1,z+1,'furnace',facing=N,lit=False)
    h.at(x+1,1,z+1,'barrel',facing=N,open=False)
    h.chest(x+2,1,z+1,N)

def table(h,x,y,z,length=2):
    for i in range(length):
        h.fence(x+i,y,z)
        h.at(x+i,y+1,z,'spruce_pressure_plate',powered=False)
    h.stair(x-1,y,z,'spruce_stairs',W)
    h.stair(x+length,y,z,'spruce_stairs',E)

def front_ground(h,xs,z=0):
    for x in xs:inset(h,x,2,z,sill='stone_brick_slab')

def side_ground(h,x,zs,out):
    for z in zs:inset(h,x,2,z,'side',out,sill='stone_brick_slab')

def chalet_compact():
    h=AlpineHouse('v07_alpine_small_chalet',9,11,REG,[29],RURAL)
    x0,x1,z0,z1=-4,4,0,9
    base(h,x0,x1,z0,z1)
    threshold(h);front_ground(h,[-3,3]);side_ground(h,x0,[3,7],-1);side_ground(h,x1,[4],1)
    inset(h,1,2,z1,out=1,sill='stone_brick_slab')
    timber(h,x0,x1,z0,z1)
    gallery(h,x0,x1)
    h.door(0,5,0,'spruce')
    for x in (-3,-1,2):inset(h,x,5,0,high=2)
    for z in (2,7):inset(h,x0,5,z,'side',-1,high=2,sill='spruce_slab',shutter=True,wood='dark_oak')
    inset(h,x1,5,5,'side',1,high=2,sill='spruce_slab',shutter=True,wood='dark_oak')
    inset(h,2,5,z1,out=1,sill='spruce_slab',high=2,shutter=True,wood='dark_oak')
    shallow(h,x0,x1,z0,z1,8)
    upper_stair(h,-3,3)
    kitchen(h,1,6);h.chimney(3,8,11)
    table(h,-1,1,6,2)
    h.bed(2,5,7,'white',N);h.chest(3,5,8,N)
    h.bed(-1,5,8,'red',N);h.chest(-1,5,6,E)
    h.log(0,8,4,BEAM,'x');h.lamp(0,7,4,True)
    h.at(3,5,1,'bookshelf')
    return h

def long_chalet():
    h=AlpineHouse('v07_alpine_gallery_farmhouse',15,13,REG+['VALLEY'],[29],RURAL)
    x0,x1,z0,z1=-7,7,0,11
    base(h,x0,x1,z0,z1);threshold(h,'dark_oak');front_ground(h,[-5,-2,3,5])
    side_ground(h,x0,[3,8],-1);side_ground(h,x1,[3,8],1)
    inset(h,-4,2,z1,out=1,sill='stone_brick_slab')
    timber(h,x0,x1,z0,z1);gallery(h,-6,6)
    h.door(0,5,0,'spruce')
    for x in (-5,-3,-1,2,4,6):inset(h,x,5,0,high=2)
    for x in (-5,-1,4):inset(h,x,5,z1,out=1,high=2,shutter=True,sill='spruce_slab',wood='dark_oak')
    for z in (2,6,9):
        inset(h,x0,5,z,'side',-1,high=2,sill='spruce_slab');inset(h,x1,5,z,'side',1,high=2,sill='spruce_slab')
    shallow(h,x0,x1,z0,z1,8,front=2)
    # Working farm partition at rear; shared kitchen/pantry and access aisle.
    h.box(-6,1,8,-2,3,8,'spruce_planks');h.door(-3,1,8,'spruce')
    h.box(2,1,8,6,3,8,'spruce_planks');h.door(3,1,8,'spruce')
    kitchen(h,3,9);h.chest(-5,1,10,E)
    h.at(-4,1,10,'barrel',facing=N,open=False)
    h.chimney(6,10,12)
    table(h,1,1,4,3);upper_stair(h,-5,2)
    # Separate heated bedrooms and front living gallery, real hallway.
    h.box(-6,5,6,-1,7,6,'spruce_planks');h.door(-3,5,6)
    h.box(1,5,6,6,7,6,'spruce_planks');h.door(3,5,6)
    h.bed(-5,5,9,'white',N);h.bed(4,5,9,'red',N)
    h.chest(-5,5,10,E);h.chest(5,5,10,W)
    h.at(5,5,3,'bookshelf');table(h,-2,5,3)
    h.log(0,8,4,BEAM,'x');h.lamp(0,7,4,True)
    # Working rear: narrow gravel route to a small woodpile, not blanket
    # paving. Wood rack is supported on posts at either end.
    for x in (-1,0,1):h.at(x,0,12,'gravel')
    h.door(0,1,z1,'spruce',S)
    for x in (-6,-5,-4):
        h.at(x,0,12,'cobblestone');h.log(x,1,12,'spruce_log','z')
    h.slab(-6,2,12,'spruce_slab');h.slab(-5,2,12,'spruce_slab');h.slab(-4,2,12,'spruce_slab')
    return h

def woodland():
    h=AlpineHouse('v07_woodland_cottage_and_woodstore',11,13,['TAIGA','ALPINE','SNOW','DARKWOOD'],[29],RURAL)
    # One storey forest cottage with hipped-feeling compact gable and a
    # lower attached open wood store. A separate form, not a chalet recolour.
    x0,x1,z0,z1=-5,2,0,10
    h.floor(x0,x1,z0,z1,FLOOR,ROCK)
    h.walls(x0,x1,z0,z1,1,3,'spruce_planks')
    for x,z in ((x0,z0),(x1,z0),(x0,z1),(x1,z1)):
        for y in range(1,4):h.log(x,y,z,'spruce_log')
    for x in range(x0,x1+1):
        for z in (z0,z1):h.log(x,3,z,BEAM,'x')
    for z in range(z0+1,z1):
        for x in (x0,x1):h.log(x,3,z,BEAM,'z')
    threshold(h);inset(h,-3,2,0,shutter=True,sill='spruce_slab')
    for z in (4,8):inset(h,x0,2,z,'side',-1,sill='spruce_slab')
    inset(h,-2,2,z1,out=1,sill='spruce_slab')
    # Steeper gable along long axis distinct from high Alpine gallery.
    h.gable(x0,x1,z0,z1,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','spruce_planks',axis='v',trim='spruce_stairs')
    for x in (-1,-2):h.trap(x,5,0,'spruce',N,open=True)
    # Service storage wing on the side. Roof eave independent and low.
    h.floor(2,5,3,9,'coarse_dirt',ROCK)
    for z in (3,9):
        h.at(5,0,z,'stone_bricks')
        for y in (1,2,3):h.log(5,y,z,BEAM)
    for z in range(3,10):
        for x in (2,3,4,5,6):
            dy=(x-2)//2
            h.slab(x,4-dy,z,'spruce_slab','top' if (x-2)%2==0 else 'bottom')
    for z in (4,6,8):
        h.log(5,1,z,'spruce_log','x');h.log(5,2,z,'spruce_log','x')
    h.door(2,1,6,'spruce',E)
    kitchen(h,-4,8);h.chimney(-4,9,9)
    h.bed(0,1,8,'red',N);h.chest(1,1,9,W)
    table(h,-3,1,4,2);h.at(-4,1,1,'barrel',facing=E,open=False)
    for x in (-1,0,1):h.at(x,0,11,'gravel')
    return h

def grain_store():
    h=AlpineHouse('v07_alpine_raised_granary',9,10,REG+['VALLEY'],[10,28,21],ALL)
    # Traditional post-raised store: low stone footing, dark compact room,
    # visible projecting floor bearer and actual unloaded grain/stores.
    x0,x1,z0,z1=-4,4,0,8
    h.floor(x0,x1,z0,z1,'gravel',ROCK)
    # Actual doorway at ground bay; store loft above on stone pads.
    for x in (-4,4):
        for z in (0,4,8):
            h.at(x,0,z,'stone_bricks');h.at(x,1,z,'cobblestone');h.log(x,2,z,BEAM)
    # Open side bays expose the raised loft. Retain central ground-level
    # entrance portal and rear shelter wall, actual load-bearing plinths.
    for z in range(z0,z1+1):
        for x in (x0,x1):
            if z in (0,4,8):
                h.at(x,1,z,'cobblestone');h.log(x,2,z,BEAM)
            elif z==7:h.at(x,1,z,'stone_bricks')
    for x in range(x0,x1+1):
        h.at(x,1,z1,'cobblestone');h.at(x,2,z1,'spruce_planks')
    for x in (-1,0,1):
        h.at(x,1,z0,'cobblestone');h.at(x,2,z0,'spruce_planks')
    for x in (-4,4):
        h.log(x,2,z0,BEAM)
    h.door(0,1,0);h.stair(0,0,-1,'stone_brick_stairs',S)
    h.log(-2,2,0,BEAM,'x');h.log(2,2,0,BEAM,'x')
    for x in range(x0,x1+1):
        h.log(x,3,z0,BEAM,'x');h.log(x,3,z1,BEAM,'x')
    # Raised upper store with 3-high usable floor and narrow vent shutters.
    h.floor(-4,4,0,8,FLOOR,y=3)
    h.walls(-4,4,0,8,4,6,'spruce_planks','spruce_log')
    for x in range(-4,5):
        h.log(x,3,0,BEAM,'x');h.log(x,3,8,BEAM,'x')
    for z in range(1,8):
        h.log(-4,3,z,BEAM,'z');h.log(4,3,z,BEAM,'z')
    # Double loading shutters flank the central hoist beneath gable.
    for x in (-1,0,1):
        h.at(x,4,0,'dark_oak_planks');h.at(x,5,0,'dark_oak_planks')
    h.door(0,4,0,'spruce')
    for x in (-1,1):
        for y in (4,5):h.trap(x,y,-1,'spruce',N,open=True)
    for x in (-2,2):h.trap(x,5,8,'spruce',S,open=True)
    shallow(h,-4,4,0,8,7,front=1)
    # Straight access stair 3-rise up to store floor.
    h.stairrun(-2,3,steps=3);h.at(-2,3,6,FLOOR)
    for x,z in ((-3,7),(0,7),(2,6),(3,7)):
        h.at(x,4,z,'hay_block',axis='y')
    h.chest(2,4,3,S);h.at(3,4,2,'barrel',facing=W,open=False)
    h.at(-3,1,7,'composter',level=3);h.at(2,1,6,'barrel',facing=W,open=False)
    h.chest(3,1,7,W)
    # One small loading beam and iron hoist from centre gable.
    h.log(0,7,-1,BEAM,'z');h.log(0,7,-2,BEAM,'z')
    h.at(0,6,-2,'iron_chain',axis='y',waterlogged=False)
    h.at(0,5,-2,'iron_chain',axis='y',waterlogged=False)
    return h

def carpentry():
    h=AlpineHouse('v07_alpine_carpenters_house_and_sawyard',13,13,REG+['VALLEY'],[18],ALL)
    # Left residential loft; right-hand open workshop lower eave.
    x0,x1,z0,z1=-6,1,0,11
    base(h,x0,x1,z0,z1);threshold(h);front_ground(h,[-4,-2])
    side_ground(h,x0,[3,8],-1)
    timber(h,x0,x1,z0,z1)
    inset(h,-4,6,0,shutter=True,sill='spruce_slab');inset(h,-1,6,0,sill='spruce_slab')
    for z in (2,7):inset(h,x0,5,z,'side',-1,high=2,sill='spruce_slab',shutter=True,wood='dark_oak')
    inset(h,-2,6,z1,out=1,sill='spruce_slab')
    shallow(h,x0,x1,z0,z1,8,front=1)
    upper_stair(h,-4,3)
    h.bed(-3,5,9,'white',N);h.chest(-2,5,10,W)
    kitchen(h,-4,9);h.chimney(-5,10,11)
    # Real workshop under a subordinate mono-pitch roof; high ventilation
    # against main timber wall with tools, saw, workbench, timber stock.
    h.floor(1,6,3,10,'spruce_planks',ROCK)
    h.door(1,1,6,'spruce',E)
    for z in (3,10):
        h.at(6,0,z,'stone_bricks')
        for y in range(1,4):h.log(6,y,z,BEAM)
    for z in range(3,11):
        h.log(6,3,z,BEAM,'z')
        for x in range(1,8):
            rise=7-x
            h.slab(x,4+rise//2,z,'spruce_slab','top' if rise%2 else 'bottom')
    for x in range(2,6):h.log(x,3,10,BEAM,'x')
    h.at(3,1,7,'crafting_table');h.at(4,1,7,'stonecutter',facing=N)
    h.at(5,1,8,'barrel',facing=W,open=False);h.chest(5,1,9,W)
    for z in (4,5):h.log(5,1,z,'spruce_log','x')
    h.at(5,1,6,'stripped_spruce_log',axis='z')
    h.at(4,0,1,'gravel');h.at(4,0,2,'gravel');h.at(5,0,2,'coarse_dirt')
    return h

def inn():
    h=AlpineHouse('v07_alpine_pass_inn',15,16,REG+['VALLEY'],[15],['village','town','city'])
    # Head-on broad gable, masonry public rooms, upper guest hall, sheltered
    # lateral service wing at rear. Unlike small cottages, two levels of
    # actual guest beds and a common taproom.
    x0,x1,z0,z1=-7,5,0,13
    base(h,x0,x1,z0,z1);threshold(h,'dark_oak')
    for x in (-5,-3,3):inset(h,x,1,0,high=2,sill='stone_brick_slab')
    side_ground(h,x0,[3,7,11],-1)
    side_ground(h,x1,[3,7],1)
    timber(h,x0,x1,z0,z1,plaster='white_terracotta')
    gallery(h,-6,4)
    h.door(0,5,0,'spruce')
    for x in (-5,-2,2,4):inset(h,x,5,0,high=2)
    for z in (3,8,11):inset(h,x0,5,z,'side',-1,high=2,sill='spruce_slab',shutter=True,wood='dark_oak')
    for z in (3,7,11):inset(h,x1,5,z,'side',1,high=2,sill='spruce_slab',shutter=True,wood='dark_oak')
    inset(h,-4,5,z1,out=1,high=2,sill='spruce_slab',shutter=True,wood='dark_oak')
    inset(h,2,5,z1,out=1,high=2,sill='spruce_slab')
    shallow(h,x0,x1,z0,z1,8,material='deepslate_tile_slab',front=2)
    # Street-facing bench beside public doorway and a mounted sign board.
    for x in (4,5):
        h.at(x,0,-1,'stone_bricks');h.stair(x,1,-1,'spruce_stairs',S)
    h.at(1,2,-1,'spruce_wall_sign',facing=N,waterlogged=False)
    upper_stair(h,-5,5)
    table(h,-4,1,3,2);table(h,1,1,4,2);table(h,1,1,9,2)
    h.at(4,1,11,'barrel',facing=W,open=False);h.at(4,1,12,'barrel',facing=W,open=False)
    kitchen(h,-4,11);h.chimney(-6,12,12)
    # Upper hallway x0..1, with room bays accessed from central aisle.
    for z in (5,10):
        h.box(-6,5,z,-2,7,z,'spruce_planks');h.door(-3,5,z)
        h.box(2,5,z,4,7,z,'spruce_planks');h.door(3,5,z)
    for x,z in ((-5,3),(3,3),(-3,8),(3,8),(-4,12),(4,12)):
        h.bed(x,5,z,'white' if x<0 else 'red',N)
    h.chest(2,5,12,N);h.chest(-2,5,12,E);h.chest(4,5,7,W)
    h.log(0,8,4,BEAM,'x');h.lamp(0,7,4,True)
    h.log(0,8,10,BEAM,'x');h.lamp(0,7,10,True)
    # Low goods-loading annex with roof against main wall, visibly smaller.
    h.floor(5,7,9,13,'spruce_planks',ROCK)
    h.walls(5,7,9,13,1,3,'spruce_planks',BEAM)
    h.door(5,1,10,'spruce',E);h.door(6,1,13,'spruce',S)
    for x in range(5,9):
        for z in range(8,15):h.slab(x,5-(x-5)//2,z,'spruce_slab','top' if (x-5)%2==0 else 'bottom')
    h.at(6,1,11,'barrel',facing=N,open=False)
    return h

def shepherd():
    h=AlpineHouse('v07_alpine_shepherds_low_house',7,10,REG,[29],RURAL)
    x0,x1,z0,z1=-3,3,0,8
    # Compact one-storey shepherd's refuge, broad shingled gable facing
    # valley. No upstairs or balcony on this poor working household.
    h.floor(x0,x1,z0,z1,'spruce_planks',ROCK)
    h.walls(x0,x1,z0,z1,1,2,'cobblestone')
    h.walls(x0,x1,z0,z1,3,3,'spruce_planks',BEAM)
    for x in range(x0,x1+1):
        for z in (z0,z1):h.log(x,3,z,BEAM,'x')
    for z in range(z0+1,z1):
        for x in (x0,x1):h.log(x,3,z,BEAM,'z')
    threshold(h);inset(h,-2,2,0,sill='stone_brick_slab')
    inset(h,2,2,0,sill='stone_brick_slab')
    inset(h,x0,2,4,'side',-1,sill='stone_brick_slab')
    inset(h,x1,2,3,'side',1,sill='stone_brick_slab')
    inset(h,0,2,z1,out=1,sill='spruce_slab')
    shallow(h,x0,x1,z0,z1,4,material='spruce_slab',front=2,trim='dark_oak_slab')
    h.chimney(2,7,7)
    h.at(1,1,7,'furnace',facing=N,lit=False)
    h.at(1,1,6,'crafting_table')
    h.bed(-2,1,6,'white',N);h.chest(-2,1,7,E)
    h.at(2,1,2,'barrel',facing=W,open=False)
    h.stair(-2,1,2,'spruce_stairs',W)
    # Tiny lean-to rack under a rear eave: fuel storage sized for one cabin.
    for x in (-3,-2,-1):
        h.at(x,0,9,'cobblestone');h.log(x,1,9,'spruce_log','x');h.slab(x,2,9,'spruce_slab')
    h.at(-3,1,0,'andesite')
    return h

def forest_homestead():
    h=AlpineHouse('v07_taiga_winter_homestead',9,12,['TAIGA','SNOW','ALPINE','DARKWOOD'],[29],RURAL)
    # Steep, small log house in timber country, projecting weather lobby
    # and connected side pantry toward the rear. One main room and loft.
    x0,x1,z0,z1=-4,2,0,9
    h.floor(x0,x1,z0,z1,FLOOR,ROCK);h.walls(x0,x1,z0,z1,1,3,'spruce_planks','spruce_log')
    for x in range(x0,x1+1):
        for z in (z0,z1):h.log(x,3,z,BEAM,'x')
    for z in range(1,9):
        for x in (x0,x1):h.log(x,3,z,BEAM,'z')
    threshold(h);inset(h,-2,2,0,shutter=True,sill='spruce_slab')
    for z in (3,7):inset(h,x0,2,z,'side',-1,sill='spruce_slab')
    inset(h,-2,2,z1,out=1,sill='spruce_slab')
    h.floor(x0,x1,z0,z1,FLOOR,y=4)
    h.gable(x0,x1,z0,z1,5,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','spruce_planks',axis='v',trim='spruce_stairs')
    # Attic floor may remain under the lowered sloped eaves, one gable
    # window illuminates the central usable sleeping space.
    inset(h,-1,6,0,sill='spruce_slab')
    inset(h,-1,6,z1,out=1,sill='spruce_slab')
    upper_stair(h,-2,2)
    h.bed(-1,5,7,'white',N);h.chest(0,5,8,N)
    h.floor(2,4,5,10,FLOOR,ROCK);h.walls(2,4,5,10,1,3,'spruce_planks')
    h.door(2,1,7,'spruce',E)
    for z in range(4,12):
        for x in range(2,6):h.slab(x,4-(x-2)//2,z,'spruce_slab','top' if (x-2)%2==0 else 'bottom')
    h.at(3,1,6,'barrel',facing=S,open=False);h.chest(3,1,8,N)
    h.at(-3,1,7,'crafting_table');h.at(-3,1,8,'furnace',facing=N,lit=False)
    h.chimney(-4,8,9)
    h.at(1,1,5,'barrel',facing=W,open=False)
    table(h,-2,1,8,2)
    return h

def seal_ground_edges(h):
    # Ground floor board ends should not be exposed where the masonry
    # foundation is directly underneath. Preserve internal wooden floors.
    for x,z in list(h.mask):
        n,p=h.b.get((x,0,z),('',{}))
        if n=='spruce_planks' and any((x+dx,z+dz) not in h.mask for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))):
            h.at(x,0,z,'cobblestone')
    return h

BUILDERS=[shepherd,chalet_compact,long_chalet,woodland,forest_homestead,grain_store,carpentry,inn]
if __name__=='__main__':
    for f in BUILDERS:
        print(seal_ground_edges(f()).export()['id'])
