"""Two street studies. Rebuild from the catalogue with Python 3.10+."""
from pathlib import Path
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'architecture_v14'))
from craft import Craft, ASSETS, FILES, BEAM, N, S, E, W, walk

LIME, WHITE, STONE = 'smooth_sandstone', 'calcite', 'stone_bricks'
OAK, TILE, SLATE = 'oak', 'brick', 'deepslate_tile'
PINE = 'stripped_spruce_log'
GLASS = 'light_blue_stained_glass_pane'


class Study(Craft):
    def __init__(self, i):
        super().__init__(i, ASSETS)
        self.b, self.mask = {}, set()

    def shell(self, l, r, f, b, y, top, posts, face=WHITE, timber=BEAM):
        """Enclosed storey with a continuous perimeter plate."""
        self.box(l,y,f,r,y,b,'spruce_planks')
        for z in (f,b):
            self.box(l,y+1,z,r,top-1,z,face)
            for x in posts:
                self.post(x,z,y+1,top-1,timber)
            for t in (y,top):
                self.strap(l,r,t,z,timber)
        for x in (l,r):
            self.box(x,y+1,f+1,x,top-1,b-1,face)
            for t in (y,top):
                self.box(x,t,f+1,x,t,b-1,timber,axis='z')
            if b-f>5:
                self.post(x,(f+b)//2,y+1,top-1,timber)

    def base(self,l,r,b,posts,face=STONE,top=4):
        self.floor(l,r,0,b)
        self.shell(l,r,0,b,0,top,posts,face)
        for z in range(b+1):
            for x in range(l,r+1):
                if x in (l,r) or z in (0,b):
                    self.at(x,0,z,'cobblestone')
                    if self.state(x,1,z)==STONE and (x+3*z)%4==1:
                        self.at(x,1,z,'andesite')
        self.door(0,1,0)
        self.at(0,0,0,'polished_andesite')

    def flight(self,x,z=1):
        for i in range(4):
            self.stair(x,i+1,z+i,'spruce_stairs',S)
            self.box(x,i+2,z+i,x,max(4,i+2),z+i,None)
            if i:
                self.box(x,1,z+i,x,i,z+i,'spruce_planks')

    def roof(self,c,f,b,a,y,roof,face=WHITE,across=False,steep=False,edge='dark_oak'):
        """Ridge with two closed gable ends. Pitch changes above the eaves."""
        def pos(u,t,v):
            return (v,t,c+u) if across else (c+u,t,v)
        for u in range(-a,a+1):
            run=a-abs(u)
            t=y+run+min(1,max(0,run-2))*steep
            direction=(S if u<0 else N) if across else (E if u<0 else W)
            for v in range(f,b+1):
                border=v in (f,b)
                mat=edge if border else roof
                if v in (f+1,b-1):
                    for j in range(y,t):
                        self.at(*pos(u,j,v),BEAM if j==y or u==0 else face,
                                **({'axis':'z' if across else 'x'} if j==y else {}))
                if not u:
                    self.at(*pos(u,t-1,v),BEAM,axis='x' if across else 'z')
                    self.slab(*pos(u,t,v),mat+'_slab')
                    continue
                else:
                    self.stair(*pos(u,t,v),mat+'_stairs',direction)
                if run>0 and (border or self.state(*pos(u,t-1,v))=='air'):
                    self.stair(*pos(u,t-1,v),mat+'_stairs',{N:S,S:N,E:W,W:E}[direction],'top')
                if steep and run==3:
                    # Fill the landing where successive steps differ by two.
                    self.at(*pos(u,t-1,v),edge+'_planks' if border else
                            {'brick':'bricks',SLATE:'deepslate_tiles'}.get(roof,roof+'_planks'))
                    if border:
                        self.stair(*pos(u,t-2,v),edge+'_stairs',direction,'top')

    def window(self,x,y,z=0,w=2,shutters=False,flowers=False):
        self.pane_run_color(x,y,z,w)
        for u in range(x,x+w):
            if flowers:
                self.at(u,y-1,z-1,'grass_block')
                self.trap(u,y-1,z-2,'spruce',N)
                self.at(u,y,z-1,('poppy','azure_bluet','red_tulip')[u%3])
            else:
                self.slab(u,y-1,z-1,'spruce_slab','top')
        for u,d in ((x-1,W),(x+w,E)):
            if flowers:
                self.trap(u,y-1,z-1,'spruce',d)
            if shutters:
                for j in (y,y+1):
                    self.trap(u,j,z-1,'spruce',N)

    def pane_run_color(self,x,y,z,w=2,side=False):
        for i in range(w):
            for t in (y,y+1):
                self.pane(x+(0 if side else i),t,z+(i if side else 0),
                          'side' if side else 'front',GLASS)

    def stack(self,x,z,top,bottom=1):
        self.box(x,bottom,z,x,top,z,'bricks')
        self.at(x,top-1,z,'polished_granite')
        self.at(x,top+1,z,'brick_wall',up=True)
        self.slab(x,top+2,z,'brick_slab')

    def jetty(self,posts):
        for x in posts:
            self.stair(x,3,-1,'dark_oak_stairs',S,'top')
            self.log(x,4,-1,'spruce_log','z')

    def table(self,x,z):
        self.fence(x,1,z,'oak')
        self.at(x,2,z,'oak_pressure_plate',powered=False)
        self.stair(x+1,1,z,'spruce_stairs',E)

    def write(self):
        assert self.state(0,1,0).endswith("_door") or self.n==35
        assert all(self.state(0,y,z)=='air' for y in (1,2) for z in range(-3,0))
        reached=walk({pos:q[0] for pos,q in self.b.items()})
        assert tuple(self.spawn) in reached
        beds=[]; jobs=[]
        for (x,y,z),(k,p) in sorted(self.b.items()):
            if k.endswith('_bed') and p['part']=='foot':
                beds.append([x,y,z])
                assert any((x+dx,y,z+dz) in reached for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))), (self.n,x,y,z)
            if k in ('blast_furnace','loom','cartography_table'):
                jobs.append([x,y,z,'minecraft:'+k])
                assert any((x+dx,y,z+dz) in reached for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))), (self.n,x,y,z)
        assert len(beds)>=len(self.meta.get('beds',[]))
        assert len(jobs)>=len(self.meta.get('workstations',[]))
        if 'beds' in self.meta:
            self.meta.update(beds=beds,workstations=jobs)
        self.meta.update(floor_mask=sorted(self.mask))
        # The parent checks bounds and serializes the palette.
        if self.original==self.b and self.meta.get("finish")=="0.15":
            return
        self.save()
        self.meta.update(finish='0.15',design='Terra Settlements 0.15')
        (ASSETS/FILES[self.n]).write_text(json.dumps(self.meta,separators=(',',':'))+'\n')
        print(self.n,len(self.b),self.meta['height'],len(reached))


