"""Terra Settlements 0.11. Shopfronts, working yards and terraced houses."""
from pathlib import Path
import json
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TOOLS/"architecture_v09"))
from amsterdam import Canal, CITY, PORT
from homes import (ALL, ASSETS, BEAM, E, N, PINE, PLASTER, S, SLATE, STEP, STONE,
                   TILE, W, WOOD, awning, dormer, gallery, street_dormer, trellis)
from check_homes import check, routes

PREFIX = "v07_10_"
CREAM = "smooth_sandstone"


class Street(Canal):
    def __init__(self, name, w, d, roles, contexts=CITY):
        super().__init__(name,w,d,roles,contexts)
        self.id = PREFIX+name

    def data(self):
        obj = super().data()
        obj["source"] = "original shopfronts and garden houses, Terra Settlements 0.11"
        return obj

    def leaf(self,x,y,z,flower=False):
        self.at(x,y,z,"flowering_azalea_leaves" if flower else "oak_leaves",
                distance=1,persistent=True,waterlogged=False)

    def shophook(self, x, y, dye):
        # A painted guild pendant on a beam projecting over the sidewalk.
        self.log(x,y,-1,BEAM,"z")
        self.log(x,y,-2,BEAM,"z")
        self.at(x,y-1,-2,"iron_chain",axis="y",waterlogged=False)
        self.at(x,y-2,-2,dye+"_wool")
        self.trap(x,y-2,-3,"dark_oak",N)
        self.lamp(x,y-3,-2,True)

    def bay(self, x, bottom, floors, wall, roof):
        # A walk-in, three-sided projecting room over the shop. Short tiled
        # spire above the mullions. The room is open to its parent storey.
        for a in (x-2,x+2):
            self.stair(a,bottom-1,-1,"dark_oak_stairs",S,"top")
            self.stair(a,bottom-1,-2,"spruce_stairs",S,"top")
        for floor in range(floors):
            y=bottom+4*floor
            self.floor(x-2,x+2,-2,0,y=y)
            self.walls(x-2,x+2,-2,0,y+1,y+3,wall,BEAM)
            self.box(x-1,y+1,0,x+1,y+3,0,None)
            self.window(x-1,y+2,-2,3,sill="dark_oak" if floor==0 else CREAM,blooms=floor==0)
            for sign in (-1,1):
                for h in (2,3):
                    self.pane(x+2*sign,y+h,-1,"side","light_blue_stained_glass_pane")
                self.stair(x+2*sign,y+1,-3,"spruce_stairs",S,"top")
            self.log(x,y+3,-2,PINE)
            self.log(x,y+2,-2,PINE)
            self.floor(x-2,x+2,-2,0,y=y+4)
        top=bottom+floors*4
        self.eaves(x-2,x+2,-2,0,top+1,"z",roof,wall,roof,side=0)
        self.window(x,top+1,-2,1,1,sill="spruce")
        self.fence(x,top+4,-2,"dark_oak")
        self.at(x,top+5,-2,"oxidized_cut_copper")

    def cord(self,x0,x1,z,y,dyes):
        # A rear washing line between timber brackets.
        for x in (x0,x1):
            self.log(x,y,z,BEAM,"z")
            self.stair(x,y-1,z,"spruce_stairs",N,"top")
        for x in range(x0+1,x1):
            self.at(x,y,z,"iron_chain",axis="x",waterlogged=False)
        for i,col in enumerate(dyes):
            self.at(x0+1+i*2,y-1,z,col+"_wool")

    def timber_side(self,x0,x1,front,back,count,paint):
        for x,face in ((x0,W),(x1,E)):
            for y in range(2,4*count,4):
                for z in range(front+2,back-1,4):
                    self.window(x,y,z,2,2,face,paint if y==6 else None,
                                sill="spruce" if y>2 else "stone_brick",blooms=y==6)
                    self.post(x,z+2,y-1,y+1,BEAM)
                for z in (front+1,back-1):
                    self.stair(x+STEP[face][0],y+2,z,"dark_oak_stairs",
                               E if x==x0 else W,"top")


