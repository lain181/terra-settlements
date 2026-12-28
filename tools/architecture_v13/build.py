"""0.13 original lot plans. North is -Z. Storey heights include the ceiling."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v08"))
from homes import Home, ASSETS, BEAM, PLASTER, N, E, S, W, WOOD
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v12"))
from finish import walk

FILES = json.loads((ASSETS / 'index.json').read_text())
DARK, SLATE, TILE = "dark_oak", "deepslate_tile", "brick"
MATS={SLATE:'deepslate_tiles',TILE:'bricks','spruce':WOOD}
LIME = 'smooth_sandstone'
STONE = 'stone_bricks'
WORK = {10:'composter',13:'cartography_table',14:'cartography_table',15:'smoker',
        16:'blast_furnace',17:'smoker',18:'crafting_table',19:'stonecutter',20:'barrel',
        21:'barrel',26:'loom',27:'brewing_stand',29:'crafting_table'}


class Lot(Home):
    def __init__(self, number):
        self.path = ASSETS / FILES[number]
        j = self.meta = json.loads(self.path.read_text())
        assert j['source'].startswith('original')
        super().__init__(j['id'], j['w'], j['d'], j['families'], j['roles'], j.get('contexts'))
        self.id, self.n, self.a, self.job = j['id'], number, self.w//2, j['roles'][0]
        self.checkpoints = []
        self.spawn = j['spawn']

    def save(self):
        palette, indices, blocks = [], {}, []
        for (x,y,z),(k,p) in sorted(self.b.items()):
            assert abs(x)<=self.a+2 and -3<=z<=self.d+1 and -3<=y<=50,(self.id,x,y,z)
            key = k,tuple(sorted(p.items()))
            if key not in indices:
                indices[key] = len(palette)
                state = dict(Name='minecraft:'+k)
                if p:
                    state['Properties'] = p
                palette.append(state)
            blocks.extend([x,y,z,indices[key]])
        if self.spawn and self.job not in (23,24):
            self.spawn = [0,1,2]
            assert self.state(0,1,0).endswith('_door')
            assert all(self.state(0,y,z)=='air' for y in (1,2) for z in range(-3,0)),self.id
            reached = walk({pos:q[0] for pos,q in self.b.items()})
            assert tuple(self.spawn) in reached and self.state(0,1,2)=='air',self.id
            for point in self.checkpoints:
                assert point in reached,(self.id,point)
            beds = [p for p,(k,q) in self.b.items() if k.endswith('_bed')]
            assert len(beds)>=2 and len(beds)%2==0,self.id
        self.meta.pop('finish',None)
        self.meta.update(source='original Terra Settlements 0.13', height=max(y for x,y,z in self.b),
                         floor_mask=sorted(self.mask),spawn=self.spawn,palette=palette,blocks=blocks)
        self.path.write_text(json.dumps(self.meta,separators=(',',':'))+'\n')

    def pane_run(self,x,y,z,width,height,side=False):
        for i in range(width):
            for j in range(height):
                self.pane(x+i*(not side),y+j,z+i*side,'side' if side else 'front','gray_stained_glass_pane')

    def strap(self,l,r,y,z,material=BEAM):
        for x in range(l,r+1):
            self.log(x,y,z,material,'x')

    def hearth(self,x,z,top,brick='bricks'):
        self.box(x,1,z,x,top,z,brick)
        self.at(x,top+1,z,STONE)
        self.at(x,top+2,z,'brick_wall' if brick=='bricks' else 'cobblestone_wall',up=True)

    def rooms(self,l,r,end,levels):
        # The flight runs south along the west wall. An open landing wraps
        # around the head to the next flight. Keep a central 2-block aisle.
        for floor,high in zip(levels,levels[1:]):
            for i in range(high-floor):
                self.stair(l+1,floor+i+1,2+i,'spruce_stairs',S)
                if self.state(l,floor+i+1,2+i)=='air':
                    self.log(l,floor+i+1,2+i,BEAM,'z')
                self.box(l+1,floor+i+2,2+i,l+1,floor+i+4,2+i,None)
            self.checkpoints.append((l+1,high+1,high-floor+2))
            for z in range(3,high-floor+1) if l< -2 else ():
                self.fence(l+2,high+1,z,'spruce',N,S)
        for i,h in enumerate(levels):
            self.checkpoints.append((0,h+1,2))
            ceiling=levels[i+1] if i+1<len(levels) else h+4
            if self.state(0,ceiling,4)=='air':
                self.strap(l+2,r,ceiling,4)
            self.lamp(0,ceiling-1,4,True)
            if i==0:
                for z,k in enumerate([WORK.get(self.job,'crafting_table'),'barrel','crafting_table'],2):
                    self.at(r-1,1,z,k)
                if self.job in (16,17,19):
                    self.at(r-1,1,4,'anvil' if self.job==16 else 'furnace')
                if self.job in (15,17,20,21,26):
                    self.box(1,1,5,r-1,1,5,'barrel')
                    self.at(1,2,5,'cake' if self.job==17 else 'lantern')
                self.chest(1,1,end-1)
                if self.job==26:
                    self.box(r-1,2,3,r-1,2,4,'white_wool')
                    self.at(r-1,3,3,'red_wool')
                    self.at(r-1,1,6,'loom',facing=W)
                    self.at(r-1,1,7,'loom',facing=W)
                    self.box(0,1,3,0,1,5,'red_carpet')
                elif self.job==17:
                    self.at(r-1,1,3,'smoker',facing=W)
                    self.at(r-1,2,3,'bricks')
                    self.at(r-1,1,end-2,'hay_block',axis='x')
                elif self.job in (20,21):
                    for z in range(5,end-1,2):
                        self.at(r-1,1,z,'barrel')
                        self.at(r-1,2,z,'barrel')
                elif self.job in (13,14,27) and r>=3:
                    self.box(r-1,1,6,r-1,2,end-2,'bookshelf')
                    self.at(r-2,1,4,'barrel')
                    self.at(r-2,2,4,'potted_fern')
                    self.at(r-1,1,2,'brewing_stand' if self.n in (68,94,124) else 'cartography_table')
                elif self.job in (18,29) and r>=3:
                    self.stair(r-1,1,end-3,'spruce_stairs',S)
                    self.slab(r-1,1,end-4,'dark_oak_slab','top')
                    self.at(r-1,2,end-4,'flower_pot')
            elif i==len(levels)-1:
                self.bed(r-1,h+1,end-3,['blue','green','white','red'][self.n%4])
                self.at(r-1,h+1,end-1,'barrel')
                self.lamp(r-1,h+2,end-1)
                self.box(r-1,h+1,1,r-1,h+2,1,'bookshelf')
                self.slab(r-1,h+1,2,'spruce_slab','top')
                self.pot(r-1,h+2,2,'poppy')
                if r>=3:
                    self.box(0,h+1,4,1,h+1,end-3,'green_carpet')
            else:
                self.stair(1,h+1,2,'spruce_stairs',N)
                self.stair(1,h+1,4,'spruce_stairs',S)
                self.slab(1,h+1,3,'oak_slab','top')
                self.pot(1,h+2,3,'fern')
                self.box(r-1,h+1,end-1,r-1,h+2,end-1,'bookshelf')
                self.at(0,h+1,end-1,'furnace',facing=N)
                self.at(-1,h+1,end-1,'cauldron')
        # Keep the room capacity of the old inn and family lots. Try the
        # inner side of the exterior walls first. Never close a landing.
        target = 6 if self.n==54 else 4 if self.n in (81,102,122,125) else 3 if self.n in (99,100,143) else 2 if self.n in (
            0,3,46,49,53,57,67,71,79,86,93,101,103,104,124,126,128,131) else 1
        left=target-1
        for floor in reversed(levels[1:]):
            for x in dict.fromkeys([r-1,r-2,l+1,l+2,1,-1]):
                for z in [end-3,end-4,2,3,end-5]:
                    if not left or x==0 or not l<x<r or z<1:
                        continue
                    if any(self.state(x,floor+1,t) not in ('air','green_carpet') or
                           self.state(x,floor,t)!=WOOD or self.state(x,floor+2,t)!='air' for t in (z,z+1)):
                        continue
                    old=self.b.copy()
                    self.bed(x,floor+1,z,'white' if left%2 else 'red')
                    path=walk({pos:q[0] for pos,q in self.b.items()})
                    if all(p in path for p in self.checkpoints) and any((x+u,floor+1,z+v) in path for u in (-1,1) for v in (0,1)):
                        left-=1
                    else:
                        self.b=old
        assert not left,(self.n,left)
        if len(levels)==1:
            self.bed(l+1,1,end-3,'blue')

    def wing(self,l,r,f,b,h,mat,roof,porch=False):
        self.floor(l,r,f,b,'polished_andesite')
        for x in (l,r):
            for z in (f,b):
                self.post(x,z,1,h)
        self.box(l,1,b,r,h,b,mat)
        self.box(r,1,f+2,r,h,b-1,mat)
        self.strap(l,r,h,f)
        if not porch:
            self.box(l+1,1,f,r-1,h-1,f,mat)
            self.door(l+1,1,f)
        self.eaves(l,r,f,b,h+1,'z',roof,mat,DARK,side=0)
        self.at(r-1,1,b-1,WORK.get(self.job,'barrel'))
        self.at(r-1,1,b-2,'barrel')
        self.lamp(r-1,h-1,f,True) if porch else self.pane_run(r,2,b-2,1,1,True)

    def sign(self,x,y,z,k):
        self.log(x,y,z,BEAM,'z')
        self.log(x,y,z-1,BEAM,'z')
        self.at(x,y-1,z-1,'iron_chain',axis='y')
        self.at(x,y-2,z-1,k)

    def yard(self,l,r,b):
        if b+1>=self.d:
            return
        self.floor(l,r,b+1,self.d-1,'coarse_dirt')
        for x in range(l,r+1):
            self.fence(x,1,self.d-1,'spruce',E,W)
        for z in range(b+1,self.d-1):
            for x in (l,r):
                self.fence(x,1,z,'spruce',N,S)
        if self.d-b>=4:
            for x in range(l+1,0):
                self.at(x,1,b+1,'flowering_azalea_leaves',persistent=True)
            self.at(r-1,1,b+1,'composter')
            self.at(r-1,1,b+2,'barrel')
            self.door(0,1,b,'spruce',S)

    def hoist(self,x,y,z,drop):
        for v in range(z-2,z+2):
            self.log(x,y,v,BEAM,'z')
        self.stair(x,y-1,z-1,'dark_oak_stairs',S,'top')
        self.box(x,y-drop,z-2,x,y-1,z-2,'iron_chain',axis='y')
        self.lamp(x,y-drop-1,z-2,True)


# Principal house, adjacent narrow house on a paired parcel, cornice profiles.
def canal(h,mat,style,count,roof=SLATE):
    a=h.a
    paired=a>=6
    l,r=(-3,3) if paired else (-a,a)
    b=h.d-1-(2 if style in ('neck','scroll') else 1)
    levels=[0,5,10,15][:count]
    top=levels[-1]+5
    trim='smooth_sandstone' if mat!='calcite' else 'polished_andesite'
    h.floor(l,r,0,b,'polished_andesite')
    h.walls(l,r,0,b,1,top,mat)
    h.walls(l,r,0,b,0,1,'tuff_bricks')
    for y in levels[1:]+[top]:
        h.floor(l,r,0,b,y=y)
        h.walls(l,r,0,b,y,y,mat)
    # Pilasters between two- or one-light sashes. Glazing is half a block
    # behind the masonry, with a projecting stone lintel and a thin sill.
    bays={3:[(-2,1),(0,1),(2,1)],4:[(-3,2),(0,1),(2,2)],
          5:[(-4,2),(-1,3),(3,2)]}[-l]
    for y in levels:
        for x,w in bays:
            for z in (0,b):
                h.pane_run(x,y+2,z,w,3)
                for u in range(x,x+w):
                    h.at(u,y+1,z,trim)
                    h.at(u,y+5,z,trim if style in ('neck','step') else mat)
                    if z==0:
                        h.slab(u,y+1,-1,trim+'_slab','top')
                        if style!='scroll':
                            h.stair(u,y+5,-1,trim+'_stairs',S,'top')
        for side in (l,r):
            for z in (3,b-3):
                h.pane_run(side,y+2,z,2,2,True)
                h.box(side,y+1,z,side,y+1,z+1,trim)
    for x in range(l,r+1):
        for y in (5,top):
            h.slab(x,y,-1,trim+'_slab','top')
        if x in (l,r) or abs(x)==1:
            h.box(x,1,0,x,4,0,trim)
            h.stair(x,4,-1,trim+'_stairs',S,'top')
        if x in (l,r):
            for y in range(6,top):
                if style=='neck' or y%5==1:
                    h.at(x,y,0,trim)
    h.at(0,1,-1,None)
    h.door(0,1,0,'warped' if mat!='cyan_terracotta' else 'mangrove')
    h.at(0,3,0,BEAM)
    h.lamp(0,4,-1,True)
    h.eaves(l,r,1,b,top,'z',roof,mat,roof,side=0,lip=0)
    # Different pediment contours share the same sealed pitched roof.
    for x in range(l,r+1):
        t=-l-abs(x)
        dy={'step':t*2,'scroll':(0,1,2,5,6,7)[t] if -l==4 else t+2*(abs(x)<2),
            'neck':t+3*(abs(x)<2),'triangle':t,'bell':t+int(abs(x)<=1)*2+int(x==0)}[style]
        cy=top+1+dy
        h.box(x,top,0,x,cy,0,mat)
        h.at(x,cy,0,trim)
        if style=='triangle' and x!=0:
            h.stair(x,cy+1,0,trim+'_stairs',E if x<0 else W)
        else:
            h.slab(x,cy, -1,trim+'_slab','top')
            if x and abs(x)==-l:
                h.at(x,cy+1,0,'stone_brick_wall',up=True)
        if style=='step' and x!=0:
            h.at(x,cy-1,0,trim)
    h.pane_run(0,top+1,0,1,2)
    if -l>=4:
        for x in (-2,2):
            h.pane_run(x,top+1,0,1,2)
    if style in ('step','scroll','neck'):
        h.hoist(0,top+3,0,2)
    if style in ('neck','bell'):
        for y in levels[1:]:
            for x,width in bays:
                for u in range(x,x+width):
                    h.at(u,y+5,-1,None)
                    if style=='bell':
                        h.at(u,y+1,-1,None)
        for x in range(l,r+1):
            h.stair(x,top,-1,trim+'_stairs',S,'top')
    if style=='scroll' or h.job==15:
        for x in range(l,r+1):
            h.log(x,5,-1,BEAM,'x')
            if x in (l,r,-1,1):
                h.post(x,-1,1,4)
            if x and abs(x)<r:
                h.at(x,4,-2,'green_wool' if x%3 else 'white_wool')
                h.at(x,4,-1,'green_wool')
                h.trap(x,3,-2,'spruce',N,'top',False)
        h.lamp(0,4,-1,True)
        h.at(r,1,-1,'barrel')
        h.at(l,1,-1,'barrel')
    if style=='step':
        for y in levels[1:]:
            for x in (l,r):
                for dy in (2,3,4):
                    h.trap(x,y+dy,-1,'warped',N)
    if h.job==15:
        for x in (l+2,r-2):
            h.slab(x,1,b-4,'dark_oak_slab','top')
            h.stair(x,1,b-3,'spruce_stairs',S)
            h.stair(x,1,b-5,'spruce_stairs',N)
    h.hearth(r,b-2,top+3)
    h.rooms(l,r,b,levels)
    h.yard(l,r,b)
    if paired:
        # Recenter the primary house at the left of the parcel, keeping the
        # shared entrance on the road axis through the adjoining shopfront.
        dx=3-a
        h.b={(x+dx,y,z):q for (x,y,z),q in h.b.items()}
        h.mask={(x+dx,z) for x,z in h.mask}
        h.checkpoints=[(x+dx,y,z) for x,y,z in h.checkpoints]
        m=r+dx+1
        high=top-(4 if count==4 else 3)
        h.floor(m,a,1,b-1)
        h.walls(m,a,1,b-1,1,high,'bricks',BEAM)
        h.eaves(m,a,1,b-1,high,'z',TILE,'white_terracotta',DARK,side=0)
        for y in range(0,high-2,4):
            if y:
                h.floor(m,a,1,b-1,y=y)
                h.strap(m,a,y,1)
                h.box(m+1,y,b-2,m+1,y,b-2,None)
            for x in range(m+1,a,3):
                h.pane_run(x,y+1,1,min(2,a-x),3)
                h.slab(x,y,0,'spruce_slab','top')
                h.pane_run(x,y+1,b-1,min(2,a-x),2)
            h.lamp(a-1,y+1,3)
            h.at(a-1,y+1,2,'barrel')
        h.box(m+1,1,b-2,m+1,high-1,b-2,'ladder',facing=N)
        h.door(a-1,1,1,'dark_oak')
        h.box(r+dx,1,4,m,2,4,None)
        h.door(0,1,0,'dark_oak')
        h.box(0,1,1,0,2,3,None)
        h.box(min(0,dx),1,3,max(0,dx),2,3,None)
        h.floor(0,0,0,0)
        h.floor(0,0,1,3)
        if m==0:
            h.at(0,3,0,'bricks')
            h.at(0,3,1,'bricks')
            h.post(-1,0,1,3)
        h.box(dx,1,0,dx,2,0,trim)
        h.pane_run(dx,2,0,1,2)
        h.checkpoints=[p for p in h.checkpoints if p[1]!=1]


def guild(h,plaster,roof,floors,form):
    # Jetty over a recessed shop, straight stair off the showroom.
    a=h.a
    annex=a>=6
    l,r=(-4,a-4) if annex else (-a+1,a-1)
    b=h.d-3 if h.d>=13 else h.d-2
    top=floors*4+1
    h.base(l,r,0,b,'tuff_bricks',4,BEAM)
    h.door(0,1,0,'dark_oak')
    for s in (-1,1):
        edge=l if s<0 else r
        h.pane_run(min(s,edge-s),2,0,abs(edge)-1,2)
        h.pane_run(edge,2,b-4,2,2,True)
        h.pane_run(s,2,b,1,2)
        h.post(s,0,1,4)
        h.post(edge,-1,1,4)
        h.stair(edge,4,-2,'dark_oak_stairs',S,'top')
        h.strap(min(s,edge),max(s,edge),4,-1)
        if abs(edge)>2:
            for x in range(min(s,edge)+1,max(s,edge)):
                h.slab(x,1,-1,'spruce_slab','top')
                if s<0:
                    h.pot(x,2,-1,'fern' if h.job!=17 else 'dandelion')
    h.floor(l,r,-1,-1,'andesite')
    h.strap(l,r,4,-1)
    h.lamp(0,3,-1,True)
    if h.job!=13 or form=='awning':
        h.sign(r,5,-2,{17:'hay_block',16:'anvil',27:'bookshelf',26:'red_wool',19:'bricks'}.get(h.job,'barrel'))
    elif form=='double':
        h.box(r,3,-2,r,4,-2,'iron_chain',axis='y')
        h.lamp(r,2,-2,True)
    L,R=l-1,r+1
    for i in range(1,floors):
        y=i*4+1
        f=-2 if form=='double' and i>=2 else -1
        h.frame(L,R,f,b,plaster,y)
        for z in (f,b):
            out=-1 if z==f else 1
            for x in range(L,R+1):
                if x in (L,R,0):
                    h.post(x,z,y+1,y+3)
                elif abs(x)==1 or (abs(x)==2 and (x>0 and R>3 or x<0 and L<-3)):
                    h.pane_run(x,y+1,z,1,2)
                    h.trap(x,y,z+out,'spruce',N if out<0 else S,'top',False)
                else:
                    # Small braces below a continuous top plate
                    h.stair(x,y+3,z,'dark_oak_stairs',E if x>0 else W,'top')
                    h.at(x,y+3,z-out,plaster)
            if z==f and form=='box' and i==1:
                h.box(-2,y,z-1,2,y,z-1,WOOD)
                for x in (-2,2):
                    h.post(x,z-1,y+1,y+2)
                    h.stair(x,y-1,z-1,'spruce_stairs',S,'top')
                h.box(-1,y+1,z,1,y+2,z,None)
                h.pane_run(-1,y+1,z-1,3,2)
                for x in range(-2,3):
                    h.stair(x,y+3,z-1,'dark_oak_stairs',S)
                    h.slab(x,y+3,z-2,'dark_oak_slab')
            elif z==f:
                for x in (-1,1):
                    h.pot(x,y+1,z-1,'poppy' if i==1 else 'fern')
        for side in (L,R):
            for z in range(1,b-1,4):
                h.post(side,z,y+1,y+3)
                h.pane_run(side,y+1,z+1,min(2,b-z-1),2,True)
                for dz in range(1,min(3,b-z)):
                    h.slab(side+(1 if side==R else -1),y,z+dz,'spruce_slab','top')
    f=-2 if floors>=3 and form=='double' else -1
    h.floor(L,R,f,b,y=top)
    h.eaves(L,R,f,b,top+1,'z',roof,plaster,DARK,steep=True)
    mid=(L+R)//2
    for z in (f,b):
        h.strap(L,R,top,z)
        h.strap(L+1,R-1,top+3,z)
        h.post(mid,z,top+1,top+R-mid+1)
        for x in (mid-1,mid+1):
            h.pane_run(x,top+1,z,1,2)
        for x in range(L,R+1):
            if (x-mid)%2==0:
                h.log(x,top,z+(-1 if z==f else 1),BEAM,'z')
    if form=='box':
        # Continuous corner oriel with a hipped cap above the upper jetty.
        for y in range(6,top+1):
            for x,z in [(R+1,0),(R+1,1),(R,-1),(R,-2),(R-1,-2)]:
                if x==R and z==-1:
                    continue
                if y%4==1:
                    h.at(x,y,z,BEAM)
                elif x==R or z==1:
                    h.log(x,y,z)
                elif y%4 in (2,3):
                    h.pane(x,y,z,'side' if x>R else 'front','gray_stained_glass_pane')
                else:
                    h.at(x,y,z,plaster)
        h.box(R-1,top+1,-2,R+1,top+1,1,MATS[roof])
        for x in range(R-1,R+2):
            h.stair(x,top+2,-2,roof+'_stairs',S)
            h.stair(x,top+2,1,roof+'_stairs',N)
        h.box(R,top+2,-1,R,top+3,0,MATS[roof])
        h.at(R,top+4,0,'brick_wall',up=True)
        for x,z in ((R,-2),(R+1,1)):
            h.stair(x,5,z,'dark_oak_stairs',W if x>R else S,'top')
    if h.n in (3,94,67,86):
        for x in (L,L+1,L+2):
            start=top+1-abs(L+1-x)
            for y in range(start-(3 if x==L else 1),start+1):
                h.at(x,y,f-1,'oak_leaves' if y%3 else 'flowering_azalea_leaves',persistent=True)
    # A cross gable breaking the long slope on the courtyard side.
    if R>=3 and b>=9:
        z=b-4
        h.box(R-1,top+1,z-1,R,top+3,z+1,plaster)
        h.pane_run(R,top+1,z,1,2,True)
        h.eaves(R-2,R,z-1,z+1,top+3,'x',roof,BEAM,DARK)
    h.yard(l,r,b)
    if annex:
        h.wing(R+1,a,2,b,5,'bricks',TILE,True)
        h.door(r,1,4,'spruce',E)
        h.box(r-1,1,4,r-1,2,4,None)
    h.hearth(L+1,b-2,top+6)
    h.rooms(l,r,b,[0]+[5+4*i for i in range(floors-1)])
    if annex:
        h.at(r-1,1,4,None)
    if h.job in (16,17,19):
        h.at(l+1,1,b-2,'furnace',facing=E)
        h.at(l,2,b-2,'bricks')
    if form=='awning':
        for x in range(l,0):
            h.at(x,4,-2,'white_wool' if x%2==0 else 'green_wool')
            h.at(x,3,-3,'white_wool' if x%2==0 else 'green_wool')
            h.at(x,3,-2,'spruce_slab',type='top')
        for x in (l,-1):
            h.stair(x,3,-2,'dark_oak_stairs',S,'top')


def chalet(h,roof,storeys,shutter,wing):
    a=h.a
    l,r=(-a+1,a-4) if wing else (-a+1,a-1)
    b=h.d-2
    h.base(l,r,0,b,PLASTER,4)
    h.walls(l,r,0,b,0,1,'cobblestone')
    h.floor(l,r,-1,-1,'stone_bricks')
    h.door(0,1,0,'spruce')
    for s in (-1,1):
        edge=l if s<0 else r
        for z in range(2,b-2,4):
            h.window(edge,2,z,2,2,W if s<0 else E,shutter)
        for x in range(min(s,edge)+1,max(s,edge),3):
            h.window(x,2,0,1,2,N,shutter,blooms=True)
        for x in (edge,):
            h.post(x,-1,1,4,'stripped_spruce_log')
            h.stair(x,4,-2,'spruce_stairs',S,'top')
        h.pane_run(s,2,b,1,2)
    if wing:
        h.wing(r+1,a,2,b-1,4,WOOD,'spruce',True)
        h.at(a-1,1,3,'composter')
        h.at(a-1,1,4,'hay_block')
    h.lamp(0,4,-1,True)
    levels=[0,5,9][:storeys]
    for i,y in enumerate(levels[1:]):
        h.frame(l,r,0,b,WOOD if i or shutter!='warped' else PLASTER,y,'stripped_spruce_log')
        # Continuous walkable front gallery and west return to side door.
        h.box(l-2,y,-2,r+1,y,-1,WOOD)
        h.box(l-2,y,0,l-1,y,b-2,WOOD)
        h.door(0,y+1,0,'spruce')
        h.door(l,y+1,b-3,'spruce',W)
        for x in range(l-2,r+2):
            h.fence(x,y+1,-2,'spruce',E,W)
            if x in (l-2,l,r,r+1) or x%4==0:
                h.log(x,y,-2,BEAM,'z')
                h.post(x,-2,y+1,y+3)
            elif x!=0:
                h.at(x,y+1,-2,'flowering_azalea_leaves' if x%3 else 'oak_leaves',persistent=True)
                h.trap(x,y+1,-3,'spruce',N)
                h.pot(x,y+2,-2,'poppy' if x%2 else 'dandelion')
        for z in range(-1,b-1):
            h.fence(l-2,y+1,z,'spruce',N,S)
            if z%3==0:
                h.log(l-2,y,z,BEAM,'x')
                h.stair(l-1,y-1,z,'spruce_stairs',E,'top')
        h.fence(l-1,y+1,b-2,'spruce',E,W)
        h.fence(r+1,y+1,-1,'spruce',N,S)
        h.fence(r+1,y+1,0,'spruce',N,W)
        for x in range(l+1,r):
            if x and abs(x)%3:
                h.pane_run(x,y+1,0,1,2)
                h.pane_run(x,y+1,b,1,2)
        for z in range(1,b-3,4):
            h.pane_run(l,y+1,z,2,2,True)
            h.window(r,y+1,z,2,2,E,shutter)
    top=levels[-1]+4
    h.floor(l,r,0,b,y=top)
    h.chalet_roof(l,r,0,b,top,2,roof)
    h.strap(l-2,r+1,top-1,-2)
    for x in range(l-1,r+1,2):
        h.stair(x,top-1,-3,'spruce_stairs',S,'top')
    if wing:
        for z in range(3,b-1,2):
            h.log(a+1,1,z,'oak_log','z')
            h.log(a+1,1,z+1,'oak_log','z')
            h.log(a+1,2,z,'spruce_log','z')
            h.slab(a+1,3,z,'spruce_slab')
    for x in range(l-2,r+3):
        dy=min(x-l+2,r+2-x)
        y=top+dy//2
        if dy%2:
            h.at(x,y,-3,WOOD)
        else:
            h.slab(x,y,-3,'spruce_slab')
        if dy%2 and dy>=3:
            h.log(x,y-1,-3,BEAM,'z')
        if dy>=4:
            h.trap(x,top,-1,'spruce',N)
    h.pane_run((l+r)//2,top+1,0,1,1)
    h.hearth(l,b-2,top+3,'cobblestone')
    h.rooms(l,r,b,levels)


def port(h,wood,roof,kind):
    a=h.a
    shed=a>=5
    l,r=(-a+1,a-3) if shed else (-a+1,a-1)
    b=h.d-3 if h.d>=13 else h.d-2
    raised=kind in ('loft','warehouse','net')
    eave=10 if kind=='warehouse' else 8 if raised else 5
    h.base(l,r,0,b,wood,eave,BEAM)
    h.walls(l,r,0,b,0,1,'tuff_bricks')
    h.door(0,1,0,'dark_oak')
    h.floor(l,r,-1,-1,'spruce_planks')
    if raised:
        h.floor(l,r,0,b,y=4)
        h.walls(l,r,0,b,4,4,BEAM)
    for s in (-1,1):
        side=l if s<0 else r
        h.pane_run(s,2,0,1,2)
        h.pane_run(s,2,b,1,2)
        h.trap(s,1,-1,'spruce',N,'top',False)
        for z in range(2,b-1,4):
            h.post(side,z-1,2,eave)
            h.pane_run(side,2,z,2,2,True)
            if raised:
                h.pane_run(side,6,z,2,2,True)
                h.pane_run(s,6,b,1,2)
    if shed:
        h.wing(r+1,a,2,b,4,WOOD,'spruce',True)
        h.box(a-1,1,2,a-1,1,3,'barrel')
        h.box(a,2,3,a,3,4,'iron_bars',south=True,north=True)
    mid=(l+r)//2
    h.eaves(l,r,0,b,eave,'z',roof,wood,'spruce',steep=raised)
    h.strap(l,r,eave,0)
    h.pane_run(mid,eave+1,0,1,2)
    if raised:
        h.box(mid-1,4,-2,mid+1,4,-1,WOOD)
        for x in (mid-1,mid+1):
            h.stair(x,3,-1,'dark_oak_stairs',S,'top')
            h.fence(x,5,-2,'spruce',S)
            h.trap(x,6,-1,'spruce',N)
            h.trap(x,5,-1,'spruce',N)
        h.door(mid,5,0,'spruce')
        h.hoist(mid,eave+3,-1,eave-4)
        h.at(mid+1,5,-2,'barrel')
        for x in (l+1,r-1):
            if abs(x-mid)>1:
                h.pane_run(x,5,0,1,2)
        h.strap(l,r,4,-1)
    else:
        for x in range(l,r+1):
            h.stair(x,4,-1,'spruce_stairs',S)
            h.slab(x,4,-2,'spruce_slab')
        h.hearth(l,b-2,8,'cobblestone')
        h.lamp(0,3,-1,True)
    if kind=='net':
        for x in (l,r):
            h.post(x,-1,1,4)
            h.at(x,1,-1,'barrel')
        h.box(l,2,2,l,3,4,'iron_bars',north=True,south=True)
    if kind=='warehouse':
        for x in range(l,r+1):
            h.log(x,8,0,BEAM,'x')
            if x not in (l,mid,r):
                h.pane_run(x,9,0,1,1)
                h.trap(x,8,-1,'spruce',N,'top',False)
        for x in (l+1,r-1):
            h.box(x,1,-1,x,2,-1,'barrel')
            h.log(x,3,-1,BEAM,'z')
        for z in range(1,b-1,3):
            h.box(r-1,5,z,r-1,6,z,'barrel')
    h.rooms(l,r,b,[0,4] if raised else [0])
    if not raised:
        h.at(l+1,1,b-4,'furnace',facing=E)
    if kind=='warehouse':
        h.at(r-1,5,1,'bookshelf')
        h.at(r-1,6,1,'bookshelf')
    h.yard(l,r,b)


CANALS={
    2:('bricks','triangle',3),4:('red_terracotta','step',3),72:('bricks','step',3),
    99:('cyan_terracotta','bell',4,TILE),100:('bricks','step',4),
    101:('mud_bricks','triangle',3),102:('calcite','neck',4,TILE),
    103:('deepslate_bricks','neck',4),104:('bricks','scroll',3),
    122:('red_terracotta','step',4),125:('cyan_terracotta','neck',3,TILE)
}
GUILDS={
    1:(PLASTER,TILE,2,'awning'),3:('white_terracotta',SLATE,3,'double'),
    5:('smooth_sandstone',SLATE,2,'box'),46:('white_terracotta',TILE,3,'box'),
    67:('yellow_terracotta',TILE,3,'double'),68:(PLASTER,SLATE,2,'box'),
    70:(LIME,TILE,2,'awning'),71:('white_terracotta',SLATE,3,'awning'),
    73:('red_terracotta',SLATE,2,'double'),74:(PLASTER,'spruce',2,'box'),
    77:(LIME,TILE,2,'awning'),86:('yellow_terracotta',SLATE,3,'box'),
    87:(PLASTER,TILE,3,'box'),88:('white_terracotta',TILE,2,'awning'),
    90:('light_gray_terracotta',SLATE,2,'double'),91:('white_terracotta',TILE,2,'awning'),
    94:('green_terracotta',SLATE,3,'double'),124:(PLASTER,'spruce',3,'box'),
    128:(PLASTER,SLATE,2,'double'),134:(LIME,SLATE,2,'awning'),
    137:('white_terracotta','spruce',3,'double'),143:(LIME,SLATE,3,'box')
}
ALPS={
    0:('spruce',2,'dark_oak',True),49:(TILE,2,'spruce',True),
    52:('spruce',2,'spruce',True),53:(DARK,2,'warped',False),
    54:(SLATE,3,'dark_oak',True),57:(DARK,2,'dark_oak',False),
    58:(SLATE,2,'spruce',False),79:(TILE,2,'warped',False),
    80:('spruce',2,'dark_oak',False),81:(SLATE,3,'spruce',False),
    89:(DARK,2,'spruce',False),92:(TILE,2,'spruce',False),
    126:(DARK,2,'warped',True),142:('spruce',2,'warped',True)
}
PORTS={
    6:('mangrove_planks',SLATE,'net'),64:('yellow_terracotta',DARK,'warehouse'),
    65:(PLASTER,SLATE,'net'),66:(WOOD,SLATE,'loft'),
    75:('mangrove_planks',DARK,'croft'),82:('mangrove_planks',SLATE,'loft'),
    83:(LIME,TILE,'loft'),84:(PLASTER,SLATE,'croft'),
    85:('red_terracotta','spruce','net'),93:('cyan_terracotta',TILE,'loft'),
    129:(WOOD,SLATE,'warehouse'),131:('red_terracotta',DARK,'net')
}

def main():
    for fn,table in [(canal,CANALS),(guild,GUILDS),(chalet,ALPS),(port,PORTS)]:
        for i,args in table.items():
            lot=Lot(i)
            fn(lot,*args)
            lot.save()

if __name__=='__main__':
    main()