def merchant(h):
    h.base(-5,5,5,[-5,-1,1,5])
    h.shell(-5,5,-1,5,4,8,[-5,-1,1,5])
    h.jetty((-5,-1,1,5))
    for i in range(4):
        h.stair(-i,1+i,4,"spruce_stairs",W)
        h.box(-i,i+2,4,-i,5,4,None)
    for x in (-3,2):
        h.window(x,2,flowers=x==2)
        h.pane_run_color(x,2,5)
        h.pane_run_color(x,6,5)
    h.window(-4,6,-1,3,True,True)
    h.window(2,6,-1,3,True)
    h.pane_run_color(5,2,2,2,True)
    for x in (-5,5):
        h.pane_run_color(x,6,2,2,True)
    h.lamp(0,3,-1,True)
    h.pane(0,3,0,'front',GLASS)
    h.pane(0,6,-1,'front',GLASS)
    h.pane(0,7,-1,'front',GLASS)
    h.table(1,2)
    for x in (-5,5):
        h.floor(x,x,-1,-1,'dirt','dirt')
        h.at(x,1,-1,'oak_leaves',persistent=True)
        if x==-5:
            h.at(x,2,-1,'flowering_azalea_leaves',persistent=True)
    h.floor(-1,1,-1,-1,'stone_bricks')
    for x in (-1,1):
        h.at(x,1,-1,'polished_andesite')
        h.fence(x,2,-1,'spruce')
    h.at(-4,1,4,'crafting_table')
    h.at(-4,1,3,'furnace',facing=N)
    h.chest(4,1,4)
    for x in (-3,-1,1,4):
        h.bed(x,5,2,'blue' if x<0 else 'red')
    h.chest(3,5,0,S)
    h.box(-4,5,0,-4,6,0,'bookshelf')
    h.lamp(-2,3,2,True)
    h.strap(-5,5,8,2)
    h.lamp(0,7,2,True)
    h.roof(-2,-2,6,4,8,TILE,steep=True)
    # Return roof of the shorter wing stops against the tall front gable.
    h.roof(2,1,6,4,8,TILE,across=True)
    for z in (-1,5):
        h.pane_run_color(-3,9,z,3)
        h.strap(-3,-1,11,z)
    h.slab(-2,8,-2,'spruce_slab','top')
    for x in (-3,-1):
        h.stair(x,8,-2,'dark_oak_stairs',S,'top')
    h.stack(2,4,12,8)
    h.box(2,1,4,2,7,4,'bricks')
    h.at(2,1,4,'furnace',facing=N)


