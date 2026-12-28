"""Original working waterfronts for Terra Settlements 0.10.

Hitra's municipal vernacular guide (pp. 7–10, 11–12) informed the long
board-clad fishing stores, gable roofs, small hoisting bays, red utility
buildings and open landing edges. No external block layouts or images copied.
https://byggogbevar.no/media/6324/byggeskikkveileder-hitra-kommune.pdf
The Historic England Hastings net-shop listing informed compact storage:
https://historicengland.org.uk/listing/the-list/list-entry/1192092

For true piers floor_mask is intentionally sparse: only piles and dry
approach. DOCK's custom placement uses timber footings, not solid stone fill.
"""
import json
from pathlib import Path
import sys
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"architecture_v08"))
from homes import Home,N,E,S,W,STEP,ASSETS,BEAM,PINE,WOOD,STONE
from check_homes import routes,check
PREFIX="v07_10_port_"
SEA=["COAST","ATLANTIC","HIGHLAND","MARSH"]
CONTEXT=["hamlet","village","town","city","edge"]

class Port(Home):
    def __init__(self,name,w,d,roles,families=SEA,contexts=CONTEXT):
        super().__init__(name,w,d,families,roles,contexts)
        self.id=PREFIX+name
    def data(self):
        out=super().data()
        out["source"]="original historically informed working waterfront, Terra Settlements 0.10"
        return out
    def barrel(self,x,y,z,face=N):
        self.at(x,y,z,"barrel",facing=face,open=False)
    def lampbeam(self,x,y,z,timber=BEAM):
        self.log(x,y+1,z,timber,"x")
        self.lamp(x,y,z,True)
    def gantry(self,x0,x1,z,y=5):
        """Beam, diagonal consoles, a short iron hoist chain over clear aisle."""
        for x in (x0,x1):
            self.post(x,z,1,y,BEAM)
            self.stair(x+(1 if x==x0 else -1),y-1,z,"dark_oak_stairs",E if x==x0 else W,"top")
        for x in range(x0,x1+1):
            self.log(x,y,z,BEAM,"x")
        x=(x0+x1)//2
        for yy in (y-1,y-2): self.at(x,yy,z,"iron_chain",axis="y",waterlogged=False)
        self.at(x,y-3,z,"iron_bars",north=False,south=False,east=False,west=False,waterlogged=False)
    def wall_lamp(self,x,y,z):
        self.slab(x,y+1,z,"dark_oak_slab")
        self.lamp(x,y,z,True)
    def sheltered_rack(self,x0,x1,z,y):
        for x in (x0,x1):
            self.post(x,z,1,y)
        for x in range(x0,x1+1):
            self.log(x,y,z,BEAM,"x")
        for x in range(x0+1,x1):
            for yy in range(y-2,y):
                self.at(x,yy,z,"iron_bars",north=False,south=False,east=True,west=True,waterlogged=False)
        # Net rail is cloth and metal, not cobweb (does not slow villagers).