def arcade_row():
    h=Street("arcade_row",19,15,[13])
    # Three inhabited houses, each with a stair and flue. The narrower brick
    # tower shares its arcade with a galleried shop and the two-storey bay.
    h.house(-9,-4,3,"yellow_terracotta","cornice",-7,"warped",TILE)
    h.house(-3,3,5,"bricks","step",0,"dark_oak",SLATE)
    h.house(4,9,4,PLASTER,"cornice",7,"mangrove",SLATE)
    h.passage(-4)
    h.passage(3)
    h.residence(-9,-4,3,"blue","loom")
    h.at(-7,5,1,None)
    h.chest(-6,5,1,S)
    h.residence(-3,3,4,"white","stonecutter")
    h.residence(4,9,4,"red","loom")
    h.sleeping(1,13,17,"green")
    h.bench(1,17,5)
    h.at(-2,17,11,"bookshelf")
    h.chest(-2,17,9,E)
    # Continuous arched ground-floor loggia, with three clear entrances.
    h.floor(-9,9,-2,-1,"andesite")
    for x in (-8,-1,6):
        h.log(x,3,-1,BEAM,"z")
    for x in range(-9,10):
        h.log(x,4,-2,BEAM,"x")
        h.at(x,4,-1,WOOD)
        if x%6 in (2,4):
            h.stair(x,3,-2,CREAM+"_stairs",E if x%6==2 else W,"top")
    for x in (-9,-3,3,9):
        h.at(x,1,-2,"chiseled_stone_bricks")
        h.at(x,2,-2,"polished_andesite")
        h.at(x,3,-2,CREAM)
    for x in (-6,0,6):
        h.lamp(x,3,-2,True)
    h.box(-9,5,-2,-4,7,-1,None)
    gallery(h,-9,-4,-7,(-8,-5))
    h.at(-7,4,0,WOOD)
    h.window(-8,10,0,3,2,shutters="warped",blooms=True)
    for x in (-9,-4):
        h.post(x,-2,5,8)
        h.log(x,8,-1,BEAM,"z")
    awning(h,-9,-4,9,-1,"green")
    # Slate-trimmed east oriel and projecting stone bands.
    h.bay(6,4,2,"white_terracotta",SLATE)
    for x in (-3,3):
        h.box(x,5,0,x,19,0,"red_terracotta")
        for y in (8,12,16,20):
            h.stair(x,y,-1,CREAM+"_stairs",S,"top")
    for x in range(-2,3):
        h.slab(x,16,-1,CREAM+"_slab","top")
    h.cord(-8,-4,15,8,("blue","white"))
    h.cord(4,9,15,12,("red","yellow"))
    for x,face in ((-3,W),(3,E)):
        for z in (3,9):
            h.window(x,18,z,2,2,face,"dark_oak",sill=CREAM)
    h.shophook(-3,8,"blue")
    h.shophook(3,8,"red")
    h.floor(-9,-7,15,15,"coarse_dirt")
    h.leaf(-9,1,15,True)
    h.leaf(-8,1,15)
    return h