def forge(h):
    h.base(-4,1,7,[-4,-1,1])
    h.shell(-5,1,-1,7,4,8,[-5,1],LIME)
    h.flight(-3,2)
    h.jetty((-4,-1,1))
    h.stair(-5,3,0,'dark_oak_stairs',E,'top')
    h.stair(-5,3,6,'dark_oak_stairs',E,'top')
    h.window(-3,2)
    h.window(-3,6,-1,3,True)
    h.pane_run_color(-2,2,7)
    h.pane_run_color(-3,6,7)
    for z in (1,4):
        h.pane_run_color(-5,6,z,2,True)
    h.pane_run_color(1,6,4,2,True)
    h.lamp(0,3,-1,True)
    h.lamp(-1,3,4,True)
    h.strap(-5,1,8,3)
    h.lamp(-1,7,3,True)
    h.bed(-4,5,1,'red')
    h.chest(0,5,6)
    h.at(-2,1,6,'smithing_table')
    h.at(-1,1,6,'barrel')
    h.at(0,1,6,'blast_furnace',facing=N)
    h.door(1,1,3,'spruce',E)
    h.roof(-2,-2,8,4,8,SLATE,LIME,edge='spruce')
    h.pane_run_color(-2,9,-1,1)
    h.slab(-2,8,-2,'spruce_slab','top')
    # The forecourt, furnace and flue form a single open-sided forge.
    h.floor(2,4,-1,6,'andesite')
    for z in (-1,3,6):
        h.at(4,1,z,'tuff_bricks')
        h.post(4,z,2,4,PINE)
    h.box(4,4,-1,4,4,6,BEAM,axis='z')
    for x in range(2,6):
        for z in range(-2,8):
            mat='dark_oak' if z in (-2,7) else 'spruce'
            h.stair(x,8-x,z,mat+'_stairs',W)
            if x<5:
                h.stair(x,7-x,z,mat+'_stairs',W,'top')
    h.box(2,1,1,3,3,1,'bricks')
    h.at(2,1,1,'blast_furnace',facing=N)
    h.at(3,1,1,'furnace',facing=N)
    h.stair(3,3,1,'brick_stairs',W)
    h.stack(2,1,12,3)
    h.at(2,1,-1,'anvil',facing=N)
    h.at(4,1,2,'water_cauldron',level=3)
    h.at(3,1,6,'grindstone',face='floor',facing=N)
    h.at(2,1,6,'barrel')
    h.log(3,4,-1,BEAM,'x')
    h.lamp(3,3,-1,True)
    for z in (4,5):
        h.log(4,1,z,'spruce_log','x')
    h.log(4,2,5,'spruce_log','x')
    h.trap(5,1,4,'spruce',E)
    h.trap(5,1,5,'spruce',E)


def chart(h):
    h.base(-3,3,7,[-3,-1,1,3],'bricks')
    h.shell(-3,3,-1,7,4,8,[-3,3], 'yellow_terracotta')
    h.jetty((-3,-1,1,3))
    h.flight(-2,2)
    for x in (-2,2):
        h.window(x,2,w=1)
    for x in (-2,1):
        h.window(x,6,-1,2)
        h.pane_run_color(x,6,7)
    h.post(0,-1,5,7)
    for x in (-3,3):
        for z in (1,4):
            h.pane_run_color(x,6,z,2,True)
    h.pane_run_color(3,2,2,2,True)
    h.pane_run_color(-1,2,7,3)
    h.roof(0,-2,8,4,8,SLATE,'yellow_terracotta',steep=True,edge='spruce')
    h.pane_run_color(0,9,-1,1)
    h.box(0,11,-3,0,11,-1,BEAM,axis='z')
    h.at(0,10,-3,'iron_chain',axis='y')
    h.lamp(0,9,-3,True)
    h.lamp(0,3,-1,True)
    h.strap(-3,3,8,3)
    h.lamp(0,7,3,True)
    h.lamp(0,3,4,True)
    h.at(1,1,3,'cartography_table')
    h.chest(2,1,1,S)
    h.box(-1,1,6,1,2,6,'bookshelf')
    h.box(2,5,2,2,6,5,'bookshelf')
    h.at(0,5,1,'lectern',facing=S)
    h.at(1,5,6,'barrel')
    h.floor(-3,-3,-1,-1,'stone_bricks')
    h.at(-3,1,-1,'barrel')
    h.at(-3,2,-1,'potted_fern')
    h.floor(2,3,-1,-1,'stone_bricks')
    h.at(3,1,-1,'flowering_azalea_leaves',persistent=True)
    h.at(-1,5,6,'crafting_table')
    for z in (2,4):
        h.stair(1,1,z,'spruce_stairs',N if z==2 else S)


