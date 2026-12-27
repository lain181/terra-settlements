"""Terra Settlements 0.10 civic landmarks, generated from original voxel plans.

Cathedral: Gothic ribbed nave and double campanile west front.
Rathaus: northern European cloth-hall tradition, asymmetric clock tower,
public records hall and council chamber.
Court: classical municipal courthouse with an octagonal lantern and wings.
The plans use no external assets, entities or imported schematics.
"""
from pathlib import Path
import importlib.util
import json
import sys
from collections import Counter

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('civic09',TOOLS/'architecture_v09'/'civic.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
Civic, N, E, S, W = old.Civic, old.N, old.E, old.S, old.W
STONE, LIME, WOOD, BEAM = old.STONE, old.LIME, old.WOOD, old.BEAM
GREY, RIM, RUST, SLATE = old.GREY, old.RIM, old.RUST, old.SLATE
PANE, OCHRE, COBALT, COPPER, SEAM, PIER = old.PANE,old.OCHRE,old.COBALT,old.COPPER,old.SEAM,old.PIER
CREAM="smooth_sandstone"
DRESS="polished_andesite"
RED="red_stained_glass_pane"
PURPLE="purple_stained_glass_pane"
DARK="dark_oak_planks"
PREFIX="v07_10_civic_"

class Landmark(Civic):
    def __init__(self,name,w,d,role):
        super().__init__(name,w,d,role)
        self.id=PREFIX+name
        self.contexts=['city']
        self.goals=[]

    def data(self):
        obj=super().data()
        obj['source']='original monumental civic architecture, Terra Settlements 0.10'
        return obj

    def skin(self,x0,x1,z0,z1,first,top,wall=STONE,course=CREAM):
        self.base(x0,x1,z0,z1,wall,top)
        self.walls(x0,x1,z0,z1,1,1,STONE)
        self.walls(x0,x1,z0,z1,first,first,course)
        self.walls(x0,x1,z0,z1,top,top,course)

    def pilaster(self,x,z,lo,hi,stone=CREAM):
        # continuous structural wall pier with real capital and stepped base
        self.at(x,lo,z,STONE)
        self.box(x,lo+1,z,x,hi-1,z,stone)
        self.at(x,hi,z,PIER)

    def panel(self,x,z,y,wid,hei,face=N,stone=CREAM,glass=PANE):
        self.window(x,y,z,wid,hei,face,sill="stone_brick",glass=glass)
        dx,dz={N:(0,-1), E:(1,0), S:(0,1), W:(-1,0)}[face]
        for k in range(wid):
            u,v=x+k*abs(dz),z+k*abs(dx)
            self.at(u+dx,y+hei,v+dz,stone)
        # small width corners at head support the outer framing
        for k in (-1,wid):
            self.at(x+k*abs(dz)+dx,y+hei,z+k*abs(dx)+dz,STONE)
            self.at(x+k*abs(dz)+dx,y+hei-1,z+k*abs(dx)+dz,stone)

    def floor_pattern(self,x0,x1,z0,z1):
        self.floor(x0,x1,z0,z1,STONE)
        # four-block-dressed panels; the aisle longitudinal band is unbroken
        for x in range(x0+1,x1):
            for z in range(z0+1,z1):
                if x%4==0 or z%4==0:
                    self.at(x,0,z,"polished_andesite")
                if abs(x)<=1:
                    self.at(x,0,z,DARK)

    def roof_spire(self,x,z,bottom,steps,mat=RIM):
        for i,r in enumerate(steps):
            y=bottom+i
            for u in range(-r,r+1):
                for v in range(-r,r+1):
                    if r>=3 and abs(u)==abs(v)==r:
                        continue
                    self.at(x+u,y,z+v,mat)
            if r>=2 and mat==RIM:
                for u in range(-r+1,r):
                    self.stair(x+u,y,z-r,"deepslate_tile_stairs",S)
                    self.stair(x+u,y,z+r,"deepslate_tile_stairs",N)
                    self.stair(x-r,y,z+u,"deepslate_tile_stairs",E)
                    self.stair(x+r,y,z+u,"deepslate_tile_stairs",W)

    def rose(self,z,cy,front):
        rimz=z+(-1 if front else 1)
        for x in range(-4,5):
            for v in range(-4,5):
                s=x*x+v*v
                if s<=10:
                    tint=(OCHRE if x==v==0 else RED if abs(x)==abs(v) else COBALT if x*v else PANE)
                    self.pane(x,cy+v,z,'front',tint)
                elif s<=20:
                    self.at(x,cy+v,z,CREAM)
                    self.at(x,cy+v,rimz,PIER if not x or not v else GREY)
        # The four stone spokes and flower boss establish visible tracery.
        for x,v in ((-2,0),(2,0),(0,2),(0,-2)):
            self.at(x,cy+v,z,CREAM)
        self.pane(0,cy,z,'front',OCHRE)

    def clock(self,x,z,y,side=False):
        for a in range(-2,3):
            for b in range(-2,3):
                if a*a+b*b<=5:
                    dx,dz=(0,a) if side else (a,0)
                    value=RIM if (a==0 and b>=0 or a<0 and b==0) else CREAM
                    self.at(x+dx,y+b,z+dz,value)

    def seats(self,rows,columns,face=N,y=1,wood="dark_oak"):
        for z in rows:
            for x in columns:
                self.stair(x,y,z,wood+"_stairs",face)

    def arch(self,x,z,y0,span=1,height=6,side=True,mat=STONE):
        # The opening is a complete void to the pointed stone arch head.
        if side:
            self.box(x,y0,z-span,x,y0+height-2,z+span,None)
            self.box(x,y0+height-1,z,x,y0+height,z,None)
            for s in (-1,1):
                self.stair(x,y0+height-1,z+s, "stone_brick_stairs",N if s<0 else S,"top")
        else:
            self.box(x-span,y0,z,x+span,y0+height-2,z,None)
            self.box(x,y0+height-1,z,x,y0+height,z,None)
            for s in (-1,1):
                self.stair(x+s,y0+height-1,z,"stone_brick_stairs",W if s<0 else E,"top")

def cathedral():
    h=Landmark('cathedral',25,26,23)
    # Continuous high crossing with two low side aisles and projecting
    # transept arms. Ground footprint and stone eaves are independently shaped.
    h.base(-6,6,0,25,STONE,16)
    h.eaves(-6,6,0,25,17,'z',SLATE,STONE,'stone_brick',steep=False)
    for z,face in ((0,N),(25,S)):
        h.lancet(0,17,z,4,face,True)
        h.at(0,22,z,PIER)
        for k in (-1,1):
            for i in range(1,6):
                h.at(k*i,22-i,z,CREAM)
    h.floor_pattern(-5,5,1,24)
    h.floor(-5,5,-2,-1,STONE)
    for s,face in ((-1,W),(1,E)):
        a,b=sorted((6*s,11*s))
        h.base(a,b,7,23,STONE,7)
        # Roof over low aisle, high to low from nave to outside eave.
        for j in range(6,13):
            y=8+(12-j)//2
            x=s*j
            for z in range(6,25):
                h.stair(x,y,z,'deepslate_tile_stairs',W if s>0 else E)
                if j<12:
                    h.at(x,y-1,z,RIM)
                if z in (7,23) and y>9:
                    h.box(x,8,z,x,y-2,z,STONE)
        # Release the aisle/nave party wall into pointed arcades. Every
        # arcade bay is defined by a stone pier rather than a solid beam.
        for z in (9,14,19):
            h.arch(s*6,z,1,1,8)
            h.lancet(s*11,2,z,5,face,True)
            h.lancet(s*6,12,z,3,face,True)
        for z in (7,12,17,22):
            h.pilaster(s*6,z,1,16,CREAM)
            # Grounded outer pier and diagonal pair of relieving buttresses
            # rise to a pinnacled shoulder. Its load follows a real pier.
            h.floor(s*12,s*12,z,z,STONE)
            h.pilaster(s*12,z,1,8,GREY)
            h.at(s*12,9,z,PIER)
            h.slab(s*12,10,z,'stone_brick_slab')
            for j in range(7,12):
                yy=15-(j-7)
                h.box(s*j,yy-1,z,s*j,yy,z,STONE)
                h.stair(s*j,yy+1,z,'stone_brick_stairs',W if s>0 else E)
            h.box(s*12,10,z,s*12,11,z,STONE)
        # Cross gables and lower transept roof break the long nave silhouette.
        a,b=sorted((6*s,12*s))
        h.base(a,b,12,17,STONE,10)
        h.eaves(a,b,12,17,11,'x',SLATE,CREAM,'stone_brick',side=1,lip=0)
        # The aisle and transept share open passages, not trapped rooms.
        for z in (12,17):
            h.box(*((min(s*7,s*10),1,z,max(s*7,s*10),4,z)),None)
        h.arch(s*6,14,1,1,8)
        h.lancet(s*12,2,14,7,face,True)
        h.box(s*12,9,13,s*12,10,16,CREAM)
        h.pane(s*12,10,14,'side',RED)
        h.pane(s*12,10,15,'side',COBALT)
        # Glazed lower chancel at rear, no exposed altar furnishings.
        h.window(s*11,2,23,1,3,S,sill='stone_brick',glass=COBALT)
        # Ribbed roof structure rises to vaulted center. Heavy stone
        # engaged ribs connect the clerestory to the timber roof shell.
        for z in (8,13,18,23):
            for i in range(1,6):
                yy=17+((6-i)//2)
                h.box(s*i,yy-1,z,s*i,yy,z,CREAM)
                h.stair(s*i,yy-2,z,'stone_brick_stairs',W if s>0 else E,'top')
                if i==1:
                    h.at(0,yy,z,PIER)
            h.box(0,19,z,0,22,z,CREAM)
            h.lamp_chain(0,z,9,19)
    # Deep west front, three doors and carved pointed archivolt.
    h.rose(0,11,True)
    h.rose(25,11,False)
    for x in (-1,0,1):
        h.door(x,1,0,'dark_oak')
    h.floor(-3,3,-2,-1,STONE)
    for s in (-1,1):
        # Short public stone bench at the walls, off the axial approach.
        h.floor(s*5,s*5,-2,-2,STONE)
        h.stair(s*5,1,-2,'stone_brick_stairs',E if s<0 else W)
        h.pilaster(s*4,-1,1,6,GREY)
        h.pilaster(s*3,-2,1,5,CREAM)
        for i in range(3):
            h.stair(s*(3-i),5+i,-1,'stone_brick_stairs',W if s>0 else E)
            h.at(s*(3-i),4+i,-1,CREAM)
        h.pane(s,5,0,'front',OCHRE)
        h.at(s*4,4,-2,STONE)
        h.lamp(s*4,3,-2,True)
        h.lancet(s*3,2,25,5,S,True)
    h.at(0,8,-1,PIER)
    for x in (-1,0,1):
        h.pane(x,3,0,'front',OCHRE)
        h.pane(x,4,0,'front',COBALT)
    h.at(0,6,0,CREAM)

    # Twin square towers rise in three distinct stages. They are hollow,
    # have a doorway from the narthex and a continuous internal ladder.
    for s in (-1,1):
        cx=9*s
        left,right=cx-3,cx+3
        h.base(left,right,0,7,STONE,24)
        h.arch(6*s,3,1,1,5)
        for yy in (7,15,24):
            h.walls(left,right,0,7,yy,yy,CREAM)
            for x in range(left,right+1):
                h.slab(x,yy,-1,'stone_brick_slab','top')
                h.slab(x,yy,8,'stone_brick_slab','top')
            for z in range(1,7):
                h.slab(left-1,yy,z,'stone_brick_slab','top')
                h.slab(right+1,yy,z,'stone_brick_slab','top')
        for x in (left,right):
            for z in (0,7):
                h.pilaster(x,z,1,24,GREY)
        # Tall narrow tower windows, with smooth chamfered jambs.
        # Leave belfry entirely open instead of glazing the bell opening.
        for y in (2,9):
            h.window(cx,y,0,1,4,N,sill='stone_brick',glass=COBALT)
            h.window(s*12,y,3,1,4,W if s<0 else E,sill='stone_brick',glass=PANE)
            for dx in (-1,1):
                h.box(cx+dx,y,0,cx+dx,y+3,0,CREAM)
                h.stair(cx+dx,y+4,-1,'stone_brick_stairs',E if dx<0 else W,'top')
            h.at(cx,y+4,0,CREAM)
        for x in (left,right):
            h.floor(x,x,-1,-1,STONE)
            h.pilaster(x,-1,1,24,GREY)
            for y in (6,14,23):
                h.at(x,y,-1,PIER)
        for y in (7,15,24):
            h.floor(left+1,right-1,1,6,STONE,y=y)
            if y!=24:
                h.at(left+1,y,1,None)
        for y in range(1,24):
            h.at(left+1,y,1,'ladder',facing=S,waterlogged=False)
        # Open belfry, bell suspended on timber; corner turrets cap the
        # towers below the slate spires.
        for z in (0,7):
            h.box(cx-1,18,z,cx+1,22,z,None)
            h.at(cx,23,z,None)
            h.stair(cx-1,23,z,'stone_brick_stairs',E,'top')
            h.stair(cx+1,23,z,'stone_brick_stairs',W,'top')
        for x in (left,right):
            h.box(x,18,2,x,22,4,None)
            h.at(x,23,3,None)
        h.box(left+1,23,3,right-1,23,3,BEAM,axis='x')
        h.at(cx,22,3,'bell',attachment='ceiling',facing=N,powered=False)
        h.roof_spire(cx,3,25,(4,4,3,3,3,2,2,2,1,1,0))
        h.at(cx,36,3,'stone_brick_wall',north='none',east='none',south='none',west='none',up=True,waterlogged=False)
    # Furnished nave: wide processional aisle and side paths to chapels.
    h.seats((7,9,11,13,15,17,19),(-4,-3,-2,2,3,4))
    h.box(-3,1,22,3,1,23,STONE)
    h.seats((21,),(-3,-2,-1,0,1,2,3),S,1,'stone_brick')
    h.desk(-2,2,23,2)
    h.lectern(0,20,N)
    for x in (-3,3):
        h.lamp(x,2,22)
        h.box(x,1,24,x,3,24,'bookshelf')
    for s in (-1,1):
        h.desk(8*s-1,8*s+1,16)
        h.lectern(8*s,15,N)
        h.lamp(8*s,2,16)
        h.chest(s*9,1,21)
        h.lamp(s*10,1,20)
    h.goals.extend(((0,1,19),(-8,1,14),(8,1,14),(0,2,22),(-9,1,3),(9,1,3)))
    return h

def town_hall():
    h=Landmark('rathaus',25,24,24)
    # Market hall rooted in the north-European Renaissance cloth-hall
    # tradition: two different wings flank a tall central council chamber.
    h.skin(-10,10,3,22,6,12,RUST)
    h.skin(-5,5,0,22,6,13,RUST)
    h.box(-4,1,3,4,11,3,None)
    h.floor(-9,9,4,21,WOOD,y=6)
    h.floor(-4,4,1,3,WOOD,y=6)
    h.floor(-10,10,0,2,STONE)
    h.hip(-11,11,2,23,13,SLATE,5)
    h.eaves(-5,5,0,22,14,'z',SLATE,CREAM,'stone_brick',steep=False)
    # Long arcaded ground-floor loggia, its ceiling is a usable balcony.
    for x in range(-10,11):
        if abs(x)>2:
            h.box(x,5,0,x,5,2,STONE)
            h.slab(x,6,0,'stone_brick_slab','top')
            if x%4==2:
                h.pilaster(x,0,1,4,CREAM)
                h.stair(x-1,4,0,'stone_brick_stairs',E,'top')
                h.stair(x+1,4,0,'stone_brick_stairs',W,'top')
    # Balcony metal balustrade; no edge hanging into a street passage.
    for x in (*range(-10,-2),*range(3,11)):
        h.at(x,7,0,'iron_bars',north=False,south=False,west=True,east=True,waterlogged=False)
    h.floor(-10,-3,1,2,STONE,y=6)
    h.floor(3,10,1,2,STONE,y=6)
    h.door(0,1,0,'dark_oak')
    h.window(-1,3,0,3,2,sill=None,glass=OCHRE)
    for s in (-1,1):
        h.pilaster(s*2,-1,1,5,GREY)
        h.lamp(s*2,4,0)
        h.panel(s*3,0,8,1,4,N)
        h.panel(s*4,0,8,1,4,N)
        for z in (6,11,16,20):
            h.panel(s*10,z,2,1,3,E if s>0 else W)
            h.panel(s*10,z,8,1,3,E if s>0 else W)
        for z in (3,9,14,19,22):
            h.pilaster(s*11,z,1,12,GREY)
            h.slab(s*11,13,z,'stone_brick_slab')
        for x in (7,9):
            h.panel(s*x,3,2,1,2)
            h.panel(s*x,3,8,1,3)
            h.panel(s*x,22,2,1,3,S)
            h.panel(s*x,22,8,1,3,S)
        h.panel(3*s,22,8,1,4,S)
    # A recessed stepped gable of sandstone string courses, tall windows
    # and alternating brick panels. The tower intentionally breaks symmetry.
    h.panel(-1,0,8,3,4,N)
    for x in range(-5,6):
        rise=5-abs(x)
        h.box(x,13,0,x,14+rise,0,RUST)
        h.at(x,15+rise,0,CREAM)
        h.slab(x,16+rise,0,'stone_brick_slab')
        if x%2==0 and x:
            h.at(x,14,-1,PIER)
    h.window(0,15,0,1,3,N,sill='stone_brick',glass=OCHRE)
    h.at(0,21,0,PIER)
    h.at(0,22,0,'stone_brick_wall',north='none',east='none',south='none',west='none',up=True,waterlogged=False)
    # Two real roof dormers face the eastern street, each with a small
    # stepped front, and visually reduce the uninterrupted tiled surface.
    for z in (9,17):
        h.walls(7,11,z-1,z+1,13,16,RUST)
        h.eaves(7,11,z-1,z+1,17,'x',SLATE,CREAM,'stone_brick',side=1,lip=0)
        h.window(11,14,z,1,2,E,sill='stone_brick')
        h.at(11,18,z,PIER)
    # Cloth-hall tower: smaller courtyard façade, lantern clock and a
    # weathered oxidized-copper roof. Tower is entered from the council floor.
    cx=-8
    h.base(cx-3,cx+3,4,10,RUST,23)
    h.box(cx+3,1,6,cx+3,4,8,None)
    h.box(cx+3,7,6,cx+3,11,8,None)
    h.floor(cx-2,cx+2,5,9,WOOD,y=6)
    for y in (12,18,23):
        h.walls(cx-3,cx+3,4,10,y,y,CREAM)
        h.floor(cx-2,cx+2,5,9,STONE,y=y)
        h.at(cx-2,y,5,None)
    for y in range(7,24):
        h.at(cx-2,y,5,'ladder',facing=S,waterlogged=False)
    for x in (cx-3,cx+3):
        for z in (4,10):
            h.pilaster(x,z,13,23,GREY)
    h.clock(cx,3,16)
    h.clock(cx-4,7,16,True)
    h.clock(cx,11,16)
    for x in (cx-2,cx+2):
        for z in (5,9):
            h.pilaster(x,z,24,27,CREAM)
    h.box(cx-2,28,5,cx+2,28,9,SEAM)
    h.box(cx-2,27,7,cx+2,27,7,BEAM,axis='x')
    h.at(cx,26,7,'bell',attachment='ceiling',facing=N,powered=False)
    h.roof_spire(cx,7,29,(3,3,2,2,1,1,0),COPPER)
    h.at(cx,36,7,'stone_brick_wall',north='none',east='none',south='none',west='none',up=True,waterlogged=False)
    # Records hall. Tall built-in shelving and separate counters, steps
    # along the right wall with an open lower soffit, work room behind.
    h.floor(-9,9,4,21,STONE)
    for s in (-1,1):
        h.desk(*sorted((s*2,s*5)),9)
        h.lectern(s*3,9,N,2)
        h.lamp(s*5,2,9)
        h.box(s*3-1,1,13,s*3+1,3,13,'bookshelf')
        h.chest(s*3,1,15)
        h.at(s*5,1,18,'cartography_table')
        h.chest(s*3,1,20)
        h.lamp(s*6,4,14,True)
        h.at(s*6,5,14,WOOD)
        h.lamp(s*6,4,18,True)
        h.at(s*6,5,18,WOOD)
    for sx in (-5,5):
        for z in (6,15):
            h.box(sx,1,z,sx,4,z+1,None)
            h.box(sx,7,z,sx,10,z+1,None)
            h.box(sx,6,z,sx,6,z+1,STONE)
    h.stairrun(8,5,steps=6)
    h.rail([(7,7,z) for z in range(6,10)])
    # Restored floor above the occupied portion of each flight, clear top.
    h.at(8,6,11,WOOD)
    # Council chamber: long public benches, speakers' dais and lecterns.
    for s in (-1,1):
        for z in (9,12,15):
            h.seats((z,),tuple(s*u for u in (2,3,4)),N,7)
        for z in (5,12,19):
            h.box(-9,12,z,9,12,z,BEAM,axis='x')
            # Full hanging-lantern support is required by the native block
            # survival rule; a decorative inverted stair is not sufficient.
            h.at(s*4,11,z,DARK)
            h.lamp_chain(s*4,z,10,11)
        h.box(s*5,7,21,s*5,9,21,'bookshelf')
    h.desk(-3,3,19,7)
    h.lectern(0,17,N,7)
    h.lamp(-3,8,19)
    h.lamp(3,8,19)
    h.goals.extend(((0,1,11),(0,7,16),(8,7,11),(0,7,4),(-8,1,7),(-8,7,7)))
    return h

def courthouse():
    h=Landmark('courthouse',23,25,31)
    # Classical assizes: central stone volume and lower public/records
    # wings set back from the portico. The drum encloses an actual skylight.
    h.skin(-7,7,0,23,5,12,CREAM,GREY)
    for s,face in ((-1,W),(1,E)):
        a,b=sorted((7*s,11*s))
        h.skin(a,b,4,21,4,7,RUST,CREAM)
        h.hip(a-1,b+1,3,22,8,SLATE,3)
        for z in (6,11,16,20):
            h.panel(s*11,z,2,1,4,face)
        h.window(s*9,2,4,1,3,N,sill='stone_brick')
        h.window(s*9,2,21,1,3,S,sill='stone_brick')
        for z in (4,10,15,21):
            h.pilaster(s*12,z,1,7,GREY)
        for z in (7,16):
            h.box(s*7,1,z,s*7,4,z+1,None)
        # Fanlights and clerestory split the high central chamber.
        for z in (3,8,14,19):
            h.lancet(s*7,8,z,4,face,False)
        for x in (4,6):
            h.panel(s*x,0,2,1,4,N)
            h.panel(s*x,23,2,1,4,S)
            h.panel(s*x,23,8,1,3,S)
        h.desk(8*s-1,8*s+1,9)
        h.lectern(s*8,9,N,2)
        h.box(s*10,1,13,s*10,3,17,'bookshelf')
        h.chest(s*9,1,18)
        h.lamp(s*9,1,12)
        h.lamp(s*9,6,20,True)
        h.at(s*9,7,20,WOOD)
    # Broad colonnaded portico, real square in front within safe bounds.
    # A pediment rises independently from the main roof.
    h.portico(6,3,8,(-6,-3,3,6))
    h.floor(-6,6,-3,-1,STONE)
    h.door(0,1,0,'dark_oak')
    h.window(-1,3,0,3,2,sill=None,glass=OCHRE)
    for x in (-5,-1,1,5):
        h.lamp(x,7,-2,True)
    h.at(0,11,-3,PIER)
    for x in (-6,-3,3,6):
        for dx in (-1,1):
            h.floor(x+dx,x+dx,-3,-3,STONE)
            h.stair(x+dx,1,-3,'stone_brick_stairs',E if dx<0 else W)
            h.stair(x+dx,7,-3,'stone_brick_stairs',E if dx<0 else W,'top')
    # Layered cornice continues onto the front steps of the pediment.
    for x in range(-6,7):
        h.slab(x,9,-3,'stone_brick_slab','top')
        h.at(x,10,-3,CREAM if abs(x)%3 else PIER)
    h.hip(-8,8,0,24,13,SLATE,3)
    # Octagonal drum of pale stone, glazing in alternating bays with
    # a green oxidized copper dome. Stone base ties load to the roof.
    for x in range(-6,7):
        for v in range(-6,7):
            z=v+13
            r=max(abs(x),abs(v))+min(abs(x),abs(v))*.5
            if r<=4.2:
                h.box(x,12,z,x,16,z,None)
            if 4.2<r<=6.5:
                h.box(x,14,z,x,19,z,CREAM)
                h.at(x,19,z,GREY)
                if (abs(x) in (0,1) and abs(v)>=4) or (abs(v) in (0,1) and abs(x)>=4):
                    for y in (16,17,18):
                        h.pane(x,y,z,'side' if abs(x)>abs(v) else 'front',PANE)
    # overlapping rings, no solid mass inside the chamber
    for i,r in enumerate((6,6,5,5,4,3,2,1,1,0)):
        y=20+i
        for x in range(-r,r+1):
            for v in range(-r,r+1):
                if max(abs(x),abs(v))+.5*min(abs(x),abs(v)) > r+.1:
                    continue
                if max(abs(x),abs(v))+.5*min(abs(x),abs(v)) < r-2:
                    continue
                h.at(x,y,13+v,SEAM if not x or not v or abs(x)==abs(v) else COPPER)
    h.at(0,30,13,'stone_brick_wall',north='none',east='none',south='none',west='none',up=True,waterlogged=False)
    # Substantial courtroom in view from entrance. Clear axial aisle, jury
    # boxes, counsel tables and raised judge's platform.
    h.floor(-6,6,1,22,STONE)
    for x in (-1,0,1):
        h.box(x,0,1,x,0,18,DARK)
    h.seats((4,6,8),(-4,-3,-2,2,3,4),N)
    for s in (-1,1):
        h.rail([(s*x,1,10) for x in range(2,7)])
        h.desk(*sorted((s*2,s*4)),14)
        h.seats((13,),(s*3,),N)
        h.lectern(s*3,14,N,2)
        for z in (13,15,17):
            h.stair(s*6,1,z,'dark_oak_stairs',W if s<0 else E)
        h.lamp(s*4,2,14)
    h.box(-4,1,20,4,1,22,WOOD)
    h.seats((19,),tuple(range(-4,5)),S,1,'spruce')
    h.desk(-3,3,21,2)
    h.seats((22,),(-2,0,2),S,2,'dark_oak')
    h.lectern(0,20,S,2)
    h.lamp(-3,3,21)
    h.lamp(3,3,21)
    for x in (-5,5):
        h.box(x,1,22,x,3,22,'bookshelf')
    for z in (3,9,18,22):
        for x in (-5,5):
            h.box(x,12,z,x,12,z,BEAM,axis='x')
            h.box(x,11,z,x,12,z,WOOD)
        for x in (-5,5):
            h.lamp_chain(x,z,7,11)
    h.goals.extend(((0,1,12),(-9,1,11),(9,1,11),(1,2,20)))
    return h

DESIGNS=(cathedral,town_hall,courthouse)

def routes(h):
    """Same two-high standing-cell/stair movement model as 0.9, but allow
    actual civic polished-stone floors and avoid routing through furniture."""
    steps={N:(0,-1),S:(0,1),W:(-1,0),E:(1,0)}
    def clear(x,y,z): return h.state(x,y,z)=="air" or h.state(x,y,z).endswith("_door")
    def walkable(x,y,z):
        n=h.state(x,y-1,z)
        floor=n in (STONE,WOOD,DARK,GREY,'andesite','cobblestone',CREAM,'tuff','mossy_cobblestone')
        floor |= n.endswith(('_stairs','_log'))
        floor |= n.endswith('_slab') and h.b[x,y-1,z][1]['type']=='top'
        return (floor or abs(x)<=1 and -3<=z<0 and y==1) and clear(x,y,z) and clear(x,y+1,z)
    def stair(x,y,z,dx,dz):
        b,p=h.b.get((x,y-1,z),("air",{}))
        return b.endswith('_stairs') and p['half']=='bottom' and steps[p['facing']]==(dx,dz)
    seen=set()
    todo=[(0,1,-3)]
    while todo:
        x,y,z=todo.pop()
        if (x,y,z) in seen or not walkable(x,y,z): continue
        seen.add((x,y,z))
        for dx,dz in steps.values():
            a,b=x+dx,z+dz
            todo.append((a,y,b))
            if stair(a,y+1,b,dx,dz) and clear(x,y+2,z): todo.append((a,y+1,b))
            if stair(x,y,z,-dx,-dz) and clear(a,y+1,b): todo.append((a,y-1,b))
    return seen

def validate(h):
    issues=[]
    seen=routes(h)
    def test(value,*msg):
        if not value: issues.append(msg)
    test((0,1,0) in seen,'entry')
    test(tuple(h.spawn) in seen,'vestibule')
    for x,z in h.mask:
        test(h.state(x,0,z)!='air','floor mask',x,z)
    for x,y,z in h.goals:
        test((x,y,z) in seen,'room access',x,y,z)
    for (x,y,z),(b,p) in h.b.items():
        test(abs(x)<=h.w//2+2 and -3<=z<=h.d+1 and -3<=y<=36,'bounds',x,y,z)
        if b.endswith('_door'):
            dy=1 if p['half']=='lower' else -1
            test(h.state(x,y+dy,z)==b,'door pair',x,y,z)
            if dy==1: test((x,y,z) in seen and h.state(x,y-1,z)!='air','door access',x,y,z)
        if b=='lantern':
            dy=1 if p.get('hanging')=='true' else -1
            n,q=h.b.get((x,y+dy,z),('air',{}))
            test(n!='air' and (not n.endswith('_slab') or q['type']==('bottom' if dy==1 else 'top')),'lamp support',x,y,z)
        if b=='chest':
            test(h.state(x,y+1,z)=='air','chest lid',x,y,z)
        if b in ('chest','cartography_table'):
            test(any((x+dx,y,z+dz) in seen for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))),'work access',b,x,y,z)
        if b=='ladder':
            dx,dz={N:(0,-1),S:(0,1),W:(-1,0),E:(1,0)}[p['facing']]
            test(h.state(x-dx,y,z-dz)!='air','ladder support',x,y,z)
    # Connected masonry/timber envelope (allows stair and glass joins).
    floating=set(h.b)
    todo=[p for p in floating if p[1]<=0]
    while todo:
        x,y,z=todo.pop()
        if (x,y,z) not in floating:continue
        floating.remove((x,y,z))
        todo.extend(((x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)))
    test(not floating,'floating component',len(floating),sorted(floating)[:6])
    test(h.data()['height']<=36,'height')
    for x,y,z in seen:
        if z>=1 and (x,z) in h.mask and y<=10:
            test(any((x,k,z) in h.b for k in range(y+2,37)),'missing roof',x,y,z)
    assert not issues,(h.id,issues)
    return dict(blocks=len(h.b),floor=len(h.mask),reachable=len(seen),height=h.data()['height'])

def generate():
    for design in DESIGNS:
        h=design()
        result=validate(h)
        asset=old.ASSETS/(h.id+'.json')
        asset.write_text(json.dumps(h.data(),separators=(',',':'))+'\n')
        print(h.id,h.w,h.d,h.roles,result)

if __name__=='__main__':
    generate()