def rorbu():
    h=Port("rorbu",13,15,[20])
    # Red painted vertical cladding over stone plinth: a compact fisher
    # dwelling + covered working yard, NOT a merchant mansion.
    h.floor(-6,2,0,12,WOOD,"cobblestone")
    h.walls(-6,2,0,12,1,3,"red_terracotta")
    h.frame(-6,2,0,12,"red_terracotta",y=4,beam="stripped_spruce_log")
    for x,z in [(-6,0),(2,0),(-6,12),(2,12)]:
        h.post(x,z,1,7,"stripped_spruce_log")
    for z in (0,12):
        for x in (-5,-3,-1,1):
            for y in (1,2,3,5,6,7):
                h.at(x,y,z,"mangrove_planks")
    for z in (2,4,6,8,10):
        for y in (1,2,3,5,6,7): h.at(-6,y,z,"mangrove_planks")
    # Bare stone below the painted wall, localized sea splash on back corner.
    for x in (-6,2):
        for z in range(13):
            h.at(x,0,z,"mossy_cobblestone" if z>9 else "andesite")
    for x in range(-5,2):
        for z in (0,12): h.at(x,0,z,"andesite")
    h.eaves(-6,2,0,12,8,"z","deepslate_tile","red_terracotta","spruce")
    # White window heads on red cladding, not a row of flowerpots.
    h.entrance("spruce")
    h.window(-4,2,0,2,1,N,"birch","birch")
    h.window(-4,5,0,2,2,N,"birch","birch")
    h.window(0,5,0,1,2,N,None,"birch")
    h.window(-2,9,0,1,1,N,None,"birch")
    for z in (3,8):
        h.window(-6,2,z,2,1,W,None,"spruce")
        h.window(-6,5,z,1,2,W,None,"birch")
    h.window(2,5,5,2,1,E,None,"birch")
    h.window(-4,2,12,1,1,S,"birch","birch")
    h.window(-4,5,12,2,1,S,None,"birch")
    h.window(0,5,12,1,2,S,None,"birch")
    # Street side wooden landing.
    h.floor(-1,1,-1,-1,WOOD)
    h.slab(-1,3,-2,"spruce_slab")
    h.slab(0,3,-2,"spruce_slab")
    h.slab(1,3,-2,"spruce_slab")
    # Working yard open to the street, straight access to dry sorting
    # counter and smoker. Connected via a door, no trapped storage.
    h.floor(3,6,3,13,WOOD,"cobblestone")
    h.door(2,1,6,"spruce",E)
    for z in (3,8,13):
        for x in (3,6): h.post(x,z,1,4,BEAM)
        for x in range(3,7): h.log(x,4,z,BEAM,"x")
    for z in range(2,15):
        for x in range(3,8):
            y=6-(x-3)//2
            # Alternating half-height courses of a shingle shed roof.
            if (x-3)%2==0: h.at(x,y,z,"dark_oak_planks")
            else: h.slab(x,y,z,"dark_oak_slab")
    for z in (4,9,13):
        h.log(6,4,z,BEAM,"z")
    for z in (5,10):
        h.lamp(3,5,z,True)
    h.sheltered_rack(3,6,13,4)
    h.at(5,1,10,"smoker",facing=W,lit=False)
    h.barrel(5,1,11,W)
    h.at(5,1,5,"crafting_table")
    h.barrel(3,1,10,E)
    h.chest(3,1,12,E)
    # Main living and fish processing rooms.
    h.stairs(-5,2)
    h.hearth(-3,11,"furnace")
    h.barrel(1,1,2,W)
    h.at(1,1,9,"crafting_table")
    h.at(-2,1,8,"cauldron")
    h.bed(-5,5,10,"white",S)
    h.bed(-1,5,10,"blue",S)
    h.chest(-3,5,9)
    h.at(1,5,10,"bookshelf")
    h.bench(-2,5,4)
    h.lampbeam(-3,6,5)
    h.spawn=[0,1,3]
    return h

def brygge():
    h=Port("brygge",13,17,[21],["COAST","ATLANTIC","HIGHLAND","MARSH","VALLEY"],["town","city","edge","village"])
    # Long warehouse with open cargo hall, partly open upper loft.
    # The bulk is dark vertical timber; window area intentionally small.
    h.floor(-5,5,0,14,WOOD,"cobblestone")
    h.walls(-5,5,0,14,1,3,"dark_oak_planks")
    h.walls(-5,5,0,14,4,8,"spruce_planks")
    for x in (-5,-2,2,5):
        for z in (0,14): h.post(x,z,1,8,BEAM)
    for z in (3,7,11):
        for x in (-5,5): h.post(x,z,1,8,BEAM)
    for z in (0,14):
        for x in range(-5,6): h.log(x,4,z,BEAM,"x")
    for x in (-5,5):
        for z in range(1,14): h.log(x,4,z,BEAM,"z")
    h.floor(-5,5,0,14,y=4)
    # Open loading gap reaching from floor to hoisting loft.
    for x in (-1,0,1):
        for z in (2,3,4,5,6):
            h.at(x,4,z,None)
    h.rail([(x,5,z) for x in (-2,2) for z in range(2,7)]+[(x,5,6) for x in (-1,0,1)])
    h.eaves(-5,5,0,14,9,"z","brick","spruce_planks","dark_oak")
    h.entrance("dark_oak")
    # Loading front framed by recessed timber and stone bollards.
    h.door(-3,1,0,"spruce",N)
    h.door(3,1,0,"spruce",N)
    for x in (-4,4):
        h.at(x,0,-1,"stone_bricks")
        h.fence(x,1,-1,"spruce")
    for z in (4,9):
        h.window(-5,2,z,1,1,W,None,"stone_brick")
        h.window(5,2,z,1,1,E,None,"stone_brick")
        h.window(-5,6,z,2,1,W,None,"spruce")
        h.window(5,6,z,2,1,E,None,"spruce")
    h.window(-4,6,0,1,2,N,"spruce","spruce")
    h.window(3,6,0,1,2,N,"spruce","spruce")
    h.window(-3,6,14,1,2,S,None,"spruce")
    h.window(2,6,14,1,2,S,None,"spruce")
    # Real gable-front cargo hatch and hood: upper opening has deck railing,
    # hoist extends under the timber hood rather than from a decorative roof.
    for y in (5,6):
        for x in (-1,1):h.trap(x,y,0,"spruce",N,open=True)
    h.door(0,5,0,"spruce",N)
    for x in (-1,0,1):h.log(x,7,0,BEAM,"x")
    for x in (-1,0,1): h.at(x,4,-1,WOOD)
    h.rail([(x,5,-1) for x in (-1,0,1)],"dark_oak")
    for z in (-2,-1):
        for x in (-2,-1,0,1,2):
            h.stair(x,10-abs(x),z,"brick_stairs",E if x<0 else W) if x else h.slab(0,10,z,"brick_slab")
    for z in (-2,-1,0): h.log(0,8,z,BEAM,"z")
    for y in (5,6,7): h.at(0,y,-2,"iron_chain",axis="y",waterlogged=False)
    h.at(0,4,-2,"iron_bars",north=False,south=False,east=False,west=False,waterlogged=False)
    # Loading work yard and lean-to at one side, back door for hand carts.
    h.floor(6,6,4,12,WOOD)
    h.door(5,1,12,"spruce",E)
    for z in (4,8,12): h.post(6,z,1,4,BEAM)
    for z in range(3,14):
        h.at(5,5,z,"dark_oak_planks")
        h.slab(6,5,z,"dark_oak_slab")
        h.at(7,4,z,"dark_oak_planks")
    h.stairs(-4,7)
    h.barrel(-4,1,3,E)
    h.barrel(4,1,3,W)
    h.barrel(4,1,4,W)
    h.barrel(4,1,7,W)
    h.chest(4,1,10,W)
    h.at(-4,1,12,"crafting_table")
    h.at(2,1,13,"cartography_table")
    h.barrel(3,1,13,N)
    h.chest(-3,5,13,N)
    h.barrel(-2,5,13,N)
    h.barrel(4,5,11,W)
    h.chest(4,5,12,W)
    h.lampbeam(3,7,5)
    h.lampbeam(-3,7,6)
    h.lampbeam(0,3,10)
    h.spawn=[0,1,2]
    return h