def oriel():
    h=Street("oriel",9,12,[13,14])
    h.base(-4,4,0,11,"tuff_bricks",corners=STONE)
    for y,paint in ((4,"white_terracotta"),(8,PLASTER),(12,"white_terracotta")):
        h.frame(-4,4,0,11,paint,y)
        h.stairs(-3,3,y-4)
        h.window(-3,y+2,0,2,2,shutters="warped",blooms=y==4)
        h.window(-3,y+2,11,2,2,S,"spruce")
        h.window(2,y+2,11,2,2,S,"spruce")
        h.post(0,11,y+1,y+3)
        h.lamp(0,y+3,4,True)
    h.floor(-3,3,1,10,y=16)
    h.eaves(-4,4,0,11,16,"z",TILE,PLASTER,"dark_oak",steep=True)
    h.timber_side(-4,4,0,11,4,"warped")
    h.window(-1,17,0,3,2,shutters="dark_oak",sill="spruce")
    h.window(0,20,0,1,1)
    h.window(-1,17,11,3,2,S)
    for z in (3,8):
        dormer(h,4,17,z,"white_terracotta",SLATE)
    h.bay(2,4,2,"yellow_terracotta",SLATE)
    h.window(1,14,0,3,2,shutters="spruce")
    for x in (-4,-1,4):
        h.post(x,0,5,15)
    for y in (4,8,12,16):
        for x in (-4,-1):
            h.stair(x,y,-1,"dark_oak_stairs",S,"top")
    h.window(-3,2,0,2,2,sill="stone_brick")
    h.window(2,2,0,2,2,sill="stone_brick")
    h.window(-1,2,11,2,1,S,sill="stone_brick")
    h.window(2,2,11,2,1,S,sill="stone_brick",blooms=True)
    h.entrance("mangrove")
    h.shophook(-4,6,"red")
    awning(h,-4,-2,4,-1,"blue")
    h.cord(-3,2,12,8,("white","blue"))
    # Cartographer's public counter, library, day room and bedrooms.
    h.at(-3,1,1,"cartography_table")
    for z in (3,5,7):
        h.at(2,1,z,"bookshelf")
        h.at(2,2,z,"lectern",facing=W,has_book=False,powered=False)
        h.at(3,1,z+1,"bookshelf")
    h.cask(2,1,8)
    h.hearth(-3,10)
    h.bench(1,5,4)
    for z in range(2,9):
        h.box(3,5,z,3,6,z,"bookshelf")
    h.chest(2,5,9)
    h.at(2,5,-1,"cartography_table")
    h.bench(1,9,2)
    h.sleeping(1,10,9,"green")
    h.sleeping(-2,10,13,"red")
    h.sleeping(1,10,13,"white")
    h.chest(3,13,3,W)
    return h


def bakehouse():
    h=Street("bakehouse",13,14,[17],PORT)
    # Long tiled cross ridge. The lean front extension shelters a bread
    # stall, while the two chimneys mark the ovens at the back.
    h.base(-6,4,0,8,"bricks",corners=BEAM)
    h.frame(-6,4,0,8,PLASTER)
    h.eaves(-6,4,0,8,8,"x",TILE,PLASTER,"dark_oak",steep=True)
    for x in (-4,2):
        street_dormer(h,x,9,"yellow_terracotta",SLATE)
    for x in (-5,-2,1):
        h.window(x,6,0,2,2,shutters="spruce",blooms=True)
    for x in (-6,-3,0,4):
        h.post(x,0,5,7)
        h.stair(x,4,-1,"spruce_stairs",S,"top")
    h.window(-5,2,0,4,2,sill=None)
    h.window(2,2,0,2,2,sill="stone_brick",blooms=True)
    h.entrance("warped",1)
    h.floor(-6,-2,-2,-1)
    awning(h,-6,-2,4,-1,"red")
    for x in range(-6,-1):
        h.at(x,1,-1,"spruce_planks")
        h.trap(x,1,-2,"dark_oak",N)
    h.at(-5,2,-1,"cake",bites=0)
    h.at(-4,2,-1,"cake",bites=2)
    h.pot(-3,2,-1,"dandelion")
    h.shophook(4,6,"yellow")
    h.window(-6,2,2,2,2,W)
    h.window(-6,6,2,2,2,W,"spruce")
    h.window(-6,9,4,1,2,W)
    h.window(4,9,4,1,2,E)
    h.window(4,6,3,2,2,E,"warped")
    h.window(-5,6,8,2,1,S,"spruce")
    h.window(1,6,8,2,1,S,"spruce")
    h.stairs(-5,3)
    h.sleeping(-2,7)
    h.bench(1,5,3)
    h.chest(3,5,7,N)
    h.bench(1,1,3)
    h.at(2,1,6,"crafting_table")
    h.cask(3,1,6)
    h.cask(-3,1,1)
    h.at(-4,1,1,"spruce_planks")
    h.at(-4,2,1,"cake",bites=1)
    h.lamp(0,3,5,True)
    h.base(-4,2,8,13,"andesite")
    h.eaves(-4,2,8,13,4,"z",SLATE,"bricks",lip=0)
    h.door(-1,1,8)
    for x in (-3,1):
        top=12 if x<0 else 10
        h.chimney(x,12,top,"bricks","brick_wall")
        h.box(x,2,11,x,7,11,"bricks")
        h.stair(x,8,11,"brick_stairs",S)
        h.at(x,top-1,12,STONE)
        h.at(x,1,12,"smoker",facing=N,lit=False)
        h.at(x,1,11,"furnace",facing=E if x<0 else W,lit=False)
    h.window(-1,2,13,1,1,S,shutters="spruce",blooms=True)
    h.window(-1,5,13,1,1,S,sill="stone_brick")
    h.window(-4,2,10,1,1,W,sill="stone_brick")
    h.window(2,2,10,1,1,E,sill="stone_brick")
    h.floor(3,5,10,13,"coarse_dirt")
    for x in (3,4,5):
        h.log(x,1,12,"spruce_log","z")
        h.log(x,1,11,"spruce_log","z")
        h.log(x,2,12,"spruce_log","z")
        h.slab(x,3,12,"spruce_slab")
    h.leaf(5,1,10,True)
    h.leaf(5,1,13)
    h.chest(-2,1,9)
    h.floor(5,6,1,8,"coarse_dirt")
    h.door(4,1,4,"dark_oak",E)
    for x in (5,6,7):
        for z in range(0,10):
            h.stair(x,10-x,z,"dark_oak_stairs",W)
            h.at(x,9-x,z,WOOD)
    for z in (1,8):
        h.post(6,z,1,3)
    h.lamp(5,4,3,True)
    for x,z in [(5,2),(6,2),(5,7),(6,7),(6,6)]:
        h.at(x,1,z,"hay_block",axis="y")
    h.at(6,2,7,"hay_block",axis="x")
    h.cask(5,1,3)
    h.at(5,1,6,"composter",level=3)
    return h


