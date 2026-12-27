"""Terra Settlements 0.8. Original, lot-sized buildings in local (x, y, z).

North is the road. Keep the 0.7 catalogue prefix for the Java selector, grading,
mirrors and saved starts. Rebuild with python3 tools/architecture_v08/homes.py.
"""
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/terra_settlements/blueprints"
sys.path.insert(0, str(TOOLS / "architecture_v07/alpine"))
from base_blueprints import House, N, E, S, W

ALPS = ["ALPINE", "TAIGA", "SNOW", "VALLEY"]
SEA = ["COAST", "ATLANTIC", "HIGHLAND", "MARSH"]
TOWN = ["VALLEY", "BIRCH", "CHERRY", "DARKWOOD", "ALPINE", "TAIGA", "COAST"]
ALL = ["hamlet", "village", "town", "city", "edge"]
BEAM, PINE = "stripped_dark_oak_log", "stripped_spruce_log"
PLASTER, WOOD, STONE = "calcite", "spruce_planks", "stone_bricks"
SLATE, TILE = "deepslate_tile", "brick"
BLOCK = {SLATE: "deepslate_tiles", TILE: "bricks", "dark_oak": "dark_oak_planks",
         "spruce": WOOD, "stone_brick": STONE, "birch": "birch_planks"}
STEP = {N: (0, -1), S: (0, 1), E: (1, 0), W: (-1, 0)}
PREFIX = "v07_08_"


