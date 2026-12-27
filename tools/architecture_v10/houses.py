"""Terra Settlements 0.10: original inhabitable street and rural architecture.

Design notes: Dutch narrow plots and stepped gables, Southampton medieval
merchant-house plans, Alpine farmhouses of Ballenberg/Matten, Highland
longhouse/croft guidance. No third-party block schematics are copied.
Rebuild: python tools/architecture_v10/houses.py
"""
from pathlib import Path
import sys, json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"architecture_v08"))
from homes import Home, ASSETS, N,E,S,W, STEP, BEAM,PINE,PLASTER,SLATE,ALPS,SEA
from check_homes import check
PREFIX="v07_10_house_"
URBAN=["VALLEY","BIRCH","DARKWOOD","CHERRY","COAST","ATLANTIC","MARSH"]
CITY=["town","city"]
VILLAGE=["hamlet","village","town","edge"]
TERRA=["ALPINE","TAIGA","SNOW","VALLEY"]

class House10(Home):
    def __init__(self,id,w,d,families,roles,contexts):
        super().__init__(id,w,d,families,roles,contexts)
        self.id=PREFIX+id
    def data(self):
        # Native lanterns require a sturdy underside, even when an adjacent
        # window lintel or canopy has changed the original attachment.
        for (x,y,z),(block,state) in list(self.b.items()):
            if block=="lantern" and state.get("hanging")=="true":
                support=self.state(x,y+1,z)
                if support.endswith("_stairs") or support=="air" or (support.endswith("_slab") and self.b[x,y+1,z][1].get("type")!="bottom"):
                    self.log(x,y+1,z,BEAM,"x")
        q=super().data()
        q["source"]="original street and vernacular homes, Terra Settlements 0.10"
        return q
    def pier(self,x,z,y0,y1,block="polished_andesite"):
        self.box(x,y0,z,x,y1,z,block)
    def molding(self,a,b,y,z,kind="stone_brick",out=-1):
        for x in range(a,b+1):
            self.slab(x,y,z+out,kind+"_slab","top")
    def sash(self,x,y,z,width=1,height=2,facing=N,trim="stone_brick",glass="glass_pane"):
        self.window(x,y,z,width,height,facing,sill=trim,glass=glass)
        dx,dz=STEP[facing]
        for k in range(width):
            u,v=x+k*abs(dz),z+k*abs(dx)
            self.stair(u+dx,y+height,v+dz,trim+"_stairs",{N:S,S:N,E:W,W:E}[facing],"top")
    def sill_lamp(self,x,y,z,face=N):
        dx,dz=STEP[face]
        self.slab(x+dx,y+1,z+dz,"dark_oak_slab","bottom")
        self.lamp(x+dx,y,z+dz,True)
    def table(self,x,y,z,wood="oak"):
        self.fence(x,y,z,wood)
        self.at(x,y+1,z,wood+"_pressure_plate",powered=False)
    def barrel(self,x,y,z,face=N):
        self.at(x,y,z,"barrel",facing=face,open=False)
    def shelf(self,x,y,z,wood="spruce"):
        self.at(x,y,z,"bookshelf")
        self.slab(x,y+1,z,wood+"_slab")
    def floorboard(self,x0,x1,z0,z1,y=4):
        self.floor(x0,x1,z0,z1,y=y)
        for z in range(z0+3,z1,4):
            for x in range(x0,x1+1):self.log(x,y,z,PINE,"x")
    def upper(self,x0,x1,z0,z1,story,wall,timber=None):
        self.floorboard(x0,x1,z0,z1,story)
        self.walls(x0,x1,z0,z1,story+1,story+3,wall,timber)
    def porch(self,x0,x1,z=0,wood="spruce"):
        for x in range(x0,x1+1):
            self.stair(x,3,z-1,wood+"_stairs",S)
            self.slab(x,3,z-2,wood+"_slab","top")
        for x in (x0,x1):
            self.stair(x,2,z-1,wood+"_stairs",S,"top")
    def entry(self,wood="dark_oak"):
        self.door(0,1,0,wood)
        self.log(0,3,0,BEAM,"x")
        self.sill_lamp(1,2,0)
    def upper_rooms(self,left,right,back,trade="loom",floors=2):
        """Stairs hugging left, workplace on other side, real separate sleeping rooms."""
        # One continuous stair shaft; preserve landing and route through each floor.
        for y in range(0,floors*4-4,4): self.stairs(left+1,3,y)
        self.at(right-1,1,4,trade,**({"facing":W} if trade in ("loom","stonecutter") else {}))
        self.barrel(right-1,1,5,W)
        self.at(right-1,1,7,"crafting_table")
        self.chest(right-1,1,back-2,W)
        self.at(left+1,1,back-1,"furnace",facing=N,lit=False)
        self.at(left+2,1,back-1,"crafting_table")
        self.lamp(left+2,2,back-1)
        self.table(1,1,2)
        for y in range(5,floors*4,4):
            self.bed(left+2,y,back-2,"blue" if y==5 else "white",S)
            self.at(right-1,y,back-1,"bookshelf")
            self.chest(right-1,y,1,W)
            self.lamp(0,y+2,2,True)
            if self.state(0,y+3,2)=="air":self.log(0,y+3,2,PINE,"x")
            if right-left >= 7:
                self.bed(right-2,y,back-3,"red",S)
        self.lamp(-1,3,2,True)
        self.lamp(0,3,back-2,True)
    def full_flue(self,x,z,y0=1):
        h=max(y for u,y,v in self.b if u==x and v==z)
        self.box(x,y0,z,x,h+1,z,"bricks")
        self.at(x,h+2,z,"bricks")
        self.slab(x,h+3,z,"brick_slab")
        for u in (-1,1):self.stair(x+u,h+2,z,"brick_stairs",E if u<0 else W,"top")