def homestead():
    h=Street("homestead",15,17,[29],ALL)
    # A plastered stone house beside a recessed cattle shed. The back
    # kitchen opens onto a woodpile and a laundry yard below the loggia.
    h.base(-6,2,0,11,PLASTER,corners=STONE)
    h.frame(-6,2,0,11,WOOD,beam=BEAM)
    h.chalet_roof(-6,2,0,11,9,2,SLATE)
    h.entrance("spruce",1)
    h.window(-5,2,0,3,2,shutters="mangrove",blooms=True)
    for x in (-5,-1):
        h.window(x,6,0,2,2,sill=None)
    h.post(-2,0,5,7)
    h.window(-3,9,0,3,1,shutters="dark_oak",sill="spruce")
    h.window(-3,9,11,3,1,S,sill="dark_oak")
    gallery(h,-6,2,-2,(-5,-4,0,1))
    for x in (-6,2):
        h.post(x,-2,1,8)
        h.at(x,1,-2,STONE)
        h.floor(x,x,-2,-2,STONE)
        for z in (-2,-1):
            h.log(x,8,z,BEAM,"z")
    for x in (-5,-1):
        h.window(x,6,11,2,2,S,"spruce",blooms=True)
    h.window(-5,2,11,2,1,S,shutters="warped")
    h.door(-1,1,11,"spruce",S)
    for z in (2,7):
        h.window(-6,2,z,2,1,W,"warped",sill="stone_brick")
        h.window(-6,6,z,2,2,W,"spruce",blooms=True)
        for x in (-6,2):
            h.post(x,z+2,5,7)
            h.log(x+(-1 if x<0 else 1),8,z+2,BEAM,"x")
    h.stairs(-5,2)
    h.bench(-2,1,3)
    h.hearth(-3,9,"smoker")
    h.cask(1,1,9,W)
    h.at(1,1,8,"cauldron")
    h.lamp(-1,3,6,True)
    h.sleeping(-4,10,5,"blue")
    h.sleeping(0,10,5,"white")
    h.bench(0,5,3)
    h.chest(-5,5,1,E)
    h.box(-5,8,7,1,8,7,BEAM,axis="x")
    h.lamp(-2,7,7,True)
    # Cross gable and an open kitchen garden. The loft is entered from
    # the main bedroom landing, the lower shed from the utility room.
    h.base(2,7,3,10,"mossy_cobblestone",corners=PINE)
    h.frame(2,7,3,10,"mangrove_planks",beam=PINE)
    h.eaves(2,7,3,10,8,"z","dark_oak",WOOD,"spruce")
    h.door(2,1,6,"dark_oak",E)
    h.door(2,5,6,"spruce",E)
    h.window(4,6,3,2,2,shutters="birch",blooms=True)
    h.window(4,9,3,2,1,sill="dark_oak")
    h.window(7,6,5,3,1,E,"birch")
    h.window(7,2,5,3,1,E)
    h.window(4,2,10,2,1,S)
    h.window(4,6,10,2,2,S)
    h.door(5,1,3)
    h.lamp(4,3,2,True)
    h.log(4,4,2,PINE,"z")
    for x,z in [(3,4),(4,4),(3,5),(6,9)]:
        h.at(x,1,z,"hay_block",axis="x")
    h.at(3,2,4,"hay_block",axis="z")
    h.cask(6,1,7)
    h.chest(6,5,8,W)
    h.at(3,5,8,"loom",facing=E)
    h.cask(3,5,9)
    h.at(3,5,4,"white_wool")
    h.at(4,5,4,"blue_wool")
    h.floor(3,7,-1,2,"coarse_dirt")
    h.rail([(x,1,-1) for x in (3,4,6,7)]+[(7,1,z) for z in (0,1,2)])
    h.at(3,1,1,"composter",level=6)
    for x,z in ((3,0),(4,0),(6,0),(6,1)):
        h.at(x,0,z,"grass_block")
        h.at(x,1,z,"red_tulip" if z else "orange_tulip")
    h.floor(-6,2,12,16,"coarse_dirt")
    h.floor(3,6,11,16,"coarse_dirt")
    h.rail([(x,1,16) for x in range(-6,7)] +
           [(x,1,z) for x in (-6,6) for z in range(12,16)])
    h.cord(-5,1,12,8,("red","white","blue"))
    for x in (-5,-4,-3):
        h.log(x,1,13,"spruce_log","z")
        h.log(x,2,13,"spruce_log","z")
        h.slab(x,3,13,"dark_oak_slab")
    for x in range(-3,5):
        h.leaf(x,1,15,x%3==0)
    h.cask(1,1,12)
    h.cask(2,1,12)
    trellis(h,8,10,5,W)
    return h


