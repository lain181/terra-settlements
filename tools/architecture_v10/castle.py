"""Original 0.10 defensive architecture; no external schematics.

The keep combines an irregular bailey, a long hall, flanking towers and a
stair-lit tower, with a north-facing entrance. City wall modules preserve the
0.9 anchor, footprint limits and passage position used by saved starts.
"""
from pathlib import Path
import sys, json
from collections import Counter
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'architecture_v08'))
from homes import Home, ASSETS, STONE, SLATE, BEAM, N,E,S,W, STEP

PREFIX='v07_10_castle_'
DRESS='polished_andesite'
CORE='stone_bricks'
SLATE_BLOCK='deepslate_tiles'
TIMBER='spruce_planks'

class Castle(Home):
    def __init__(self,id,w,d,role,contexts=['city','town']):
        super().__init__('castle',w,d,['ANY'],[role],contexts)
        self.id=PREFIX+id
        self.spawn=None
        self.goals=[]
    def data(self):
        data=super().data()
        data['source']='original medieval defensive architecture Terra Settlements 0.10'
        return data

    def stonewall(self,a,b,c,d,lo,hi):
        self.walls(a,b,c,d,lo,hi,CORE)
        # Battered stonework at the splash zone; dressed quoins remain clear.
        for x,z in product(range(a,b+1),range(c,d+1)):
            if x not in (a,b) and z not in (c,d):continue
            for y in range(lo,hi+1):
                if x in (a,b) and z in (c,d):
                    if (y-lo)%3==0:self.at(x,y,z,DRESS)
                elif y==lo:
                    self.at(x,y,z,'cobblestone' if (x+z)%5 else 'mossy_cobblestone')
                elif y==lo+1 and (2*x+3*z)%9<3:
                    self.at(x,y,z,'mossy_stone_bricks')
                elif (y-lo)%6==5:
                    self.at(x,y,z,DRESS)
                elif (5*x+7*z+3*y)%43==0:
                    self.at(x,y,z,'cracked_stone_bricks')

    def slit(self,x,y,z,face=N,h=2):
        for yy in range(y,y+h):
            self.pane(x,yy,z,'front' if face in (N,S) else 'side','gray_stained_glass_pane')
        self.at(x,y+h,z,DRESS)

    def cornice(self,a,b,c,d,y):
        for x in range(a,b+1):
            self.stair(x,y,c,'stone_brick_stairs',S,'top')
            self.stair(x,y,d,'stone_brick_stairs',N,'top')
        for z in range(c+1,d):
            self.stair(a,y,z,'stone_brick_stairs',E,'top')
            self.stair(b,y,z,'stone_brick_stairs',W,'top')

    def crenel(self,a,b,c,d,y):
        self.walls(a,b,c,d,y,y,CORE)
        for x,z in product(range(a,b+1),range(c,d+1)):
            if x not in (a,b) and z not in (c,d):continue
            if (x+z)%3!=0:
                self.at(x,y+1,z,CORE)
                self.slab(x,y+2,z,'stone_brick_slab')
            else:self.slab(x,y+1,z,'stone_brick_slab')

    def hip(self,a,b,c,d,y,steep=False):
        count=min(b-a,d-c)//2
        for i in range(count+1):
            r=y+i+(i//2 if steep else 0)
            if i:
                self.walls(a+i,b-i,c+i,d-i,r-1,r-1,SLATE_BLOCK)
                if steep and i%2==0:self.walls(a+i,b-i,c+i,d-i,r-2,r-2,SLATE_BLOCK)
            if i==count:
                self.box(a+i,r,c+i,b-i,r,d-i,SLATE_BLOCK)
                return r
            for z in range(c+i+1,d-i):
                self.stair(a+i,r,z,'deepslate_tile_stairs',E)
                self.stair(b-i,r,z,'deepslate_tile_stairs',W)
            for x in range(a+i,b-i+1):
                self.stair(x,r,c+i,'deepslate_tile_stairs',S)
                self.stair(x,r,d-i,'deepslate_tile_stairs',N)

    def flight(self,x,z,y,n=5,face=S):
        dx,dz=STEP[face]
        for i in range(n):
            a,c=x+dx*i,z+dz*i
            self.stair(a,y+i+1,c,'spruce_stairs',face)
            self.box(a,y+i+2,c,a,y+i+4,c,None)
            if y==0 and i>0:self.box(a,1,c,a,i,c,TIMBER)
        self.goals.append((x+n*dx,y+n+1,z+n*dz))

    def octagonal(self,cx,cz,r,lo,hi,roof=True):
        # A true chamfered footprint, rather than a square with decorative corners.
        pts={(cx+x,cz+z) for x,z in product(range(-r,r+1),repeat=2) if abs(x)+abs(z)<=2*r-1}
        border={(x,z) for x,z in pts if any((x+dx,z+dz) not in pts for dx,dz in STEP.values())}
        if lo==1:
            for x,z in sorted(pts):self.floor(x,x,z,z,CORE)
        for x,z in sorted(border):
            for y in range(lo,hi+1):
                self.at(x,y,z,DRESS if (abs(x-cx)==r and abs(z-cz)==r-1 or abs(z-cz)==r and abs(x-cx)==r-1) and y%3==0 else CORE)
        for x,z in sorted(pts):self.at(x,hi+1,z,CORE)
        # Weather skirt and proud cornice delineate the tower's storeys.
        for x,z in sorted(border):
            for y in range(lo,hi+1):
                if y==lo:self.at(x,y,z,'cobblestone')
                elif y==lo+1 and (x+z)%4 in (0,1):self.at(x,y,z,'mossy_cobblestone')
                elif y in (6,12,18,24):self.at(x,y,z,DRESS)
            if abs(x-cx)==r and abs(z-cz)<=r-2:
                dx=1 if x>cx else -1
                self.stair(x+dx,hi,z,'stone_brick_stairs',W if dx>0 else E,'top')
            elif abs(z-cz)==r and abs(x-cx)<=r-2:
                dz=1 if z>cz else -1
                self.stair(x,hi,z+dz,'stone_brick_stairs',N if dz>0 else S,'top')
        for y in range(lo+2,hi-1,5):
            self.slit(cx,y,cz-r,N);self.slit(cx,y,cz+r,S)
            self.slit(cx-r,y,cz,W);self.slit(cx+r,y,cz,E)
        if roof:
            top=self.hip(cx-r,cx+r,cz-r,cz+r,hi+2,True)
            self.at(cx,top+1,cz,'iron_bars',north=False,east=False,south=False,west=False,waterlogged=False)
        else:
            for x,z in sorted(border):
                self.at(x,hi+2,z,CORE)
                if (x+z)%2==0:self.at(x,hi+3,z,CORE)
        return pts

    def benchpair(self,x,z,y=1):
        self.stair(x,y,z,'spruce_stairs',N)
        self.slab(x+1,y,z,'spruce_slab','top')
        self.stair(x+2,y,z,'spruce_stairs',N)


def hill_keep():
    h=Castle('hill_keep',25,26,40)
    # Forecourt's asymmetry is determined by the two flanking wings: a
    # castellated watchtower on the left, a roofed stair turret on the right.
    h.floor(-4,4,0,10,'stone_bricks')
    h.floor(-9,-5,4,12,'cobblestone')
    h.floor(5,9,7,12,'cobblestone')
    h.floor(-8,8,11,23,CORE)
    # Entrance arcade and outer curtain, with no blocks across the gate mouth.
    h.floor(-8,-5,0,4,CORE);h.floor(5,8,0,4,CORE)
    h.stonewall(-8,-5,0,4,1,8);h.stonewall(5,8,0,4,1,7)
    h.box(-4,4,0,4,5,2,CORE)
    for dx in (-1,1):
        h.box(dx*4,1,0,dx*4,3,2,CORE)
        h.stair(dx*3,3,0,'stone_brick_stairs',W if dx>0 else E,'top')
        h.stair(dx*2,4,0,'stone_brick_stairs',W if dx>0 else E,'top')
    h.box(-4,6,0,4,6,2,DRESS)
    for x in (-4,4):h.box(x,2,-1,x,5,-1,'polished_andesite')
    for x in (-3,3):h.stair(x,4,-1,'stone_brick_stairs',W if x>0 else E,'top')
    for x in range(-4,5):h.slab(x,6,-1,'stone_brick_slab','top')
    h.at(0,7,0,'chiseled_stone_bricks')
    # Heraldic two-colour pennants anchored to the front of the gate piers.
    for x in (-7,7):
        h.log(x,6,-1,'stripped_dark_oak_log','x')
        h.at(x,5,-1,'red_wool');h.at(x,4,-1,'yellow_wool');h.at(x,3,-1,'red_wool')
    for x in (-4,-2,0,2,4):h.at(x,7,0,CORE)
    for a,b,hi in ((-8,-5,8),(5,8,7)):
        h.floor(a,b,0,4,CORE,y=hi+1)
        for x in range(a,b+1):
            h.pane(x,3,0,'front','gray_stained_glass_pane') if x in (-6,6) else None
        if a<0:h.crenel(a,b,0,4,hi+2)
        else:h.hip(a,b,0,4,hi+2)
    # Low bailey curtain follows an offset approach. Usable court is not a
    # uniform square; two paved shoulders open into a narrower entrance.
    for side in (-1,1):
        a=-9 if side<0 else 9
        for z in range(4 if side<0 else 7,12):
            h.box(a,1,z,a,4,z,CORE)
            h.at(a,5,z,DRESS)
            if z%3!=1:h.at(a,6,z,CORE)
        h.box(min(side*5,side*9),1,4 if side<0 else 7,max(side*5,side*9),4,4 if side<0 else 7,CORE)
    # Keep: tall, slate-roofed great hall and upper chambers.
    h.stonewall(-6,6,11,24,1,14)
    h.floor(-6,6,11,24,CORE)
    h.floor(-6,6,11,24,TIMBER,y=5)
    h.floor(-6,6,11,24,TIMBER,y=10)
    h.door(0,1,11,'dark_oak')
    h.box(-1,4,10,1,4,10,DRESS)
    h.stair(-1,3,10,'stone_brick_stairs',E,'top');h.stair(1,3,10,'stone_brick_stairs',W,'top')
    # Limestone-dressed great hall: pale ashlar above the darker lower masonry,
    # sandstone tracery, and a continuous timber eave below the slate roof.
    for x,z in product(range(-6,7),range(11,25)):
        if x not in (-6,6) and z not in (11,24):continue
        for y in range(7,15):
            if x in (-6,6) and z in (11,24):continue
            if y in (9,14):h.at(x,y,z,DRESS)
            elif (x+z)%6!=0:h.at(x,y,z,'tuff_bricks' if (x+z)%3==0 else 'calcite')
    h.eaves(-6,6,11,24,15,'z',SLATE,'calcite',SLATE,side=1,lip=0,steep=True)
    for x in (-4,0,4):
        # Sandstone arches mark deep-set upper lancets and make facade scale legible.
        h.slab(x,6,10,'smooth_sandstone_slab','top')
        h.stair(x,9,10,'stone_brick_stairs',S,'top')
        h.slab(x,11,10,'smooth_sandstone_slab','top')
        h.stair(x,14,10,'stone_brick_stairs',S,'top')
    for x in (-6,6):
        h.box(x,1,10,x,13,10,DRESS)
        h.stair(x,14,10,'stone_brick_stairs',S,'top')
    # A shallow timber rain canopy over the keep's carved entry arch.
    h.box(-2,4,9,2,4,10,'spruce_planks')
    for x in (-2,2):h.stair(x,3,10,'spruce_stairs',S,'top')
    h.box(-2,5,9,2,5,9,'dark_oak_planks')
    for x in range(-2,3):h.stair(x,6,9,'deepslate_tile_stairs',S)
    for x in (-4,0,4):
        if x!=0:h.slit(x,2,11)
        h.slit(x,7,11,h=2);h.slit(x,12,11,h=2)
    for z in (14,19,22):
        for y in (3,7,12):
            h.slit(-6,y,z,W);h.slit(6,y,z,E)
    h.flight(-3,13,0,5,S)
    h.flight(2,14,5,5,S)
    # Tower on left: octagonal stair tower, connected at two chamber levels.
    h.octagonal(-8,20,4,1,24,False)
    h.floor(-11,-5,17,23,CORE,y=5)
    h.floor(-11,-5,17,23,CORE,y=10)
    h.floor(-11,-5,17,23,CORE,y=15)
    h.floor(-11,-5,17,23,CORE,y=20)
    # Clear internal great-hall/guard-tower passages.
    for y in (1,6,11):
        h.box(-6,y,19,-4,y+1,20,None)
    # Continuous four stacked flights, alternating direction from level 10.
    h.flight(-9,18,0,5,S)
    h.flight(-7,22,5,5,N)
    h.flight(-9,18,10,5,S)
    h.flight(-7,22,15,5,N)
    h.flight(-9,18,20,5,S)
    h.post(-8,20,26,32,'stripped_dark_oak_log')
    h.box(-7,29,20,-5,31,20,'red_wool')
    h.box(-7,30,20,-5,30,20,'yellow_wool')
    h.at(-4,30,20,'red_wool')
    # Right round tower: pointed slate spire and upper balcony visible over
    # roofs. Its lower chamber is connected but otherwise a distinct mass.
    h.octagonal(8,21,4,1,19,True)
    h.box(4,1,19,7,3,20,None)
    h.floor(5,10,18,24,CORE,y=5)
    h.floor(5,10,18,24,CORE,y=10)
    h.floor(5,10,18,24,CORE,y=15)
    h.flight(9,23,0,5,N)
    h.flight(7,19,5,5,S)
    h.flight(9,23,10,5,N)
    h.lamp(10,6,23)
    # Keep interior: hall with banquet table, shield display, fireplace,
    # stores and living quarters instead of an unused hollow shell.
    for z in range(16,21):
        h.at(0,1,z,'dark_oak_planks')
        h.stair(-1,1,z,'spruce_stairs',W)
        h.stair(1,1,z,'spruce_stairs',E)
    h.at(3,1,24,'furnace',facing=N,lit=False)
    h.at(2,1,23,'crafting_table')
    h.chest(-2,1,23,N)
    h.box(3,2,24,3,12,24,'bricks')
    h.box(3,13,24,3,25,24,'bricks')
    h.slab(3,26,24,'stone_brick_slab','top')
    for x,z in ((-5,12),(5,12),(-5,22),(5,22)):
        for y in (1,6,11):
            if h.state(x,y,z)=='air' and h.state(x,y-1,z)!='air':h.lamp(x,y,z)
    h.bed(-2,6,22,'blue',N);h.bed(1,6,22,'red',N)
    h.at(-4,6,23,'bookshelf');h.chest(2,6,23,N)
    h.at(-2,11,22,'smithing_table');h.chest(2,11,22,N)
    # Well and small armour bench in forecourt. Paving is irregular and a
    # garden is sheltered behind the lower rear curtain.
    h.floor(4,7,5,7,'cobblestone')
    for x,z in ((4,5),(6,5),(4,7),(6,7)):
        h.post(x,z,1,3,'stripped_spruce_log')
    h.box(4,1,5,6,1,7,CORE);h.at(5,1,6,'cauldron')
    h.box(3,4,4,7,4,8,'spruce_planks');h.hip(3,7,4,8,5)
    h.chest(-7,1,9,E);h.at(-7,1,10,'barrel',facing=E,open=False)
    h.door(-6,1,4,'dark_oak',S)
    h.door(5,1,3,'dark_oak',W)
    h.lamp(-6,1,1);h.chest(-7,1,2,E)
    h.lamp(6,1,2);h.at(7,1,2,'barrel',facing=W,open=False)
    h.at(-7,0,11,'mossy_cobblestone')
    h.goals.extend([(0,1,11),(0,1,13),(0,6,19),(0,11,19)])
    # The internal passages were carved after floors and stair clearances.
    return h


def gatehouse():
    h=Castle('gatehouse',15,9,38,['city','town'])
    # Preserve the old seven-wide road void and identical wall interfaces.
    for side in (-1,1):
        a,b=sorted((side*4,side*7))
        hi=15 if side<0 else 13
        h.floor(a,b,0,8,CORE)
        h.stonewall(a,b,0,8,1,hi-1)
        h.floor(a,b,0,8,CORE,y=6)
        h.floor(a,b,0,8,CORE,y=hi)
        h.door(side*5,1,8,'dark_oak',S)
        h.door(side*7,7,4,'dark_oak',E if side>0 else W)
        h.door(side*4,8,4,'dark_oak',W if side>0 else E)
        for y in (3,10):
            h.slit(side*5,y,0);h.slit(side*5,y,8,S)
            h.slit(side*7,y,2,E if side>0 else W)
        # Old tower paths retained; compact stair turns onto bridge.
        for i in range(4):
            h.stair(side*6,i+1,4-i,'spruce_stairs',N)
            h.box(side*6,i+2,4-i,side*6,i+4,4-i,None)
        h.stair(side*5,5,1,'spruce_stairs',W if side>0 else E)
        h.box(side*5,6,1,side*5,8,1,None)
        h.stair(side*5,6,2,'spruce_stairs',S)
        h.at(side*4,7,4,CORE)
        h.stair(side*5,7,4,'spruce_stairs',W if side>0 else E)
        h.lamp(side*5,1,1)
        for x in range(a,b+1):
            for z in (0,8):h.at(x,12,z,DRESS)
        for z in range(9):h.at(side*7,12,z,DRESS)
        for x in range(a,b+1):h.stair(x,12,-1,'stone_brick_stairs',S,'top')
        # Deep-cut slits in the sheltered upper guardrooms, stone jambs.
        for z in (1,7):h.slab(side*7,9,z,'stone_brick_slab','top')
        h.log(side*6,10,-1,'stripped_dark_oak_log','x')
        h.at(side*6,9,-1,'red_wool');h.at(side*6,8,-1,'yellow_wool');h.at(side*6,7,-1,'red_wool')
        if side<0:
            h.crenel(a,b,0,8,hi+1)
            # Roofed timber watch shelter sits behind the open fighting deck.
            for x in (a,b):
                for z in (2,6):h.post(x,z,hi+2,hi+4,'stripped_dark_oak_log')
            h.hip(a,b,1,7,hi+5,True)
        else:
            h.hip(a,b,0,8,hi+1)
        # Angle brackets dress the bridge opening without encroaching on the
        # six-block-high clear road envelope.
        for z in (1,7):h.stair(side*3,6,z,'stone_brick_stairs',W if side<0 else E,'top')
    h.box(-3,7,1,3,7,7,CORE)
    for z in (1,7):
        h.box(-3,8,z,3,8,z,CORE)
        for x in (-3,-1,1,3):
            h.at(x,9,z,CORE);h.slab(x,10,z,'stone_brick_slab')
        h.lamp(0,6,z,True)
    h.box(-2,8,2,2,8,2,'dark_oak_planks')
    # Upper guard gallery has distinct opening and timber lintel profile.
    for x in (-2,0,2):h.pane(x,8,1,'front','gray_stained_glass_pane')
    h.at(0,10,1,CORE);h.post(0,1,11,14,'stripped_dark_oak_log')
    h.box(1,13,1,2,14,1,'red_wool')
    return h


def round_bastion():
    h=Castle('round_bastion',9,9,37,['city','town'])
    h.octagonal(0,4,4,1,12,True)
    # Reuse the old side access coordinates where city rampart meets this
    # corner tower; squared buttresses project just at these seams.
    h.floor(-4,4,0,8,CORE,y=6)
    h.floor(-4,4,0,8,CORE,y=12)
    for x,z in ((3,8),(4,4),(0,8)):
        if (x,z) not in h.mask:h.floor(x,x,z,z,CORE)
    h.door(3,1,8,'dark_oak',S)
    h.door(4,7,4,'dark_oak',E)
    h.door(0,7,8,'dark_oak',S)
    for i in range(6):
        z=6-i
        h.stair(-3,i+1,z,'spruce_stairs',N)
        h.box(-3,i+2,z,-3,i+4,z,None)
    h.lamp(2,1,2);h.lamp(2,7,2)
    h.chest(1,1,6,N);h.at(1,7,6,'barrel',facing=N,open=False)
    h.goals.extend([(3,1,8),(4,7,4),(0,7,8),(0,7,4)])
    return h


def curtain():
    h=Castle('curtain',11,5,36,['city','town'])
    h.floor(-5,5,0,2,CORE)
    h.box(-5,1,0,5,2,2,'cobblestone')
    h.box(-5,3,0,5,6,2,CORE)
    h.box(-5,3,0,5,3,0,'tuff_bricks')
    h.box(-5,6,0,5,6,0,DRESS)
    h.box(-5,7,0,5,7,0,DRESS)
    for x in range(-5,6):
        h.stair(x,6,-1,'stone_brick_stairs',S,'top')
        if x%2==0:
            h.at(x,8,0,CORE);h.slab(x,9,0,'stone_brick_slab')
        else:h.slab(x,8,0,'stone_brick_slab')
    for x in (-4,0,4):
        h.floor(x,x,-1,-1,CORE)
        h.box(x,1,-1,x,4,-1,DRESS)
        h.stair(x,5,-1,'stone_brick_stairs',S)
    for x in (-2,2):
        h.at(x,2,0,'mossy_stone_bricks');h.at(x,3,0,'cracked_stone_bricks')
    h.rail([(x,7,2) for x in range(-5,6)],'dark_oak')
    h.at(0,7,2,CORE);h.lamp(0,8,2)
    return h

DESIGNS=(hill_keep,gatehouse,round_bastion,curtain)


def validate(h):
    for (x,y,z),(b,p) in h.b.items():
        assert abs(x)<=h.w//2+2 and -3<=z<=h.d+1 and -3<=y<=36,(h.id,(x,y,z),b)
        if b=='lantern':assert h.state(x,y+(1 if p.get('hanging')=='true' else -1),z)!='air',(h.id,b,(x,y,z))
        if b.endswith('_door') and p['half']=='lower':
            assert h.state(x,y-1,z)!='air' and h.state(x,y+1,z)==b,(h.id,b,(x,y,z))
    for x,z in h.mask:assert h.state(x,0,z)!='air',(h.id,(x,z))
    if h.id.endswith('hill_keep'):
        from check_homes import routes
        seen=routes(h)
        assert set(h.goals)<=seen,(h.id,'inaccessible landing',set(h.goals)-seen)
        for (x,y,z),(b,p) in h.b.items():
            if b.endswith('_door') and p.get('half')=='lower':assert (x,y,z) in seen,(h.id,'door',x,y,z)
            if b in ('chest','barrel','furnace','crafting_table','smithing_table') or b.endswith('_bed') and p.get('part')=='foot':
                assert any((x+dx,y,z+dz) in seen for dx,dz in STEP.values()),(h.id,'destination',b,x,y,z)
        print(h.id,'reachable dry walker cells',len(seen),'tested goals',len(h.goals))
    if h.id.endswith(('gatehouse','round_bastion')):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'architecture_v09'))
        from check_city import check_stairways
        check_stairways(h)
    if h.id.endswith('gatehouse'):
        for x,z in product(range(-3,4),range(9)):
            assert (x,z) not in h.mask and all(h.state(x,y,z)=='air' for y in range(6))
    if h.id.endswith('curtain'):
        assert all(h.state(x,y,1)=='air' for x in range(-5,6) for y in (7,8))

if __name__=='__main__':
    for design in DESIGNS:
        h=design();validate(h)
        data=h.data()
        (ASSETS/(h.id+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
        print(h.id,h.w,h.d,data['height'],len(h.b),'blocks',len(h.mask),'floor cells')