def dutch_brewery():
    # Narrow deep plot, true rear bottling room, two upper living floors.
    h=House10("delft_brewer",9,15,URBAN,[13,14],CITY)
    a,b,c=-4,4,14
    h.base(a,b,0,c,"bricks",h=3,corners="stone_bricks")
    for y in (4,8):h.upper(a,b,0,c,y,"bricks")
    h.walls(a,b,0,c,12,12,"bricks")
    h.eaves(a,b,0,c,12,"z",SLATE,"bricks",side=0,lip=0)
    # Broad shoulder courses and a raised stepped gable; no arbitrary trim lattice.
    for x in range(a,b+1):
        rise=min(x-a,b-x)
        top=12+rise+(2 if rise>=3 else 0)
        h.box(x,12,0,x,top,0,"bricks")
        h.slab(x,top+1,0,"smooth_sandstone_slab")
    h.at(0,17,0,"chiseled_stone_bricks")
    h.window(0,13,0,1,2,sill="stone_brick",glass="glass_pane")
    for y in (5,9):
        for x in (-2,1):
            h.sash(x,y+1,0,2,2,trim="smooth_sandstone")
        h.molding(a,b,y-1,0,"smooth_sandstone")
        for z in (4,10):
            h.window(a,y+1,z,1,2,W,sill="stone_brick",glass="glass_pane")
            h.window(b,y+1,z,1,2,E,sill="stone_brick",glass="glass_pane")
        h.window(-1,y+1,c,2,2,S,glass="glass_pane")
    h.entry("spruce")
    for x in (-3,1):
        h.sash(x,1,0,2,2,trim="stone_brick")
    # Stout carved brackets under narrow awning, loading hoist in gable.
    for x in (-4,-3,-2,-1):
        h.stair(x,3,-1,"spruce_stairs",S)
        h.slab(x,3,-2,"spruce_slab")
    h.log(0,16,-1,BEAM,"z");h.log(0,16,-2,BEAM,"z")
    h.at(0,15,-2,"iron_chain",axis="y",waterlogged=False)
    h.upper_rooms(a,b,c,"brewing_stand",3)
    for x in (1,2,3):h.barrel(x,1,11)
    h.full_flue(3,13)
    # Restore clear adjacent brewing work surface.
    h.at(3,1,13,"smoker",facing=W,lit=False)
    return h

