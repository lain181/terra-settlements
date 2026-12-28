"""Original street houses for Terra Settlements. Local +z is away from the street.
The geometry (including the hand-set doors, furniture and outbuildings) is authored
here, not sampled from an external map. Run this file to rebuild the append-only kit.
"""
import json, sys
from pathlib import Path
BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(BASE/'tools/architecture_v08'))
from homes import Home, N,E,S,W
ASSETS=BASE/'src/main/resources/assets/terra_settlements/blueprints'
TOWNS=['VALLEY','BIRCH','ALPINE','TAIGA','HIGHLAND','COAST','ATLANTIC','DARKWOOD','CHERRY']
RURAL=['VALLEY','HIGHLAND','COAST','ATLANTIC','TAIGA','BIRCH','ALPINE','SNOW']
WOOD='spruce_planks'; BEAM='stripped_dark_oak_log'; OAK='stripped_oak_log'
PLASTER='white_terracotta'; LIME='calcite'; BUFF='smooth_sandstone'
STONE='stone_bricks'; ROCK='cobblestone'; TILE='brick'; SLATE='deepslate_tile'; SHAKE='spruce'
BRICK='bricks'
FULL={TILE:BRICK,SLATE:'deepslate_tiles','deepslate_brick':'deepslate_bricks','dark_prismarine':'dark_prismarine',
      'stone_brick':STONE,'tuff_brick':'tuff_bricks','mud_brick':'mud_bricks',
      'spruce':WOOD,'dark_oak':'dark_oak_planks','oak':'oak_planks','bamboo_mosaic':'bamboo_mosaic'}
STEP={N:(0,-1),S:(0,1),E:(1,0),W:(-1,0)}
JOBS={'loom','smoker','blast_furnace','barrel','cartography_table','lectern','composter','smithing_table','stonecutter'}