class Home(House):
    def __init__(self, name, w, d, regions, roles, contexts=ALL):
        super().__init__(PREFIX + name, w, d, regions, roles)
        self.contexts = contexts

    def state(self, x, y, z):
        return self.b.get((x, y, z), ("air", {}))[0]

    def base(self, left, right, front, back, wall, h=3, corners=None):
        self.floor(left, right, front, back)
        self.walls(left, right, front, back, 0, 0, "andesite")
        self.walls(left, right, front, back, 1, h, wall)
        if corners:
            for x in (left,right):
                for z in (front,back):
                    if corners.endswith("_log"):
                        self.post(x,z,1,h,corners)
                    else:
                        self.box(x,1,z,x,h,z,corners)
        # Splash zone follows the shaded rear corner, not random spots.
        for x in range(left, min(left+3, right)):
            self.at(x, 0, back, "mossy_cobblestone")
        for z in range(back-2, back):
            self.at(left, 0, z, "tuff")

    def frame(self, left, right, front, back, fill, y=4, beam=BEAM):
        self.floor(left, right, front, back, y=y)
        self.walls(left, right, front, back, y+1, y+3, fill, beam)
        for h in (y, y+4):
            for x in range(left, right+1):
                for z in (front, back):
                    self.log(x, h, z, beam, 'x')
            for z in range(front+1, back):
                for x in (left, right):
                    self.log(x, h, z, beam, 'z')

    def post(self, x, z, y0, y1, timber=BEAM):
        self.box(x, y0, z, x, y1, z, timber, axis="y")

    def window(self, x, y, z, width=1, height=2, face=N, shutters=None,
               sill="spruce", blooms=False, glass="light_blue_stained_glass_pane"):
        """Pane in wall, open shutters flush with wall, planted outer sill."""
        dx, dz = STEP[face]
        for k in range(width):
            u, v = x + k*abs(dz), z + k*abs(dx)
            for h in range(y, y+height):
                self.pane(u, h, v, "front" if dz else "side", glass)
            a, b = u+dx, v+dz
            if sill:
                self.slab(a, y-1, b, sill+"_slab", "top")
            if blooms:
                self.pot(a, y, b, ["poppy", "fern", "dandelion"][k % 3])
        if shutters:
            for k in (-1, width):
                for h in range(y, y+height):
                    self.trap(x+dx+k*abs(dz), h, z+dz+k*abs(dx), shutters, face)

    def eaves(self, left, right, front, back, y, ridge, roof=SLATE,
              fill=PLASTER, trim="dark_oak", side=1, lip=1, steep=False):
        """Gabled tile roof. ridge='x' presents the long eave to the street.
        The rising stair courses meet full backing at each gable."""
        cross = ridge == 'x'
        lo, hi, start, end = ((front, back, left, right) if cross
                              else (left, right, front, back))
        for i in range(lo-side, hi+side+1):
            run = min(i-lo+side, hi+side-i)
            h = y + run + (max(0, run-1)//2 if steep else 0)
            face = (S if cross else E) if 2*i < lo+hi else (N if cross else W)
            for j in range(start-lip, end+lip+1):
                x, z = (j, i) if cross else (i, j)
                material = trim if j < start or j > end else roof
                if lo <= i <= hi and j in (start, end):
                    self.box(x, y, z, x, h-1, z, fill)
                if run and (start <= j <= end or (steep and run >= 3 and run % 2)):
                    # Back the tile, including the extra riser in steep pitches.
                    if start <= j <= end and steep and run >= 3 and run % 2:
                        self.at(x, h-2, z, BLOCK[material])
                    self.at(x, h-1, z, BLOCK[material])
                if 2*i == lo+hi:
                    self.slab(x, h, z, material+"_slab")
                else:
                    self.stair(x, h, z, material+"_stairs", face)

    def chalet_roof(self, left, right, front, back, eave, over, roof):
        # Alternating full and half courses. Fill underneath the sloped
        # soffit as well, so the top slab rows never leave a slit outdoors.
        for x in range(left-over, right+over+1):
            run = min(x-left+over, right+over-x)
            h = eave + run//2
            for z in range(front-2, back+2):
                rim = z in (front-2, back+1)
                mat = "spruce" if rim else roof
                if left <= x <= right and z in (front, back):
                    self.box(x, eave, z, x, h-1, z, WOOD)
                if run % 2:
                    self.at(x, h, z, BLOCK[mat])
                else:
                    self.slab(x, h, z, mat+"_slab")
                    if run and self.state(x, h-1, z) == "air":
                        self.slab(x, h-1, z, "dark_oak_slab", "top")
        for x in (left, right, (left+right)//2):
            h = eave + (min(x-left, right-x)+over)//2
            if (min(x-left, right-x)+over) % 2:
                h += 1
            self.log(x, h-1, front-1, BEAM, "z")
            self.stair(x, h-2, front-1, "spruce_stairs", S, "top")

    def flue(self, x, z, bottom=1, brick="bricks"):
        peak = max(y for a,y,b in self.b if abs(x-a)+abs(z-b) <= 1)
        self.box(x, bottom, z, x, peak+1, z, brick)
        self.at(x, peak+2, z, "stone_bricks")
        self.at(x, peak+3, z, "brick_wall" if brick=="bricks" else "stone_brick_wall",
                north="none", east="none", south="none", west="none",
                up=True, waterlogged=False)

    def rail(self, points, wood="dark_oak"):
        pts = set(points)
        for x, y, z in sorted(pts):
            connections = [k for k,(dx,dz) in STEP.items() if (x+dx,y,z+dz) in pts]
            self.fence(x, y, z, wood, *connections)

    def stairs(self, x, z=2, y=0):
        if y:
            # Open stringer above another flight. A solid wedge here would
            # obstruct the lower stairs even if the landing is clear.
            for i in range(4):
                self.stair(x,y+i+1,z+i,"spruce_stairs",S)
                self.box(x,y+i+2,z+i,x,y+i+4,z+i,None)
        else:
            self.stairrun(x, z, y)
        self.at(x, y+4, z+4, WOOD)
        # Guard the side of the upper opening, leave a full-block landing.
        self.rail([(x+(1 if x < 0 else -1), y+5, z+i) for i in range(1,4)])

    def bench(self, x, y, z):
        self.stair(x-1, y, z, "spruce_stairs", W)
        self.fence(x, y, z)
        self.at(x, y+1, z, "spruce_pressure_plate", powered=False)
        self.stair(x+1, y, z, "spruce_stairs", E)

    def hearth(self, x, z, oven="furnace"):
        self.flue(x, z)
        self.at(x, 1, z, oven, facing=N, lit=False)
        self.at(x+1, 1, z, "crafting_table")
        self.chest(x+2, 1, z)
        self.lamp(x+1, 2, z)

    def sleeping(self, x, z, y=5, color="red"):
        self.bed(x, y, z-1, color, S)
        self.at(x+1, y, z, "bookshelf")
        self.lamp(x+1, y+1, z)

    def entrance(self, door="spruce", lamp=-1):
        self.door(0, 1, 0, door)
        self.log(0, 3, 0, BEAM, 'x')
        self.slab(lamp, 3, -1, "dark_oak_slab")
        self.lamp(lamp, 2, -1, True)

    def data(self):
        palette, indices, blocks = [], {}, []
        for pos, (block, props) in sorted(self.b.items(), key=lambda p:(p[0][1], p[0][2], p[0][0])):
            key = block, tuple(sorted(props.items()))
            if key not in indices:
                indices[key] = len(palette)
                state = {"Name": "minecraft:"+block}
                if props:
                    state["Properties"] = props
                palette.append(state)
            blocks.extend((*pos, indices[key]))
        return dict(id=self.id, source="original regional homes, Terra Settlements 0.8",
                    roles=self.roles, families=self.families, contexts=self.contexts,
                    w=self.w, d=self.d, height=max(y for _,y,_ in self.b),
                    spawn=self.spawn, floor_mask=[list(pos) for pos in sorted(self.mask)], palette=palette,
                    blocks=blocks)


def gallery(h, left, right, door, boxes, y=4):
    # The rail is two blocks out, leaving a continuous walk behind the flowers.
    h.floor(left, right, -2, -1, y=y)
    for x in (left, right, door):
        for z in (-1,-2):
            h.log(x, y, z, BEAM, 'z')
        h.stair(x, y-1, -1, "dark_oak_stairs", S, "top")
    h.rail([(x,y+1,-2) for x in range(left,right+1)] +
           [(x,y+1,-1) for x in (left,right)])
    h.door(door, y+1, 0, "spruce")
    for x in boxes:
        h.at(x, y+1, -2, WOOD)
        h.trap(x, y+1, -3, "spruce")
        h.pot(x, y+2, -2, "poppy" if x%3 else "fern")


def brienz():
    h = Home("brienz_flower_gallery", 11, 13, ALPS, [29,13])
    h.base(-5,5,0,9,PLASTER, corners="stone_bricks")
    h.frame(-5,5,0,9,WOOD,beam=PINE)
    h.chalet_roof(-5,5,0,9,9,2,SLATE)
    # Distinct narrower service bay projecting into the orchard.
    h.base(-4,1,9,12,"andesite")
    h.eaves(-4,1,9,12,4,'z',"dark_oak",WOOD,lip=0)
    h.door(-1,1,9)
    h.window(-3,2,12,2,1,S,"spruce")
    for x in (-4,2):
        h.window(x,2,0,3,1,shutters="warped",sill="stone_brick")
        h.window(x,6,0,3,2,sill=None)
    for x in (-5,5):
        face = W if x < 0 else E
        for z in (2,6):
            h.window(x,2,z,2,1,face,"spruce","stone_brick")
            h.window(x,6,z,2,2,face,"warped","spruce",True)
    h.window(-3,6,9,2,2,S,sill=None)
    h.window(2,6,9,2,2,S,"spruce")
    h.window(-1,9,0,3,1,sill="dark_oak")
    h.window(-1,9,9,3,1,S)
    gallery(h,-5,5,0,(-4,-3,-1,1,3,4))
    h.entrance("dark_oak")
    h.stairs(-4)
    h.bench(2,1,3)
    h.hearth(1,8)
    h.sleeping(-2,8)
    h.sleeping(3,8,color="white")
    h.bench(1,5,3)
    h.at(-3,1,11,"barrel",facing=N,open=False)
    h.at(-2,1,11,"composter",level=0)
    return h


def matten():
    h = Home("matten_carved_chalet",9,11,ALPS,[29])
    # Recess the workshop under a jettied left bay. The two front walls
    # differ by two blocks. Only the upper rooms span the whole width.
    h.base(-1,4,0,9,"white_terracotta")
    h.base(-4,-1,2,9,PLASTER)
    h.box(-1,1,3,-1,2,5,None)
    h.floor(-4,-2,0,1,"stone_bricks")
    for x in (-4,-2):
        h.post(x,0,1,3,PINE)
        h.stair(x+1,3,0,"spruce_stairs",W,"top")
    h.at(-4,1,1,"barrel",facing=N,open=False)
    h.window(-2,2,2,1,1,sill=None)
    h.door(-3,1,2)
    h.frame(-4,4,0,9,WOOD)
    h.chalet_roof(-4,4,0,9,9,2,"dark_oak")
    h.window(2,2,0,2,1,shutters="spruce",sill="stone_brick",blooms=True)
    h.window(-3,6,0,2,2,sill=None)
    h.window(1,6,0,3,2,shutters="mangrove",blooms=True)
    h.window(-1,9,0,2,1,sill="dark_oak")
    for x,face in ((4,E),(-4,W)):
        for y in (2,6):
            h.window(x,y,4,2,1 if y==2 else 2,face,"spruce" if y==2 else "mangrove")
        h.window(x,6,7,1,1,face)
    for x in (-3,1):
        h.window(x,6,9,2,1,S,"spruce")
    h.window(-3,2,9,2,1,S)
    h.window(2,2,9,1,1,S,"spruce","stone_brick",True)
    gallery(h,-4,0,-1,(-3,-2))
    h.entrance(lamp=1)
    h.stairs(3)
    h.hearth(-1,8)
    h.bench(0,1,5)
    h.sleeping(-3,8,color="blue")
    h.bench(-1,5,3)
    h.at(2,5,8,"bookshelf")
    return h


def reine():
    h = Home("reine_net_loft",9,11,SEA,[29,20])
    # Red boarded gable with a pale bargeboard. The tarred side roof
    # falls away from the living room to a lower outdoor workbench.
    h.base(-4,2,0,9,"mangrove_planks",4,"stripped_birch_log")
    h.eaves(-4,2,0,9,5,'z',SLATE,"mangrove_planks","birch")
    h.floor(3,5,1,9)
    for x in range(3,7):
        y = 5-(x-3)//2
        for z in range(0,11):
            if x%2:
                h.at(x,y,z,"deepslate_tiles")
            else:
                h.slab(x,y,z,"deepslate_tile_slab")
    for z in (1,5,9):
        h.post(5,z,1,3,PINE)
        h.log(4,4,z,PINE,"x")
    h.door(2,1,4,"spruce",E)
    h.at(3,1,2,"barrel",facing=E,open=False)
    h.at(4,1,2,"barrel",facing=N,open=False)
    h.lamp(4,2,2)
    for z in (6,7,8):
        h.fence(5,1,z,"spruce",N,S)
        if z!=7:
            h.trap(5,2,z,"spruce",E)
    h.at(3,1,8,"cauldron")
    h.window(-3,2,0,2,2,shutters="birch",sill="birch")
    h.window(-1,6,0,1,1,sill="birch")
    h.window(-2,2,9,2,2,S,"birch","birch")
    for z in (2,6):
        h.window(-4,2,z,2,2,W,"birch","birch")
    h.window(2,2,6,2,1,E)
    h.entrance("birch",1)
    # Entry canopy and mooring posts stop short of the central road.
    for x in (-1,0,1):
        h.stair(x,4,-1,"deepslate_tile_stairs",S)
    h.floor(-4,-2,-2,-1)
    h.post(-4,-2,-1,0)
    h.at(-4,1,-2,"barrel",facing=N,open=False)
    h.hearth(-3,8,"smoker")
    h.sleeping(-3,6,1,"blue")
    h.bench(-2,1,2)
    # A short loft for dry goods above the porch. Walk up from the rear.
    h.floor(-3,1,0,4,y=4)
    for i in range(4):
        h.stair(0,i+1,7-i,"spruce_stairs",N)
        h.box(0,1,7-i,0,i,7-i,WOOD)
    h.at(-2,5,1,"barrel",facing=S,open=False)
    h.rail([(-2,5,4),(-1,5,4)])
    return h


def mousehole():
    h = Home("mousehole_sailmaker",11,13,SEA,[29,13,26])
    # Limewashed cross-wing, slate ridge parallel to the street.
    h.base(-5,5,0,6,"andesite")
    h.frame(-5,5,0,6,PLASTER,beam="stripped_birch_log")
    h.eaves(-5,5,0,6,8,'x',SLATE,PLASTER,SLATE)
    h.base(0,5,6,11,"cobblestone")
    h.eaves(0,5,6,11,4,'z',SLATE,PLASTER,SLATE,lip=0)
    h.door(2,1,6)
    h.window(2,2,11,2,1,S,"spruce")
    h.window(5,2,8,2,1,E)
    for x in (-4,-2,2,4):
        h.window(x,6,0,1,2,shutters="warped",sill="birch",blooms=x in (-4,2))
    h.window(-4,2,0,3,2,shutters="birch",sill="stone_brick")
    h.window(2,2,0,2,1,shutters="warped",sill="stone_brick")
    # Slate porch with a pale triangular head, set off the longer ridge.
    for x in (-1,0,1):
        h.at(x,4,-1,PLASTER)
    h.eaves(-1,1,-1,-1,4,'z',SLATE,PLASTER,SLATE,lip=1)
    h.entrance("warped")
    street_dormer(h,-3,9,PLASTER,SLATE)
    h.window(-5,2,2,2,1,W)
    for x,face in ((-5,W),(5,E)):
        h.window(x,6,2,2,2,face,"warped","birch")
        h.window(x,9,3,1,1,face,sill="birch")
    h.window(-2,6,6,2,2,S,"warped")
    for x in range(4):
        h.stair(x,1+x,4,"spruce_stairs",E)
        h.box(x,1,4,x,x,4,WOOD)
        h.box(x,2+x,4,x,4+x,4,None)
    h.rail([(x,5,3) for x in range(3)])
    h.hearth(-4,5)
    h.at(-4,1,1,"loom",facing=S)
    h.at(-3,1,1,"white_wool")
    h.at(4,1,10,"barrel",facing=N,open=False)
    h.at(3,1,10,"loom",facing=N)
    h.sleeping(-2,5,color="blue")
    h.bench(1,5,2)
    return h


def skye():
    h = Home("skye_hearth_croft",9,12,["HIGHLAND","ATLANTIC","COAST"],[29])
    h.base(-5,5,0,6,PLASTER)
    h.eaves(-5,5,0,6,4,'x',SLATE,PLASTER,"stone_brick")
    # Stone byre returns at the left. Short roof, independent entrance.
    h.base(-5,-1,6,11,"cobblestone")
    h.eaves(-5,-1,6,11,4,'z',"spruce","andesite","dark_oak",lip=0)
    h.door(-3,1,6)
    h.door(-1,1,9,"spruce",E)
    h.window(-5,2,8,1,1,W)
    h.window(-3,2,11,1,1,S)
    h.at(-4,1,10,"hay_block",axis="y")
    h.at(-3,1,10,"barrel",facing=N,open=False)
    for x in (-4,-2,2,4):
        h.window(x,2,0,1,2,sill="stone_brick",blooms=x in (-4,2))
    h.window(1,2,6,2,1,S,"spruce","stone_brick")
    for x,face in ((5,E),(-5,W)):
        h.window(x,2,1,1,1,face)
        h.window(x,2,5,1,1,face)
        h.flue(x,3,brick="stone_bricks")
    h.at(-4,1,3,"furnace",facing=E,lit=False)
    h.at(-4,1,2,"crafting_table")
    h.chest(-4,1,4,E)
    h.entrance("warped")
    h.sleeping(2,5,1,"white")
    h.bench(-1,1,3)
    # Dry-stone front wall and two planted caps, set back from the road.
    for x in (-5,-4,-3,3,4,5):
        h.at(x,0,-2,"andesite")
        h.at(x,1,-2,"mossy_cobblestone" if abs(x)==5 else "cobblestone")
        h.mask.add((x,-2))
        if abs(x)==3:
            h.pot(x,2,-2,"fern")
        else:
            h.slab(x,2,-2,"stone_brick_slab")
    return h


def lofoten():
    h = Home("lofoten_cod_store",9,13,SEA,[20,14])
    h.base(-3,3,0,11,"yellow_terracotta",corners=PINE)
    h.frame(-3,3,0,11,"mangrove_planks",beam=PINE)
    h.eaves(-3,3,0,11,8,'z',SLATE,"mangrove_planks","birch")
    h.window(-2,2,0,1,1,sill="birch")
    h.window(2,2,0,1,1,sill="birch")
    h.window(-2,6,0,1,2,sill="birch")
    h.window(2,6,0,1,2,sill="birch")
    h.window(0,9,0,1,1,shutters="birch",sill="birch")
    gallery(h,-2,2,0,())
    h.entrance()
    # Open loading gallery and a projecting hoist.
    for z in range(-3,1):
        h.log(0,8,z,BEAM,"z")
    h.at(0,7,-3,"iron_chain",axis="y",waterlogged=False)
    h.lamp(0,6,-3,True)
    h.floor(4,5,0,10)
    for x in (4,5,6):
        for z in range(12):
            h.stair(x,8-(x-3),z,"deepslate_tile_stairs",W)
            h.at(x,7-(x-3),z,"deepslate_tiles")
    for z in (0,5,10):
        h.post(5,z,1,4)
        h.log(5,5,z,PINE,"x")
    h.door(3,1,5,"spruce",E)
    for x,z in [(4,1),(4,2),(4,9)]:
        h.at(x,1,z,"barrel",facing=N,open=False)
    h.lamp(4,2,1)
    for z in (2,6,9):
        h.window(-3,2,z,1,1,W,"birch")
        h.window(-3,6,z,1,1,W,"birch")
    h.window(-1,6,11,2,2,S,"birch")
    h.window(-1,2,11,2,1,S)
    h.stairs(-2)
    h.hearth(0,10,"smoker")
    h.sleeping(-2,10,color="white")
    h.bench(1,5,7)
    h.at(2,1,2,"barrel",facing=N,open=False)
    return h


def awning(h, left, right, y, z, dye):
    """Two courses of stripes and wooden arms above the shop counter."""
    for x in range(left,right+1):
        col = (dye if (x-left)%2==0 else "white")+"_wool"
        h.at(x,y,z,col)
        h.at(x,y-1,z-1,col)
        h.trap(x,y-1,z,"spruce",N,half="top",open=False)
    for x in (left,right):
        h.stair(x,y-2,z,"dark_oak_stairs",S,"top")


def colmar():
    h = Home("colmar_silk_and_spice",11,14,TOWN,[13,14,26],["town","city"])
    # The left shop has an extra storey. A shared party wall opens into a
    # rear workroom. One stair serves both upper rooms on the common landing.
    h.base(-5,5,0,11,"white_terracotta",corners=PINE)
    h.box(0,1,2,0,3,7,"terracotta")
    h.box(0,1,3,0,2,3,None)
    h.spawn=[-1,1,1]
    h.frame(-5,0,-1,11,PLASTER)
    h.frame(0,5,0,10,"yellow_terracotta",beam=PINE)
    h.box(0,5,6,0,6,7,None)
    h.frame(-5,0,-1,11,"white_terracotta",8)
    h.eaves(-5,0,-1,11,12,"z",TILE,"white_terracotta",steep=True)
    h.eaves(1,5,0,10,8,"z",SLATE,"yellow_terracotta",steep=True)
    h.window(-4,2,0,3,2,sill="dark_oak")
    h.window(2,2,0,3,2,sill="dark_oak")
    awning(h,1,5,4,-1,"red")
    h.entrance("dark_oak")
    for x in (-5,-2,0):
        h.stair(x,3,-1,"dark_oak_stairs",S,"top")
    for y in (6,10):
        for x in (-4,-1):
            h.window(x,y,-1,1,2,shutters="spruce" if y==6 else None,blooms=y==6)
        for x in (-3,-2):
            h.post(x,-1,y-1,y+1,PINE)
        h.window(-4,y,11,2,1,S,"spruce")
        for z in (1,5,8):
            h.window(-5,y,z,2,2,W,"spruce" if y==6 else None)
    h.window(-3,13,-1,2,1,sill="dark_oak")
    h.window(2,6,0,3,2,shutters="dark_oak",blooms=True)
    h.window(3,9,0,1,1,sill="dark_oak")
    h.window(2,6,10,2,1,S)
    h.window(-4,2,11,2,2,S,"spruce","stone_brick")
    h.window(-3,13,11,2,1,S)
    for z in (2,7):
        h.post(5,z+2,5,7,PINE)
        h.window(5,6,z,2,2,E)
        h.window(5,2,z,2,1,E)
    h.stairs(-4,2)
    h.stairs(-4,2,4)
    h.hearth(1,10)
    h.at(3,1,1,"loom",facing=S)
    h.at(4,1,1,"red_wool")
    h.at(-2,1,1,"barrel",facing=S,open=False)
    h.bench(2,5,3)
    h.sleeping(2,9,color="blue")
    h.sleeping(-3,10,9,"red")
    h.bench(-2,5,9)
    h.at(-1,9,1,"bookshelf")
    return h


def rothenburg():
    h = Home("rothenburg_oriel",11,16,TOWN,[13,14],["town","city"])
    # Street gable above a deep plot. Upper room projects into a glazed
    # oriel beside the entrance. The rear wing is a lower kitchen.
    h.base(-4,4,0,9,"white_terracotta",corners=BEAM)
    h.frame(-4,4,-1,9,PLASTER)
    h.eaves(-4,4,-1,9,8,"z",TILE,PLASTER,steep=True)
    h.base(-4,1,9,14,"andesite")
    h.eaves(-4,1,9,14,4,"z",SLATE,PLASTER,lip=0)
    h.door(-1,1,9)
    h.window(-2,2,14,2,1,S)
    h.window(1,2,11,1,1,E)
    h.hearth(-3,13)
    for x in (-4,-1,1,4):
        h.stair(x,3,-1,"dark_oak_stairs",S,"top")
        h.post(x,-1,5,7)
    for x in (-3,2):
        h.window(x,2,0,2,2,sill="stone_brick")
    h.window(-3,6,-1,2,2,shutters="warped",blooms=True)
    h.window(0,6,-1,1,2,sill="dark_oak")
    h.floor(1,4,-2,-2,y=4)
    h.box(1,5,-2,4,7,-2,"yellow_terracotta")
    h.box(2,5,-1,3,7,-1,None)
    h.window(2,6,-2,2,2,sill="spruce",blooms=True)
    for x in (1,4):
        h.post(x,-2,5,7,PINE)
        h.stair(x,3,-2,"dark_oak_stairs",S,"top")
    for x in range(1,5):
        h.stair(x,8,-3,"deepslate_tile_stairs",S)
        h.at(x,8,-2,"deepslate_tiles")
    h.post(0,-1,9,12)
    for x in (-2,1):
        h.window(x,9,-1,2,2,sill="dark_oak")
    h.window(0,12,-1,1,1)
    dormer(h,4,9,4,PLASTER,SLATE)
    h.window(-2,6,9,2,2,S)
    h.window(2,2,9,2,1,S,sill="stone_brick")
    h.window(0,10,9,1,2,S,"spruce")
    for x,face in ((4,E),(-4,W)):
        for z in (1,5):
            h.window(x,2,z,2,1,face,"spruce")
            h.window(x,6,z,2,2,face,"warped")
            h.post(x,z+2,5,7)
    h.entrance()
    h.floor(-3,3,0,8,y=8)
    h.stairs(-3,2)
    h.stairs(-1,3,4)
    h.bench(1,1,3)
    h.at(3,1,1,"barrel",facing=S,open=False)
    h.bench(2,5,2)
    h.sleeping(1,8)
    h.chest(0,9,2)
    h.at(1,9,2,"bookshelf")
    return h


def oven_house():
    h = Home("baker_and_rye_oven",11,13,TOWN+["SNOW","HIGHLAND"],[17,29])
    h.base(-5,1,0,10,"white_terracotta",corners=PINE)
    h.frame(-5,1,-1,10,"yellow_terracotta")
    h.eaves(-5,1,-1,10,8,'z',SLATE,"yellow_terracotta")
    # Brick oven wing. The working entrance is in the side of the shop.
    h.base(1,5,2,9,"bricks")
    h.eaves(1,5,2,9,4,'x',TILE,"white_terracotta",lip=0)
    h.door(1,1,5,"dark_oak",E)
    h.window(3,2,2,1,1,shutters="spruce",sill="stone_brick")
    h.window(5,2,4,1,1,E)
    h.window(3,2,9,1,1,S)
    h.flue(4,6)
    for z in (5,6):
        h.at(4,1,z,"smoker",facing=W,lit=False)
    h.at(4,1,7,"crafting_table")
    h.chest(2,1,8)
    h.window(-4,2,0,3,1,sill="spruce")
    awning(h,-5,-1,4,-2,"red")
    h.window(-4,6,-1,2,2,shutters="spruce",blooms=True)
    h.window(-1,6,-1,2,2,shutters="spruce",blooms=True)
    h.post(-2,-1,5,7)
    h.window(-2,9,-1,1,1,shutters="dark_oak")
    for z in (2,6):
        h.window(-5,2,z,2,1,W)
        h.window(-5,6,z,2,2,W,"spruce")
    h.window(-3,6,10,2,1,S,"spruce")
    h.window(-3,2,10,2,1,S)
    h.window(1,6,1,1,1,E)
    dormer(h,1,9,3,"yellow_terracotta",TILE)
    h.entrance("spruce",1)
    h.stairs(-4)
    h.at(-2,1,1,"barrel",facing=S,open=False)
    h.at(-1,1,1,"hay_block",axis="y")
    h.bench(-2,1,8)
    h.sleeping(-3,9)
    h.at(0,5,1,"bookshelf")
    h.window(5,5,6,1,1,E,sill="stone_brick")
    return h


def street_dormer(h, x, y, fill, roof):
    # Short projecting gable through a street-facing roof plane.
    h.box(x-1,y,0,x+1,y+1,1,fill)
    h.box(x,y,1,x,y+1,1,None)
    h.window(x,y,0,1,2,N,sill="dark_oak")
    for z in (-1,0,1):
        for u in (-1,1):
            h.stair(x+u,y+2,z,roof+"_stairs",E if u<0 else W)
        h.at(x,y+2,z,BLOCK[roof])
        h.slab(x,y+3,z,roof+"_slab")


def dormer(h, x, y, z, fill, roof):
    # Cut into the east pitch. The flashing returns into the tiles and
    # the pane opens onto the attic. No floating decoration above the roof.
    for u in (x-1,x):
        h.box(u,y,z-1,u,y+1,z+1,fill)
    h.box(x-1,y,z,x-1,y+1,z,None)
    h.window(x,y,z,1,2,E,sill="dark_oak")
    for u in range(x-1,x+2):
        for v in (-1,1):
            h.stair(u,y+2,z+v,roof+"_stairs", S if v<0 else N)
        h.at(u,y+2,z,BLOCK[roof])
        h.slab(u,y+3,z,roof+"_slab")


def lauterbrunnen():
    h = Home("lauterbrunnen_guesthouse",13,16,ALPS,[15,14])
    h.base(-6,2,0,11,PLASTER,corners=PINE)
    h.frame(-6,2,0,11,WOOD,beam=PINE)
    h.frame(-6,2,0,11,WOOD,y=8)
    h.chalet_roof(-6,2,0,11,13,2,SLATE)
    # Lower dining hall meets the tall lodge at right angles.
    h.base(2,6,2,10,"white_terracotta",corners=PINE)
    h.eaves(2,6,2,10,5,'x',"dark_oak",WOOD,lip=0)
    h.walls(2,6,2,10,4,4,WOOD)
    h.box(2,1,4,2,2,5,None)
    h.bench(4,1,7)
    h.bench(4,1,4)
    h.window(3,2,2,3,2,shutters="warped",blooms=True)
    for z in (3,7):
        h.window(6,2,z,2,2,E,"spruce")
    h.window(6,6,6,1,1,E)
    h.window(3,2,10,2,1,S)
    h.window(-5,2,0,3,2,shutters="warped",sill="stone_brick")
    h.window(-2,13,0,1,1,sill="dark_oak")
    h.window(-5,2,11,2,1,S,"spruce","stone_brick")
    h.window(0,2,11,1,1,S,"spruce","stone_brick",True)
    for y in (6,10):
        for x in (-5,-1):
            h.window(x,y,0,3,2,sill=None if y==6 else "spruce",blooms=y==10)
            h.window(x,y,11,2,2,S,"spruce")
        for z in (2,6,9):
            h.window(-6,y,z,1,2,W,"warped")
    h.window(2,10,4,3,2,E,"spruce",blooms=True)
    h.window(-6,2,6,2,1,W)
    gallery(h,-6,2,-2,(-5,-4,-1,0,1))
    h.entrance()
    h.stairs(-5)
    h.stairs(-5,2,4)
    h.hearth(-3,10)
    h.bench(-2,1,4)
    for y in (5,9):
        h.sleeping(-5,10,y)
        h.sleeping(0,10,y,"white")
        h.bench(-1,y,3)
        h.box(-4,y,7,0,y+2,7,WOOD)
        h.box(-3,y,7,-3,y+1,7,None)
        h.box(-1,y,7,-1,y+1,7,None)
    return h


def forester():
    h = Home("black_forest_woodshed",11,13,["DARKWOOD","BIRCH","TAIGA","VALLEY",
             "SNOW","ALPINE","CHERRY"],[18,29])
    h.base(-5,1,0,10,"white_terracotta",corners=PINE)
    h.walls(-5,1,0,10,4,5,WOOD,PINE)
    h.floor(-4,0,0,9,y=4)
    h.eaves(-5,1,0,10,6,'z',"spruce",WOOD,"dark_oak",steep=True)
    h.window(-4,2,0,2,2,shutters="dark_oak",blooms=True)
    h.window(-3,6,0,3,2,shutters="spruce",blooms=True)
    h.window(-3,6,10,2,2,S)
    for z in (2,6):
        h.window(-5,2,z,2,1,W,"dark_oak")
    h.window(-3,2,10,2,1,S)
    h.entrance()
    h.stairs(-4)
    h.hearth(-3,9)
    h.sleeping(-2,8,color="white")
    h.floor(2,5,1,10)
    for x in range(2,7):
        y = 5-(x-2)//2
        for z in range(0,12):
            if x%2:
                h.slab(x,y,z,"dark_oak_slab")
            else:
                h.at(x,y,z,"dark_oak_planks")
    for z in (1,5,10):
        h.post(5,z,1,3)
        h.log(5,4,z,PINE,"x")
        h.log(4,4,z,PINE,"x")
    h.door(1,1,4,"spruce",E)
    h.at(3,1,2,"crafting_table")
    h.at(2,1,2,"barrel",facing=N,open=False)
    h.lamp(2,2,2)
    for z in (7,8,9):
        for x in (2,3,4):
            h.log(x,1,z,"spruce_log","x")
        if z!=7:
            h.log(3,2,z,PINE,"x")
    h.window(1,2,6,1,1,E)
    dormer(h,1,7,5,WOOD,SLATE)
    return h


def smithy():
    h = Home("valley_open_forge",9,11,TOWN+["HIGHLAND","SNOW"],[16])
    # Short shop-front with a roofed smithing yard on the street.
    h.base(-4,4,3,10,"stone_bricks",corners=BEAM)
    h.base(-1,4,0,3,"andesite",corners=BEAM)
    h.box(0,1,3,2,2,3,None)
    h.floor(-4,-2,0,2,"stone_bricks")
    h.frame(-4,4,0,10,"white_terracotta")
    h.eaves(-4,4,0,10,8,'x',SLATE,"white_terracotta")
    h.post(-4,0,1,3)
    h.log(-3,4,0,BEAM,"x")
    h.at(-3,1,0,"anvil",facing=E)
    h.door(-1,1,1,"spruce",W)
    h.at(-4,1,2,"blast_furnace",facing=E,lit=False)
    h.flue(-4,2,2,"stone_bricks")
    h.at(-2,1,2,"smithing_table")
    h.lamp(-2,3,1,True)
    h.window(2,2,0,2,1,shutters="spruce",sill="stone_brick")
    h.window(-3,6,0,2,2,shutters="spruce",blooms=True)
    h.window(1,6,0,3,2,shutters="spruce")
    h.post(0,0,5,7)
    street_dormer(h,1,9,"white_terracotta","dark_oak")
    for x,face in ((4,E),(-4,W)):
        h.window(x,6,6,2,2,face,"spruce")
        h.window(x,2,6,2,1,face)
        h.window(x,9,5,1,2,face)
    h.window(-2,2,10,2,1,S)
    h.window(1,6,10,2,2,S)
    h.entrance("dark_oak")
    h.stairs(3)
    h.chest(-3,1,9)
    h.bench(0,1,7)
    h.sleeping(-3,9)
    h.bench(-1,5,4)
    return h


def faience():
    h = Home("faience_pottery",9,11,TOWN+["HIGHLAND","ATLANTIC"],[19,13,29])
    h.base(-3,3,0,9,"terracotta",corners=PINE)
    h.frame(-3,3,0,9,PLASTER,beam=PINE)
    h.eaves(-3,3,0,9,8,'z',TILE,PLASTER,"dark_oak")
    h.window(-2,2,0,1,1,sill="stone_brick")
    h.window(2,2,0,1,1,sill="stone_brick")
    h.window(-2,6,0,2,2,shutters="warped",blooms=True)
    h.window(1,6,0,2,2,shutters="warped",blooms=True)
    h.window(0,9,0,1,1,shutters="spruce")
    h.post(0,0,5,7)
    h.entrance("warped")
    for x in (-3,3):
        h.post(x,-2,1,3,PINE)
        h.at(x,0,-2,STONE)
        h.mask.add((x,-2))
        h.log(x,4,-2,BEAM,"z")
    for x in range(-4,5):
        h.at(x,4,-1,"deepslate_tiles")
        h.stair(x,4,-2,"deepslate_tile_stairs",S)
    for x in (-2,2):
        h.at(x,1,-2,WOOD)
        h.pot(x,2,-2,"fern" if x<0 else "poppy")
    for x,face in ((3,E),(-3,W)):
        h.window(x,2,3,2,1,face)
        h.window(x,6,3,2,2,face,"warped")
        h.window(x,6,7,1,1,face)
    h.window(-1,6,9,2,1,S)
    h.window(1,2,9,1,1,S,sill="stone_brick",blooms=True)
    h.window(-2,2,9,1,1,S,sill="stone_brick")
    h.stairs(-2)
    h.hearth(-1,8)
    h.at(2,1,2,"stonecutter",facing=W)
    h.at(2,1,3,"cauldron")
    h.at(2,1,4,"terracotta")
    h.sleeping(1,8,color="blue")
    h.at(2,5,1,"bookshelf")
    return h


def trellis(h, x, z, y, face):
    """A clipped vine climbing up the side of a post."""
    dx,dz = STEP[face]
    h.at(x,0,z,"rooted_dirt")
    h.mask.add((x,z))
    h.fence(x,1,z)
    h.fence(x,2,z)
    for k in range(2,y):
        h.at(x,k+1,z,"flowering_azalea_leaves" if k in (2,y-1) else "oak_leaves",
             persistent=True,distance=1,waterlogged=False)
    h.at(x+dx,y-1,z+dz,"flowering_azalea_leaves",persistent=True,distance=1,waterlogged=False)
    for k in range(1,3):
        h.at(x+dx*k,y,z+dz*k,"oak_leaves",persistent=True,distance=1,waterlogged=False)


def emmental():
    h = Home("emmental_orchard_house",9,12,ALPS+["BIRCH","DARKWOOD","CHERRY"],[18,29])
    # A smaller projecting gable shelters the workbench on the right.
    h.base(-4,4,0,8,PLASTER,corners=STONE)
    h.frame(-4,4,0,8,"white_terracotta",beam=PINE)
    h.chalet_roof(-4,4,0,8,9,2,SLATE)
    h.window(-3,2,0,2,1,shutters="spruce",blooms=True)
    h.window(-3,6,0,3,2,shutters="warped",blooms=True)
    h.window(-1,9,0,2,1,sill="dark_oak")
    h.window(2,2,0,2,1,sill=None)
    h.floor(2,4,-2,-1)
    for x in (2,4):
        h.post(x,-2,1,3)
        h.log(x,4,-2,BEAM,"z")
    h.at(3,1,-1,"crafting_table")
    h.frame(1,4,-2,0,WOOD)
    h.box(2,5,0,3,7,0,None)
    h.eaves(1,4,-2,0,8,"z","dark_oak",WOOD,"spruce",lip=1)
    h.window(2,6,-2,2,2,sill="spruce",blooms=True)
    h.window(4,6,-1,1,1,E)
    for x,face in ((4,E),(-4,W)):
        h.window(x,6,3,2,2,face,"warped")
        h.window(x,2,4,2,1,face)
    h.window(-3,6,8,2,1,S,"spruce")
    h.window(1,6,8,2,1,S,"spruce")
    h.entrance()
    h.stairs(-3)
    h.hearth(1,7)
    h.sleeping(-2,7)
    h.bench(1,5,3)
    h.door(-1,1,8,"spruce",S)
    h.window(-3,2,8,1,1,S,sill="stone_brick")
    h.window(2,2,8,2,1,S,sill="stone_brick",blooms=True)
    h.floor(-4,4,9,11,"coarse_dirt")
    h.rail([(x,1,11) for x in range(-4,5)] +
           [(x,1,z) for z in (9,10) for x in (-4,4)])
    for x in (1,2,3):
        h.at(x,1,10,"flowering_azalea_leaves",persistent=True,distance=1,waterlogged=False)
    h.at(-3,1,10,"composter",level=3)
    trellis(h,-5,0,5,S)
    return h


def whitby():
    # Narrow saltbox for the small slots between waterfront and road.
    h = Home("whitby_quay_house",7,11,SEA,[29,13,20,15])
    h.base(-3,3,0,8,"andesite",corners="stone_bricks")
    h.frame(-3,3,0,8,PLASTER,beam="stripped_birch_log")
    h.eaves(-3,3,0,8,8,"z",SLATE,PLASTER,SLATE)
    h.window(-2,2,0,1,2,shutters="warped",sill="birch")
    h.window(2,2,0,1,2,shutters="warped",sill="birch")
    for x in (-2,1):
        h.window(x,6,0,2,2,shutters="warped",sill="birch",blooms=True)
    h.window(0,9,0,1,1,sill="birch")
    for x,face in ((-3,W),(3,E)):
        h.window(x,2,3,1,1,face)
        h.window(x,6,3,2,2,face,"spruce")
    h.window(-1,6,8,2,1,S,"spruce")
    h.window(-2,2,8,1,1,S,sill="stone_brick")
    h.window(1,2,8,2,1,S,sill="stone_brick")
    h.entrance("warped")
    h.stairs(-2)
    h.hearth(-1,7,"smoker")
    h.sleeping(-1,2,color="blue")
    h.sleeping(1,7,color="white")
    h.at(2,1,2,"barrel",facing=W,open=False)
    h.bench(1,1,4)
    h.floor(4,4,1,7)
    h.door(3,1,6,"spruce",E)
    h.rail([(4,1,z) for z in (1,2,3)])
    h.at(4,1,7,"barrel",facing=N,open=False)
    h.lamp(4,2,7)
    return h


def goslar():
    h = Home("goslar_herbalist",9,12,TOWN+["ATLANTIC","HIGHLAND"],[13,27,29])
    # Projecting cross gable above an open dispensary, garden down the side.
    h.base(-3,3,0,10,"white_terracotta",corners=BEAM)
    h.frame(-3,3,-1,10,"white_terracotta",beam=BEAM)
    h.eaves(-3,3,-1,10,8,"z","dark_oak",PLASTER,"spruce",steep=True)
    for x in (-3,0,3):
        h.post(x,-1,5,7)
        h.stair(x,3,-1,"dark_oak_stairs",S,"top")
    for x in (-2,1):
        h.window(x,6,-1,2,2,shutters="mangrove",blooms=True)
        h.window(x,2,0,2,2,sill="spruce")
    h.window(0,9,-1,1,2,shutters="spruce")
    h.entrance("dark_oak")
    h.stairs(-2)
    h.hearth(0,9)
    h.sleeping(-2,9,color="white")
    h.window(-1,6,10,2,2,S,"spruce")
    h.window(-2,2,10,2,1,S,"spruce","stone_brick")
    h.window(0,9,10,1,2,S,sill="dark_oak")
    for x,face in ((-3,W),(3,E)):
        h.window(x,2,3,1,1,face)
        h.window(x,6,2,2,2,face,"mangrove")
        h.window(x,6,7,1,1,face)
        h.post(x,5,5,7,PINE)
    h.door(3,1,6,"spruce",E)
    h.floor(4,5,0,9,"coarse_dirt")
    h.rail([(5,1,z) for z in range(10)]+[(4,1,0),(4,1,9)])
    h.at(2,1,1,"barrel",facing=W,open=False)
    h.at(2,2,1,"brewing_stand",has_bottle_0=False,has_bottle_1=False,has_bottle_2=False)
    h.at(2,1,2,"cauldron")
    h.at(4,1,8,"composter",level=2)
    for z in (1,2,3):
        h.at(4,1,z,"flowering_azalea_leaves",persistent=True,distance=1,waterlogged=False)
    trellis(h,-4,0,6,S)
    h.at(2,5,1,"bookshelf")
    h.at(2,5,2,"bookshelf")
    return h


DESIGNS = (brienz, matten, lauterbrunnen, reine, mousehole, skye, lofoten,
           colmar, rothenburg, oven_house, forester, smithy, faience, emmental, whitby, goslar)


def generate():
    index = ASSETS / "index.json"
    files = json.loads(index.read_text())
    for design in DESIGNS:
        data = design().data()
        name = data["id"]+".json"
        (ASSETS / name).write_text(json.dumps(data, separators=(",",":"))+"\n")
        if name not in files:
            files.append(name)
    index.write_text(json.dumps(files, indent=2)+"\n")


if __name__ == "__main__":
    generate()