def deck(h,rows,piles):
    """The deck is open water beneath, only pile x,z locations in floor_mask."""
    for z,left,right in rows:
        for x in range(left,right+1):
            # Longitudinal walk planks alternate with weathered transverse
            # joists at the structural pile bents. Not a random block mosaic.
            h.at(x,0,z,"dark_oak_planks" if x in (left,right) and z>=4 else WOOD)
    for x,z in piles:
        h.mask.add((x,z));h.log(x,0,z,PINE)
    for x in (-1,0,1):
        h.mask.add((x,0));h.at(x,0,0,"spruce_planks")

def bollard(h,x,z):
    h.log(x,1,z,BEAM)
    h.trap(x,2,z,"dark_oak",N,open=False)

def landing(h,x,z,side):
    """Ladder below deck, next to designated timber pile and open boat berth."""
    dx,dz=STEP[side]
    for y in (-2,-1,0):h.at(x+dx,y,z+dz,"ladder",facing=side,waterlogged=y<0)

def fishing_pier():
    h=Port("fishing_pier",5,13,[8],["ANY"])
    ranges=[(z,-1,1) if z<5 else (z,-2,2) if z<9 else (z,-2,1) if z<11 else (z,-1,1) for z in range(13)]
    piles=[(x,z) for z in (2,5,8,11) for x in (-1,1)]
    piles += [(-2,6),(2,6),(-2,9)]
    deck(h,ranges,piles)
    # Short narrow gangway opens into a fish sorting deck; on right,
    # a side alcove for boarding, on left net basket and overhead shade.
    for x,z in [(-2,5),(-2,8)]:
        h.post(x,z,1,4,BEAM)
    for z in range(5,9):
        h.log(-2,4,z,BEAM,"z")
        h.at(-2,5,z,"dark_oak_planks")
        h.slab(-1,5,z,"dark_oak_slab")
    # Knee braces stabilize the small cantilever and create a real post-and-
    # beam shelter instead of a disconnected cap.
    for z in (5,8): h.stair(-1,3,z,"dark_oak_stairs",E,"top")
    h.sheltered_rack(-2,-2,8,4)
    h.barrel(-2,1,7,E)
    h.chest(-2,1,6,E)
    # Net float floats and fish basket rest on a raised working bench.
    h.at(2,1,7,"spruce_planks")
    h.trap(2,2,7,"spruce",N,open=False)
    h.lamp(-2,3,5,True)
    for x,z in [(1,2),(-1,2),(2,5),(-2,9),(1,11),(-1,11)]:
        bollard(h,x,z)
    landing(h,2,6,E)
    landing(h,-2,9,W)
    # Tie rails constrain the dead end but leave boarding faces open.
    h.rail([(-1,1,12),(0,1,12),(1,1,12)],"spruce")
    h.spawn=[0,1,3]
    return h

