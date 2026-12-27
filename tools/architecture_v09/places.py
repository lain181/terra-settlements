"""Public spaces and working waterfronts for Terra Settlements 0.9.

Coordinates are local to the parcel. The first three blocks north of the
central entrance are reserved for the planner's street connection.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v08"))
from homes import Home, N, E, S, W, STEP, ASSETS, BEAM, PINE, PLASTER, STONE, WOOD, SEA
from check_homes import routes, check

PREFIX = "v07_09_place_"
CONTEXTS = ["hamlet", "village", "town", "city"]


class Place(Home):
    def __init__(self, name, w, d, role, families=None):
        super().__init__(name, w, d, families or ["ANY"], [role], CONTEXTS)
        self.id = PREFIX + name

    def data(self):
        obj = super().data()
        obj["source"] = "original commons and waterfronts, Terra Settlements 0.9"
        return obj

    def leaves(self, x, y, z, kind="oak"):
        self.at(x, y, z, kind+"_leaves", persistent=True, distance=1, waterlogged=False)

    def lamp_post(self, x, z, direction):
        dx, dz = STEP[direction]
        self.at(x, 1, z, "chiseled_stone_bricks")
        for y in (2, 3):
            self.fence(x, y, z, "dark_oak")
        self.log(x, 4, z, BEAM, "x" if dx else "z")
        self.slab(x, 5, z, "deepslate_tile_slab")
        self.slab(x+dx, 4, z+dz, "dark_oak_slab")
        self.lamp(x+dx, 3, z+dz, True)

    def seat(self, x, z, back):
        dx, dz = STEP[back]
        for i in (-1, 0, 1):
            u, v = x + i*abs(dz), z + i*abs(dx)
            self.stair(u, 1, v, "spruce_stairs", back)
        for i in (-2, 2):
            u, v = x + i*abs(dz), z + i*abs(dx)
            self.slab(u, 1, v, "dark_oak_slab", "top")

    def street(self):
        half = self.w//2
        self.floor(-half, half, 0, self.d-1, "andesite")
        for x, z in sorted(self.mask):
            if abs(x) == half or z in (0, self.d-1):
                self.at(x, 0, z, STONE)
            elif (x+z) % 4 == 0:
                self.at(x, 0, z, "tuff")


def tree(h, x, z, height, conifer=False):
    """Sculpt two different crowns. Use persistent leaves even far out on limbs."""
    timber = "spruce_log" if conifer else "oak_log"
    h.at(x, 0, z, "rooted_dirt")
    h.post(x, z, 1, height, timber)
    if conifer:
        for i, radius in enumerate((2, 1, 2, 1, 1, 0)):
            for a in range(-radius, radius+1):
                for b in range(-radius, radius+1):
                    if abs(a)+abs(b)>radius+1 or (a == b == 0 and i<=3):
                        continue
                    h.leaves(x+a, height-3+i, z+b, "spruce")
        return
    for a, b in ((1, 0), (0, -1), (-1, 0)):
        h.log(x+a, height-1, z+b, timber, "x" if a else "z")
    for a, b, rise, radius in ((0, 0, 1, 2), (-1, 0, 0, 2), (1, -1, 0, 2), (0, 1, 0, 2)):
        for dy in (-1, 0, 1):
            for u in range(-radius, radius+1):
                for v in range(-radius, radius+1):
                    if u*u + v*v + 2*dy*dy > radius*radius+1:
                        continue
                    q = x+a+u, height+rise+dy, z+b+v
                    if h.state(*q) == "air":
                        h.leaves(*q)


def promenade_park():
    h = Place("promenade_park", 15, 17, 33)
    h.floor(-7, 7, 0, 16, "moss_block", "dirt")
    # Bend the promenade around a pond. A cross path connects the benches.
    for z, center in enumerate((0,0,0,-1,-1,-1,-1,-1,0,0,1,1,0,0,0,0,0)):
        for x in range(center-1, center+2):
            h.at(x, 0, z, "coarse_dirt" if (x+z) % 5 else "andesite")
    for z in (9,10):
        for x in range(-7, 8):
            h.at(x, 0, z, "coarse_dirt")
    for u, v in ((2,4),(2,5),(2,6),(3,3),(3,4),(3,5),(3,6),
                 (3,7),(4,4),(4,5),(4,6),(4,7),(5,5),(5,6)):
        h.at(u, -1, v, "andesite")
        h.at(u, 0, v, "water", level=0)
    for x, z in ((1,5),(4,3),(6,6),(5,7),(2,7)):
        h.slab(x, 1, z, "stone_brick_slab")
    for x, z in ((1,4),(6,5),(5,4),(4,8),(-4,7),(-5,7),(6,12),(-6,13)):
        h.leaves(x, 1, z, "flowering_azalea")
    for x,z in ((-6,1),(-5,1),(-4,1),(-3,1),(3,1),(4,1),(5,1),(6,1),
                (-7,6),(-7,7),(-7,8),(6,13),(6,14),(-6,14)):
        h.leaves(x, 1, z, "azalea" if x%2 else "flowering_azalea")
    tree(h, -5, 4, 5)
    tree(h, -5, 13, 7, True)
    tree(h, 5, 13, 6)
    tree(h, 6, 8, 6, True)
    h.seat(-4, 8, N)
    h.seat(4, 11, S)
    h.lamp_post(-2, 1, E)
    h.lamp_post(2, 1, W)
    h.lamp_post(-2, 10, W)
    # A vine-covered garden pergola at the head of the path.
    for x in (-2, 2):
        for z in (12, 16):
            h.at(x, 1, z, STONE)
            h.post(x, z, 2, 4, PINE)
        for z in range(12, 17):
            h.log(x, 5, z, BEAM, "z")
    for z in (12, 14, 16):
        for x in range(-3,4):
            h.slab(x, 6, z, "spruce_slab")
    for x,z in ((-2,12),(-2,13),(-2,14),(-1,14),(1,16),(2,16),(2,15),(2,14),(3,14)):
        h.leaves(x, 6, z, "flowering_azalea")
    h.lamp(0,5,12,True)
    h.seat(0, 15, S)
    return h


def fountain_square():
    h = Place("fountain_square", 13, 13, 34)
    h.street()
    for x in (-5,5):
        h.lamp_post(x, 1, S)
        h.lamp_post(x, 11, N)
        h.seat(x, 6, E if x>0 else W)
        for z in (0,12):
            h.leaves(x, 1, z, "flowering_azalea")
            h.leaves(x-(1 if x>0 else -1), 1, z, "azalea")
    # Closed octagonal basin. The stone rim is one block higher than
    # the pool and the four falling jets all land inside the rim.
    def pool(x, z):
        return max(abs(x),abs(z)) <= 2 and abs(x)+abs(z) <= 3

    for x in range(-3,4):
        for z in range(-3,4):
            if pool(x,z):
                h.at(x, 1, z+6, "water", level=0)
                h.at(x, -1, z+6, "polished_andesite")
            elif any(pool(x+a,z+b) for a,b in STEP.values()):
                h.at(x, 0, z+6, STONE)
                h.at(x, 1, z+6, STONE)
                h.slab(x, 2, z+6, "stone_brick_slab")
    for x in (-2,2):
        for z in (4,8):
            h.at(x, 2, z, "chiseled_stone_bricks")
            h.pot(x, 3, z, "fern")
    for y, block in enumerate((STONE, "chiseled_stone_bricks", "polished_andesite",
                               "chiseled_stone_bricks", STONE)):
        h.at(0, y, 6, block)
    for x,z in STEP.values():
        h.at(x, 4, 6+z, "polished_andesite")
        h.at(x, 5, 6+z, "water", level=1)
        for y in range(2,6):
            h.at(2*x, y, 6+2*z, "water", level=2 if y==5 else 8)
    for x in (-1,1):
        for z in (5,7):
            h.at(x, 4, z, STONE)
            h.at(x, 5, z, "chiseled_stone_bricks")
    h.at(0, 5, 6, "water", level=0)
    return h


def octagon(radius):
    """Integer octagon centred eight blocks back from the road."""
    return {(x,z+8) for x in range(-radius,radius+1) for z in range(-radius,radius+1)
            if abs(x)+abs(z) <= radius+radius//2}


def rim(points):
    return {(x,z) for x,z in points if any((x+dx,z+dz) not in points
                                           for dx,dz in STEP.values())}


def sails(h):
    # Four wind-catching cloths rotate the same way about a horizontal axle.
    # The leading edge is continuous even at the jogs in the stepped diagonal.
    for z in range(-2,8):
        h.log(0, 15, z, BEAM, "z")
    for quadrant in range(4):
        def place(i,j,block):
            x,y = i,j
            for _ in range(quadrant):
                x,y = -y,x
            if block == BEAM:
                h.log(x,15+y,-2,block,"x" if quadrant%2==0 else "y")
            else:
                h.at(x,15+y,-2,block)
        for i in range(1,10):
            rise = i*2//3
            place(i, rise, BEAM)
            if rise > (i-1)*2//3:
                place(i,rise-1,BEAM)
            if i>=3:
                place(i,rise+1,"white_wool")
                place(i,rise+2,"white_wool")
    h.at(0,15,-3,"chiseled_stone_bricks")


def windmill():
    h = Place("windmill",15,15,5)
    # A miller's porch projects from a tapered, eight-sided tower.
    for x,z in sorted(octagon(5)):
        h.floor(x, x, z, z, WOOD)
    h.floor(-2,2,0,3,"andesite")
    h.walls(-2,2,0,3,1,3,"bricks",PINE)
    h.eaves(-2,2,0,3,4,"z","deepslate_tile",PLASTER,"dark_oak",lip=1)
    h.entrance("dark_oak")
    # The tower narrows above the brick base. Window openings line up
    # with the grinding, grain and transmission floors respectively.
    for y in range(1,16):
        radius = 5 if y<=4 else 4
        area = octagon(radius)
        if y in (4,8,12):
            for x,z in area:
                h.at(x,y,z,WOOD)
        if y == 5:
            for x,z in octagon(radius+1)-area:
                h.slab(x,y,z,"dark_oak_slab")
        for x,z in rim(area):
            if y<=3:
                h.at(x,y,z,"bricks")
            elif y in (4,8,12,15):
                h.log(x,y,z,BEAM,"x" if abs(x)<radius else "z")
            elif abs(x)==abs(z-8) or min(abs(x),abs(z-8))==radius//2:
                h.log(x,y,z,PINE)
            else:
                h.at(x,y,z,PLASTER if y<=8 else WOOD)
    h.box(-1,1,3,1,3,3,None)
    for x, face in ((-5,W),(5,E)):
        h.window(x,2,7,2,2,face,"spruce","stone_brick")
        # A narrow, offset window on the west clears the stair brackets.
        h.window(x*4//5,6,9 if x<0 else 7,1 if x<0 else 2,2,face,sill=None)
        h.window(x*4//5,10,9 if x<0 else 8,1,2,face,"spruce")
    for x in (-2,2):
        h.window(x,2,13,1,2,S,"spruce","stone_brick")
        h.window(x,6,12,1,2,S,sill=None)
    h.window(0,10,4,1,2,N,"spruce")
    h.window(0,10,12,1,2,S,"spruce")
    # Working balcony encircles the mill above the unloading porch.
    deck = {(x,z) for x,z in octagon(6)-octagon(4) if not (z<=4 and abs(x)<=2)}
    for x,z in deck:
        h.at(x,4,z,WOOD)
        h.at(x,5,z,None)
    edges = rim(octagon(6)) & deck
    edges.update((x,z) for x in (-3,3) for z in (2,3,4))
    h.rail([(x,5,z) for x,z in edges])
    for x in (-5,5):
        for z in (5,11):
            h.post(x,z,1,3,PINE)
            h.at(x,0,z,STONE)
            h.mask.add((x,z))
    h.door(0,5,12,"spruce",S)
    # Slate cap and service lantern. Solid overlapping rings shed rain.
    for y,radius in ((16,5),(17,4),(18,3),(19,2),(20,1)):
        for x,z in octagon(radius):
            h.at(x,y,z,"deepslate_tiles")
    h.at(0,21,8,STONE)
    h.at(0,20,8,PINE,axis="y")
    h.lamp(0,22,8)
    # Open stringers leave the area below the upper flight clear.
    h.stairs(-2,6)
    for level in (4,8):
        h.stairs(-2,6,level)
        for i in range(3):
            h.log(-3,level+1+i,6+i,PINE,"x")
    h.post(0,8,1,15,BEAM)
    h.at(0,2,8,"chiseled_stone_bricks")
    h.at(1,1,8,"grindstone",face="floor",facing=E)
    h.at(3,1,10,"crafting_table")
    h.chest(2,1,10,N)
    h.at(3,1,6,"barrel",facing=W,open=False)
    h.lamp(3,2,6)
    for x,z in ((1,6),(2,6),(2,7)):
        h.at(x,5,z,"hay_block",axis="y")
    h.at(2,5,10,"barrel",facing=W,open=False)
    h.lamp(2,6,10)
    h.at(1,9,7,"grindstone",face="floor",facing=S)
    h.at(1,9,9,"barrel",facing=W,open=False)
    h.lamp(1,10,9)
    h.at(1,13,7,"crafting_table")
    h.lamp(1,14,7)
    h.floor(3,6,0,4,"coarse_dirt")
    h.floor(2,2,-1,-1,STONE)
    h.floor(3,3,-1,-1,STONE)
    for x,z in ((4,2),(5,2),(5,3)):
        h.at(x,1,z,"hay_block",axis="y")
    h.at(5,2,2,"hay_block",axis="x")
    h.at(3,1,2,"composter",level=5)
    h.floor(-6,-3,0,4,"coarse_dirt")
    h.floor(-3,-2,-2,-1,STONE)
    h.at(-4,1,2,"barrel",facing=N,open=False)
    h.at(-5,1,2,"barrel",facing=N,open=False)
    h.lamp(-5,2,2)
    sails(h)
    return h


def stall(h, side, z, cloth, trade):
    """Three-sided selling counter under a pitched, striped textile roof."""
    face = W if side>0 else E
    for v in range(-2,3):
        dye = cloth if v%2==0 else "white"
        for u in range(2,7):
            x = side*u
            h.at(x, 4 if abs(u-4)==2 else 5, z+v, dye+"_wool")
            if u in (3,5):
                h.slab(x,4,z+v,"spruce_slab","top")
        if v in (-2,2):
            for u in (2,6):
                for y in range(1,4):
                    h.fence(side*u,y,z+v)
            for u in range(3,6):
                h.log(side*u,4,z+v,PINE,"x")
        h.at(side*6,1,z+v,WOOD)
    for v in (-1,0,1):
        h.at(side*2,1,z+v,WOOD)
        if v:
            h.trap(side,1,z+v,"spruce",face)
    h.lamp(side*2,3,z,True)
    h.at(side*6,1,z,"barrel",facing=face,open=False)
    x = side*2
    if trade=="bakery":
        h.at(x,2,z-1,"cake",bites=0)
        h.at(x,2,z+1,"cake",bites=2)
        h.at(side*6,1,z-1,"smoker",facing=face,lit=False)
        h.at(side*5,1,z+1,"hay_block",axis="x")
    elif trade=="garden":
        h.pot(x,2,z-1,"poppy")
        h.pot(x,2,z+1,"fern")
        h.leaves(side*6,2,z-1,"flowering_azalea")
        h.leaves(side*6,2,z+1,"azalea")
        h.at(side*5,1,z+1,"composter",level=4)
    elif trade=="cloth":
        h.at(side*5,1,z+1,"loom",facing=face)
        for v, color in zip((-1,0,1), ("red","white","light_blue")):
            h.at(x,2,z+v,color+"_carpet")
            h.at(side*6,2,z+v,color+"_wool")
    else:
        h.at(x,1,z,"cartography_table")
        h.at(x,2,z-1,"lectern",facing=face,has_book=False,powered=False)
        h.at(side*6,2,z-1,"bookshelf")
        h.at(side*6,2,z+1,"bookshelf")
        h.chest(side*5,1,z+1,face)


def covered_market():
    h = Place("covered_market",15,15,7)
    h.street()
    for x in (-1,1):
        for z in range(15):
            h.at(x,0,z,STONE)
    for x in range(-7,8):
        h.at(x,0,7,STONE)
    for side, z, color, goods in ((-1,3,"red","bakery"),(1,3,"green","garden"),
                                  (-1,11,"blue","cloth"),(1,11,"yellow","books")):
        stall(h,side,z,color,goods)
    for side in (-1,1):
        # The arcade is a gate, never a post in the middle of the street.
        h.post(side*2,7,1,4)
        h.at(side*2,1,7,STONE)
        h.lamp(side*3,3,7,True)
        h.slab(side*3,4,7,"dark_oak_slab")
        h.stair(side,4,7,"spruce_stairs",E if side>0 else W,"top")
        for z in (0,14):
            h.leaves(side*6,1,z,"flowering_azalea")
            h.leaves(side*5,1,z,"azalea")
    for x in range(-2,3):
        h.log(x,5,7,BEAM,"x")
        h.slab(x,6,7,"deepslate_tile_slab")
    h.at(0,4,7,"iron_chain",axis="y",waterlogged=False)
    h.lamp(0,3,7,True)
    return h


def fishing_coop():
    h = Place("fishing_coop",13,15,20,SEA)
    # The upper bunkhouse and front workshop share a single warm flue.
    h.base(-5,1,0,11,PLASTER,corners=PINE)
    h.frame(-5,1,0,11,"mangrove_planks",beam="stripped_birch_log")
    h.eaves(-5,1,0,11,8,"z","deepslate_tile","mangrove_planks","birch")
    h.window(-4,2,0,3,2,shutters="warped",sill="stone_brick")
    h.window(-4,6,0,2,2,shutters="birch",sill="birch")
    h.window(-1,6,0,2,2,shutters="birch",sill="birch")
    h.window(-2,9,0,1,1,shutters="birch",sill="birch")
    for v in (2,7):
        h.window(-5,2,v,2,1,W,"spruce")
        h.window(-5,6,v,2,2,W,"birch")
    h.window(1,2,3,2,1,E)
    h.window(1,6,3,2,2,E,"birch")
    h.window(-3,6,11,2,2,S,"birch")
    h.window(-4,2,11,1,1,S,"spruce")
    h.entrance("warped")
    h.stairs(-4)
    h.hearth(-2,10,"smoker")
    h.sleeping(-4,10,color="white")
    h.sleeping(-1,8,color="blue")
    h.bench(-2,5,2)
    h.at(-2,1,2,"barrel",facing=N,open=False)
    h.at(-3,1,2,"barrel",facing=N,open=False)
    h.lamp(-3,2,2)
    # A lofted drying shed opens to the shipwright's slipway. Separated
    # panes of iron mesh hang from the rear crossbeam, clear of the work aisle.
    h.floor(2,6,0,13)
    h.door(1,1,9,"spruce",E)
    for x in range(2,8):
        top = 7-(x-2)//2
        for z in range(7,15):
            if x%2==0:
                h.at(x,top,z,"dark_oak_planks")
            else:
                h.slab(x,top,z,"dark_oak_slab")
    for z in (8,13):
        h.post(6,z,1,4)
        for x in range(2,7):
            h.log(x,5,z,PINE,"x")
        h.post(2,z,1,4)
        for x in (2,3):
            h.log(x,6,z,PINE,"x")
        h.lamp(4,4,z,True)
    for x in range(3,6):
        for y in (2,3,4):
            h.at(x,y,13,"iron_bars",east=True,west=True,north=False,south=False,waterlogged=False)
    for z in (10,11,12):
        h.at(6,1,z,"barrel",facing=W,open=False)
    h.at(3,1,12,"cauldron")
    h.at(4,1,12,"crafting_table")
    # Skiff on two cradles, with inward seats, a single mast and furled sail.
    for z in range(1,7):
        h.at(4,1,z,"dark_oak_planks")
        if z in (1,6):
            h.stair(4,2,z,"spruce_stairs",N if z==1 else S)
        else:
            for x in (3,5):
                h.stair(x,1,z,"spruce_stairs",E if x==3 else W,"top")
                h.trap(x,2,z,"spruce",E if x==3 else W)
    for z in (2,5):
        for x in range(3,6):
            h.log(x,1,z,PINE,"x")
    h.slab(4,2,5,"birch_slab")
    h.post(4,3,2,7,PINE)
    for z in (2,4,5):
        h.log(4,4,z,PINE,"z")
    for z in (4,5):
        h.at(4,5,z,"white_wool")
    h.at(4,6,4,"white_wool")
    h.at(4,7,4,"red_wool")
    h.lamp(4,3,2,True)
    return h


DESIGNS = (promenade_park, fountain_square, windmill, covered_market, fishing_coop)


def validate(h):
    """Run the residential geometry checks with explicit public-space rules."""
    seen = routes(h)
    outdoor = h.roles[0] in (7, 33, 34)
    assert tuple(h.spawn) in seen, (h.id, "spawn inaccessible")
    assert all((0,1,z) in seen for z in range(-3,2)), (h.id, "entrance")
    if outdoor:
        assert h.state(0,1,0) == h.state(0,2,0) == "air"
        # A visitor must be able to cross the square or reach the pergola.
        assert (0,1,h.d-(3 if h.roles == [33] else 1)) in seen, h.id
    issues, _ = check(h)
    # Open lots have no street door and their spawn is intentionally outdoors.
    exempt = {("spawn",), ("street door",)} if outdoor else set()
    if h.roles != [20]:
        exempt.add(("no beds",))
    failures = [item for item in issues if item not in exempt]
    assert not failures, (h.id, failures)
    for (x,y,z), (name,props) in h.b.items():
        if name in ("grindstone", "cartography_table", "lectern"):
            standing = y-1 if name == "lectern" else y
            assert any((x+dx,standing,z+dz) in seen for dx,dz in STEP.values()), (h.id,name)
        if name == "water" and props["level"] == "0":
            assert all(h.state(x+dx,y,z+dz) != "air" for dx,dz in STEP.values())
            assert h.state(x,y-1,z) != "air"


def generate():
    for factory in DESIGNS:
        h = factory()
        validate(h)
        obj = h.data()
        (ASSETS/(h.id+".json")).write_text(json.dumps(obj,separators=(",",":"))+"\n")


if __name__=="__main__":
    generate()
