"""Small modular pieces. Widths below are actual footprints, not outer bounds."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"architecture_v08"))
from homes import Home, ASSETS, STONE, SLATE, BEAM, N, E, S, W


class Fixture(Home):
    def data(self):
        obj=super().data()
        obj["source"]="original street fixtures, Terra Settlements 0.9"
        return obj


def piece(name, w, d, role):
    h = Fixture("fixture",w,d,["ANY"],[role])
    h.id = "v07_09_street_"+name
    h.spawn = None
    return h


def lamp():
    h = piece("lamp",5,5,35)
    h.mask.add((0,0))
    h.at(0,0,0,"polished_andesite")
    h.at(0,1,0,"stone_brick_wall",up=True,north="none",east="none",south="none",west="none",waterlogged=False)
    for y in (2,3):
        h.fence(0,y,0,"dark_oak")
    h.lamp(0,4,0)
    return h


def wall():
    h = piece("wall",11,5,36)
    # Continuous three-block walk, a dressed base and corbelled merlons.
    h.floor(-5,5,0,2,STONE)
    h.box(-5,1,0,5,2,2,"cobblestone")
    h.box(-5,3,0,5,6,2,STONE)
    h.box(-5,7,0,5,7,0,"polished_andesite")
    for x in range(-5,6):
        h.stair(x,6,-1,"stone_brick_stairs",S,"top")
        if x%2==0:
            h.at(x,8,0,STONE)
            h.slab(x,9,0,"stone_brick_slab")
        else:
            h.slab(x,8,0,"stone_brick_slab")
    h.rail([(x,7,2) for x in range(-5,6)])
    for x in (-3,3):
        h.floor(x,x,-1,-1,STONE)
        h.box(x,1,-1,x,4,-1,"andesite")
        h.stair(x,5,-1,"stone_brick_stairs",S)
    h.at(0,7,2,STONE)
    h.lamp(0,8,2)
    return h


def tower():
    h = piece("bastion",9,9,37)
    h.floor(-4,4,0,8,STONE)
    h.walls(-4,4,0,8,1,3,"cobblestone")
    h.walls(-4,4,0,8,4,12,STONE)
    # Access from the city side of the corner, clear of the adjoining wall.
    h.floor(-4,4,0,8,y=6)
    h.floor(-4,4,0,8,y=12)
    for i in range(6):
        z = 6-i
        h.stair(-3,i+1,z,"spruce_stairs",N)
        h.box(-3,i+2,z,-3,i+4,z,None)
    for y in (0,6):
        for z in (2,4,6):
            h.pane(0,y+3,0)
            for x in (-4,4):
                h.pane(x,y+3,z,"side")
                h.pane(x,y+4,z,"side")
    h.door(3,1,8,"dark_oak",S)
    h.door(4,7,4,"dark_oak",E)
    h.door(0,7,8,"dark_oak",S)
    for x in (-4,4):
        for z in (0,8):
            h.box(x,1,z,x,12,z,"polished_andesite")
    for i in range(5):
        h.walls(-4+i,4-i,i,8-i,13+i,13+i,"deepslate_tiles")
        for x in range(-4+i,5-i):
            h.stair(x,13+i,i,"deepslate_tile_stairs",S)
            h.stair(x,13+i,8-i,"deepslate_tile_stairs",N)
        for z in range(i+1,8-i):
            h.stair(-4+i,13+i,z,"deepslate_tile_stairs",E)
            h.stair(4-i,13+i,z,"deepslate_tile_stairs",W)
    h.post(0,4,17,20,BEAM)
    h.box(1,19,4,2,20,4,"red_wool")
    h.at(3,20,4,"red_wool")
    h.lamp(2,1,2)
    h.lamp(2,7,2)
    return h


def gate():
    h = piece("gate",15,9,38)
    # No blocks below the soffit over the seven-block road clearance.
    for side in (-1,1):
        a,b = sorted((side*4,side*7))
        h.floor(a,b,0,8,STONE)
        h.walls(a,b,0,8,1,12,STONE)
        h.floor(a,b,0,8,y=6)
        for x in (a,b):
            for z in (0,8):
                h.box(x,1,z,x,11,z,"polished_andesite")
        for y in (3,9):
            for z in (0,8):
                h.pane(5*side,y,z)
                h.pane(5*side,y+1,z)
        h.door(5*side,1,8,"dark_oak",S)
        h.door(7*side,7,4,"dark_oak",E if side>0 else W)
        h.door(4*side,8,4,"dark_oak",W if side>0 else E)
        # Turn at the top so the y=6 landing connects both parapet doors.
        for i in range(4):
            h.stair(6*side,i+1,4-i,"spruce_stairs",N)
            h.box(6*side,i+2,4-i,6*side,i+4,4-i,None)
        h.stair(5*side,5,1,"spruce_stairs",W if side>0 else E)
        h.box(5*side,6,1,5*side,8,1,None)
        h.stair(5*side,6,2,"spruce_stairs",S)
        h.at(4*side,7,4,STONE)
        h.stair(5*side,7,4,"spruce_stairs",W if side>0 else E)
        h.lamp(side*5,1,1)
        h.eaves(a,b,0,8,12,"z",SLATE,STONE,SLATE,side=0,lip=0,steep=True)
        for z in (1,7):
            h.stair(3*side,6,z,"stone_brick_stairs",W if side<0 else E,"top")
    h.box(-3,7,1,3,7,7,STONE)
    for z in (1,7):
        h.box(-3,8,z,3,8,z,STONE)
        for x in (-3,-1,1,3):
            h.at(x,9,z,STONE)
            h.slab(x,10,z,"stone_brick_slab")
        h.lamp(0,6,z,True)
    h.log(0,9,1,BEAM,"y")
    h.lamp(0,10,1)
    return h


def tree():
    h = piece("tree",5,5,39)
    h.floor(-1,1,1,3,"polished_andesite")
    for x in (-1,0,1):
        h.stair(x,1,1,"spruce_stairs",S)
    for x in (-1,1):
        h.at(x,1,2,"stone_bricks")
        h.pot(x,2,2,"poppy" if x<0 else "dandelion")
        h.slab(x,1,3,"stone_brick_slab")
    h.at(0,0,2,"grass_block")
    h.post(0,2,1,5,"oak_log")
    for y,radius in ((4,2),(5,3),(6,2),(7,1)):
        for x in range(-2,3):
            for z in range(5):
                if abs(x)+abs(z-2)>radius or h.state(x,y,z)!="air":
                    continue
                leaves = "flowering_azalea_leaves" if (x+y+2*z)%7==0 else "oak_leaves"
                h.at(x,y,z,leaves,persistent=True,distance=1,waterlogged=False)
    return h


DESIGNS = (lamp,wall,tower,gate,tree)
if __name__=="__main__":
    for design in DESIGNS:
        h=design()
        obj=h.data()
        (ASSETS/(h.id+".json")).write_text(json.dumps(obj,separators=(",",":"))+"\n")
