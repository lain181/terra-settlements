"""Original 0.11 inner castle, barbican, lookout and roofed wall walk.

The street pieces reuse the existing wall joints; all roofs, flags and
projecting bays respect the lateral seams. Run directly to rebuild and test.
"""
from functools import lru_cache
import json
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "architecture_v09"))
import fortifications as old
from check_city import check_fixture
from homes import Home, ASSETS, STONE, SLATE, BEAM, WOOD, STEP, N, E, S, W

DRESS = "polished_andesite"
RUBBLE = "cobblestone"
CROWN = "chiseled_stone_bricks"
LIME = "calcite"
GREY = "deepslate_tiles"
COPPER = "oxidized_cut_copper"
RED = "red_wool"
GOLD = "yellow_wool"
GLASS = "light_blue_stained_glass_pane"


def pennant(h, x, y, z, sign=1, long=False):
    """Forked pennon with a white hoist and a gold charge."""
    h.post(x,z,y,y+5)
    h.at(x,y+6,z,"cut_copper")
    for dx in range(1,6 if long else 4):
        for dy in (2,3,4):
            if dx>=(4 if long else 3) and dy==3:
                continue
            h.at(x+dx*sign,y+dy-(long and dx>=3),z,LIME if dx==1 else GOLD if dx==2 and dy==3 else RED)


def arms(h, x, y, z):
    for j,row in enumerate(("rrr","ryr","yyy","ryr"," r ")):
        for i,k in enumerate(row):
            if k!=" ":
                h.at(x-1+i,y-j,z,RED if k=="r" else GOLD)
    for i in range(-1,2):
        h.log(x+i,y+1,z,BEAM,"x")


def cone(h, x, z, base, radius, steep=True):
    """Corbelled, faceted slate cap with a patinated copper band."""
    y = base
    for r in range(radius,0,-1):
        repeat=2 if steep and r<radius else 1
        for layer in range(repeat):
            for u,v in footprint(r):
                exposed=any((u+dx,v+dz) not in footprint(r) for dx,dz in STEP.values())
                if exposed and layer==repeat-1:
                    face=(E if u<0 else W) if abs(u)>abs(v) else (S if v<0 else N)
                    h.stair(x+u,y,z+v,"deepslate_tile_stairs",face)
                elif exposed or layer==0 and r==radius:
                    h.at(x+u,y,z+v,COPPER if r in (2,radius-1) else GREY)
                if layer==0 and r<radius and exposed:
                    h.at(x+u,y-1,z+v,GREY)
            y+=1
    h.box(x,y-1,z,x,y,z,COPPER)
    return y