def weaver(h):
    h.base(-5,2,6,[-5,-1,2],LIME)
    h.pane_run_color(-4,2,0,3)
    h.pane_run_color(-4,2,6,3)
    h.pane_run_color(-5,2,2,2,True)
    h.roof(3,-6,3,4,4,TILE,LIME,across=True,edge='spruce')
    h.door(2,1,3,'spruce',E)
    h.at(-4,1,1,'loom',facing=S)
    h.at(-3,1,1,'loom',facing=S)
    h.at(-4,1,5,'barrel')
    h.chest(-3,1,5)
    h.at(1,1,5,'crafting_table')
    h.strap(-5,2,4,3)
    h.lamp(-2,3,3,True)
    h.stair(-1,3,-1,'spruce_stairs',S,'top')
    h.stair(1,3,-1,'spruce_stairs',S,'top')
    h.slab(0,3,-1,'spruce_slab','top')
    h.log(1,3,-1,PINE,'z')
    h.lamp(1,2,-1,True)
    h.stack(-4,4,8)
    # Projecting cloth counter below the window. Two shades within one dye family.
    for x,k in zip((-4,-3,-2),('cyan','light_blue','cyan')):
        h.at(x,1,-1,'spruce_planks')
        h.at(x,2,-1,k+'_carpet')
        h.trap(x,1,-2,'spruce',N)
    h.floor(3,5,0,5,'spruce_planks')
    for z in (0,5):
        h.post(5,z,1,3,PINE)
    h.box(5,3,0,5,3,5,BEAM,axis='z')
    for x in range(3,7):
        for z in range(-1,7):
            h.slab(x,4-(x-3)//2,z,'spruce_slab','top' if x%2 else 'bottom')
    h.box(3,1,5,4,2,5,'white_wool')
    h.at(4,1,4,'cyan_wool')
    h.at(5,1,2,'water_cauldron',level=3)
    h.at(3,1,0,'barrel')
    h.lamp(3,2,0)


def mill(h):
    def inside(x,z,r):
        return max(abs(x),abs(z-5))<=r and abs(x)+abs(z-5)<=r+r//2
    step=((1,0),(-1,0),(0,1),(0,-1))
    for y in range(0,21):
        r=5 if y<=5 else 4 if y<=10 else 3 if y<=16 else 4 if y==17 else 21-y
        for z in range(5-r,6+r):
            for x in range(-r,r+1):
                if not inside(x,z,r):
                    continue
                rim=any(not inside(x+dx,z+dz,r) for dx,dz in step)
                if y==0:
                    h.floor(x,x,z,z,STONE if rim else 'spruce_planks')
                elif y in (5,10,14,17):
                    h.at(x,y,z,BEAM if rim else 'spruce_planks')
                elif y>=18:
                    h.at(x,y,z,'deepslate_tiles' if rim else 'spruce_planks')
                elif rim:
                    k=WHITE
                    if y<=1:
                        k=STONE if (x+z)%3 else 'cobblestone'
                    elif y<=4:
                        k='bricks' if (x-3*z)%5 else 'polished_granite'
                    elif y>=15:
                        k=PINE
                    elif abs(x)+abs(z-5)==r+r//2:
                        k='white_wool'
                    h.at(x,y,z,k)
    for x in range(-6,7):
        for z in range(-1,12):
            if not inside(x,z,6) or inside(x,z,5):
                continue
            h.at(x,5,z,'spruce_planks')
            dirs=[d for (dx,dz),d in zip(step,(E,W,S,N)) if inside(x+dx,z+dz,6)]
            h.fence(x,6,z,'dark_oak',*dirs)
            if x*z%2==0 and (abs(x)==6 or z in (-1,11)):
                h.stair(x,4,z,'spruce_stairs',S if z==-1 else N if z==11 else W if x>0 else E,'top')
    # The gallery is accessible from the first landing, behind the sails.
    h.door(0,1,0)
    h.door(0,6,9,'spruce',S)
    h.strap(-1,1,8,9)
    for x in (-1,1):
        h.post(x,0,1,3,BEAM)
        h.stair(x,3,-1,'dark_oak_stairs',S,'top')
    h.strap(-1,1,3,0)
    h.slab(0,3,-1,'spruce_slab','top')
    for y,r in ((2,5),(7,4),(11,3)):
        for sign in (-1,1):
            h.pane_run_color(sign*r,y,5,1,True)
            h.pane_run_color(2*sign if y==2 else 0,y,5-r,1)
        if y!=7:
            h.pane_run_color(0,y,5+r,1)
    for x in (-2,2):
        h.floor(x,x,-1,-1,STONE)
        h.slab(x,1,-1,'stone_brick_slab','top')
    h.at(-2,1,2,'barrel')
    h.at(-3,1,2,'barrel')
    h.at(-2,2,2,'barrel')
    h.lamp(-3,2,2)
    h.at(2,1,2,'grindstone',face='floor',facing=W)
    h.chest(3,1,2)
    h.box(-3,1,6,-2,1,7,'hay_block')
    h.at(-2,6,4,'grindstone',face='floor',facing=E)
    h.at(2,6,5,'barrel')
    h.at(-1,11,5,'grindstone',face='floor',facing=E)
    h.post(0,5,1,16,'stripped_spruce_log')
    h.post(1,8,1,14,BEAM)
    for y in range(1,15):
        h.at(1,y,7,'ladder',facing=N)
    for y in (4,9,13,16):
        h.lamp(-1,y,6,True)
    h.at(0,21,5,'waxed_oxidized_cut_copper')
    h.slab(0,22,5,'waxed_oxidized_cut_copper_slab')
    # Lay out one sloping stock with its sail on the trailing edge, then
    # rotate in the vertical plane. All four share the same bearing.
    h.box(0,16,-3,0,16,5,'dark_oak_log',axis='z')
    for q in range(4):
        def rotor(x,t):
            for _ in range(q):
                x,t=t,-x
            return x,16+t,-2
        for t in range(1,10):
            x=t//2
            if t%2==0:
                h.at(*rotor(x-1,t),BEAM)
            h.at(*rotor(x,t),BEAM)
            if t>=3:
                for j in (1,2):
                    h.at(*rotor(x+j,t),'white_wool' if j==1 else 'white_terracotta')
                if t in (3,9):
                    for j in (1,2):
                        u,v,_=rotor(x+j,t)
                        h.trap(u,v,-3,'spruce',N)
    h.at(0,16,-3,'stripped_spruce_log',axis='z')
    h.box(-4,1,0,-3,1,1,'hay_block')
    h.at(-3,2,0,"hay_block")
    h.at(-3,1,1,"bricks")
    h.at(3,1,0,'barrel')
    h.lamp(3,2,0)
    h.floor(3,3,0,0,STONE)
    h.floor(-4,-3,0,1,STONE)


def cottage(h):
    h.base(-4,4,5,[-4,-1,1,4],WHITE)
    h.window(-3,2,flowers=True)
    h.window(2,2,shutters=True)
    h.pane_run_color(4,2,2,2,True)
    h.pane_run_color(-4,2,2,2,True)
    for x in (-3,2):
        h.pane_run_color(x,2,5)
    h.roof(2,-5,5,4,4,OAK,WHITE,across=True,edge='spruce')
    # Cut the roof back over a small covered stoop. Finish the return into the slope.
    for z in range(-2,1):
        for x in (-1,1):
            h.stair(x,5,z,'spruce_stairs',W if x>0 else E)
        h.at(0,5,z,BEAM,axis='z')
        h.slab(0,6,z,'spruce_slab')
    h.strap(-1,1,4,-1)
    for x in (-1,1):
        h.at(x,1,-2,'stone_bricks')
        h.fence(x,2,-2,'spruce')
        h.fence(x,3,-2,'spruce')
        h.log(x,4,-2,BEAM,'z')
    h.strap(-1,1,4,-2)
    h.floor(-1,1,-2,-1,'spruce_planks')
    h.lamp(0,3,-2,True)
    h.pane(0,3,0,'front',GLASS)
    h.strap(-4,4,4,2)
    h.lamp(1,3,2,True)
    h.bed(-3,1,2,'white')
    h.chest(-2,1,4)
    h.stack(3,4,9)
    h.at(2,1,4,'smoker',facing=N)
    h.table(-2,1)
    h.at(3,1,1,'barrel')
    for x in (-4,4):
        h.pane_run_color(x,5,2,1,True)
    for x,z in ((4,-1),(5,-1),(5,0),(5,1),(-4,-1)):
        h.floor(x,x,z,z,'dirt','dirt')
        h.at(x,1,z,'flowering_azalea_leaves' if x==4 else 'oak_leaves',persistent=True)


def stable(h):
    h.floor(-8,8,0,6,'coarse_dirt')
    h.shell(-8,8,0,6,0,5,[-8,-4,-1,1,4,8],'spruce_planks',PINE)
    h.box(-7,0,1,7,0,5,'coarse_dirt')
    h.box(-1,0,0,1,0,6,'andesite')
    h.box(-1,1,6,1,3,6,None)
    h.box(-1,1,0,1,3,0,None)
    # Central carriage entrance, flanked by two ventilated stalls.
    for s in (-1,1):
        for z in (0,6):
            for n in (1,2,3,5,6,7):
                if n!=1:
                    h.at(n*s,1,z,'stone_bricks')
                    for y in (2,3):
                        h.at(n*s,y,z,None)
                    if n>=5:
                        h.fence(n*s,2,z,'spruce',W,E)
            h.post(s*2,z,1,4,BEAM)
            h.post(s*4,z,1,4,BEAM)
            h.post(s*8,z,1,4,BEAM)
            h.stair(s,4,z,'spruce_stairs',E if s>0 else W,'top')
        for x in (2*s,):
            for z in range(1,6):
                if z in (1,5):
                    h.fence(x,1,z,'spruce',N,S)
                elif z in (2,3,4):
                    h.at(x,1,z,'spruce_fence_gate',facing=E if s>0 else W,
                         open=False,in_wall=False,powered=False)
        h.box(5*s,1,5,5*s,2,5,'hay_block')
        h.at(6*s,1,5,'hay_block')
        h.at(7*s,1,1,'water_cauldron',level=3)
        h.pane_run_color(8*s,2,2,2,True)
        h.strap(min(2*s,8*s),max(2*s,8*s),4,3)
        h.lamp(6*s,3,3,True)
        h.log(s*2,3,-1,PINE,'z')
        h.lamp(s*2,2,-1,True)
    h.roof(3,-9,9,4,5,'spruce',LIME,across=True)
    # Central hayloft gable and hoist above the open arch.
    h.roof(0,-2,4,3,6,'spruce',LIME,steep=True)
    for x in range(-2,3):
        h.at(x,5,-1,BEAM,axis='x')
        h.at(x,5,0,BEAM,axis='x')
        if abs(x)==2:
            h.post(x,-1,6,7)
    h.box(-1,6,-1,1,8,0,None)
    h.at(0,7,1,'spruce_planks')
    h.strap(-1,1,8,-1)
    for x in (-1,1):
        h.trap(x,6,-1,'oak',N)
        h.trap(x,7,-1,'oak',N)
        h.at(x,6,0,'hay_block')
    h.box(0,8,-3,0,8,1,BEAM,axis='z')
    h.at(0,7,-3,'iron_chain',axis='y')
    h.lamp(0,6,-3,True)
    h.box(-3,5,1,3,5,5,'spruce_planks')
    h.box(-2,6,1,-1,6,2,'hay_block')
    h.post(3,4,1,5,PINE)
    h.box(-2,6,2,3,7,3,None)
    h.box(-2,6,2,-1,6,2,"hay_block")
    for y in range(1,6):
        h.at(3,y,3,"ladder",facing=N)
    h.box(5,1,-1,6,1,-1,'hay_block')
    h.floor(5,6,-1,-1,'coarse_dirt')
    h.at(5,2,-1,'hay_block')
    h.at(-7,1,-1,'barrel')
    h.floor(-7,-7,-1,-1,'coarse_dirt')


DESIGNS={22:forge,23:merchant,26:chart,33:weaver,34:cottage,35:stable,109:mill}

if __name__=='__main__':
    for number,draw in DESIGNS.items():
        lot=Study(number)
        draw(lot)
        lot.write()
