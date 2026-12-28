"""Large civic landmarks. Run directly to regenerate the two 0.11 resources."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v09"))
from civic import (Civic, ASSETS, STONE, RIM, RUST, SLATE, BEAM, LIME, COPPER,
                   SEAM, PIER, GREY, OCHRE, PANE, COBALT, N, E, S, W)
from check_homes import routes, check

CREAM = "smooth_sandstone"
GOLD = "yellow_terracotta"
SIDES = ((-1,W),(1,E))
PREFIX = "v07_10_grand_"


class Grand(Civic):
    def __init__(self, name, w, d, role):
        super().__init__(name,w,d,role)
        self.id=PREFIX+name
        self.contexts=["city"]

    def data(self):
        obj=super().data()
        obj["source"]="original monumental public buildings, Terra Settlements 0.11"
        return obj

    def rose(self,z,y,out):
        for x in range(-4,5):
            for j in range(-4,5):
                r=x*x+j*j
                if r>20:
                    continue
                if r>=14:
                    self.at(x,y+j,z,LIME)
                    self.at(x,y+j,z+out,PIER if not j*x else CREAM)
                elif r==0 or (r>=4 and x*j==0):
                    self.at(x,y+j,z,PIER if r else GOLD)
                else:
                    glass=OCHRE if r<=2 else COBALT if abs(x)==abs(j) else PANE
                    self.pane(x,y+j,z,"front",glass)

    def peak(self,x,z,y):
        self.at(x,y,z,PIER)
        self.at(x,y+1,z,LIME)
        self.at(x,y+2,z,"stone_brick_wall",up=True,waterlogged=False,
                north="none",east="none",south="none",west="none")
        self.at(x,y+3,z,GOLD)

    def corona(self,x,y,z,top):
        """Four lanterns hanging on chains below a wooden wheel."""
        for level in range(y+1,top):
            self.at(x,level,z,"iron_chain",axis="y",waterlogged=False)
        self.log(x,y,z,BEAM)
        for side in (-1,1):
            for j in (1,2):
                self.log(x+side*j,y,z,BEAM,"x")
                self.log(x,y,z+side*j,BEAM,"z")
            self.lamp(x+side*2,y-1,z,True)
            self.lamp(x,y-1,z+side*2,True)
            for k in (-1,1):
                self.slab(x+side,y,z+k,"dark_oak_slab","top")


def west_tower(h,side,face):
    """Splayed piers, open bell stage and a slate spire with four pinnacles."""
    c=9*side
    a,b=c-3,c+3
    h.base(a,b,0,6,STONE,29,LIME)
    h.box(a+1,1,1,b-1,28,5,None)
    for y in (1,8,17,23,29):
        h.walls(a,b,0,6,y,y,CREAM)
        for i in range(-3,4):
            h.slab(c+i,y,-1,"stone_brick_slab","top")
            h.slab(13*side,y,3+i,"stone_brick_slab","top")
    for x in (a,b):
        for z in (0,6):
            h.shaft(x,z,1,29,CREAM)
        h.shaft(x,-1,1,29,LIME)
        h.shaft(x,-2,1,7,GREY)
        h.stair(x,8,-2,"stone_brick_stairs",S)
    for z in (0,6):
        h.shaft(13*side,z,1,29,LIME)
    for y,height in ((2,5),(10,6),(19,4)):
        h.lancet(c,y,0,height,N,True)
        h.lancet(12*side,y,3,height,face,True)
    h.floor(a+1,b-1,1,5,STONE,y=6)
    h.floor(a+1,b-1,1,5,STONE,y=23)
    # Access to the choir loft from each side of the nave.
    for y in (1,7):
        h.door(6*side,y,4,"dark_oak",face)
    for i in range(4):
        if i:
            h.box(8*side,1,4-i,8*side,i,4-i,STONE)
        h.stair(8*side,i+1,4-i,"spruce_stairs",N)
        h.box(8*side,i+2,4-i,8*side,i+4,4-i,None)
    h.stair(c,5,1,"spruce_stairs",face)
    h.box(c,6,1,c,8,1,None)
    h.stair(10*side,6,1,"spruce_stairs",face)
    for y in range(7,24):
        h.at(c,y,5,"ladder",facing=N,waterlogged=False)
    for i in range(-1,2):
        for z in (0,6):
            h.box(c+i,24,z,c+i,28-abs(i),z,None)
        for x in (a,b):
            h.box(x,24,3+i,x,28-abs(i),3+i,None)
    for x in range(a,b+1):
        h.log(x,28,3,BEAM,"x")
    h.at(c,27,3,"bell",attachment="ceiling",facing=N,powered=False)
    h.floor(a,b,0,6,STONE,y=29)
    for x in (a,b):
        for z in (0,6):
            h.peak(x,z,30)
    for y,r in enumerate((3,3,3,3,2,2,2,2,1,1,1,1,1,1,0,0),30):
        for dx in range(-r,r+1):
            for dz in range(-r,r+1):
                if r>=2 and abs(dx)==abs(dz)==r:
                    continue
                if r==1 and y>=41 and dx*dz:
                    continue
                if dx*dz==0 and abs(dx)+abs(dz)==r:
                    block=COPPER if y in (31,35,39) else SEAM
                else:
                    block=RIM
                h.at(c+dx,y,3+dz,block)
    h.box(c,46,3,c,49,3,CREAM)
    h.box(c-1,48,3,c+1,48,3,CREAM)
    h.at(c,46,3,GOLD)


def cathedral():
    h=Grand("cathedral",27,35,23)
    h.base(-6,6,0,34,STONE,20,GREY)
    h.eaves(-6,6,0,34,21,"z",SLATE,CREAM,"stone_brick",steep=True)
    for z in range(35):
        h.at(0,31,z,SEAM)
        if z%6==1:
            h.slab(0,32,z,"stone_brick_slab")
    # A copper fleche rises over the chancel. Stone ribs subdivide the
    # long slate roof into bays above the flying buttresses.
    for z in (12,18,24,30):
        for x in range(-7,8):
            line=max(y for u,y,v in h.b if u==x and v==z)
            h.slab(x,line+1,z,"deepslate_tile_slab")
    h.walls(-2,2,20,24,28,33,CREAM)
    for x in (-2,2):
        for z in (21,22,23):
            h.pane(x,32,z,"side",OCHRE)
            h.pane(x,33,z,"side",PANE)
    for z in (20,24):
        for x in (-1,0,1):
            h.pane(x,32,z,"front",OCHRE)
            h.pane(x,33,z,"front",PANE)
    for y,r in enumerate((3,2,2,1,1,1,0,0),34):
        for x in range(-r,r+1):
            for dz in range(-r,r+1):
                if r>=2 and abs(x)==abs(dz)==r:
                    continue
                h.at(x,y,22+dz, SEAM if x*dz==0 else COPPER)
    h.at(0,42,22,GOLD)
    for side,face in SIDES:
        a,b=sorted((6*side,11*side))
        h.base(a,b,6,30,STONE,8,GREY)
        # Lead-roofed aisle. The high stained lights sit above this roof.
        for i in range(6,13):
            x=i*side
            y=21-i
            for z in range(6,32):
                h.stair(x,y,z,"deepslate_tile_stairs",W if side==1 else E)
                if i<12:
                    h.at(x,y-1,z,RIM)
            h.box(x,9,30,x,y-1,30,STONE)
        for z in (9,15,21,27):
            x=side*6
            for i in range(-2,3):
                top=10-abs(i)
                h.box(x,1,z+i,x,top,z+i,None)
                if i:
                    h.stair(x,top+1,z+i,"stone_brick_stairs",N if i<0 else S,"top")
            h.lancet(11*side,2,z,7,face,True)
            h.lancet(x,16,z,4,face,True)
            for i in (-2,2):
                h.shaft(12*side,z+i,1,6,CREAM)
                h.stair(12*side,7,z+i,"stone_brick_stairs",W if side>0 else E)
            h.lamp_chain(9*side,z,5,12)
        # Arches spring from flanking pinnacles and meet the clerestory.
        for z in (6,12,18,24,30):
            h.shaft(6*side,z,1,19,CREAM)
            h.shaft(12*side,z,1,14,STONE)
            h.shaft(13*side,z,1,10,GREY)
            h.stair(13*side,11,z,"stone_brick_stairs",W if side>0 else E)
            h.peak(12*side,z,14)
            for i in range(7,12):
                x=i*side
                y=25-i
                h.at(x,y-1,z,CREAM)
                h.stair(x,y,z,"stone_brick_stairs",W if side>0 else E)
                h.at(x,y-2,z,STONE)
        h.lancet(6*side,3,32,8,face,True)
        h.lancet(9*side,2,30,5,S,True)
        h.shaft(side*6,35,1,21,CREAM)
        h.peak(side*6,35,22)
        west_tower(h,side,face)
    # Under the vault, dark ribs carry a sequence of suspended chandeliers.
    for z in (6,12,18,24,30):
        for x in range(-6,7):
            h.log(x,20,z,BEAM,"x")
            if abs(x)>2:
                h.box(x,23-abs(x),z,x,19,z,CREAM)
        h.corona(0,12,z,20)
    h.floor(-5,5,1,5,y=6)
    h.rail([(x,7,5) for x in range(-5,6)])
    for x in range(-3,4):
        h.stair(x,7,2,"dark_oak_stairs",N)
    # Deep west portal, pointed tympanum and two concentric rose windows.
    for z,out in ((0,-1),(34,1)):
        h.rose(z,15,out)
        h.lancet(0,22,z,5,N if z==0 else S,True)
        for x in (-4,4):
            h.lancet(x,2,z,6,N if z==0 else S,True)
    h.door(0,1,0,"dark_oak")
    h.lancet(0,4,0,5,N,True)
    for side in (-1,1):
        for i in (2,3):
            h.shaft(i*side,1-i,1,9-i,CREAM if i==3 else LIME)
            for j in range(i+1):
                h.at(side*(i-j),9-i+j,1-i,PIER if j==i else CREAM)
                h.stair(side*(i-j),10-i+j,1-i,"stone_brick_stairs",W if side>0 else E)
        h.at(2*side,5,-2,PIER)
        h.lamp(2*side,4,-2,True)
    for x in (-1,1):
        h.post(x,0,1,3)
        h.log(x,4,0,BEAM,"x")
    h.log(0,3,0,BEAM,"x")
    h.at(0,3,-1,PIER)
    h.box(0,27,-1,0,30,-1,CREAM)
    h.box(-1,29,-1,1,29,-1,CREAM)
    for z in range(8,26,2):
        for x in (-4,-3,-2,2,3,4):
            h.stair(x,1,z,"dark_oak_stairs",N)
    h.box(-1,0,1,1,0,28,"dark_oak_planks")
    h.desk(-3,3,31)
    h.lectern(0,29)
    for x in (-3,3):
        h.lamp(x,2,31)
        h.box(x,1,33,x,3,33,"bookshelf")
    h.box(0,3,33,0,9,33,CREAM)
    h.box(-2,7,33,2,7,33,CREAM)
    for x in (-2,2):
        h.lancet(x,3,34,6,S,True)
    h.goals.extend(((0,1,28),(8,1,24),(-8,1,24),(0,7,4),(9,7,4),(-9,7,4)))
    return h


def clock(h):
    # The copper-roofed belfry sits directly over the front hall and its stairs.
    h.walls(-4,4,0,8,16,29,RUST)
    h.box(-3,16,1,3,28,7,None)
    for y in (16,20,28):
        h.walls(-4,4,0,8,y,y,LIME)
        for i in range(-4,5):
            h.slab(i,y,-1,"stone_brick_slab","top")
    for x in (-4,4):
        h.shaft(x,-1,17,28,CREAM)
        h.shaft(x,8,17,28,CREAM)
        for i in (0,8):
            h.peak(x,i,29)
    for a in range(-3,4):
        for b in range(-3,4):
            r=a*a+b*b
            if r>12:
                continue
            hand=(a==0 and b>=0 or a==b and a>=0)
            col=RIM if hand else CREAM if r<8 else GOLD if a*b==0 else SEAM
            h.at(a,24+b,-1,col)
            for x in (-5,5):
                h.at(x,24+b,4+a,col)
    h.lancet(0,17,0,3,N)
    for x in range(-4,5):
        h.log(x,17,5,BEAM,"x")
    h.at(0,16,5,"iron_chain",axis="y",waterlogged=False)
    h.floor(-4,4,0,8,STONE,y=29)
    for x in (-2,2):
        for z in (2,6):
            h.shaft(x,z,30,34,CREAM)
    for i in range(-2,3):
        h.log(i,34,4,BEAM,"x")
        for x in (-2,2):
            h.log(x,34,4+i,BEAM,"z")
    # Open belfry reached from the gallery, through a trap-free shaft.
    for y in range(13,30):
        h.at(-3,y,2,"ladder",facing=E,waterlogged=False)
    h.at(0,33,4,"bell",attachment="ceiling",facing=N,powered=False)
    for y,r in enumerate((3,3,2,2,1,2,2,1,0),35):
        for x in range(-r,r+1):
            for dz in range(-r,r+1):
                if r>=2 and abs(x)==abs(dz)==r:
                    continue
                h.at(x,y,4+dz, SEAM if x*dz==0 or y in (35,40) else COPPER)
    h.box(0,44,4,0,46,4,GOLD)
    for x in range(1,5):
        h.at(x,46,4,"white_wool")
        h.at(x,45,4,"red_wool")
    h.at(1,44,4,"red_wool")
    h.at(2,44,4,"red_wool")


def dormer(h,x,z,side):
    """Pitched dormer with a copper cheek, a masonry sill and a split roof."""
    out=1 if side==S else -1
    for dz in range(4):
        for i in (-1,1):
            h.box(x+i,18,z-dz*out,x+i,20,z-dz*out,RUST)
            h.stair(x+i,21,z-dz*out,"deepslate_tile_stairs",E if i<0 else W)
        h.at(x,21,z-dz*out,COPPER)
        h.slab(x,22,z-dz*out,"deepslate_tile_slab")
    h.at(x,18,z,CREAM)
    h.window(x,19,z,1,2,side,sill="stone_brick",glass=OCHRE)
    for i in (-1,1):
        h.stair(x+i,21,z+out,"stone_brick_stairs",E if i<0 else W)
    h.at(x,21,z+out,CREAM)
    h.slab(x,22,z+out,"stone_brick_slab")


def arcades(h,sign):
    # Two four-block arches carry an outdoor gallery overlooking the square.
    a,b=sorted((4*sign,12*sign))
    h.floor(a,b,0,2,STONE)
    h.floor(a,b,0,2,STONE,y=6)
    for x in (4*sign,8*sign,12*sign):
        h.shaft(x,0,1,5,CREAM)
        h.at(x,6,0,PIER)
        h.at(x,7,0,LIME)
        h.lamp(x,8,0)
    for c in (6*sign,10*sign):
        h.slab(c,7,0,"dark_oak_slab","top")
        h.pot(c,8,0,"poppy" if abs(c)==6 else "dandelion")
        for dx in (-1,1):
            h.fence(c+dx,7,0,"dark_oak",W,E)
        h.lamp(c,5,1,True)
        for i in (-1,1):
            h.stair(c+i,5,0,"polished_andesite_stairs",E if i<0 else W,"top")
    h.rail([(12*sign,7,1),(12*sign,7,2)])
    h.door(8*sign,7,3,"dark_oak")
    h.at(8*sign,6,3,STONE)
    for x in (6*sign,10*sign):
        h.window(x-1,2,3,3,3,N,sill="stone_brick")
        h.window(x-1,8,3,3,3,N,sill="stone_brick")
        h.window(x-1,14,3,3,2,N,sill="stone_brick",glass=OCHRE)
        dormer(h,x,2,N)
    for x in (8*sign,12*sign):
        h.shaft(x,2,9,16,CREAM)
        h.at(x,17,2,PIER)
    for y in (12,17):
        for x in range(a,b+1):
            h.slab(x,y,2,"stone_brick_slab","top")


def hall():
    h=Grand("hall",25,27,24)
    h.base(-12,12,3,18,RUST,17,LIME)
    h.base(-4,4,0,3,RUST,17,LIME)
    h.box(-3,1,3,3,16,3,None)
    for y in (1,6,12,17):
        h.walls(-12,12,3,18,y,y,CREAM if y!=1 else GREY)
        h.walls(-4,4,0,3,y,y,CREAM if y!=1 else GREY)
        if y==1:
            h.box(-3,y,3,3,y,3,None)
    # Large broken roof and a pair of projecting, stepped rear wings.
    h.eaves(-12,12,3,18,18,"x",SLATE,CREAM,"stone_brick",steep=True)
    for y in (6,12,17):
        h.floor(-11,11,4,17,y=y)
        h.floor(-3,3,1,3,y=y)
    for sign,face in SIDES:
        a,b=sorted((6*sign,12*sign))
        h.base(a,b,18,26,RUST,12,LIME)
        h.box(sign*9,1,18,sign*9,3,18,None)
        h.box(sign*9,7,18,sign*9,9,18,None)
        h.floor(a+1,b-1,19,25,y=6)
        for y in (1,6,12):
            h.walls(a,b,18,26,y,y,GREY if y==1 else CREAM)
            if y==1:
                h.at(sign*9,1,18,None)
        h.at(sign*9,6,18,STONE)
        h.eaves(a,b,18,26,13,"z",SLATE,RUST,"stone_brick",steep=True)
        for i in range(-3,4):
            x=sign*9+i
            height=20-abs(i)*2
            h.box(x,13,26,x,height-1,26,RUST)
            h.at(x,height,26,CREAM)
            h.slab(x,height+1,26,"stone_brick_slab")
        h.lancet(sign*9,14,26,4,S)
        for z in (6,10,14,16,20,24):
            for y in (2,8):
                h.window(sign*12,y,z-1 if z!=16 else z,2 if z!=16 else 1,3,face,sill="stone_brick")
            if z<=16:
                h.window(sign*12,14,z,1,2,face,sill="stone_brick",glass=OCHRE)
        for z in (3,8,12,18,22,26):
            top=16 if z<=18 else 11
            h.shaft(13*sign,z,1,top,CREAM)
            h.slab(13*sign,top+1,z,"stone_brick_slab")
        # Stepped string courses and a group of three narrow attic windows.
        for i in range(1,17):
            z=i+2
            h.at(12*sign,18,z,CREAM)
            h.slab(13*sign,18,z,"stone_brick_slab","top")
        for z in (8,13):
            h.lancet(12*sign,20,z,5,face,True)
        for z in (6,10,11,15):
            h.shaft(13*sign,z,19,21,GREY)
        for z in (10,11):
            h.at(13*sign,22,z,PIER)
            h.box(13*sign,23,z,13*sign,26,z,RUST)
            h.at(13*sign,27,z,CREAM)
        h.shaft(11*sign,13,23,29,RUST)
        h.at(11*sign,30,13,PIER)
        h.slab(11*sign,31,13,"stone_brick_slab")
        for y in (2,8):
            h.window(sign*9-1,y,26,3,3,S,sill="stone_brick")
            h.window(sign*3-1,y,18,3,3,S,sill="stone_brick")
            h.window(sign*2-1,y,0,2,3,N,sill="stone_brick")
        for x in (sign*4,sign*9):
            dormer(h,x,19,S)
        for x in (2*sign,5*sign):
            h.window(x-1,14,18,2,2,S,sill="stone_brick",glass=OCHRE)
        x=7*sign
        for dx in (-1,1):
            h.box(x+dx,24,13,x+dx,26,15,SEAM)
            for z in (13,14,15,16):
                h.stair(x+dx,27,z,"deepslate_tile_stairs",W if dx>0 else E)
        h.box(x,27,13,x,27,16,COPPER)
        h.box(x,24,15,x,24,15,PIER)
        h.window(x,25,15,1,2,S,sill="stone_brick",glass=OCHRE)
        arcades(h,sign)
        for z in (0,3):
            h.shaft(4*sign,z,7,17,CREAM)
        for y in (1,7,13):
            h.shaft(sign*4,-1,y,y+4,CREAM)
            h.at(sign*4,y+5,-1,PIER)
        # Split staircases rising inside the two outer walls.
        for bottom in (0,6):
            for x in (9*sign,10*sign):
                for i in range(6):
                    v=i+7
                    if not bottom:
                        h.box(x,1,v,x,i,v,STONE)
                    h.stair(x,bottom+i+1,v,"spruce_stairs",S)
                    h.box(x,bottom+i+2,v,x,bottom+i+4,v,None)
            if bottom:
                for i in range(6):
                    for x in (9*sign,10*sign):
                        h.log(x,6+i,7+i,BEAM,"x")
            for x in (8*sign,11*sign):
                h.rail([(x,bottom+7,v) for v in range(9,13)])
        # Counters and record room at street level.
        a,b=sorted((2*sign,6*sign))
        h.desk(a,b,7)
        h.at(5*sign,2,7,"lectern",facing=N,has_book=False,powered=False)
        h.lamp(2*sign,2,7)
        for z in (10,13,16):
            h.box(a,1,z,b,2,z,"bookshelf")
            h.lamp(2*sign,3,z)
        for x in (7*sign,11*sign):
            h.box(x,1,20,x,3,24,"bookshelf")
            h.box(x,7,20,x,9,24,"bookshelf")
            h.lamp(x,4,22)
            h.lamp(x,10,22)
        h.chest(sign*8,1,24)
        h.desk(min(8*sign,10*sign),max(8*sign,10*sign),23,7)
        h.lamp(8*sign,8,23)
        h.lectern(9*sign,22,N,7)
        # Council benches and high archive.
        for z in (7,9,11,13):
            for i in range(2,7):
                h.stair(i*sign,7,z,"dark_oak_stairs",N)
        for z in (6,10,14):
            h.box(a,13,z,b,15,z,"bookshelf")
            h.lamp(3*sign,16,z)
        h.goals.extend(((sign*9,1,21),(sign*9,7,21),(sign*8,7,1),
                        (sign*4,13,12),(sign*4,1,8)))
    h.door(0,1,0,"dark_oak")
    for x in (-1,1):
        h.post(x,0,1,4)
        h.log(x,5,0,BEAM,"x")
    h.log(0,3,0,BEAM,"x")
    h.pane(0,4,0,"front",OCHRE)
    h.door(0,1,18,"dark_oak",S)
    h.floor(-5,5,19,25,STONE)
    for sign in (-1,1):
        h.shaft(sign*2,-2,1,5)
        h.shaft(sign*2,-1,1,5)
        h.stair(sign,5,-2,"stone_brick_stairs",E if sign<0 else W,"top")
        h.lamp(sign*2,4,-3,True)
        h.at(sign*2,5,-3,PIER)
        for z in (20,22,24):
            h.at(4*sign,1,z,PIER)
            h.pot(4*sign,2,z,"fern" if z==22 else "poppy")
        for z in (20,24):
            h.stair(sign*2,1,z,"spruce_stairs",E if sign>0 else W)
    h.floor(-2,2,-2,-1,STONE,y=6)
    h.rail([(x,7,-2) for x in range(-2,3)]+[(x,7,-1) for x in (-2,2)])
    h.door(0,7,0,"dark_oak")
    h.at(0,6,0,STONE)
    h.desk(-4,4,15,7)
    h.lectern(0,14,N,7)
    for x in (-4,4):
        h.lamp(x,8,15)
    for z in (5,11,16):
        for y in (4,10,15):
            h.lamp_chain(0,z,y,6 if y==4 else 12 if y==10 else 17)
    # Two long civic pennants, their brackets pegged into the belfry.
    for x in (-3,3):
        h.log(x,16,-1,BEAM,"z")
        h.log(x,16,-2,BEAM,"z")
        for y in range(9,16):
            h.at(x,y,-2,"red_wool" if y not in (11,14) else "white_wool")
    h.lancet(0,13,0,3,N,True)
    h.window(-1,8,18,3,3,S,sill="stone_brick")
    clock(h)
    h.goals.extend(((0,7,-1),(0,7,13),(0,13,1),(0,1,23)))
    return h


DESIGNS=(cathedral,hall)


def neighbours(x,y,z):
    return ((x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1))


def validate(h):
    """Check solid support, the indoor envelope and stair routes separately."""
    errors,counts=check(h)
    # The 0.8 helper has a 36-block residential envelope. Validate these taller
    # non-residential designs with their own height limit and no bed quota.
    errors=[e for e in errors if e[0] not in ("bounds","no beds")]
    assert not errors, (h.id,errors)
    assert counts["doors"]==5
    assert 38<=h.data()["height"]<=49
    assert all(abs(x)<=h.w//2+2 and -3<=z<=h.d+1 and -3<=y<=49 for x,y,z in h.b)
    assert all(h.state(0,y,z)=="air" for y in (1,2) for z in range(-3,0))
    seen=routes(h)
    assert set(h.goals)<=seen, (h.id,set(h.goals)-seen)
    for (x,y,z),(name,state) in h.b.items():
        if name=="lectern":
            assert any((x+dx,y+dy,z+dz) in seen for dy in (-1,0)
                       for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))
        if name=="ladder":
            dx,dz={E:(-1,0),N:(0,1)}[state["facing"]]
            assert h.state(x+dx,y,z+dz)!="air"
        if name=="bell":
            assert h.state(x,y+1,z).endswith("_log")
    # Every block including the outer roof ornaments touches a supported mass.
    floating=set(h.b)
    stack=[p for p in h.b if p[1]<=0]
    while stack:
        p=stack.pop()
        if p in floating:
            floating.remove(p)
            stack.extend(neighbours(*p))
    assert not floating, (h.id,floating)
    # A full-height flood with doors and glass closed catches holes above
    # the galleries that the short-house exterior check cannot detect.
    stack=[tuple(h.spawn)]
    reached=set()
    while stack:
        p=stack.pop()
        if p in reached or p in h.b:
            continue
        x,y,z=p
        assert abs(x)<=h.w//2 and 0<=z<h.d and 1<=y<=49, (h.id,"leak",p)
        reached.add(p)
        stack.extend(neighbours(*p))


def generate():
    for design in DESIGNS:
        h=design()
        validate(h)
        path=ASSETS/(h.id+".json")
        path.write_text(json.dumps(h.data(),separators=(",",":"))+"\n")


if __name__=="__main__":
    generate()