@lru_cache(None)
def footprint(r):
    return {(u,v) for u in range(-r,r+1) for v in range(-r,r+1)
            if abs(u)+abs(v)<=r+r//2}


def rampart():
    h=old.wall()
    h.id="v07_10_rampart"
    # Projecting hoarding with narrow archer's lights on the field side.
    h.floor(-3,3,-2,0,WOOD,y=6)
    for x in range(-3,4):
        h.log(x,6,-2,BEAM,'x')
        for z in (-2,2):
            h.log(x,10,z,BEAM,'x')
        if x%3==0:
            h.post(x,-2,7,9)
            h.post(x,2,7,9)
            h.log(x,5,-1,BEAM,'z')
            h.stair(x,5,-2,"dark_oak_stairs",S,"top")
            h.stair(x,4,-1,"stone_brick_stairs",S,"top")
        else:
            h.at(x,7,-2,"spruce_planks")
            h.trap(x,8,-2,"spruce",N,open=False)
            h.stair(x,9,-2,"dark_oak_stairs",S,"top")
        if abs(x)<=2:
            h.box(x,7,0,x,9,0,None)
        for z in (-1,0,1):
            h.at(x,10,z,WOOD)
    h.eaves(-3,3,-2,2,11,"x",SLATE,WOOD,"dark_oak",steep=True)
    for sign in (-1,1):
        h.lamp(2*sign,9,0,True)
        h.log(3*sign,11,0,BEAM,"y")
        h.post(4*sign,0,13,15)
        h.at(4*sign,16,0,"cut_copper")
    h.box(0,7,-3,0,9,-3,RED)
    h.at(0,8,-3,GOLD)
    return h


def bastion():
    h=old.tower()
    h.id="v07_10_bastion"
    h.box(-4,13,0,4,22,8,None)
    # Second stair climbs to the look-out, above the two wall-walk doors.
    for i in range(6):
        h.stair(-3,7+i,6-i,"spruce_stairs",N)
        h.box(-3,8+i,6-i,-3,10+i,6-i,None)
    for a in range(-4,5):
        h.log(a,12,0,BEAM,"x")
        h.log(a,12,8,BEAM,"x")
        for side in (-4,4):
            h.log(side,12,4+a,BEAM,'z')
            if a%2==0:
                h.post(side,4+a,13,16)
                h.post(a,4+side,13,16)
            else:
                h.at(side,13,4+a,LIME)
                h.at(a,13,4+side,LIME)
                h.pane(side,14,4+a,"side",GLASS)
                h.pane(a,14,4+side,"front",GLASS)
                h.at(side,15,4+a,LIME)
                h.at(a,15,4+side,LIME)
        if a%2==0:
            h.stair(a,11,-1,"dark_oak_stairs",S,"top")
        else:
            h.slab(a,12,-1,"dark_oak_slab","top")
    for x in (-3,3):
        h.box(x,1,-1,x,5,-1,DRESS)
        h.stair(x,6,-1,"stone_brick_stairs",S)
        for y in (3,9):
            h.pane(x//3*2,y,0,"front",GLASS)
            h.pane(x//3*2,y+1,0,"front",GLASS)
            h.slab(x//3*2,y-1,-1,"stone_brick_slab","top")
    h.walls(-4,4,0,8,16,16,BEAM,BEAM,BEAM)
    h.floor(-4,4,0,8,WOOD,y=16)
    arms(h,0,10,-1)
    h.chest(2,13,6)
    h.bench(1,13,2)
    h.lamp(3,13,3)
    y=cone(h,0,4,17,4)
    pennant(h,0,y,4)
    return h


def gate():
    h=old.gate()
    h.id="v07_10_gate"
    h.box(-7,12,0,7,15,8,None)
    # Field-side spurs, machicolations, arrow slits and twin roofed turrets.
    for side in (-1,1):
        a,b=sorted((4*side,7*side))
        for x in range(a,b+1):
            h.box(x,1,-1,x,2,-1,RUBBLE)
            h.stair(x,3,-1,"stone_brick_stairs",S)
            h.log(x,12,-1,BEAM,"x")
            h.log(x,12,8,BEAM,"x")
            if x in (a,b):
                h.box(x,2,-1,x,10,-1,DRESS)
                h.at(x,6,-1,CROWN)
                h.stair(x,11,-1,"dark_oak_stairs",S,"top")
                h.post(x,-1,13,16)
            else:
                h.at(x,13,-1,LIME)
                h.pane(x,14,-1,"front",GLASS)
                h.at(x,15,-1,LIME)
        h.floor(a,b,0,8,WOOD,y=12)
        h.walls(a,b,0,8,13,15,LIME,BEAM)
        h.box(a+1,13,0,b-1,15,0,None)
        for z in (2,4,6):
            h.pane(side*7,14,z,"side",GLASS)
            h.pane(side*7,10,z,"side",GLASS)
            h.pane(side*7,4,z,"side",GLASS)
        h.box(6*side,5,-1,6*side,9,-1,RED)
        h.at(6*side,8,-1,GOLD)
        h.log(6*side,10,-1,BEAM,'x')
        h.stair(5*side,8,-1,"stone_brick_stairs",S,"top")
        h.pane(5*side,4,0,"front",GLASS)
        h.pane(5*side,5,0,"front",GLASS)
        h.log(4*side,8,-2,BEAM,"z")
        h.lamp(4*side,7,-2,True)
        h.pane(5*side,14,8,"front",GLASS)
        h.pane(6*side,14,8,"front",GLASS)
        h.eaves(a,b,-1,8,16,'z',SLATE,WOOD,SLATE,side=0,lip=1,steep=True)
        for z in (1,7):
            h.post(6*side,z,17,19)
            h.at(6*side,20,z,"cut_copper")
    # Keep seven blocks of passage completely clear for the street.
    for z in (0,8):
        for x in range(-3,4):
            h.box(x,8,z,x,11,z,STONE)
            if abs(x)>1:
                h.stair(x,7,z,"stone_brick_stairs",W if x<0 else E,"top")
            h.log(x,12,z,BEAM,"x")
            if abs(x)==2:
                for y in (9,10):
                    h.pane(x,y,z,"front",GLASS)
    h.box(-3,8,1,3,11,7,None)
    h.floor(-3,3,0,8,WOOD,y=12)
    h.lamp(0,11,4,True)
    h.eaves(-3,3,0,8,13,'x',SLATE,WOOD,SLATE,side=1,lip=0)
    arms(h,0,12,-1)
    for x in (-3,-2,2,3):
        h.log(x,12,-1,BEAM,"z")
        h.stair(x,11,-1,"dark_oak_stairs",S,"top")
    pennant(h,0,18,4)
    return h


def tower(h, x, z, levels):
    """Octagonal corner stair towers. Openings meet both wall walks at y=7."""
    inner = 1 if x<0 else -1
    front = z<16
    toward = 1 if front else -1
    top=6*levels
    disk=footprint(4)
    for u,v in disk:
        outside=any((u+dx,v+dz) not in disk for dx,dz in STEP.values())
        if outside:
            for y in range(1,top+1):
                trim = y%6==0 or abs(u)==abs(v)
                color = DRESS if trim else RUBBLE if y<3 else STONE
                if y==top and (u+v)%2:color=CROWN
                h.at(x+u,y,z+v,color)
        else:
            for y in range(6,top+1,6):
                h.at(x+u,y,z+v,WOOD)
    # The outer gallery has alternating stone and timber corbels.
    for u,v in footprint(5)-disk:
        if abs(x+u)>16 or z+v>32:continue
        h.at(x+u,top,z+v,"dark_oak_planks")
        if (u+v)%2==0:
            face=(E if u<0 else W) if abs(u)>abs(v) else (S if v<0 else N)
            h.stair(x+u,top-1,z+v,"dark_oak_stairs",face,"top")
    for foot in range(0,top,6):
        for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
            if foot==6 and ((a==inner and b==0) or (a==0 and b==toward)):
                continue
            if foot==0 and b==toward:continue
            for dy in (2,3,4):
                h.pane(x+4*a,foot+dy,z+4*b,"side" if a else "front",GLASS)
            if a==-inner or b==-toward:
                h.slab(x+5*a,foot+1,z+5*b,"stone_brick_slab","top")
                h.slab(x+5*a,foot+5,z+5*b,"stone_brick_slab")
        h.lamp(x+inner,foot+1,z-toward)
        h.at(x+2*inner,foot+1,z+toward,"barrel",open=False,facing=N)
    h.door(x,1,z+4*toward,"dark_oak",S if front else N)
    h.door(x+2*(-inner),7,z+4*toward,"dark_oak",S if front else N)
    h.door(x+4*inner,7,z if front else z+2,"dark_oak",E if x<0 else W)
    # Cut the corner beside the longitudinal walkway's door.
    h.box(x-inner*2,7,z+3*toward,x-inner*2,8,z+3*toward,None)
    h.box(x+3*inner,7,z if front else z+2,x+3*inner,8,z if front else z+2,None)
    # The climbing face stands against a solid quoin on every level.
    h.box(x+inner,1,z-3*toward,x+inner,top-1,z-3*toward,None)
    for y in range(1,top-1):
        h.at(x+inner,y,z-3*toward,"ladder",facing=S if front else N,waterlogged=False)
    if levels>2:
        arms(h,x,top-2,z-5*toward)
        # Leave stone backing behind the high pennant.
        h.box(x-1,top-6,z-4*toward,x+1,top-1,z-4*toward,STONE)
    # Narrow timbered belfry and an oversized slate hood.
    for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
        for t in range(-2,3):
            u,v=x+4*a+t*abs(b),z+4*b+t*abs(a)
            if t%2==0:
                h.post(u,v,top+1,top+4)
            else:
                h.at(u,top+1,v,LIME)
                h.pane(u,top+2,v,"side" if a else "front",GLASS)
                h.pane(u,top+3,v,"side" if a else "front",GLASS)
                h.at(u,top+4,v,LIME)
        for t in (-3,3):
            if a:
                h.post(x+3*a,z+t,top+1,top+4)
    h.floor(x-2,x+2,z-2,z+2,WOOD,y=top+4)
    h.lamp(x,top+3,z,True)
    y=cone(h,x,z,top+5,5)
    if levels>2:
        pennant(h,x,y,z,inner,True)
    else:
        h.fence(x,y+1,z)
        h.at(x,y+2,z,"cut_copper")


def great_hall(h):
    h.walls(-6,6,16,30,1,24,STONE)
    for y in (6,12,18,24):
        h.floor(-6,6,16,30,WOOD,y=y)
        h.walls(-6,6,16,30,y,y,DRESS)
    for x in (-6,6):
        for z in (16,30):
            h.box(x,1,z,x,24,z,DRESS)
    for side in (-1,1):
        for x in (2*side,4*side):
            for y in (2,8,14,20):
                for z in (16,30):
                    if z==30 and y==8:continue
                    h.win(x,y,z,height=3,out=-1 if z==16 else 1,glass=GLASS)
        for z in (18,21,24,27):
            for y in (2,8,14,20):
                h.win(6*side,y,z,height=3,side="side",out=side,glass=GLASS)
        h.box(5*side,1,15,5*side,18,15,CROWN)
        h.box(5*side,1,14,5*side,6,14,DRESS)
        h.stair(5*side,7,14,"stone_brick_stairs",S)
        for y in (6,12,18,24):
            for x in (1,3):
                h.stair(side*x,y-1,15,"dark_oak_stairs",S,"top")
                h.log(side*x,y,15,BEAM,'z')
    # Covered balcony over the keep entrance.
    h.floor(-3,3,13,15,WOOD,y=6)
    for x in (-3,3):
        h.post(x,13,1,6)
        h.at(x,1,13,DRESS)
        h.stair(2*(1 if x>0 else -1),5,13,"dark_oak_stairs",E if x>0 else W,"top")
        h.lamp(x,5,14,True)
    h.rail([(x,7,13) for x in range(-3,4)]+[(x,7,z) for x in (-3,3) for z in (14,15)])
    h.door(0,1,16,"dark_oak")
    h.door(0,7,16,"dark_oak")
    for sign in (-1,1):
        h.box(sign*6,7,29,sign*6,9,29,None)
    arms(h,0,17,15)
    for y in (20,21,22):
        h.pane(0,y,16,"front",GLASS)
    # Stacked open stairs and landings. The four chambers have distinct uses.
    for floor in (0,6,12):
        for i in range(6):
            h.stair(-5,floor+i+1,20+i,"spruce_stairs",S)
            h.box(-5,floor+i+2,20+i,-5,floor+i+4,20+i,None)
        h.rail([(-4,floor+7,z) for z in range(23,26)])
    for side in (-1,1):
        for z in (19,23,27):
            h.post(4*side,z,1,23)
        h.box(2*side,1,20,2*side,1,25,"dark_oak_planks")
        for z in (20,22,24):
            h.stair(3*side,1,z,"spruce_stairs",E if side>0 else W)
        for z in (20,25):
            h.lamp(2*side,2,z)
        h.box(2*side,7,20,2*side,9,25,"bookshelf")
        h.bench(side*2,7,27)
        for z in (19,24):
            h.bench(2*side,13,z)
            h.lamp(side*2,16,z,True)
            h.log(side*2,17,z,BEAM,'x')
        for z in (21,25):
            h.at(2*side,19,z,"barrel",facing=N,open=False)
            h.chest(3*side,19,z)
        for y in (7,13,19):
            h.lamp(3*side,y,28)
    h.box(-1,1,28,1,1,28,"dark_oak_planks")
    h.box(0,2,28,0,4,28,RED)
    h.at(0,3,28,GOLD)
    h.at(0,7,22,"lectern",facing=N,has_book=False,powered=False)
    h.at(0,13,28,"cartography_table")
    h.at(0,19,21,"smithing_table")
    h.at(0,19,25,"anvil",facing=N)
    for x in range(-6,7):
        h.log(x,24,15,BEAM,'x')
        if x%2==0:
            h.stair(x,23,15,"dark_oak_stairs",S,"top")
    h.eaves(-6,6,16,30,25,'z',"brick",LIME,SLATE,steep=True)
    for z in (15,31):
        for x in (-2,0,2):
            h.post(x,z,25,29 if x else 32)
        for x in (-1,1):
            for y in (26,27,28):
                h.pane(x,y,z+1 if z==15 else z-1,"front",GLASS)
        for x in range(-3,4):
            h.log(x,25,z,BEAM,"x")
    # Two tall flues and a copper lantern on the ridge.
    for x,z in ((-3,26),(4,20)):
        h.box(x,25,z,x,35,z,"bricks")
        h.at(x,36,z,DRESS)
    h.box(-1,32,21,1,34,23,WOOD)
    for x in (-1,1):
        for z in (21,23):
            h.post(x,z,34,37)
    h.lamp(0,35,22)
    tip=cone(h,0,22,38,2)
    pennant(h,0,tip,22,1,True)


def castle():
    h=Home("castle",31,32,["ANY"],[40],["city"])
    h.id="v07_10_castle"
    h.spawn=None
    h.floor(-15,15,0,31,RUBBLE)
    h.box(-2,0,0,2,0,15,DRESS)
    h.box(-12,0,10,12,0,12,DRESS)
    # The inner curtain carries a continuous six-block-high walk.
    for side in (-1,1):
        a,b=sorted((side*12,side*15))
        h.floor(a,b,8,23,WOOD,y=6)
        h.box(side*15,1,8,side*15,7,23,STONE)
        h.rail([(side*12,7,z) for z in range(9,23)])
        for z in range(9,23):
            if z%2==0:
                h.at(side*15,8,z,STONE)
                h.slab(side*15,9,z,"stone_brick_slab")
            if z%3==0:
                h.stair(side*16,6,z,"stone_brick_stairs",W if side>0 else E,"top")
                h.post(side*12,z,1,5)
                h.log(side*13,5,z,BEAM,"x")
                h.log(side*14,5,z,BEAM,"x")
        h.at(side*13,1,16,"barrel",open=False,facing=N)
        h.chest(side*13,1,17)
    h.box(-7,1,31,7,7,31,STONE)
    h.floor(-7,7,28,30,WOOD,y=6)
    h.rail([(x,7,28) for x in range(-6,7)])
    for x in range(-6,7,2):h.at(x,8,31,DRESS)
    for x,z,n in ((-11,4,2),(11,4,3),(-11,27,4),(11,27,2)):
        tower(h,x,z,n)
    # Main entrance and wall walk from the courtyard.
    h.floor(-7,7,1,6,WOOD,y=6)
    for sign in (-1,1):
        a,b=sorted((sign*3,sign*6))
        h.box(a,1,1,b,5,1,STONE)
        h.box(sign*3,1,0,sign*3,5,5,DRESS)
        h.box(sign*4,1,0,sign*4,5,0,STONE)
        h.stair(sign*2,5,0,"stone_brick_stairs",E if sign>0 else W,"top")
        h.stair(sign*2,5,5,"stone_brick_stairs",E if sign>0 else W,"top")
        h.post(4*sign,-1,1,6)
        h.lamp(4*sign,5,-2,True)
        h.log(4*sign,6,-2,BEAM,'z')
        for i in range(6):
            h.stair(5*sign,i+1,8-i,"spruce_stairs",N)
            h.box(5*sign,i+2,8-i,5*sign,i+4,8-i,None)
            h.log(5*sign,i,8-i,BEAM,'x')
    h.walls(-6,6,1,6,7,10,LIME,BEAM)
    for side in (-1,1):
        h.box(side*6,7,4,side*6,9,4,None)
        h.box(5*side,7,6,5*side,9,6,None)
        for x in (2,4):
            for z in (1,6):
                h.win(side*x,8,z,height=2,out=-1 if z==1 else 1,glass=GLASS)
        for x in (1,3,5):
            h.post(x*side,0,7,10)
    h.floor(-6,6,1,6,WOOD,y=10)
    h.eaves(-6,6,1,6,11,"x",SLATE,WOOD,"dark_oak",steep=True)
    arms(h,0,10,-1)
    h.log(0,10,0,BEAM,"z")
    for x in range(-6,7):
        h.log(x,6,0,BEAM,"x")
        if abs(x)<=2:h.stair(x,5,1,"dark_oak_stairs",S,"top")
    h.bench(0,7,4)
    h.lamp(0,9,4,True)
    great_hall(h)
    # Courtyard well, planted borders, stables and workshop.
    for x in range(-9,-5):
        h.box(x,0,12,x,0,14,STONE)
    h.walls(-9,-6,12,14,1,1,STONE)
    h.box(-8,1,13,-7,1,13,"water",level=0)
    for x in (-9,-6):
        h.post(x,13,2,4)
        h.log(x,5,13,BEAM,'x')
    h.eaves(-9,-6,12,14,5,"x","spruce",WOOD,"dark_oak")
    h.log(-8,5,13,BEAM,"x")
    h.lamp(-8,4,13,True)
    h.box(8,1,14,10,1,14,"hay_block",axis="y")
    h.at(9,1,18,"crafting_table")
    h.at(10,1,18,"grindstone",facing=N,face="floor")
    for sign in (-1,1):
        for z in (16,20,24):
            for x in (8,9,10):
                h.at(x*sign,1,z,"flowering_azalea_leaves",persistent=True,distance=1,waterlogged=False)
        h.lamp(6*sign,1,12)
    return h


def castle_paths(h):
    def clear(x,y,z):
        n = h.state(x,y,z)
        return n in ("air","ladder") or n.endswith("_door")

    def walkable(x,y,z):
        block = h.state(x,y-1,z)
        floor = block in (STONE,DRESS,RUBBLE,WOOD,BEAM,"andesite","dark_oak_planks","spruce_stairs")
        return (floor or h.state(x,y,z)=="ladder" or block=="ladder") and clear(x,y,z) and clear(x,y+1,z)

    def uphill(x,y,z,dx,dz):
        b,s=h.b.get((x,y-1,z),("air",{}))
        return b.endswith("_stairs") and s["half"]=="bottom" and STEP[s["facing"]]==(dx,dz)
    todo,seen=[(0,1,0)],set()
    while todo:
        pos=todo.pop()
        x,y,z=pos
        if pos in seen or not walkable(x,y,z):continue
        seen.add(pos)
        if h.state(x,y,z)=="ladder":todo.append((x,y+1,z))
        if h.state(x,y-1,z)=="ladder":todo.append((x,y-1,z))
        for dx,dz in STEP.values():
            a,b=x+dx,z+dz
            todo.append((a,y,b))
            if uphill(a,y+1,b,dx,dz) and clear(x,y+2,z):todo.append((a,y+1,b))
            if uphill(x,y,z,-dx,-dz) and clear(a,y+1,b):todo.append((a,y-1,b))
    return seen


DESIGNS=(castle,gate,bastion,rampart)


def validate(h):
    # The outer fixtures share exact door coordinates with the original ring.
    keep=h.roles==[40]
    if not keep:
        check_fixture(h)
    assert h.spawn is None
    if h.roles==[36]:
        assert all(h.state(u,v,1)=="air" for u in range(-5,6) for v in (7,8))
    # Check that every flag, bay, canopy and turret is rooted in the ground.
    remaining=set(h.b)
    pending=[p for p in remaining if p[1]<=0]
    while pending:
        p=pending.pop()
        if p not in remaining:continue
        remaining.remove(p)
        x,y,z=p
        pending.extend((x+dx,y,z+dz) for dx,dz in STEP.values())
        pending.extend(((x,y+1,z),(x,y-1,z)))
    assert not remaining, (h.id,remaining)
    if keep:
        paths=castle_paths(h)
        assert all((0,1,z) in paths for z in range(17))
        assert all((0,y,18) in paths for y in (1,7,13,19))
        for x,z,y in ((-11,4,7),(11,4,13),(-11,27,19),(11,27,7)):
            assert (x,y,z) in paths
    for (x,y,z),(b,state) in h.b.items():
        assert abs(x)<=h.w//2+(2 if keep else 0) and -3<=z<=h.d+1 and -3<=y<=48
        if b=="ladder":
            dx,dz=STEP[state["facing"]]
            assert h.state(x-dx,y,z-dz) in (DRESS,STONE,RUBBLE)
        if b=="lantern":
            assert h.state(x,y+(1 if state.get("hanging")=="true" else -1),z)!="air"
        if keep:
            if b.endswith("_door") and state["half"]=="lower":
                assert (x,y,z) in paths and h.state(x,y-1,z)!="air"
            if b in ("barrel","chest","smithing_table","anvil","cartography_table",
                     "lectern","crafting_table","grindstone"):
                assert any((x+dx,y,z+dz) in paths for dx,dz in STEP.values()), (x,y,z,b)
            if b=="chest":assert h.state(x,y+1,z)=="air"


def export(h):
    data=h.data()
    data["source"]="original castle and ramparts, Terra Settlements 0.11"
    return data


if __name__=="__main__":
    for design in DESIGNS:
        h=design()
        validate(h)
        target=ASSETS/(h.id+".json")
        target.write_text(json.dumps(export(h),separators=(",",":"))+"\n")
        print(h.id,h.w,h.d,h.data()["height"],len(h.b))