def cooper():
    h=Street("cooper",11,13,[18,14],PORT)
    # An open bay under a pitched loading canopy. A pulley projects
    # from the attic. The cooper's loft spans the barrels and workbench.
    h.base(-2,5,0,11,STONE,corners=PINE)
    h.frame(-2,5,0,11,"mangrove_planks",beam=BEAM)
    h.frame(-2,5,0,11,PLASTER,y=8,beam=BEAM)
    h.box(-1,12,7,4,12,7,BEAM,axis="x")
    h.eaves(-2,5,0,11,12,"z",SLATE,WOOD,"spruce",steep=True)
    for y in (6,10):
        for x in (-1,3):
            h.window(x,y,0,2,2,shutters="birch" if y==6 else "dark_oak",blooms=y==10)
            h.window(x,y,11,2,1,S,shutters="spruce")
        h.lamp(2,y+1,7,True)
    h.window(1,13,0,2,2,sill="dark_oak")
    h.window(1,13,11,2,1,S)
    for x in (1,2):
        h.post(x,0,5,11)
    for z in range(-3,2):
        h.log(1,15,z,BEAM,"z")
    for y in (14,13,12):
        h.at(1,y,-3,"iron_chain",axis="y",waterlogged=False)
    h.at(1,11,-3,"tripwire_hook",attached=False,powered=False,facing=N)
    h.log(1,11,-2,PINE,"z")
    h.log(1,11,-1,PINE,"z")
    h.window(2,2,0,3,2,sill="stone_brick")
    h.window(1,2,11,2,1,S,sill="stone_brick",blooms=True)
    h.window(4,2,11,1,1,S,sill="stone_brick")
    h.cord(-2,3,12,8,("blue","white"))
    for y in (2,6,10):
        for z in (2,7):
            h.window(5,y,z,2,2,E,"spruce",blooms=y==6)
            if y>=6:
                h.window(-2,y,z,2,2,W,"dark_oak")
    dormer(h,5,13,5,"mangrove_planks",TILE)
    h.entrance("warped",-1)
    h.stairs(4,3)
    h.stairs(4,3,4)
    h.hearth(-1,10)
    h.at(3,1,1,"crafting_table")
    h.at(2,1,1,"stonecutter",facing=S)
    h.cask(3,1,9)
    h.bench(1,5,4)
    h.cask(-1,5,8)
    h.cask(-1,5,9)
    h.sleeping(2,10,9,"green")
    h.chest(-1,9,3,E)
    h.at(0,9,1,"bookshelf")
    h.lamp(0,10,1)
    h.door(-2,1,5,"spruce",W)
    h.floor(-5,-3,-1,10)
    for x in range(-6,-2):
        for z in range(-2,12):
            h.stair(x,10+x,z,"dark_oak_stairs",E)
            h.at(x,9+x,z,WOOD)
    for z in (-1,5,10):
        h.post(-5,z,1,4,BEAM)
        h.log(-4,5,z,BEAM,"x")
        h.at(-5,1,z,STONE)
    for z in (1,8):
        h.at(-4,5,z,"iron_chain",axis="y",waterlogged=False)
        h.lamp(-4,4,z,True)
    for x,z in ((-3,0),(-3,1),(-3,2),(-5,2),(-5,3),(-5,7),(-5,8)):
        h.cask(x,1,z,N if z==0 else E)
    for x,z in ((-3,1),(-5,8)):
        h.log(x,2,z,"spruce_log","z")
        h.slab(x,3,z,"spruce_slab")
    h.at(-3,1,7,"crafting_table")
    h.at(-3,1,8,"anvil",facing=E)
    h.at(-3,1,9,"grindstone",face="floor",facing=W)
    h.shophook(-2,6,"green")
    return h