def merchant_mansard():
    # Wider high-status townhouse has low mansard-shaped cap, not another tall gable.
    h=House10("brussels_cloth_merchant",11,15,URBAN,[13,14,26],CITY)
    a,b,c=-5,5,14
    h.base(a,b,0,c,"tuff_bricks",h=3,corners="polished_andesite")
    for y in (4,8): h.upper(a,b,0,c,y,"light_gray_terracotta")
    h.walls(a,b,0,c,12,12,"polished_andesite")
    # Closed mansard: steep lower flanks, shallow top and a smaller skylight.
    for x in range(a,b+1):
        r=min(x-a,b-x)
        top=13+min(r,2)*2+(max(0,r-2)//2)
        for z in range(-1,c+2):
            h.at(x,top-1,z,"deepslate_tiles")
            if r>0:h.at(x,top-2,z,"deepslate_tiles")
            h.stair(x,top,z,"deepslate_tile_stairs",E if x<0 else W) if r<3 else h.at(x,top,z,"deepslate_tiles")
        for z in (0,c):h.box(x,12,z,x,top-2,z,"light_gray_terracotta")
    for x in (-3,2):
        h.box(x,13,0,x+1,15,0,"calcite")
        h.window(x,14,0,2,1,sill="stone_brick",glass="glass_pane")
        h.slab(x,16,0,"stone_brick_slab");h.slab(x+1,16,0,"stone_brick_slab")
    # First floor is dressed shop masonry; upper façades calm plaster with large sash on middle.
    h.entry()
    for x in (-4,1):h.sash(x,1,0,3,2,trim="stone_brick")
    for y in (5,9):
        for x in (-4,-1,2):
            h.sash(x,y+1,0,2,2,trim="stone_brick")
        for x in (-2,1,4):
            h.pier(x,0,y,y+3,"polished_andesite")
        for x in (-4,-1,2):
            h.stair(x,y+3,-1,"stone_brick_stairs",S,"top")
            h.stair(x+1,y+3,-1,"stone_brick_stairs",S,"top")
        for side,face in ((a,W),(b,E)):
            for z in (3,8,11):h.window(side,y+1,z,1,2,face,sill="stone_brick",glass="glass_pane")
        h.window(-2,y+1,c,2,2,S,glass="glass_pane")
        h.molding(a,b,y-1,0,"stone_brick")
    # Muscular stone pilasters; timber side yard loading door at back.
    for x in (a,b):
        h.pier(x,0,1,11)
        for y in (1,3,5,7,9,11):h.at(x,y,0,"stone_bricks")
    for x in (-5,-4,-3):
        h.at(x,4,-1,"green_wool" if x==-4 else "white_wool")
        h.slab(x,4,-2,"spruce_slab")
    # Recessed balcony on middle story, projecting ironwork rail only here.
    h.floor(-2,2,-2,-1,"dark_oak_planks",y=4)
    for x in (-2,2):h.stair(x,3,-1,"stone_brick_stairs",S,"top")
    h.door(0,5,0,"dark_oak")
    h.rail([(x,5,-2) for x in range(-2,3)]+[(-2,5,-1),(2,5,-1)],"dark_oak")
    h.upper_rooms(a,b,c,"loom",3)
    h.at(3,1,9,"loom",facing=W)
    h.barrel(4,1,10,W)
    h.full_flue(4,13)
    h.at(4,1,13,"furnace",facing=W,lit=False)
    return h

def tudor_apothecary():
    # Medieval mixed-use house: narrow shop downstairs and one dominant
    # jettied timber story, roof perpendicular to the street.
    h=House10("chester_apothecary",9,13,URBAN+["ALPINE","HIGHLAND"],[13,27],CITY)
    a,b,c=-4,4,12
    h.base(a,b,0,c,"stone_bricks",h=3)
    h.floorboard(a,b,-1,c,4)
    h.walls(a,b,-1,c,5,7,"calcite",BEAM)
    for x in (-4,0,4):
        h.log(x,4,-1,BEAM,"z")
        h.stair(x,3,-1,"dark_oak_stairs",S,"top")
        h.box(x,5,-1,x,7,-1,BEAM,axis="y")
    for x in range(a,b+1):h.log(x,8,-1,BEAM,"x")
    h.eaves(a,b,-1,c,8,"z","dark_oak","calcite",side=1,lip=1,steep=True)
    # Central projecting oriel cut out of timber bay. Side braces and bay sill.
    h.floor(-1,2,-2,-2,"dark_oak_planks",y=5)
    for x in (-1,2):
        h.log(x,6,-2,BEAM)
        h.log(x,7,-2,BEAM)
        h.stair(x,4,-2,"dark_oak_stairs",S,"top")
    for x in (0,1):h.window(x,6,-2,1,2,sill=None,glass="glass_pane")
    h.box(0,6,-1,1,7,-1,None)
    for x in range(-2,4):h.slab(x,8,-2,"dark_oak_slab","top")
    h.window(-3,6,-1,2,1,sill="dark_oak",glass="glass_pane")
    h.log(0,9,-1,BEAM)
    h.log(0,10,-1,BEAM)
    h.window(0,11,-1,1,1,sill="dark_oak",glass="glass_pane")
    for x,y in ((-3,9),(-2,10),(-1,11),(3,9),(2,10),(1,11)):
        h.log(x,y,-1,BEAM,"x")
    for x in (-3,-2,2,3):h.log(x,8,-1,BEAM,"x")
    h.window(3,6,-1,1,1,sill="dark_oak",glass="glass_pane")
    for x,f in ((a,W),(b,E)):
        h.window(x,2,5,1,1,f,sill="stone_brick",glass="glass_pane")
        h.window(x,6,3,2,1,f,shutters="spruce",sill="spruce",glass="glass_pane")
        h.window(x,6,9,1,2,f,sill="spruce",glass="glass_pane")
    h.window(-1,2,c,2,1,S,sill="stone_brick")
    h.window(-2,6,c,2,1,S,sill="spruce")
    h.entry("dark_oak")
    h.sash(-3,1,0,2,2,trim="stone_brick")
    h.sash(2,2,0,1,1,trim="stone_brick")
    # Herbs, barrels, tiny counter, upstairs living. Not a mirrored generic workshop.
    h.upper_rooms(a,b,c,"brewing_stand",2)
    h.at(3,1,4,"brewing_stand")
    h.at(3,1,5,"cauldron")
    h.barrel(3,1,6,W)
    h.at(3,1,9,"bookshelf");h.pot(3,2,9,"fern")
    h.at(-3,1,1,"bookshelf");h.pot(-3,2,1,"dandelion")
    h.full_flue(3,11)
    h.at(3,1,11,"furnace",facing=W,lit=False)
    return h

def worker_terrace():
    # Lower single-story, irregular front: a worker and a seamstress share
    # the service garden but have separate rooms and entrances.
    h=House10("york_worker_duplex",13,13,URBAN+["HIGHLAND"],[13,26,29],["village","town","city","edge"])
    h.base(-6,0,0,9,"bricks",h=3)
    h.base(0,6,1,10,"white_terracotta",h=4)
    h.eaves(-6,0,0,9,4,"x","brick","bricks",side=1,lip=1)
    h.eaves(0,6,1,10,5,"z",SLATE,"white_terracotta",side=0,lip=0)
    # Central vestibule/side entry, two genuine households through shared passage.
    h.floor(-1,1,-1,1,"stone_bricks")
    h.box(0,1,1,0,2,1,None)
    h.door(0,1,0,"spruce")
    h.door(1,1,1,"spruce")
    h.box(0,1,6,0,2,6,None);h.door(0,1,6,"spruce",E)
    h.sash(-5,2,0,2,1,trim="stone_brick")
    h.sash(-2,2,0,1,1,trim="stone_brick")
    h.window(3,2,1,2,1,shutters="spruce",glass="glass_pane")
    h.window(3,5,1,1,1,sill="dark_oak",glass="glass_pane")
    for x in range(1,7):h.at(x,1,1,"cobblestone") if x!=1 else None
    for z in range(2,10):h.at(6,1,z,"cobblestone")
    h.pier(-6,0,1,3,"stone_bricks")
    # Visible cottage masonry splash zone rather than stripes of random weathering.
    for z in (2,3,4):h.at(-6,1,z,"mossy_cobblestone")
    for x,f in ((-6,W),(6,E)):
        for z in (3,7):h.window(x,2,z,1,1,f,shutters="spruce",glass="glass_pane")
    h.window(-4,2,9,2,1,S,sill="stone_brick")
    h.window(3,2,10,1,1,S)
    # Small entry canopy, chicken-coop shelter and one kitchen garden plot.
    for x in (-1,0,1):h.stair(x,4,-1,"spruce_stairs",S)
    h.floor(-5,-2,10,11,"coarse_dirt")
    for x in (-5,-2):
        h.log(x,1,11,PINE)
        h.slab(x,2,11,"spruce_slab","top")
    h.floor(2,5,11,12,"coarse_dirt")
    h.door(3,1,10,"spruce",S)
    h.at(3,1,11,None)
    for x in (2,4):h.at(x,1,12,"barrel",facing=N,open=False)
    h.bed(-4,1,7,"red",S);h.bed(4,1,8,"blue",S)
    h.at(-5,1,3,"crafting_table");h.chest(-5,1,2,E)
    h.at(5,1,4,"loom",facing=W);h.chest(5,1,5,W)
    h.full_flue(-5,8);h.at(-5,1,8,"furnace",facing=E,lit=False)
    h.full_flue(5,9);h.at(5,1,9,"smoker",facing=W,lit=False)
    h.table(-3,1,4);h.table(3,1,4)
    h.lamp(-3,2,3,True);h.at(-3,3,3,"spruce_planks")
    h.lamp(3,2,3,True);h.at(3,3,3,"spruce_planks")
    h.spawn=[-1,1,2]
    h.box(-1,1,1,-1,2,1,None)
    return h

def alpine_woodcarver():
    # Stone ground floor, long shallow eaves and side workshop under secondary roof.
    h=House10("emmental_woodcarver",13,15,TERRA,[29,18],VILLAGE+["city"])
    a,b,c=-6,2,13
    h.base(a,b,0,c,"cobblestone",h=3,corners="stone_bricks")
    h.upper(a,b,0,c,4,"spruce_planks",PINE)
    h.chalet_roof(a,b,0,c,8,1,SLATE)
    for x in range(a,b+1):h.log(x,4,0,BEAM,"x");h.log(x,7,0,PINE,"x")
    for z in range(0,c+1):
        h.log(a,4,z,BEAM,"z");h.log(a,7,z,PINE,"z")
    for x in (-6,-2,2):
        h.box(x,5,0,x,7,0,PINE,axis="y")
    for z in (4,9): h.post(a,z,5,7,PINE)
    # Secondary side wing partly open as a woodcutting shop, set back.
    h.floor(3,6,5,12)
    for z in (5,9,12):
        h.post(6,z,1,3,PINE);h.log(6,4,z,PINE,"z")
    h.box(3,1,12,6,3,12,"spruce_planks")
    for x in range(3,8):
        top=6-(x-3)//2
        for z in range(4,14):
            h.at(x,top,z,"deepslate_tiles" if x%2==0 else "dark_oak_planks")
            if x%2:h.slab(x,top+1,z,"deepslate_tile_slab")
    h.door(2,1,8,"spruce",E)
    h.entry("spruce")
    for x in (-5,-3):
        h.window(x,2,0,1,1,shutters="spruce",glass="glass_pane",sill="stone_brick")
    h.window(-4,6,0,2,1,shutters="mangrove",glass="glass_pane")
    h.window(0,6,0,1,1,glass="glass_pane")
    # Small upper gallery only on south aspect, sheltered by roof overhang.
    h.floor(-4,1,-2,-1,"spruce_planks",y=4)
    h.door(-1,5,0,"spruce")
    for x in (-4,1):h.stair(x,3,-1,"spruce_stairs",S,"top")
    h.rail([(x,5,-2) for x in range(-4,2)]+[(-4,5,-1),(1,5,-1)],"spruce")
    for x in (-4,1):
        h.at(x,5,-2,"spruce_planks");h.pot(x,6,-2,"poppy")
    for z in (3,8):
        h.window(a,2,z,2,1,W,sill="stone_brick")
        h.window(a,6,z,2,1,W,shutters="spruce",glass="glass_pane")
    h.window(-3,2,c,1,1,S,sill="stone_brick")
    h.window(-2,6,c,2,1,S,glass="glass_pane")
    h.stairs(-5,3)
    h.bed(-3,5,11,"blue",S);h.bed(0,5,10,"white",S)
    h.chest(1,5,2,W);h.at(-4,5,10,"bookshelf")
    h.lamp(-1,7,3,True);h.at(-1,8,3,"spruce_planks")
    h.full_flue(-5,12);h.at(-5,1,12,"furnace",facing=N,lit=False)
    h.at(-4,1,12,"crafting_table");h.chest(-3,1,12,S)
    h.table(-2,1,5)
    h.at(5,1,8,"stonecutter",facing=W)
    h.at(5,1,10,"crafting_table")
    h.barrel(5,1,11,W)
    for z in (5,6,7):h.log(6,1,z,"spruce_log","z")
    h.log(6,2,5,"spruce_log","z")
    return h

def atlantic_croft():
    # One low asymmetric limewashed croft, deep stone walls and a separate
    # attached lower roof over the service wing. No alpine balconies here.
    h=House10("hebridean_spinner",11,15,SEA+["SNOW"],[29,26],VILLAGE)
    a,b,c=-5,2,13
    h.base(a,b,0,c,"calcite",h=3,corners="cobblestone")
    h.eaves(a,b,0,c,4,"z",SLATE,"calcite",side=0,lip=1)
    h.base(2,5,4,12,"andesite",h=2)
    h.eaves(3,5,4,12,3,"z","dark_oak","andesite",side=0,lip=1)
    h.door(2,1,8,"spruce",E)
    h.entry("spruce")
    h.window(-4,2,0,1,1,shutters="spruce",glass="glass_pane",sill="stone_brick")
    h.window(-2,4,0,1,1,sill="stone_brick",glass="glass_pane")
    for x in (a,b):
        for y in (1,3):h.at(x,y,0,"andesite")
    for z in (3,8,11):
        h.window(a,2,z,1,1,W,sill="stone_brick",glass="glass_pane")
    h.window(-2,2,c,1,1,S,sill="stone_brick")
    h.window(5,2,8,1,1,E,sill="stone_brick")
    for x in (-1,0,1):h.stair(x,3,-1,"stone_brick_stairs",S)
    h.full_flue(-4,12);h.at(-4,1,12,"furnace",facing=N,lit=False)
    h.at(-3,1,12,"crafting_table")
    h.bed(-3,1,9,"white",S);h.bed(0,1,11,"red",S)
    h.chest(-4,1,2,E);h.table(-2,1,4)
    h.at(4,1,6,"loom",facing=W);h.barrel(4,1,10,W)
    h.at(4,1,11,"crafting_table")
    h.lamp(-2,3,5,True);h.at(-2,4,5,"spruce_planks")
    # Small wall-enclosed patch for dry firewood, not identical flower boxes.
    h.floor(3,5,1,2,"coarse_dirt")
    for x in (4,5):
        h.log(x,1,1,"spruce_log","x")
        h.log(x,1,2,"spruce_log","x")
    h.at(5,2,1,"stone_brick_slab",type="bottom",waterlogged=False)
    for z in (1,2):h.at(3,1,z,"cobblestone");h.slab(3,2,z,"stone_brick_slab")
    h.at(5,0,0,"cobblestone");h.at(5,1,0,"cobblestone")
    return h


def canal_corner_row():
    """Three adjoining period houses: a green cloth shop, narrow stepped
    merchant and recessed pale bakery. Party walls + distinct rooflines
    produce a real streetscape, not a row of detached identical cuboids."""
    h=House10("canal_corner_row",17,15,URBAN, [13,14,17,26],CITY)
    # Paved shared frontage and each distinct entrance can be reached.
    h.floor(-8,8,-2,-1,"stone_bricks")
    h.floor(-8,-4,0,0,"stone_bricks")
    h.floor(4,8,0,1,"stone_bricks")
    archetypes=[
      (-8,-4,0,12,2,"green_terracotta","dark_oak","loom","step"),
      (-3,3,0,14,3,"bricks",SLATE,"cartography_table","bell"),
      (4,8,1,11,2,"calcite","brick","smoker","gable"),
    ]
    for a,b,front,back,stories,wall,roof,job,gable in archetypes:
        mid=(a+b)//2
        h.base(a,b,front,back,"stone_bricks",h=3)
        for y in range(4,stories*4,4):
            h.upper(a,b,front,back,y,wall)
        # Tight shared sides, not eave collisions across party walls.
        h.walls(a,b,front,back,stories*4,stories*4,wall)
        h.eaves(a,b,front,back,stories*4+1,"z",roof,wall,side=0,lip=0)
        if gable in ("step","bell"):
            for x in range(a,b+1):
                rise=min(x-a,b-x)
                top=stories*4+2+rise+(2 if gable=="bell" and rise>=2 else 0)
                h.box(x,stories*4,front,x,top,front,wall)
                h.slab(x,top+1,front,"smooth_sandstone_slab")
            h.window(mid,stories*4+1,front,1,1,sill="stone_brick",glass="glass_pane")
        h.door(mid,1,front,"spruce" if job=="smoker" else "dark_oak")
        h.log(mid,3,front,BEAM,"x")
        h.sash(a+1,1,front,1,2,trim="stone_brick")
        h.sash(b-1,2,front,1,1,trim="stone_brick")
        for y in range(5,stories*4,4):
            h.sash(a+1,y+1,front,1,2,trim="stone_brick")
            h.sash(b-1,y+1,front,1,2,trim="stone_brick")
            h.window(mid,y+1,back,1,2,S,glass="glass_pane")
        if a==-8 or b==8:
            side,face=(a,W) if a==-8 else (b,E)
            for y in (2,6):
                h.window(side,y,5,1,2 if y==6 else 1,face,shutters="spruce",glass="glass_pane")
        # Work and home have different functions on street level. Upper floor
        # has bedding, storage and light, with open stair shaft all the way.
        h.at(b-1,1,front+4,job,**({"facing":W,"lit":False} if job=="smoker" else {"facing":W} if job=="loom" else {}))
        h.barrel(b-1,1,front+5,W);h.chest(b-1,1,back-1,W)
        for y in range(0,stories*4-4,4): h.stairs(a+1,front+2,y)
        for y in range(5,stories*4,4):
            h.bed(mid,y,back-3,"white" if gable=="gable" else "blue",S)
            h.chest(b-1,y,back-1,W)
            h.at(b-1,y,front+2,"bookshelf")
            h.lamp(mid,y+2,front+4,True)
            if h.state(mid,y+3,front+4)=="air":h.log(mid,y+3,front+4,PINE,"x")
        h.lamp(mid,3,front+2,True)
        h.lamp(mid,3,back-2,True)
        h.at(a+1,1,back-1,"furnace",facing=N,lit=False)
    # Colorful textile awning and a bakery shop sign, each tied to its function.
    for x in (-7,-6,-5):
        h.at(x,4,-1,"green_wool" if x!=-6 else "white_wool")
        h.slab(x,4,-2,"spruce_slab")
    h.molding(-3,3,4,0,"smooth_sandstone")
    h.molding(-3,3,8,0,"smooth_sandstone")
    for x in (5,6,7):
        h.stair(x,3,0,"brick_stairs",S)
    h.sill_lamp(4,2,1)
    h.full_flue(7,10);h.at(7,1,10,"smoker",facing=W,lit=False)
    # Merchant hoist beam and suspended iron chain.
    h.log(0,17,-1,BEAM,"z");h.log(0,17,-2,BEAM,"z")
    h.at(0,16,-2,"iron_chain",axis="y",waterlogged=False)
    return h

DESIGNS=[dutch_brewery,merchant_mansard,tudor_apothecary,worker_terrace,alpine_woodcarver,atlantic_croft,canal_corner_row]

if __name__=="__main__":
    totals=Counter();failures=[]
    for f in DESIGNS:
        h=f()
        q=h.data();errors,counts=check(h)
        # Catch unroofed service doors, invalid footprints, stranded intended villagers.
        print(h.id,h.w,h.d,q["height"],len(h.b),dict(counts), "PASS" if not errors else errors)
        totals.update(counts)
        if errors: failures.append(h.id)
        else:(ASSETS/(h.id+".json")).write_text(json.dumps(q,separators=(",",":"))+"\n")
    print("Totals:",dict(totals))
    if failures: raise SystemExit("Failed: "+", ".join(failures))
