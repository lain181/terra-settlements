"""Original 0.9 canal-front buildings. Run directly to rebuild only the Dutch lots."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v08"))
from homes import ASSETS, BEAM, E, Home, N, PLASTER, S, SLATE, STEP, STONE, TOWN, W
from check_homes import check

PREFIX = "v07_09_nl_"
LOWLANDS = TOWN + ["ATLANTIC", "HIGHLAND", "MARSH", "SNOW"]
CITY = ["town", "city"]
PORT = ["village", "town", "city"]
CREAM = "smooth_sandstone"


class Canal(Home):
    def __init__(self, name, width, depth, roles, contexts=CITY):
        super().__init__(name, width, depth, LOWLANDS, roles, contexts)
        self.id = PREFIX + name

    def data(self):
        # A decorative inverted stair cannot hold a hanging lantern in the
        # native block-state survival check. Later canopy/balcony passes may
        # overwrite the original corbel, so repair its final geometry here.
        for (x,y,z),(block,state) in list(self.b.items()):
            if block == "lantern" and state.get("hanging") == "true" and self.state(x,y+1,z).endswith("_stairs"):
                self.log(x,y+1,z,BEAM,"z")
        result = super().data()
        result["source"] = "original Dutch canal houses, Terra Settlements 0.9"
        return result

    def cask(self, x, y, z, face=N):
        self.at(x, y, z, "barrel", facing=face, open=False)

    def canopy(self, start, end, colour, y=4):
        for x in range(start, end+1):
            self.at(x, y, -1, colour+"_wool" if (x-start)%2 == 0 else "white_wool")
            self.slab(x, y, -2, "birch_slab" if (x-start)%2 else "dark_oak_slab")
        for x in (start, end):
            self.stair(x, y-1, -1, "dark_oak_stairs", S, "top")

    def crown(self, left, right, y, wall, shape, roof):
        """A narrow roof runs back from the raised street wall. Three different
        parapets mask its eaves; the hoist sits just above the loading hatch."""
        mid = (left+right)//2
        if shape == "cornice":
            # A broad cornice conceals the foot of the pitched roof.
            self.eaves(left, right, 0, self.d-1, y+1, "z", roof, wall, side=0, lip=0)
            for x in range(left, right+1):
                self.at(x, y, 0, PLASTER)
                self.at(x, y+1, 0, CREAM)
                self.slab(x, y+2, 0, CREAM+"_slab")
                self.slab(x, y+1, -1, CREAM+"_slab")
                if (x-left)%2 == 0:
                    self.stair(x, y, -1, CREAM+"_stairs", S, "top")
            return
        if shape == "verandah":
            self.chalet_roof(left, right, 0, self.d-1, y+1, 0, roof)
            return

        self.eaves(left, right, 0, self.d-1, y+1, "z", roof, wall, side=0, lip=0)
        for x in range(left, right+1):
            rise = min(x-left, right-x)
            if shape == "step":
                cap = y + 1 + rise + rise//2
                self.box(x, y, 0, x, cap, 0, wall)
                self.slab(x, cap+1, 0, CREAM+"_slab")
                self.slab(x, cap, -1, CREAM+"_slab", "top")
            else:
                # Broad shoulders taper into a high, flat-topped neck.
                cap = y + 1 + rise + (2 if abs(x-mid) <= 1 else 0)
                self.box(x, y, 0, x, cap, 0, wall)
                if abs(x-mid) > 1:
                    self.stair(x, cap+1, 0, CREAM+"_stairs", E if x < mid else W)
                else:
                    self.at(x, cap, 0, PLASTER)
                    self.slab(x, cap, -1, CREAM+"_slab", "top")
                    self.slab(x, cap+1, 0, CREAM+"_slab")
                if x in (left, right):
                    self.at(x, cap, 0, PLASTER)
                    self.stair(x, cap, -1, CREAM+"_stairs", S, "top")
        self.window(mid, y+1, 0, height=2, shutters="dark_oak", sill=CREAM)
        for z in range(-2, 1):
            self.log(mid, y+3, z, BEAM, "z")
        self.at(mid, y+2, -2, "iron_chain", axis="y", waterlogged=False)

    def house(self, left, right, storeys, wall, shape, door, paint, roof=SLATE):
        """One independently entered house, including its stair and flue."""
        back = self.d-1
        mid = (left+right)//2
        walk = left+1 if left < 0 else right-1
        self.base(left, right, 0, back, STONE)
        # Keep the weather side masonry continuous over the floor joints.
        for floor in range(1, storeys+1):
            self.floor(left+1, right-1, 1, back-1, y=4*floor)
        self.walls(left, right, 0, back, 4, 4*storeys, wall)
        self.crown(left, right, 4*storeys, wall, shape, roof)

        # The three- and five-bay houses have taller sash windows flanking
        # the central hoist bay. The smaller houses have paired windows.
        bays = list(range(left+1, right, 2))
        if (right-left)%2:
            bays[-1] = right-1
        for floor in range(storeys):
            y = floor*4
            for x in bays:
                if floor or abs(x-door) >= 2:
                    bloom = floor == 1 and x in (bays[0], bays[-1])
                    self.window(x, y+2, 0, sill=CREAM, blooms=bloom)
                    self.at(x, y+4, 0, PLASTER if floor != storeys-1 else wall)
                    if floor == 1:
                        for k in (x-1, x+1):
                            self.trap(k, y+2, -1, paint)
                            self.trap(k, y+3, -1, paint)
                self.window(x, y+2, back, face=S, sill="stone_brick")
            for x in (left, right):
                if abs(x) != self.w//2:
                    continue
                side = W if x == left else E
                for z in (2, back-4):
                    self.window(x, y+2, z, 2, 2, side, paint if floor == 1 else None,
                                sill="stone_brick", blooms=floor == 1)
            for x in (left, right):
                self.at(x, y+1, 0, PLASTER if floor else "polished_andesite")
                if floor == 0:
                    self.post(x, 0, 1, 3)
                if floor == storeys-1:
                    self.stair(x, y+4, -1, CREAM+"_stairs", S, "top")
            self.lamp(mid, y+3, 2, True)
            self.lamp(mid, y+3, back-3, True)
        for y in range(0, storeys*4-4, 4):
            self.stairs(walk, 3, y)
        for x in (left, right):
            if abs(x) == self.w//2:
                # Only expose the gutter and its brackets on a free side.
                side = -1 if x == left else 1
                trim = "dark_oak" if roof == "dark_oak" else "stone_brick"
                for z in range(1, back):
                    self.slab(x+side, storeys*4, z, trim+"_slab", "top")
                for z in (1, back//2, back-1):
                    self.stair(x+side, storeys*4-1, z, trim+"_stairs",
                               E if x == left else W, "top")
        self.door(door, 1, 0, paint)
        self.pane(door, 3, 0)
        self.slab(door, 4, -1, CREAM+"_slab")
        jamb = door+1 if door < mid else door-1
        self.log(jamb, 3, -1, BEAM, "z")  # Full underside supports hanging lantern in native Minecraft.
        self.lamp(jamb, 2, -1, True)

    def residence(self, left, right, storeys, colour, trade):
        """A shop with a back kitchen, upstairs parlour and sleeping rooms."""
        mid = (left+right)//2
        a, b = left+1, right-1
        z = self.d-2
        free = b if left < 0 else a   # opposite the stairs
        self.hearth(a, z)
        self.at(free, 1, 4, trade, facing=W if free == b else E)
        self.cask(free, 1, 5, W if free == b else E)
        self.at(free, 1, 6, "bookshelf")
        self.pot(free, 2, 6, "fern")
        self.bench(mid, 5, z-1)
        self.at(free, 5, 2, "bookshelf")
        self.pot(free, 6, 2, "dandelion")
        self.chest(mid, 5, 1, S)
        if right-left > 4:
            self.stair(free, 5, 4, "dark_oak_stairs", E if free == b else W)
        self.sleeping(a+1, z, 9, colour)
        self.at(free, 9, 1, "bookshelf")
        self.lamp(free, 10, 1)
        self.chest(mid, 9, 1, S)
        if storeys == 4:
            self.sleeping(a+1, z, 13, "white")
            self.at(free, 13, 1, "crafting_table")
            self.cask(free, 13, 8)
            self.cask(free, 13, 9)
            self.chest(free, 13, 10)

    def passage(self, x):
        """Shared passage at the back of the shops through two party walls."""
        self.box(x, 1, 8, x+1, 3, 8, None)
        self.door(x, 1, 8, "dark_oak", E)
        self.log(x, 3, 8, BEAM, "x")
        self.log(x+1, 3, 8, BEAM, "x")


def canal_pair():
    h = Canal("canal_pair", 13, 14, [13, 14])
    h.house(-6, 0, 3, "bricks", "step", 0, "warped")
    h.house(1, 6, 4, "tuff_bricks", "cornice", 2, "mangrove", "brick")
    h.box(0, 1, 1, 0, 2, 3, None)
    h.passage(0)
    h.residence(-6, 0, 3, "red", "loom")
    h.residence(1, 6, 4, "blue", "stonecutter")
    h.canopy(-5, -2, "green")
    return h


def keizersgracht_row():
    h = Canal("keizersgracht_row", 15, 15, [13, 14])
    h.house(-7, -3, 3, "tuff_bricks", "cornice", -6, "spruce", "brick")
    h.house(-2, 2, 4, "bricks", "step", 0, "warped")
    h.house(3, 7, 3, "yellow_terracotta", "bell", 6, "dark_oak")
    h.passage(-3)
    h.passage(2)
    h.residence(-7, -3, 3, "red", "stonecutter")
    h.residence(-2, 2, 4, "green", "loom")
    h.residence(3, 7, 3, "blue", "loom")
    h.canopy(3, 5, "red")
    return h


def bell_gable():
    h = Canal("bell_gable", 7, 12, [13])
    h.house(-3, 3, 4, "bricks", "bell", 0, "dark_oak")
    h.residence(-3, 3, 4, "blue", "loom")
    h.stair(2, 1, 8, "dark_oak_stairs", E)
    h.at(2, 1, 9, "bookshelf")
    h.at(-1, 5, 1, "bookshelf")
    h.at(1, 5, 1, "bookshelf")
    h.bed(2, 9, 9, "blue", S)
    return h


def spice_exchange():
    """A receiving hall, bonded store and counting house above the quay."""
    h = Canal("spice_exchange", 11, 16, [14, 21])
    h.house(-5, 5, 3, "bricks", "step", 0, "dark_oak")
    for x in (-5, -1, 1, 5):
        h.post(x, 0, 1, 4)
    h.canopy(-5, -2, "red")
    h.canopy(2, 5, "red")
    # Stacked inward-opening cargo bays, with a cordoned hoisting platform.
    for y in (4, 8):
        h.floor(-1, 1, -2, -1, y=y)
        h.log(0, y, 0, BEAM, "x")
        h.door(0, y+1, 0, "mangrove")
        h.at(0, y+1, -1, None)
        h.pane(0, y+3, 0)
        h.rail([(x, y+1, -2) for x in (-1, 0, 1)] +
               [(x, y+1, -1) for x in (-1, 1)])
        for x in (-1, 1):
            h.stair(x, y-1, -1, "dark_oak_stairs", S, "top")
    for y in range(10, 14):
        h.at(0, y, -2, "iron_chain", axis="y", waterlogged=False)

    # Goods on runners either side of the main receiving aisle.
    for y in (1, 5):
        for x in (-2, 2):
            for z in (4, 5, 6, 9, 10):
                h.cask(x, y, z, E if x < 0 else W)
            h.chest(x, y, 11)
        for z in (3, 8, 12):
            h.post(3, z, y, y+2)
            h.post(-3, z, y, y+2)
            for x in range(-2, 3):
                h.log(x, y+2, z, BEAM, "x")
        h.at(4, y, 6, "crafting_table")
        h.at(4, y, 5, "cauldron")
        h.at(4, y, 10, "hay_block", axis="y")
        h.at(4, y, 11, "hay_block", axis="x")
    h.door(0, 1, 15, "spruce", S)
    h.at(0, 1, 16, None)
    h.hearth(-4, 14)
    h.at(1, 1, 14, "cartography_table")
    h.chest(2, 1, 14)
    h.bench(1, 5, 13)

    h.box(-4, 9, 10, 4, 11, 10, "dark_oak_planks")
    h.door(0, 9, 10, "dark_oak", S)
    for x in (-3, 2):
        h.window(x, 10, 10, 2, 1, sill=None)
        h.at(x, 9, 4, "cartography_table")
        h.at(x+1, 9, 4, "bookshelf")
        h.lamp(x+1, 10, 4)
        h.stair(x, 9, 5, "spruce_stairs", S)
        h.chest(x, 9, 1, S)
        h.sleeping(x, 14, 9, "green")
    h.box(4, 9, 5, 4, 10, 8, "bookshelf")
    return h


def weavers_house():
    """Dyed bolts in the window, vats, work benches and a weaving gallery."""
    h = Canal("weavers_house", 9, 13, [26, 13])
    h.house(-4, 4, 3, "white_terracotta", "bell", 0, "warped", "brick")
    h.canopy(-4, -1, "blue")
    h.canopy(1, 4, "blue")
    for x in (-4, 4):
        h.post(x, 0, 1, 12)
    for x in (-2, 2):
        h.log(x, 9, -1, BEAM, "z")
        h.log(x, 9, -2, BEAM, "z")
        for y, cloth in ((8, "blue"), (7, "white"), (6, "blue")):
            h.at(x, y, -2, cloth+"_wool")
    # Display windows with looms and a continuous band of fabric behind.
    for x in (-3, 1):
        h.window(x, 2, 0, 3, 2, sill="dark_oak")
        h.at(x, 1, 1, "loom", facing=S)
        for dx, cloth in enumerate(("red", "white", "blue")):
            h.at(x+dx, 3, 1, cloth+"_wool")
    for z, dye in ((3, "poppy"), (5, "dandelion"), (7, "fern")):
        h.at(3, 1, z, "cauldron")
        h.cask(3, 1, z+1, W)
        h.pot(3, 2, z+1, dye)
    h.at(-1, 1, 5, "crafting_table")
    h.at(0, 1, 5, "loom", facing=N)
    h.at(1, 1, 5, "blue_wool")
    h.at(1, 2, 5, "white_carpet")
    h.hearth(-3, 11)
    h.bench(2, 1, 10)
    for z in (2, 5, 8):
        h.at(2, 5, z, "loom", facing=W)
        h.stair(1, 5, z, "spruce_stairs", W)
        h.at(3, 5, z, "blue_wool")
        h.at(3, 6, z, "white_wool")
    for x in (-3, -1, 1, 3):
        h.cask(x, 5, 10)
    h.at(0, 5, 1, "crafting_table")
    h.sleeping(-2, 11, 9, "blue")
    h.sleeping(2, 11, 9, "red")
    h.bench(1, 9, 4)
    h.chest(3, 9, 6, W)
    h.at(3, 9, 2, "bookshelf")
    h.pot(3, 10, 2, "poppy")
    return h


def harbor_saloon():
    """Public taproom below a gallery, a dining floor and two guest chambers."""
    h = Canal("harbor_saloon", 11, 14, [15], PORT)
    h.house(-5, 5, 3, "yellow_terracotta", "verandah", 0, "mangrove", "dark_oak")
    # Structural posts of the verandah continue as jambs on the upper floor.
    h.floor(-5, 5, -2, -1, y=4)
    h.rail([(x, 5, -2) for x in range(-5, 6)] + [(-5, 5, -1), (5, 5, -1)])
    h.door(0, 5, 0, "dark_oak")
    h.log(0, 4, 0, BEAM, "x")
    h.at(0, 5, -1, None)
    for x in (-5, -1, 1, 5):
        h.post(x, 0, 1, 11)
        h.log(x, 4, -2, BEAM, "z")
        h.stair(x, 3, -1, "dark_oak_stairs", S, "top")
        h.lamp(x, 3, -2, True)
    for x in (-4, 2):
        h.window(x, 2, 0, 3, 2, sill="dark_oak")
        h.window(x, 6, 0, 3, 2, sill=None)
        for dx in range(3):
            h.at(x+dx, 5, -1, None)
            h.at(x+dx, 6, -1, None)
            h.at(x+dx, 7, -1, None)
    h.canopy(-4, 4, "red", 8)
    for x in (-5, 5):
        h.post(x, -1, 5, 7)
        h.log(x, 8, -1, BEAM, "z")
        h.lamp(x, 6, -2)

    # Back bar with taps; leave the ends open for a server to pass through.
    for z in range(3, 9):
        h.cask(4, 1, z, W)
        h.at(2, 1, z, "dark_oak_planks")
        if z%2:
            h.stair(1, 1, z, "spruce_stairs", W)
    h.pot(2, 2, 4, "fern")
    h.lamp(2, 2, 8)
    h.at(4, 1, 9, "cauldron")
    h.hearth(-4, 12, "smoker")
    h.bench(-2, 1, 4)
    h.bench(-2, 1, 9)
    h.bench(2, 1, 11)
    for z in (3, 7, 11):
        h.bench(2, 5, z)
        h.at(4, 5, z, "bookshelf")
        h.lamp(4, 6, z)
    h.bench(-2, 5, 10)
    h.cask(-4, 5, 8, E)
    h.at(4, 5, 12, "crafting_table")

    # Enclosed rooms flank a common landing and front reading nook.
    h.box(-4, 9, 8, 4, 11, 8, "spruce_planks")
    h.box(0, 9, 9, 0, 11, 12, "spruce_planks")
    for x in (-3, 2):
        h.door(x, 9, 8, "spruce")
        h.pane(x, 11, 8)
        h.sleeping(x, 12, 9, "red" if x < 0 else "blue")
        h.chest(x-1, 9, 10, E)
        h.bench(x, 9, 1)
    h.box(4, 9, 3, 4, 10, 6, "bookshelf")
    h.bench(2, 9, 5)
    return h


DESIGNS = (canal_pair, keizersgracht_row, bell_gable, spice_exchange,
           weavers_house, harbor_saloon)


if __name__ == "__main__":
    houses = [make() for make in DESIGNS]
    for h in houses:
        errors, count = check(h)
        # A door may be reachable from inside and still open onto a sill.
        for (x, y, z), (block, state) in h.b.items():
            if block.endswith("_door") and state["half"] == "lower":
                dx, dz = STEP[state["facing"]]
                for sign in (-1, 1):
                    for dy in (0, 1):
                        if h.state(x+sign*dx, y+dy, z+sign*dz) != "air":
                            errors.append(("obstructed doorway", x, y, z))
        if errors:
            raise ValueError((h.id, errors))
        print(h.id, count)
    for h in houses:
        (ASSETS / (h.id + ".json")).write_text(json.dumps(h.data(), separators=(",", ":")) + "\n")
