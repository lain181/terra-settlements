"""Public buildings for Terra Settlements 0.9.

The front door is on the north elevation at (0, 1, 0). All four designs
use actual stairs, galleries and fittings. No schematic imports or entities.
Run this module directly to rebuild only the civic resources.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v08"))
from homes import Home, ASSETS, BEAM, WOOD, STONE, SLATE, TILE, N, E, S, W
from check_homes import routes, check

LIME = "calcite"
GREY = "polished_andesite"
RUST = "bricks"
RIM = "deepslate_tiles"
COPPER = "oxidized_cut_copper"
SEAM = "dark_prismarine"
PANE = "light_blue_stained_glass_pane"
OCHRE = "yellow_stained_glass_pane"
COBALT = "blue_stained_glass_pane"
WHITE = "white_stained_glass_pane"
PIER = "chiseled_stone_bricks"
PREFIX = "v07_09_civic_"


class Civic(Home):
    def __init__(self, name, w, d, role):
        super().__init__(name, w, d, ["ANY"], [role], ["city", "town"])
        self.id = PREFIX + name
        self.goals = []

    def data(self):
        obj = super().data()
        obj["source"] = "original civic architecture, Terra Settlements 0.9"
        return obj

    def shaft(self, x, z, y, top, stone=LIME):
        if y == 1 and (x,z) not in self.mask:
            self.floor(x,x,z,z,STONE)
        self.at(x, y, z, PIER)
        self.box(x, y+1, z, x, top-1, z, stone)
        self.at(x, top, z, GREY)

    def lamp_chain(self, x, z, y, ceiling):
        for level in range(y+1, ceiling):
            self.at(x, level, z, "iron_chain", axis="y", waterlogged=False)
        self.lamp(x, y, z, True)

    def lectern(self, x, z, facing=N, y=1):
        self.at(x, y, z, "lectern", facing=facing, has_book=False, powered=False)

    def desk(self, x0, x1, z, y=1):
        for x in range(x0, x1+1):
            if x in (x0, x1):
                self.at(x, y, z, "dark_oak_planks")
            else:
                self.slab(x, y, z, "dark_oak_slab", "top")

    def hip(self, x0, x1, z0, z1, y, material=SLATE, steps=None):
        """Four pitches, with an intermediate full row under each riser."""
        count = min(x1-x0, z1-z0)//2
        if steps is not None:
            count = min(count, steps)
        for i in range(count+1):
            a, b, c, d = x0+i, x1-i, z0+i, z1-i
            if i:
                self.walls(a,b,c,d,y+i-1,y+i-1, RIM if material==SLATE else RUST)
            if i == count:
                self.box(a,y+i,c,b,y+i,d, RIM if material==SLATE else RUST)
                return
            for z in range(c+1,d):
                self.stair(a,y+i,z,material+"_stairs",E)
                self.stair(b,y+i,z,material+"_stairs",W)
            for x in range(a,b+1):
                self.stair(x,y+i,c,material+"_stairs",S)
                self.stair(x,y+i,d,material+"_stairs",N)

    def lancet(self, x, y, z, height, face=N, stained=False):
        """Pointed three-light opening and recessed stone tracery."""
        side = face in (E,W)
        for i in (-1,0,1):
            a, b = x+(0 if side else i), z+(i if side else 0)
            for j in range(height-abs(i)):
                tint = (OCHRE if j in (0,height-3) else COBALT if i else PANE) if stained else PANE
                self.pane(a,y+j,b,"side" if side else "front",tint)
            if side:
                a += 1 if face==E else -1
            else:
                b += 1 if face==S else -1
            self.slab(a,y-1,b,"polished_andesite_slab","top")
            if i:
                f = (S if i<0 else N) if side else (E if i<0 else W)
                self.stair(a,y+height-1,b,"stone_brick_stairs",f)
            else:
                self.at(a,y+height,b,PIER)

    def portico(self, width, reach, height, columns):
        """Stone colonnade under a three-layer pediment with a recessed field."""
        self.floor(-width,width,-reach,-1,STONE)
        for x in columns:
            self.shaft(x,-reach,1,height-1)
            for dx in (-1,1):
                self.stair(x+dx,height-1,-reach,"polished_andesite_stairs",
                           W if dx==1 else E, "top")
        self.box(-width,height,-reach,width,height,-1, GREY)
        for x in range(-width,width+1):
            rise = (width-abs(x))//2
            for z in range(-reach,1):
                self.box(x,height+1,z,x,height+1+rise,z,LIME)
                self.slab(x,height+2+rise,z,"stone_brick_slab")
                if (width-abs(x))%2:
                    self.at(x,height+2+rise,z,STONE)
        self.box(-width,height+1,-reach,width,height+1,-reach,"smooth_sandstone")
        for x in range(-width+1,width,2):
            self.at(x,height+1,-reach,PIER)


def cathedral():
    h = Civic("cathedral",19,25,23)
    # Tall nave, two lower side aisles, a broad chancel and a west campanile.
    h.base(-4,4,0,23,STONE,12,GREY)
    h.eaves(-4,4,0,23,13,"z",SLATE,STONE,"stone_brick",steep=True)
    for sign, face in ((-1,W),(1,E)):
        lo,hi = sorted((sign*4,sign*8))
        h.base(lo,hi,6,21,STONE,5)
        for j in range(5,10):
            x = sign*j
            y = 6+9-j
            for z in range(5,23):
                h.stair(x,y,z,"deepslate_tile_stairs",W if sign==1 else E)
                if j<9:
                    h.at(x,y-1,z,RIM)
            for z in (6,21):
                h.box(x,6,z,x,y-2,z,STONE)
        # Open arcade between the column line and the nave.
        for center in (9,14,19):
            h.box(4*sign,1,center-1,4*sign,6,center+1,None)
            h.at(4*sign,7,center,None)
            for dz in (-1,1):
                h.stair(4*sign,7,center+dz,"stone_brick_stairs",N if dz<0 else S,"top")
            h.lancet(8*sign,2,center,4,face,True)
            h.window(4*sign,11,center-1,3,2,face,sill=None,glass=OCHRE)
            h.log(4*sign,10,center,BEAM,"x")
        for z in (6,11,16,21):
            h.shaft(9*sign,z,1,4,GREY)
            h.stair(9*sign,5,z,"polished_andesite_stairs",W if sign==1 else E)
            h.shaft(4*sign,z,1,10,LIME)
            h.log(4*sign,11,z,BEAM,"x")
        h.lancet(4*sign,2,3,6,face,True)
        h.shaft(4*sign,-1,1,12,GREY)
        h.at(4*sign,13,-1,PIER)
        h.slab(4*sign,14,-1,"stone_brick_slab")
    for z in (6,11,16,21):
        for x in range(-4,5):
            h.log(x,11,z,BEAM,"x")
        for x in (-3,3):
            h.stair(x,10,z,"dark_oak_stairs",W if x<0 else E,"top")
        h.lamp_chain(0,z,7,11)
    # Radial rose window, below a smaller lancet in the gable.
    for z in (0,23):
        for u in range(-3,4):
            for v in range(-3,4):
                r = u*u+v*v
                if r > 11:
                    continue
                if r>=8:
                    h.at(u,9+v,z,LIME)
                    h.at(u,9+v,-1 if z==0 else 24,PIER if not u or not v else GREY)
                else:
                    glass = OCHRE if not u and not v else (COBALT if u*v else PANE)
                    h.pane(u,9+v,z,"front",glass)
        h.window(0,14,z,1,2,N if not z else S,sill="stone_brick",glass=OCHRE)
    h.door(0,1,0,"dark_oak")
    for sign in (-1,1):
        h.shaft(sign*2,-1,1,3)
        h.stair(sign,4,-1,"stone_brick_stairs",E if sign<0 else W)
        h.at(2*sign,3,-2,STONE)
        h.lamp(2*sign,2,-2,True)
        h.window(2*sign,2,23,1,3,S,sill="stone_brick",glass=COBALT)
    h.at(0,5,-1,PIER)
    h.window(0,3,0,1,2,sill=None,glass=OCHRE)
    # The tower stands partly outside the wall of the nave. A ladder in
    # the enclosed shaft opens through a trap-free hole in the belfry floor.
    h.base(-10,-4,0,6,STONE,20,GREY)
    h.box(-9,1,1,-5,15,5,None)
    h.door(-4,1,3,"dark_oak",E)
    for level in (5,11,16,21):
        h.walls(-10,-4,0,6,level,level,LIME)
        for x in range(-10,-3):
            h.slab(x,level,-1,"stone_brick_slab","top")
    for side in (-10,-4):
        for z in (0,6):
            h.shaft(side,z,1,21,GREY)
    for level in (2,7,13):
        h.window(-7,level,0,1,2,sill="stone_brick",glass=COBALT)
        h.window(-10,level,3,1,2,W,sill="stone_brick",glass=COBALT)
    h.floor(-9,-5,1,5,y=16)
    for y in range(1,17):
        h.at(-9,y,5,"ladder",facing=N,waterlogged=False)
    for z in (0,6):
        h.box(-8,17,z,-6,19,z,None)
        h.at(-7,20,z,None)
    for x in (-10,-4):
        h.box(x,17,2,x,19,4,None)
        h.at(x,20,3,None)
    for x in range(-10,-3):
        h.log(x,20,3,BEAM,"x")
    h.at(-7,19,3,"bell",attachment="ceiling",facing=N,powered=False)
    h.floor(-10,-4,0,6,STONE,y=21)
    for level,radius in enumerate((4,3,3,2,2,1,1,1,0)):
        y = 22+level
        h.box(-7-radius,y,3-radius,-7+radius,y,3+radius,RIM)
        if radius:
            for i in range(-radius+1,radius):
                h.stair(-7+i,y,3-radius,"deepslate_tile_stairs",S)
                h.stair(-7+i,y,3+radius,"deepslate_tile_stairs",N)
                h.stair(-7-radius,y,3+i,"deepslate_tile_stairs",E)
                h.stair(-7+radius,y,3+i,"deepslate_tile_stairs",W)
    h.box(-7,31,3,-7,34,3,"smooth_sandstone")
    h.box(-8,33,3,-6,33,3,"smooth_sandstone")
    for z in range(4,17,2):
        for x in (-3,-2,2,3):
            h.stair(x,1,z,"dark_oak_stairs",N)
    h.box(-1,0,2,1,0,20,"dark_oak_planks")
    h.desk(-2,2,21)
    h.lectern(0,19)
    for x in (-2,2):
        h.lamp(x,2,21)
        h.box(x,1,22,x,2,22,"bookshelf")
    h.goals.extend(((0,1,18),(6,1,14),(-6,1,14),(-7,1,3)))
    return h


def town_hall():
    h = Civic("town_hall",17,19,24)
    # A two-storey brick market hall with arcaded lobby, public counters
    # and an upper council room. The centre bay carries a clock lantern.
    h.base(-8,8,2,17,RUST,10,LIME)
    h.base(-3,3,0,2,RUST,10,LIME)
    h.box(-2,1,2,2,9,2,None)
    h.floor(-7,7,2,16,y=5)
    h.floor(-2,2,1,2,y=5)
    h.hip(-9,9,1,18,11,SLATE,4)
    h.walls(-8,8,2,17,5,5,LIME)
    h.walls(-8,8,2,17,10,10,LIME)
    h.at(0,5,2,WOOD)
    for sign,face in ((-1,W),(1,E)):
        for z in (4,8,12,15):
            h.window(sign*8,2,z,1,2,face,sill="stone_brick")
            h.window(sign*8,7,z,1,3,face,sill="stone_brick")
        for z in (2,6,10,14,17):
            h.shaft(9*sign,z,1,9,GREY)
            h.slab(9*sign,10,z,"stone_brick_slab")
        for x in (4,6):
            h.window(sign*x,7,2,1,3,sill="stone_brick")
            h.window(sign*x,2,2,1,2,sill="stone_brick")
            h.window(sign*x,7,17,1,3,S,sill="stone_brick")
            h.window(sign*x,2,17,1,2,S,sill="stone_brick")
        # Covered return on each side of the entrance projection.
        lo,hi = sorted((3*sign,8*sign))
        h.floor(lo,hi,0,1,STONE)
        h.floor(lo,hi,0,1,STONE,y=5)
        for x in (lo,hi):
            h.shaft(x,0,1,4)
        h.stair(lo+1,4,0,"stone_brick_stairs",W,"top")
        h.stair(hi-1,4,0,"stone_brick_stairs",E,"top")
        h.rail([(x,6,0) for x in range(lo,hi+1)])
        h.lamp(6*sign,4,0,True)
        h.door(7*sign,6,2,"dark_oak")
        h.at(7*sign,5,2,STONE)
        h.rail([(8*sign,6,1)])
        h.box(sign*3,6,0,sign*3,12,0,LIME)
    h.door(0,1,0,"dark_oak")
    h.window(-1,3,0,3,1,sill=None,glass=OCHRE)
    for x in (-2,2):
        h.shaft(x,-1,1,4)
        h.lamp(x,5,-1)
    h.window(-1,7,0,3,3,sill="stone_brick")
    h.window(-1,2,17,3,2,S,sill="stone_brick")
    h.window(-1,7,17,3,3,S,sill="stone_brick")
    # Clock, four open belfry faces and a copper ogee spire.
    h.floor(-3,3,0,6,STONE,y=10)
    h.box(-2,11,1,2,15,5,None)
    h.walls(-3,3,0,6,11,17,RUST)
    h.walls(-3,3,0,6,11,11,LIME)
    h.walls(-3,3,0,6,17,17,LIME)
    for a in range(-2,3):
        for b in range(-2,3):
            if a*a+b*b<=5:
                color = RIM if (a==0 and b>=0 or b==0 and a>=0) else LIME
                h.at(a,14+b,-1,color)
                for x in (-4,4):
                    h.at(x,14+b,3+a,color)
    for x in (-3,3):
        for z in (0,6):
            h.shaft(x,z,11,17)
    h.floor(-3,3,0,6,STONE,y=17)
    for x in (-2,2):
        for z in (2,4):
            h.shaft(x,z,18,21)
    for y,r in enumerate((3,2,2,1,1,2,1,0),22):
        for x in range(-r,r+1):
            for dz in range(-r,r+1):
                if r>=2 and abs(x)==abs(dz)==r:
                    continue
                h.at(x,y,3+dz, SEAM if x*dz==0 or y in (22,27) else COPPER)
    h.log(0,21,3,BEAM,"x")
    for x in (-2,-1,1,2):
        h.log(x,21,3,BEAM,"x")
    for x in (-2,2):
        for z in (2,4):
            h.log(x,21,z,BEAM,"z")
    h.at(0,20,3,"bell",attachment="ceiling",facing=N,powered=False)
    h.fence(0,30,3)
    h.box(0,31,3,2,31,3,"red_wool")
    h.box(0,32,3,2,32,3,"white_wool")
    # Public records and filing counters, side stairs to the meeting room.
    for sign in (-1,1):
        a,b = sorted((sign*2,sign*5))
        h.desk(a,b,8)
        h.lectern(3*sign,8,N,2)
        h.box(a,1,11,b,2,11,"bookshelf")
        h.box(a,1,15,b,2,15,"bookshelf")
        h.chest(5*sign,1,13)
        h.lamp(2*sign,2,8)
        h.lamp(2*sign,3,15)
        h.stairrun(7*sign,6,steps=5)
        h.rail([(6*sign,6,z) for z in range(7,11)])
        for x in (1,2,3):
            for z in (6,10):
                h.stair(sign*x,6,z,"dark_oak_stairs",N if z==6 else S)
        for z in (5,13):
            for i in range(4,8):
                h.log(sign*i,10,z,BEAM,"x")
            h.lamp_chain(sign*4,z,8,10)
    h.desk(-3,3,8,6)
    h.lectern(0,13,N,6)
    # A wall ladder from the clock room to the bell loft.
    for y in range(6,18):
        h.at(-2,y,1,"ladder",facing=S,waterlogged=False)
    h.goals.extend(((0,1,9),(0,6,12),(0,6,2)))
    return h


def courthouse():
    h = Civic("courthouse",17,17,31)
    # Sandstone hall with a projecting pediment, a recessed entrance and
    # two smaller end pavilions. The rear contains a screened holding room.
    h.base(-8,8,0,16,"smooth_sandstone",8,GREY)
    h.walls(-8,8,0,16,1,1,STONE)
    h.walls(-8,8,0,16,8,8,LIME)
    h.hip(-9,9,-1,17,9,SLATE,5)
    h.portico(6,3,7,(-6,-3,3,6))
    h.door(0,1,0,"dark_oak")
    h.window(-1,3,0,3,2,sill=None,glass=OCHRE)
    for x in (-7,-4,-2,2,4,7):
        h.window(x,2,0,1,4,sill="stone_brick")
    for x in (-5,-1,1,5):
        h.lamp(x,6,-2,True)
    h.at(0,9,-3,PIER)
    for x,face in ((-8,W),(8,E)):
        for z in (3,8,13):
            h.lancet(x,2,z,5,face)
        for z in (0,5,11,16):
            h.shaft(x+(1 if x>0 else -1),z,1,8)
        for z in (5,11):
            a = 1 if x>0 else -1
            h.shaft(a*6,z,1,7)
            h.log(a*6,8,z,BEAM,"x")
        h.window(4 if x>0 else -6,3,16,3,3,S,sill="stone_brick")
    for z in (5,11):
        for x in range(-7,8):
            h.log(x,8,z,BEAM,"x")
        for x in (-3,3):
            h.lamp_chain(x,z,5,8)
    # Public gallery, low bar, opposing counsel, jury and judge.
    for z in (3,5):
        for x in (-4,-3,-2,2,3,4):
            h.stair(x,1,z,"spruce_stairs",N)
    for sign in (-1,1):
        h.rail([(x*sign,1,7) for x in range(2,7)])
        h.desk(*sorted((sign*2,sign*4)),10)
        h.stair(sign*3,1,9,"dark_oak_stairs",N)
        h.lectern(2*sign,10,N,2)
    for z in (9,10,11,12):
        h.stair(-6,1,z,"spruce_stairs",W)
    h.desk(-2,2,13)
    h.box(-2,1,14,2,1,15,WOOD)
    h.stair(0,2,15,"dark_oak_stairs",S)
    h.stair(-3,1,14,"spruce_stairs",E)
    h.lectern(0,13,S,2)
    h.lamp(2,2,13)
    h.lamp(-2,2,13)
    h.box(-7,1,15,-5,3,15,"bookshelf")
    h.chest(-5,1,14)
    # Bars face into the courtroom. The cell door opens to the aisle.
    h.box(4,1,13,7,4,13,"iron_bars",east=True,west=True,north=False,south=False,waterlogged=False)
    h.box(4,1,13,4,4,15,STONE)
    h.door(5,1,13,"spruce")
    h.box(4,5,13,7,5,15,WOOD)
    h.stair(7,1,15,"spruce_stairs",S)
    h.goals.extend(((0,1,12),(-5,1,9),(0,2,14),(6,1,14)))
    return h


def parliament():
    h = Civic("parliament",23,23,32)
    # Centre drum over a clear debating floor. A pair of lower archive
    # wings flank the chamber, with public galleries above the stacks.
    h.base(-7,7,0,21,LIME,10,GREY)
    for sign,face in ((-1,W),(1,E)):
        a,b = sorted((7*sign,11*sign))
        h.base(a,b,3,18,RUST,9,LIME)
        h.walls(a,b,3,18,5,5,LIME)
        h.walls(a,b,3,18,9,9,LIME)
        h.hip(a-1,b+1,2,19,10,SLATE,3)
        h.floor(a,b,3,18,y=5)
        for z in (5,9,13,16):
            h.window(11*sign,2,z,1,2,face,sill="stone_brick")
            h.window(11*sign,6,z,1,3,face,sill="stone_brick")
        for z in (3,18):
            h.window(9*sign,2,z,1,2,N if z==3 else S,sill="stone_brick")
            h.window(9*sign,6,z,1,3,N if z==3 else S,sill="stone_brick")
        for z in (4,15):
            h.box(7*sign,1,z,7*sign,3,z+1,None)
        for z in (5,9,13,17):
            h.box(7*sign,6,z-1,7*sign,8,z+1,None)
            h.rail([(7*sign,6,z+i) for i in (-1,0,1)])
        h.box(8*sign,1,8,8*sign,3,12,"bookshelf")
        h.chest(10*sign,1,15)
        h.stairrun(10*sign,6,steps=5)
        h.rail([(9*sign,6,z) for z in range(7,11)])
        for z in (5,13,16):
            h.log(9*sign,9,z,BEAM,"x")
            h.box(8*sign,9,z,8*sign,9,z,WOOD)
            h.box(10*sign,9,z,10*sign,9,z,WOOD)
            h.lamp_chain(9*sign,z,8,9)
            h.lamp(9*sign,4,z,True)
        h.goals.extend(((9*sign,6,12),(9*sign,1,14)))
        for x in (4,6):
            h.window(x*sign,2,0,1,5,sill="stone_brick")
            h.window(x*sign,3,21,1,5,S,sill="stone_brick")
        for x in (3,5,7):
            h.shaft(x*sign,-1,1,8)
            h.shaft(x*sign,22,1,8)
    # Frieze and the main axial entrance. Maintain a dry clear threshold.
    h.walls(-7,7,0,21,9,9,GREY)
    h.box(-8,10,-1,8,10,22,STONE)
    h.box(-7,10,0,7,10,21,LIME)
    h.box(-7,11,0,7,11,21,RIM)
    h.door(0,1,0,"dark_oak")
    h.window(-1,3,0,3,4,sill=None,glass=OCHRE)
    h.window(-1,3,21,3,5,S,sill="stone_brick",glass=OCHRE)
    for x in (-2,2):
        h.shaft(x,-2,1,7,LIME)
    for x in range(-3,4):
        h.box(x,8,-2,x,8,0,GREY)
        h.stair(x,9,-3,"deepslate_tile_stairs",S)
        h.at(x,9,-2,SEAM)
        h.at(x,9,-1,COPPER)
    h.floor(-3,3,-2,-1,STONE)
    h.rail([(x,1,-2) for x in (-3,3)])
    for x in (-1,1):
        h.lamp(x,7,-2,True)
    # Stone drum with windows on each octant. The dome radius contracts
    # more sharply towards the oculus. Each ring overlaps the preceding
    # one along the inside edge. No interior solid infill.
    for x in range(-7,8):
        for v in range(-7,8):
            z = v+10
            if x*x+v*v<=30:
                h.box(x,10,z,x,11,z,None)
            if 30<x*x+v*v<=45:
                h.box(x,12,z,x,16,z,LIME)
                h.at(x,16,z,GREY)
                if (abs(x) in (0,3) or abs(v) in (0,3)):
                    for y in range(13,16):
                        h.pane(x,y,z,"side" if abs(x)>abs(v) else "front",PANE)
    for y,r in enumerate((7,7,7,6,6,5,4,2),17):
        inner = max(0,r-2)
        for x in range(-r,r+1):
            for dz in range(-r,r+1):
                if inner*inner<=x*x+dz*dz<=r*r+1:
                    rib = x==0 or dz==0 or abs(x)==abs(dz)
                    h.at(x,y,10+dz, SEAM if y in (17,24) or rib else COPPER)
    h.box(-1,25,9,1,25,11,STONE)
    for x in (-1,1):
        for z in (9,11):
            h.shaft(x,z,26,28)
    h.box(-1,29,9,1,29,11,SEAM)
    h.at(0,30,10,COPPER)
    h.lamp_chain(0,10,26,29)
    h.fence(0,31,10)
    h.lamp(0,32,10)
    # Angled benches face the speaker's raised lectern. Low book
    # rails give each row a writing surface. Two side aisles remain clear.
    for sign in (-1,1):
        for r,z in enumerate((5,8,11)):
            for u in range(2,6):
                x = sign*u
                turn = max(0,u-3)
                h.stair(x,1,z+turn,"dark_oak_stairs",N if u<5 else (E if sign>0 else W))
                h.slab(x,1,z+turn+1,"spruce_slab","top")
        h.lectern(sign*3,15,N)
        h.box(sign*5,1,19,sign*5,2,20,"bookshelf")
        for z in (3,17):
            for x in range(-6,7):
                h.log(x,9,z,BEAM,"x")
            h.lamp_chain(3*sign,z,6,9)
    h.box(-3,1,17,3,1,20,WOOD)
    h.desk(-2,2,19,2)
    for x in (-2,0,2):
        h.stair(x,2,20,"dark_oak_stairs",S)
    for x in (-1,0,1):
        h.stair(x,1,16,"spruce_stairs",S)
    h.lectern(0,17,N,2)
    h.lamp(-2,3,19)
    h.lamp(2,3,19)
    h.goals.extend(((0,1,15),(1,2,18)))
    return h


DESIGNS = (cathedral, town_hall, courthouse, parliament)


def validate(h):
    issues, _ = check(h)
    # Civic buildings deliberately have no resident or bed.
    issues = [i for i in issues if i != ("no beds",)]
    reachable = routes(h)
    for goal in h.goals:
        if goal not in reachable:
            issues.append(("route", goal))
    assert not issues, (h.id, issues)
    # Flood the solid envelope from the foundations. A local support
    # check alone cannot catch an entire chandelier floating with its beam.
    floating = set(h.b)
    stack = [p for p in floating if p[1]<=0]
    while stack:
        x,y,z = stack.pop()
        if (x,y,z) not in floating:
            continue
        floating.remove((x,y,z))
        stack.extend(((x+1,y,z),(x-1,y,z),(x,y+1,z),
                      (x,y-1,z),(x,y,z+1),(x,y,z-1)))
    assert not floating, (h.id, floating)
    assert h.data()["height"] <= 34
    assert all(h.state(0,y,z)=="air" for y in (1,2) for z in (-3,-2,-1))


def generate():
    for design in DESIGNS:
        h = design()
        validate(h)
        asset = ASSETS / (h.id+".json")
        asset.write_text(json.dumps(h.data(), separators=(",",":"))+"\n")


if __name__=="__main__":
    generate()