def trade_wharf():
    h=Port("trade_wharf",9,17,[8],["ANY"],["town","city"])
    ranges=[(z,-1,1) if z<4 else (z,-3,3) if z<8 else (z,-4,4) if z<14 else (z,-3,4) if z<16 else (z,-2,4) for z in range(17)]
    piles=[(x,z) for z in (2,5,8,11,14,16) for x in (-1,1)] + [(x,z) for z in (5,8,11,14) for x in (-3,3)] + [(-4,8),(-4,11),(4,8),(4,11),(4,14)]
    deck(h,ranges,piles)
    # A proper working pavilion and loading hoist, with two distinct
    # roofed loading bays on one face and an unobstructed other side.
    for z in (7,11,13):
        for x in (-4,-1): h.post(x,z,1,4,BEAM)
        for x in range(-4,0): h.log(x,4,z,BEAM,"x")
        h.stair(-3,3,z,"dark_oak_stairs",E,"top")
        h.stair(-2,3,z,"dark_oak_stairs",W,"top")
    for z in range(6,15):
        for x in range(-4,0):
            y=6 if x in (-3,-2) else 5
            h.stair(x,y,z,"deepslate_tile_stairs",E if x<=-3 else W)
            if x in (-3,-2): h.at(x,y-1,z,"deepslate_tiles")
    h.lampbeam(-3,3,9)
    h.lampbeam(-3,3,12)
    h.barrel(-3,1,8,E);h.chest(-3,1,10,E)
    h.barrel(-3,1,12,E);h.at(-2,1,13,"crafting_table")
    h.sheltered_rack(-4,-1,13,4)
    # Cargo gantry on the right, but chain stops above walking height.
    h.gantry(1,4,11,7)
    h.barrel(3,1,12,W)
    h.chest(3,1,9,W)
    h.barrel(4,1,13,W)
    # Small sealed wicker-style cargo boxes next to sorting bench.
    h.at(-4,1,9,"oak_planks")
    h.trap(-4,2,9,"oak",N,open=False)
    h.at(4,1,10,"spruce_planks")
    h.trap(4,2,10,"spruce",N,open=False)
    h.lamp(4,2,13)
    for x,z in [(-1,2),(1,2),(-3,5),(3,5),(-4,8),(4,8),(-4,11),(4,11),(4,14),(-3,14),(4,16),(-2,16)]:
        if h.state(x,1,z)=="air": bollard(h,x,z)
    # Open side berths, timber piles naturally extend through water.
    landing(h,-4,8,W)
    landing(h,4,8,E)
    landing(h,4,14,E)
    h.rail([(x,1,16) for x in range(-1,4)],"spruce")
    h.spawn=[0,1,3]
    return h

DESIGNS=(rorbu,brygge,fishing_pier,trade_wharf)

def validate(h):
    issues,counts=check(h)
    dock=h.roles==[8]
    exempt=set()
    if dock:exempt|={("spawn",),("street door",),("no beds",)}
    if h.roles==[21]:exempt.add(("no beds",))
    issues=[i for i in issues if i not in exempt]
    assert not issues,(h.id,issues)
    reach=routes(h)
    assert tuple(h.spawn) in reach, (h.id,"spawn route")
    if dock:
        deck_cells={(x,z) for (x,y,z),(b,p) in h.b.items() if y==0 and b in (WOOD,PINE,"dark_oak_planks")}
        assert len(h.mask) < len(deck_cells)*0.4,(h.id,"too many piles")
        assert any(z==h.d-2 for x,y,z in reach if y==1),(h.id,"end inaccessible")
        for (x,y,z),(b,p) in h.b.items():
            if b=="ladder":
                dx,dz=STEP[p["facing"]]
                assert (x-dx,z-dz) in h.mask,(h.id,"ladder missing pile")
    return dict(counts)

if __name__=="__main__":
    for design in DESIGNS:
        h=design()
        result=validate(h)
        (ASSETS/(h.id+".json")).write_text(json.dumps(h.data(),separators=(",",":"))+"\n")
        print(h.id,h.w,h.d,h.data()["height"],len(h.b),len(h.mask),result)