class Close(Home):
    def __init__(self,name,w,d,roles,contexts=('city','town'),regions=TOWNS):
        super().__init__(name,w,d,regions,roles,list(contexts))
        self.id='v07_16_'+name
        self.checkpoints={}
    def checkpoint(self,name,x,y,z): self.checkpoints[name]=(x,y,z)
    def timber(self,l,r,z,y,t=BEAM):
        for x in range(l,r+1): self.log(x,y,z,t,'x')
    def ridgebeam(self,x,z1,z2,y,t=BEAM):
        for z in range(z1,z2+1): self.log(x,y,z,t,'z')
    def frame(self,l,r,f,b,y,h,fill,posts=(),timber=BEAM,sides=True):
        # Wall panels are at the actual face, not a post stuck on a flat box.
        self.floor(l,r,f,b,y=y)
        self.walls(l,r,f,b,y+1,y+h-1,fill)
        for z in (f,b):
            for x in sorted({l,r,*posts}):
                self.post(x,z,y+1,y+h-1,timber)
            self.timber(l,r,z,y,timber); self.timber(l,r,z,y+h,timber)
        for x in (l,r):
            self.ridgebeam(x,f+1,b-1,y,timber); self.ridgebeam(x,f+1,b-1,y+h,timber)
            if sides and b-f>=6: self.post(x,(f+b)//2,y+1,y+h-1,timber)
    def masonry(self,l,r,f,b,top=3,mat=STONE):
        self.floor(l,r,f,b)
        self.walls(l,r,f,b,0,0,ROCK)
        self.walls(l,r,f,b,1,top,mat)
        for x in (l,r):
            for z in (f,b):
                self.at(x,1,z,'andesite' if mat!=BUFF else 'cut_sandstone')
                self.at(x,3,z,'polished_andesite' if mat!=BUFF else 'smooth_sandstone')
    def door_at(self,x,z,face=N,y=1,wood='spruce'):
        self.door(x,y,z,wood,face)
    def flight(self,x,z,dx=0,dz=1,y=0,steps=4):
        face={(0,1):S,(0,-1):N,(1,0):E,(-1,0):W}[dx,dz]
        for i in range(steps):
            u,v=x+i*dx,z+i*dz
            self.stair(u,y+i+1,v,'spruce_stairs',face)
            if i: self.box(u,y+1,v,u,y+i,v,WOOD)
            self.box(u,y+i+2,v,u,y+i+4,v,None)
        land=(x+dx*steps,y+steps,z+dz*steps)
        self.at(*land,WOOD)
    def roof(self,l,r,f,b,eave,skin=SLATE,fill=PLASTER,timber=BEAM,
             axis='z',high=False,lip=1,over=1,endtrim='dark_oak'):
        """Stepped gables. Tile rises from exterior eaves; hidden mass appears only
        where needed to close the roof. Rakes have shaped, returned soffits."""
        A,B,U,V=(l,r,f,b) if axis=='z' else (f,b,l,r)
        xyz=lambda t,y,v:(t,y,v) if axis=='z' else (v,y,t)
        down,up=(E,W) if axis=='z' else (S,N)
        for t in range(A-over,B+over+1):
            run=min(t-A+over,B+over-t)
            y=eave+run+(max(0,run-1)//2 if high else 0)
            mid=abs(2*t-A-B)<=1
            facing=down if t<(A+B)/2 else up
            for v in range(U-lip,V+lip+1):
                border=v<U or v>V
                cover=skin  # tile folds over the verge; only its exposed soffit is timber
                if A<=t<=B and v in (U,V):
                    for j in range(eave,y):
                        self.at(*xyz(t,j,v),fill)
                    if y>eave: self.log(*xyz(t,eave,v),timber,'x' if axis=='z' else 'z')
                    if 2*t==A+B:
                        for j in range(eave+1,y):self.log(*xyz(t,j,v),timber)
                if run and not border:
                    self.at(*xyz(t,y-1,v),FULL[cover])
                    if high and run>2 and run%2==1:
                        self.at(*xyz(t,y-2,v),FULL[cover])
                if mid and 2*t==A+B:
                    self.slab(*xyz(t,y,v),cover+'_slab')
                else:
                    self.stair(*xyz(t,y,v),cover+'_stairs',facing)
                if border and run:
                    self.slab(*xyz(t,y-1,v),endtrim+'_slab','top')
                    if mid or (high and run>2 and run%2==1):
                        self.at(*xyz(t,y-1,v),FULL[cover])
                    if high and run>2 and run%2==1:
                        self.stair(*xyz(t,y-2,v),endtrim+'_stairs',up if facing==down else down,'top')
                if (not border) and t in (A-over,B+over):
                    self.slab(*xyz(t,y-1,v),'dark_oak_slab','top')
    def leanroof(self,l,r,f,b,outer,skin='spruce',axis='x',up=1):
        # A weatherproof half-rise per block on low service buildings.
        for z in range(f,b+1):
            for x in range(l,r+1):
                run=(x-l if up==1 else r-x) if axis=='x' else (z-f if up==1 else b-z)
                h=outer+run//2
                if run%2:self.at(x,h,z,FULL[skin])
                else:self.slab(x,h,z,skin+'_slab')
                if run:self.slab(x,h-1,z,'dark_oak_slab','top')
    def facewin(self,x,y,z,w=1,h=2,face=N,glass='light_gray_stained_glass_pane',sill=None,shutter=False):
        dx,dz=STEP[face]
        for i in range(w):
            a,c=x+i*abs(dz),z+i*abs(dx)
            for j in range(h): self.pane(a,y+j,c,'front' if dz else 'side',glass)
            if sill:self.slab(a+dx,y-1,c+dz,sill+'_slab','top')
        if shutter:
            a,c=x-abs(dz)+dx,z-abs(dx)+dz
            for j in range(h):self.trap(a,y+j,c,'spruce',face)
    def hatch(self,l,r,z=0,wood='oak'):
        # Street counter; the lifted shutters create the overhanging shelf.
        for x in range(l,r+1):
            self.at(x,1,z,wood+'_planks')
            self.at(x,2,z,None);self.at(x,3,z,None)
            self.trap(x,1,z-1,wood,N,'top',False)
            self.trap(x,3,z-1,wood,N,'top',False)
    def shutter(self,x,y,z,h=2,wood='spruce'):
        for i in range(h):self.trap(x,y+i,z,wood,N)
    def sillbox(self,l,r,y,z,herbs,wood='spruce'):
        # Front rail on the exterior face of the earth, not on top of the plants.
        for x in range(l,r+1):
            self.at(x,y,z,'grass_block')
            self.trap(x,y,z-1,wood,S)
            self.pot(x,y+1,z,herbs[(x-l)%len(herbs)])
        self.trap(l-1,y,z,wood,E);self.trap(r+1,y,z,wood,W)
    def return_jetty(self,posts,z=-1,y=4,wood='dark_oak'):
        for x in posts:
            self.stair(x,y-1,z,wood+'_stairs',S,'top')
            self.log(x,y,z,'stripped_dark_oak_wood','z')
    def shingle(self,x,z,eave):
        self.box(x,1,z,x,eave,z,BRICK)
        self.at(x,eave-1,z,'polished_granite')
        self.at(x,eave+1,z,'brick_wall',up=True)
    def yard(self,l,r,f,b,mat='gravel'):
        self.floor(l,r,f,b,mat,'cobblestone')
    def wattle(self,points,wood='spruce'):
        points=set(points)
        for x,z in sorted(points):
            self.fence(x,1,z,wood,*[k for k,(dx,dz) in STEP.items() if (x+dx,z+dz) in points])
    def tub(self,x,z): self.at(x,1,z,'water_cauldron',level=2)
    def sack(self,x,z,face='up'): self.at(x,1,z,'barrel',facing=face,open=False)
    def stool(self,x,y,z,face): self.stair(x,y,z,'oak_stairs',face)
    def desk(self,x,y,z):
        self.fence(x,y,z,'oak');self.at(x,y+1,z,'oak_pressure_plate',powered=False)
    def data(self):
        j=super().data()
        j.update(source='original 0.16 street architecture, Terra Settlements',finish='0.16',
                 license='Project-original block arrangement; no third-party structure assets',
                 beds=[],workstations=[])
        for (x,y,z),(k,p) in sorted(self.b.items()):
            if k.endswith('_bed') and p['part']=='foot':j['beds'].append([x,y,z])
            if k in JOBS:j['workstations'].append([x,y,z,'minecraft:'+k])
        return j

def weaver():
    h=Close('weavers_jettied_close',7,11,[26,13],('city','town','village'))
    # Small double-height window over the real floor loom; the projecting oriel
    # belongs to the upstairs chamber. Cloth dries behind, not in the street.
    h.yard(-3,3,8,10)
    h.masonry(-3,3,0,8,mat='tuff_bricks')
    h.frame(-3,3,-1,8,4,4,LIME,posts=(0,),timber=BEAM)
    h.roof(-3,3,-1,8,8,SLATE,LIME,high=True)
    h.return_jetty((-3,0,3))
    h.door_at(0,0);h.door_at(0,8,S)
    h.facewin(-2,2,0,2,2);h.facewin(1,2,0,2,1)
    h.facewin(-2,6,-1,2,2,sill='dark_oak')
    h.facewin(1,6,-1,2,2,sill='dark_oak')
    h.facewin(-3,2,3,2,1,W);h.facewin(3,6,3,2,2,E)
    h.facewin(1,6,8,1,2,S);h.facewin(-2,6,8,2,1,S)
    h.facewin(0,10,-1,1,1,glass='gray_stained_glass_pane')
    h.timber(-1,1,-1,9)
    h.flight(2,2)
    h.at(-2,1,1,'loom',facing=S);h.at(-2,1,2,'loom',facing=N)
    h.sack(-2,7,N);h.at(-2,1,6,'crafting_table')
    h.bed(-2,5,6,'cyan',S);h.chest(-2,5,1,E);h.at(-1,5,7,'bookshelf')
    h.desk(1,5,0);h.stool(1,5,1,S)
    h.wattle([(x,10) for x in range(-3,4)]+[(-3,9),(3,9)])
    h.tub(-2,9);h.at(2,1,9,'cauldron')
    # A single rail sets off two broad lengths of wool stretched under the rack.
    for x in (-2,2):h.fence(x,2,10,'dark_oak')
    for x in range(-2,3):h.fence(x,3,10,'dark_oak',*[k for k,yes in ((W,x>-2),(E,x<2)) if yes])
    for x,col in ((-1,'cyan'),(0,'cyan'),(1,'white')):
        h.at(x,2,10,col+'_wool')
    h.lamp(-1,3,2,True);h.lamp(1,7,0,True);h.log(1,8,0,BEAM,'x')
    # Loom samples and an herb sill break the symmetry; bedroom does not
    # repeat the workshop opening. A linen awning shades the actual loom.
    h.at(-2,6,-1,PLASTER);h.at(-2,7,-1,PLASTER);h.shutter(-2,6,-2,2)
    h.sillbox(1,2,5,-2,['fern','azure_bluet'])
    h.timber(-3,-1,3,3,OAK);h.lamp(-2,3,-1,True)
    h.log(-2,4,-1,BEAM,'z')
    h.trap(3,2,-1,'dark_oak',N,'bottom',True)
    # Small mixed timber/daub gable; do not fill the whole verge with logs.
    h.at(-1,9,-1,LIME);h.at(1,9,-1,LIME)
    h.checkpoint('loom bench',-1,1,2);h.checkpoint('drying yard',0,1,9);h.checkpoint('upstairs',0,5,6)
    return h

def bakehouse():
    h=Close('bakehouse_yard',9,11,[17,14],('city','town','village'))
    h.yard(-4,4,0,10)
    h.masonry(-4,2,0,8,mat=BUFF)
    h.frame(-4,2,0,8,4,3,PLASTER,posts=(-1,),timber=OAK)
    # The street reads a long, rain-shedding eave above the *entire* bakery
    # counter, not the gable of the weaver repeated in yellow. The tall oven
    # and a louvred side gable sit visibly off that horizontal shop front.
    h.roof(-4,2,0,8,7,TILE,PLASTER,timber=OAK,axis='x',endtrim='spruce')
    # Main hearth is a separate low masonry volume with a visible, broad dome.
    h.box(2,1,5,4,3,8,BRICK)
    h.box(2,4,5,4,4,8,None)
    for z in range(4,10):
        h.stair(2,4,z,'brick_stairs',E);h.slab(3,5,z,'brick_slab')
        h.at(3,4,z,BRICK);h.stair(4,4,z,'brick_stairs',W)
    h.shingle(3,7,10)
    h.box(2,1,5,2,2,5,None)
    h.at(3,1,5,'smoker',facing=W,lit=False)
    h.at(3,2,5,BRICK);h.at(2,1,6,'furnace',facing=W,lit=False)
    h.hatch(-3,-1,0,'spruce')
    # Stepped linen awning with a hem, held by two short real struts; it
    # shelters the serving counter and never crosses the foot of the door.
    for x in (-3,-2,-1):
        h.at(x,4,-1,'white_wool' if x==-2 else 'brown_wool')
        h.slab(x,3,-2,'spruce_slab','top')
        h.at(x,4,-2,'white_carpet' if x==-2 else 'brown_carpet')
    for x in (-4,):
        h.post(x,-2,1,3,OAK);h.log(x,4,-2,OAK,'z');h.log(x,4,-1,OAK,'z')
        h.at(x,0,-2,'andesite');h.mask.add((x,-2))
    h.door_at(0,0);h.door_at(0,8,S)
    h.facewin(-3,5,0,2,2,sill='oak');h.facewin(1,6,0,1,1)
    h.facewin(-4,2,2,2,1,W);h.facewin(-4,5,4,2,1,W)
    h.facewin(-2,5,8,2,2,S);h.facewin(1,2,8,1,1,S)
    h.facewin(-4,9,4,1,1,W);h.trap(-5,8,4,'spruce',W)
    h.at(-2,2,0,'cake',bites=0)
    h.flight(-3,2);h.at(1,1,4,'crafting_table');h.sack(-2,7)
    h.bed(1,5,5,'brown',S);h.chest(-1,5,1,S)
    h.desk(-2,5,1);h.stool(-2,5,2,N)
    h.wattle([(x,10) for x in range(-4,5)]+[(4,9),(4,8)])
    h.sack(2,9);h.at(-3,1,9,'composter',level=1);h.tub(-4,9)
    h.lamp(1,3,2,True);h.lamp(-1,7,4,True);h.timber(-4,2,4,8,OAK)
    # Unload fuel on the lane side; the client can see the oven's true
    # clustered brick flue past it. A low natural bench is not a full log post.
    h.door_at(2,2,E);h.sack(4,2,W);h.at(4,1,3,'stripped_spruce_log',axis='x')
    h.log(4,1,4,'spruce_log','x');h.trap(4,2,3,'spruce',N,'bottom',False)
    h.at(-4,1,-2,'cobblestone_wall',up=True)
    h.fence(-4,2,-2,'oak');h.fence(-4,3,-2,'oak')
    h.shutter(0,6,-1,1,'spruce')
    h.facewin(2,5,4,2,2,E,sill='spruce')
    h.checkpoint('serving counter',-1,1,1);h.checkpoint('oven mouth',2,1,5)
    h.checkpoint('yard',0,1,9);h.checkpoint('sleeping loft',0,5,6)
    return h

def double_front():
    h=Close('merchants_double_front',11,11,[14,13])
    h.yard(-5,5,0,10,'andesite')
    # Two households share a protected entry passage. They do *not* share a
    # facade or a roof: the apothecary is one bay shallower than the stationer.
    h.masonry(-5,-1,0,7,mat='tuff_bricks');h.masonry(1,5,0,9,mat=STONE)
    h.frame(-5,-1,-1,7,4,4,BUFF,posts=(-3,),timber=OAK)
    h.frame(1,5,0,9,4,5,LIME,posts=(),timber=BEAM)
    # Storey above the pend has a real connecting landing; outer ends retain
    # separate stair cores, beds and exits. The opposing gables share a valley.
    h.floor(-1,1,0,4,y=4);h.timber(-1,1,0,7);h.facewin(0,6,0)
    h.at(0,5,0,PLASTER);h.at(0,8,0,BEAM,axis='x')
    for z in range(5):h.slab(0,8,z,'deepslate_tile_slab')
    h.roof(-5,-1,-1,7,8,TILE,BUFF,timber=OAK,high=True)
    h.roof(1,5,0,9,9,SLATE,LIME,timber=BEAM,high=True)
    h.return_jetty((-5,-3,-1));h.stair(-1,3,0,'stone_brick_stairs',E,'top')
    h.stair(1,3,0,'stone_brick_stairs',W,'top')
    h.door_at(-1,3,E);h.door_at(1,3,W)
    h.door_at(-2,7,S);h.door_at(2,9,S)
    h.door_at(-1,3,E,5,'oak');h.door_at(1,3,W,5,'dark_oak')
    h.hatch(-4,-2,0,'oak')
    h.facewin(2,2,0,3,2,glass='light_blue_stained_glass_pane',sill='dark_oak')
    h.facewin(-4,6,-1,1,2,sill='oak');h.facewin(-2,6,-1,1,2,sill='oak')
    # Cantilevered oriel projects a single block and is glazed on its returns.
    for x in (2,3,4):
        h.at(x,5,-1,'dark_oak_planks');h.log(x,8,-1,BEAM,'x')
        for y in (6,7):
            h.at(x,y,0,None)
            h.pane(x,y,-1,'front','light_blue_stained_glass_pane')
    for x,face in ((2,E),(4,W)):
        h.stair(x,4,-1,'dark_oak_stairs',S,'top')
    h.facewin(-3,10,-1,1,1);h.facewin(3,11,0,1,1)
    h.facewin(-5,2,4,2,1,W);h.facewin(5,2,5,2,1,E)
    h.facewin(-5,6,2,2,1,W);h.facewin(5,7,4,2,1,E)
    h.flight(-4,1);h.flight(4,2)
    h.at(-2,1,1,'cartography_table');h.at(-2,1,5,'bookshelf');h.chest(-4,1,6,E)
    h.at(2,1,1,'lectern',facing=S,has_book=False,powered=False)
    h.at(2,1,6,'crafting_table');h.sack(4,8,W)
    h.bed(-2,5,5,'orange',S);h.chest(-4,5,0,E)
    h.bed(2,5,6,'blue',S);h.at(4,5,8,'bookshelf')
    h.facewin(-3,6,7,1,1,S);h.facewin(3,6,9,2,2,S)
    h.log(-2,8,3,OAK,'x');h.lamp(-2,7,3,True)
    h.timber(1,5,2,9);h.lamp(3,8,2,True)
    h.lamp(-2,3,2,True);h.lamp(2,3,2,True)
    h.wattle([(x,10) for x in range(-5,0)]+[(-5,9),(-5,8)])
    h.tub(-4,9);h.pot(-3,1,9,'fern');h.at(-3,0,9,'grass_block')
    # Pottery-and-paper shopfront on one side, a three-plane leaded bay on
    # the other. Replace blue glass ribbon with clear panes and thin muntin.
    h.at(3,2,0,'spruce_fence',north=False,south=False,east=True,west=True,waterlogged=False)
    h.at(3,3,0,'spruce_fence',north=False,south=False,east=True,west=True,waterlogged=False)
    for x in (2,4):
        for y in (6,7):h.pane(x,y,-1,'front','light_gray_stained_glass_pane')
    for y in (6,7):h.log(3,y,-1,'stripped_spruce_log')
    for x in (-4,-2):
        h.pot(x,2,-1,'fern' if x==-4 else 'poppy')
    h.shingle(-4,6,12);h.at(-4,1,6,'furnace',facing=E,lit=False)
    h.stair(-1,3,1,'tuff_brick_stairs',E,'top')
    h.stair(1,3,1,'tuff_brick_stairs',W,'top')
    h.checkpoint('covered passage',0,1,6);h.checkpoint('stationer',-2,1,3)
    h.checkpoint('other shop',2,1,3);h.checkpoint('pend landing',0,5,3)
    h.checkpoint('first household',-3,5,5);h.checkpoint('second household',3,5,6)
    return h

def inn():
    h=Close('cross_keys_innyard',11,13,[15])
    h.yard(-5,5,0,12,'andesite')
    # Long taproom along the left. Set-back east end is stabling, not another
    # accommodation cube. The gated through-entry leads directly to a sky-lit
    # court, with a cross-range behind and guest rooms reached from the hall.
    h.masonry(-5,-1,0,12,mat='tuff_bricks')
    h.frame(-5,-1,-1,12,4,4,LIME,posts=(),timber=BEAM)
    h.masonry(1,5,0,4,mat=BUFF)
    h.frame(-1,5,0,4,4,3,PLASTER,posts=(2,),timber=OAK)
    h.masonry(-1,5,8,12,mat=STONE);h.frame(-1,5,8,12,4,3,PLASTER,posts=(2,),timber=OAK)
    h.roof(-1,5,8,12,7,'dark_oak',PLASTER,axis='x',endtrim='spruce')
    # At the street a single long, quiet eave distinguishes the inn from
    # two independent shops. The taller slate wing runs backwards *behind*
    # the front roof. The sheltered court is legible from the return lane.
    h.roof(-5,-1,3,12,8,SLATE,LIME,high=True)
    h.roof(-5,5,-1,4,8,'dark_oak',PLASTER,axis='x',endtrim='spruce')
    h.timber(0,5,0,7,'stripped_spruce_wood');h.timber(0,5,-1,8,'stripped_spruce_wood')
    h.return_jetty((-5,-1));h.door_at(-1,2,E);h.door_at(1,2,W)
    h.door_at(-1,6,E);h.door_at(2,8,N);h.door_at(-1,10,E)
    h.door_at(-1,2,E,5);h.door_at(-1,10,E,5)
    h.facewin(-4,2,0,2,2,sill='stone_brick');h.facewin(-4,6,-1,3,2,sill='dark_oak')
    h.facewin(2,2,0,2,1,sill='oak');h.facewin(1,5,0,1,2);h.facewin(3,5,0,2,2)
    h.facewin(-5,2,4,2,1,W);h.facewin(-5,6,4,2,2,W)
    h.facewin(-5,2,9,1,2,W);h.facewin(-5,6,9,1,2,W)
    h.facewin(5,2,10,2,1,E);h.facewin(2,5,12,2,2,S)
    h.facewin(3,2,12,1,1,S);h.facewin(0,5,8,2,1,N)
    # Framed wooden inn sign, deliberately blank (no block-entity payload).
    h.log(-5,4,-2,'stripped_dark_oak_wood','z');h.log(-5,4,-3,'stripped_dark_oak_wood','z')
    h.at(-5,3,-3,'iron_chain',axis='y',waterlogged=False)
    h.trap(-5,2,-3,'oak',N);h.lamp(-5,3,-2,True)
    h.stair(-1,3,0,'stone_brick_stairs',E,'top');h.stair(1,3,0,'stone_brick_stairs',W,'top')
    # Two balcony posts terminate on the courtyard's stone drains.
    for z in (5,7):
        h.at(0,0,z,'polished_andesite');h.post(0,z,1,3,OAK)
    h.floor(-1,0,4,9,y=4);h.ridgebeam(0,4,9,4)
    h.rail([(0,5,z) for z in (5,6,7)])
    h.door_at(-1,6,E,5)
    h.flight(-4,3)
    h.desk(-3,1,1);h.stool(-4,1,1,W);h.at(-3,1,10,'smoker',facing=N,lit=False)
    h.shingle(-4,10,12);h.at(-4,1,10,'furnace',facing=E,lit=False)
    h.sack(4,1,N);h.sack(4,3,N);h.at(3,1,3,'brewing_stand',has_bottle_0=False,has_bottle_1=False,has_bottle_2=False)
    h.at(3,1,11,'hay_block',axis='x');h.at(4,1,11,'hay_block',axis='y')
    h.tub(4,9);h.sack(0,11)
    h.bed(-3,5,10,'green',S);h.bed(4,5,2,'blue',S)
    h.bed(4,5,10,'red',S);h.bed(1,5,10,'red',S)
    h.chest(2,5,1,W);h.at(3,5,11,'bookshelf')
    h.at(4,0,6,'grass_block');h.pot(4,1,6,'fern')
    h.wattle([(5,5),(5,6),(5,7)])
    h.lamp(-2,3,3,True);h.lamp(2,3,2,True)
    h.log(-2,8,8,BEAM,'x');h.lamp(-2,7,8,True)
    # The actual carriage mouth flares towards the road, just before the
    # internal taproom door; a pair of stone springers reads as an arch.
    for x in (-1,1):
        h.box(x,1,0,x,2,1,None)
        h.at(x,3,0,None)
        h.stair(x,3,0,'stone_brick_stairs',E if x<0 else W,'top')
    h.log(0,3,0,BEAM,'x')
    h.shutter(-2,6,-2,2,'spruce')
    h.yard(0,5,-2,-1,'andesite')
    h.sack(4,-1,W);h.at(4,0,-1,'andesite');h.mask.add((4,-1))
    h.timber(1,5,0,3,'stripped_spruce_wood')
    h.facewin(5,2,1,2,1,E,sill='stone_brick');h.facewin(5,5,1,2,2,E)
    h.desk(3,1,-1);h.at(3,0,-1,'andesite');h.mask.add((3,-1))
    h.slab(2,1,-1,'oak_slab');h.at(2,0,-1,'andesite');h.mask.add((2,-1))
    # A lean, three-block dormer differentiates the east guest roof and
    # actually opens to the chamber below, not a roof ornament.
    h.box(2,8,-2,4,9,0,'stripped_spruce_wood',axis='x')
    h.pane(3,9,-2);h.box(3,9,-1,3,9,1,None)
    for z in range(-2,2):
        h.stair(2,10,z,'dark_oak_stairs',E);h.stair(4,10,z,'dark_oak_stairs',W)
        h.at(3,10,z,'dark_oak_planks');h.slab(3,11,z,'dark_oak_slab')
    h.checkpoint('taproom',-2,1,2);h.checkpoint('covered entry',0,1,3)
    h.checkpoint('courtyard',2,1,6);h.checkpoint('stable',2,1,9);h.checkpoint('gallery',-1,5,6)
    h.checkpoint('front guest',3,5,2);h.checkpoint('rear guest',2,5,10)
    return h

def croft():
    h=Close('roadside_bakecroft',9,13,[29,17],('hamlet','village','edge'),RURAL)
    # Eave fronts the lane: low stone croft and a side-gabled timber bake shed
    # at the back. Sky, orchard and work yard occupy the notch of this L.
    h.yard(-4,4,0,5,'gravel');h.yard(-4,4,6,10,'coarse_dirt');h.yard(-4,1,11,12,'grass_block')
    h.masonry(-4,4,0,5,mat=ROCK)
    h.timber(-4,4,0,3,OAK);h.timber(-4,4,5,3,OAK)
    # Low clipped hips. End slopes only start partway up the roof, unlike
    # the urban front gables. Brown clay shingles, spruce at the drip edge.
    for x in range(-5,6):
        hip=min(x+5,5-x)+1
        for z in range(-1,7):
            run=min(z+1,6-z);dy=min(run,hip);height=4+dy
            skin='mud_brick' if run else 'spruce'
            if hip<run:face=E if x<0 else W
            else:face=S if z<3 else N
            if dy:
                h.at(x,height-1,z,FULL[skin])
            if x in (-4,4) and 0<=z<=5:
                for level in range(4,height-1):h.at(x,level,z,PLASTER)
            h.stair(x,height,z,skin+'_stairs',face)
    for x in range(-2,3):
        h.slab(x,7,2,'mud_brick_slab','top')

    h.floor(-4,-1,5,10)
    h.walls(-4,-1,5,10,1,3,'mud_bricks','stripped_spruce_log')
    h.leanroof(-5,0,6,11,3,'spruce',up=1)
    h.door_at(0,0);h.door_at(0,5,S);h.door_at(-1,8,E)
    h.slab(0,0,-1,'stone_brick_slab','top');h.mask.add((0,-1))
    h.facewin(-3,2,0,2,1,sill='spruce',shutter=True);h.facewin(2,2,0,1,1)
    h.facewin(4,2,2,1,1,E);h.facewin(-4,2,2,1,1,W);h.facewin(2,2,5,1,1,S)
    h.facewin(-4,2,7,1,1,W);h.facewin(-3,2,10,1,1,S)
    h.shingle(-3,8,6);h.at(-3,1,8,'smoker',facing=E,lit=False)
    h.at(-2,1,6,'crafting_table');h.sack(-2,9);h.at(-3,1,9,'furnace',facing=E,lit=False)
    h.bed(-3,1,2,'gray',S);h.desk(2,1,2);h.stool(3,1,2,E);h.chest(-2,1,4,E)
    h.box(-1,1,4,-1,2,4,WOOD) # sleeping screen, not another room
    h.wattle([(4,z) for z in range(6,11)]+[(x,10) for x in range(1,5)])
    for x in (1,2,3):
        h.at(x,0,9,'farmland',moisture=7)
        h.at(x,1,9,'wheat',age=(7 if x!=2 else 5))
    h.tub(3,8);h.at(-4,1,11,'composter',level=2)
    h.timber(-4,4,2,4,OAK);h.lamp(1,3,2,True)
    # Shelter the front step with a low pent roof. Its posts are fence-sized,
    # the entrance passage remains two blocks high. Another true outbuilding
    # beyond the low ridge serves the oven and fenced growing yard.
    for x in (-1,1):
        h.at(x,0,-2,'andesite');h.mask.add((x,-2))
        for y in (1,2):h.fence(x,y,-2,'spruce')
    for x in (-1,0,1):
        h.slab(x,3,-2,'dark_oak_slab','top')
        h.at(x,4,-1,'spruce_planks')
    h.shingle(3,4,8);h.at(3,1,4,'furnace',facing=W,lit=False)
    for x in (-4,-3):h.log(x,1,-1,'spruce_log','z');h.at(x,0,-1,'coarse_dirt');h.mask.add((x,-1))
    h.trap(-4,2,-1,'spruce',S,'bottom',False)
    h.checkpoint('kitchen',-2,1,8);h.checkpoint('garden',1,1,7);h.checkpoint('sleeping bay',-2,1,2)
    return h

def cloth_hall():
    h=Close('quayside_cloth_hall',15,17,[14,26],('city','town'),
            ['COAST','ATLANTIC','VALLEY','HIGHLAND','BIRCH','TAIGA','DARKWOOD'])
    # Three distinct masses: stone counting house at the street; open cloth
    # exchange under a low colonnade; rear store/hall tented over the court.
    h.yard(-7,7,0,16,'stone_bricks')
    h.masonry(-7,-1,0,14,mat='tuff_bricks');h.frame(-7,-1,-1,14,4,4,BUFF,posts=(-4,),timber=BEAM)
    h.roof(-7,-1,-1,14,8,'dark_prismarine',BUFF,high=True,endtrim='dark_oak')
    h.masonry(-1,7,11,16,mat=ROCK);h.frame(-1,7,11,16,4,3,PLASTER,posts=(3,),timber=OAK)
    h.roof(-1,7,11,16,7,TILE,PLASTER,axis='x',endtrim='spruce')
    # Loading loggia holds the exchange's cloth tables, but leaves a true
    # street-facing aisle and a deeper outdoor dyer's court behind it.
    h.walls(1,7,0,5,0,0,'andesite')
    h.box(7,1,1,7,3,5,STONE);h.box(1,1,5,7,3,5,PLASTER)
    for x in (1,4,7):
        h.at(x,1,0,'polished_andesite');h.post(x,0,2,3,OAK)
        h.post(x,5,1,3,OAK)
    h.timber(1,7,0,4);h.timber(1,7,5,4);h.roof(1,7,0,5,5,'mud_brick',PLASTER,axis='x',endtrim='spruce')
    h.door_at(4,5,S);h.door_at(-1,3,E);h.door_at(-1,8,E)
    h.door_at(-1,12,E,5);h.door_at(3,11,N)
    h.hatch(-6,-4,0,'dark_oak');h.facewin(-3,2,0,2,2,sill='stone_brick')
    h.facewin(-6,6,-1,2,2,sill='dark_oak');h.facewin(-3,6,-1,2,2,sill='dark_oak')
    h.facewin(-4,10,-1,1,1);h.return_jetty((-7,-4,-1))
    h.facewin(-7,2,3,2,2,W);h.facewin(-7,2,10,2,1,W);h.facewin(-7,6,8,3,2,W)
    h.facewin(-1,6,5,2,2,E);h.facewin(-1,6,9,2,2,E)
    h.facewin(-4,6,14,2,2,S);h.facewin(4,5,11,2,2,N)
    h.facewin(7,2,12,2,1,E);h.facewin(2,5,16,2,2,S)
    h.flight(-6,4);h.flight(1,15,1,0)
    h.shingle(-6,11,13);h.at(-6,1,11,'furnace',facing=E,lit=False)
    h.at(-5,1,2,'cartography_table');h.at(-6,1,2,'loom',facing=S)
    h.at(-5,1,1,'lectern',facing=E,has_book=False,powered=False)
    for x in (2,3,5,6):
        h.at(x,1,3,'dark_oak_planks');h.at(x,2,3,('blue','light_gray','cyan','gray')[(2,3,5,6).index(x)]+'_carpet')
    h.sack(1,12);h.sack(1,14);h.at(6,1,15,'loom',facing=W)
    h.bed(-5,5,11,'white',S);h.bed(-3,5,11,'cyan',S);h.bed(5,5,13,'light_gray',S)
    h.chest(-2,5,0,S);h.at(-2,5,13,'bookshelf');h.chest(0,5,15,E)
    for z in (7,9):h.tub(6,z);h.sack(7,z,N)
    h.at(2,0,9,'grass_block');h.pot(2,1,9,'fern')
    for x in (2,6):
        h.log(x,4,1,OAK,'z');h.lamp(x,3,1,True)
    h.lamp(-2,3,4,True);h.timber(-7,-1,4,8);h.lamp(-5,7,4,True)
    h.shutter(-6,6,-2,2);h.sillbox(-3,-2,5,-2,['fern','allium'])
    # A working upper hoist lets cloth bolts pass from the lane to the attic.
    h.log(-4,11,-2,OAK,'z');h.log(-4,11,-3,OAK,'z')
    h.at(-4,10,-3,'iron_chain',axis='y',waterlogged=False)
    h.trap(-4,9,-1,'spruce',N)
    h.sack(6,1,W);h.sack(5,4,N)
    # Stepped masonry parapet on the quay hides the tile rake at this end.
    # It carries the working hoist above a narrow loft hatch and has its own
    # distinct contour, not a timber house with a different roof colour.
    for x in range(-8,1):
        for y in range(8,16):h.at(x,y,-2,None)
    for x,height in zip(range(-7,0),(9,11,12,14,12,11,9)):
        h.box(x,8,-1,x,height,-1,'bricks')
        h.slab(x,height+1,-1,'stone_brick_slab')
        if x in (-7,-1):
            h.at(x,8,-2,'polished_andesite')
            h.at(x,9,-2,'brick_wall',up=True)
    h.trap(-4,9,-2,'spruce',N);h.facewin(-4,10,-1,1,2)
    h.log(-4,12,-2,'stripped_spruce_wood','z');h.log(-4,12,-3,'stripped_spruce_wood','z')
    h.at(-4,11,-3,'iron_chain',axis='y',waterlogged=False)
    h.at(-4,10,-3,'iron_chain',axis='y',waterlogged=False)
    h.shutter(-7,6,-2,2);h.facewin(7,2,2,2,1,E,sill='stone_brick')
    h.checkpoint('counting house',-2,1,3);h.checkpoint('open market',3,1,1)
    h.checkpoint('dyers court',4,1,8);h.checkpoint('rear hall',3,1,14)
    h.checkpoint('bedchamber',-4,5,11);h.checkpoint('loft',4,5,14)
    return h

DESIGNS=(weaver,bakehouse,double_front,inn,croft,cloth_hall)
def write():
    ix=json.loads((ASSETS/'index.json').read_text())
    assert len(set(ix))==len(ix)
    for design in DESIGNS:
        h=design();j=h.data();name=h.id+'.json'
        if name not in ix:ix.append(name)
        (ASSETS/name).write_text(json.dumps(j,separators=(',',':'))+'\n')
    (ASSETS/'index.json').write_text(json.dumps(ix,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':write()