DESIGNS=(arcade_row,oriel,bakehouse,homestead,cooper)


def validate(h):
    issues,counts=check(h)
    assert not issues,(h.id,issues)
    reach=routes(h)
    for (x,y,z),(b,v) in h.b.items():
        if b.endswith("_door") and v["half"]=="lower":
            dx,dz=STEP[v["facing"]]
            assert all(h.state(x+s*dx,y+t,z+s*dz)=="air"
                       for s in (-1,1) for t in (0,1)),(h.id,x,y,z)
        if b=="lantern" or b.startswith("potted_"):
            hanging=v.get("hanging")=="true"
            support,props=h.b[x,y+1 if hanging else y-1,z]
            if support.endswith("_stairs"):
                assert props["half"]==("bottom" if hanging else "top")
        if b=="tripwire_hook":
            dx,dz=STEP[v["facing"]]
            assert h.state(x-dx,y,z-dz).endswith("_log")
        if b in ("cake","cartography_table","grindstone"):
            assert h.state(x,y-1,z)!="air"
        if b in ("cartography_table","grindstone"):
            assert any((x+dx,y,z+dz) in reach for dx,dz in STEP.values())
    # All projections and roof details must have a path to the foundation.
    remaining=set(h.b)
    stack=[pos for pos in remaining if pos[1]<=0]
    while stack:
        x,y,z=stack.pop()
        if (x,y,z) not in remaining:
            continue
        remaining.remove((x,y,z))
        stack.extend((x+dx,y,z+dz) for dx,dz in STEP.values())
        stack.extend(((x,y-1,z),(x,y+1,z)))
    assert not remaining,(h.id,remaining)
    return counts


def generate():
    for factory in DESIGNS:
        h=factory()
        print(h.id,validate(h))
        path=ASSETS/(h.id+".json")
        path.write_text(json.dumps(h.data(),separators=(",",":"))+"\n")


if __name__=="__main__":
    generate()
