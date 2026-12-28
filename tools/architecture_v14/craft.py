"""Workshop roofs, loggias and detail work over an immutable 0.13 catalogue."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v13"))
from streets import read, FILES, ASSETS, Home, N, S, E, W, STONE, BEAM
from build import Lot, walk

SLATE, TILE, OX, RUSH = 'deepslate_tile', 'brick', 'waxed_oxidized_cut_copper', 'bamboo_mosaic'
FULL = {SLATE:'deepslate_tiles', TILE:'bricks', OX:OX, RUSH:RUSH, 'mud_brick':'mud_bricks',
        'dark_oak':'dark_oak_planks','spruce':'spruce_planks','red_sandstone':'red_sandstone',
        'dark_prismarine':'dark_prismarine','sandstone':'sandstone','tuff_brick':'tuff_bricks'}
WORK = {'grindstone','blast_furnace','barrel','chest','brewing_stand','furnace','loom','smoker',
        'smithing_table','cartography_table','fletching_table','lectern','stonecutter','composter'}


class Craft(Lot):
    def __init__(self,i,root):
        j = self.meta = json.loads((root/FILES[i]).read_text())
        Home.__init__(self,j['id'],j['w'],j['d'],j['families'],j['roles'],j.get('contexts'))
        self.id,self.n,self.job,self.a = j['id'],i,j['roles'][0],self.w//2
        self.spawn = j['spawn']
        self.b = read(i,root)
        self.original = self.b.copy()
        self.mask = set(map(tuple,j['floor_mask']))

    def high(self,x,z):
        return next((y for y in range(50,-4,-1) if (x,y,z) in self.b),-4)

    def clear(self,l,r,f,b,y):
        for x,t,z in list(self.b):
            if t>=y and l<=x<=r and f<=z<=b:
                self.at(x,t,z,None)

    def tiles(self,c,f,b,a,y,roof,fill='calcite',rotate=False,lip='dark_oak'):
        """Two rakes project past a closed gable. Underside returns under the verge."""
        def xyz(u,t,v):
            return (v,t,c+u) if rotate else (c+u,t,v)
        for u in range(-a,a+1):
            t=y+a-abs(u)
            face=(S if u<0 else N) if rotate else (E if u<0 else W)
            for v in range(f,b+1):
                edge=v in (f,b)
                mat=lip if edge else roof
                if v in (f+1,b-1) and abs(u)<a:
                    for j in range(y,t):
                        self.at(*xyz(u,j,v),BEAM if not u or j==y else fill)
                if not u:
                    self.at(*xyz(u,t,v),FULL[mat])
                    self.slab(*xyz(u,t+1,v),lip+'_slab')
                else:
                    self.stair(*xyz(u,t,v),mat+'_stairs',face)
                    if abs(u)<a and (edge or self.state(*xyz(u,t-1,v))=='air'):
                        self.stair(*xyz(u,t-1,v),lip+'_stairs',face,'top')
                if edge and abs(u)==a:
                    self.slab(*xyz(u,t-1,v),lip+'_slab','top')
        if a>=3:
            for v in (f+1,b-1):
                for t in range(y+1,y+a-1):
                    self.pane(*xyz(0,t,v),'side' if rotate else 'front','gray_stained_glass_pane')
                for s in (-1,1):
                    self.trap(*xyz(s,y+1,v+(-1 if v==f+1 else 1)),'spruce',
                              (W if v==f+1 else E) if rotate else (N if v==f+1 else S))

    def cap(self,x,z,y,r,roof,spire=False):
        for a in range(r,0,-1):
            for u in range(-a,a+1):
                for v in range(-a,a+1):
                    if abs(u)==abs(v)==a and a>=2:
                        self.slab(x+u,y,z+v,roof+'_slab')
                    elif max(abs(u),abs(v))==a:
                        face=(E if u<0 else W) if abs(u)==a else (S if v<0 else N)
                        self.stair(x+u,y,z+v,roof+'_stairs',face)
                    else:
                        self.at(x+u,y,z+v,FULL[roof])
                    if spire and max(abs(u),abs(v))<a:
                        self.at(x+u,y+1,z+v,FULL[roof])
            y+=1+int(spire)
        self.at(x,y,z,'waxed_copper_block' if roof==OX else FULL[roof])
        self.at(x,y+1,z,'lightning_rod',facing='up')

    def bell(self,x,z,y,roof,base='stone_bricks',span=2):
        for u in (-1,0,1):
            for v in (-1,0,1):
                self.at(x+u,y,z+v,base)
                if u and v:
                    self.box(x+u,y+1,z+v,x+u,y+span,z+v,'polished_tuff_wall',up=True)
        self.at(x,y+span,z,'bell',attachment='ceiling',facing=N)
        self.cap(x,z,y+span+1,2,roof,True)

    def fluepot(self,x,z,bottom,top,hot=False):
        self.box(x,bottom,z,x,top,z,'bricks' if hot else 'stone_bricks')
        self.at(x,top,z,'chiseled_tuff_bricks' if hot else 'polished_andesite')
        self.at(x,top+1,z,'brick_wall' if hot else 'cobblestone_wall',up=True)
        self.slab(x,top+2,z,'brick_slab' if hot else 'stone_brick_slab')

    def shop(self,l,r,y,z,cloth,wood='dark_oak',stock=()):
        for x in range(l,r+1):
            self.log(x,y,z,BEAM,'x')
            for j in (1,2):
                k=cloth if (x-l)%3!=1 else 'white'
                self.at(x,y+1,z-j,k+'_wool')
                self.at(x,y+2,z-j,k+'_carpet')
            self.trap(x,y,z-2,wood,N,'top',False)
        for x in (l,r):
            self.at(x,0,z-2,'polished_andesite')
            self.fence(x,1,z-2,wood)
            self.box(x,2,z-2,x,y,z-2,wood+'_fence')
            self.log(x,y,z-1,BEAM,'z')
        for x,k in zip(range(l+1,r),stock):
            if x and k:
                self.at(x,0,z-2,'stone_bricks')
                self.at(x,1,z-2,k)
                if k=='barrel':
                    self.lamp(x,2,z-2)
                elif k=='crafting_table':
                    self.pot(x,2,z-2,'fern')

    def porch(self,x,y,z,wood,material):
        for s in (-1,1):
            u=x+s*2
            self.at(u,0,z,material)
            self.at(u,1,z,material)
            self.box(u,2,z,u,y-1,z,wood+'_fence')
            self.stair(u,y,z,wood+'_stairs',S,'top')
        self.box(x-2,y+1,z,x+2,y+1,z+1,wood+'_planks')
        for j in range(-2,3):
            self.stair(x+j,y+1,z-1,wood+'_stairs',S)
        self.log(x,y,z,BEAM,'z')
        self.lamp(x,y-1,z,True)

    def save(self):
        palette,indices,blocks=[],{},[]
        for pos,(k,p) in sorted(self.b.items()):
            x,y,z=pos
            assert abs(x)<=self.a+2 and -3<=z<=self.d+1 and -3<=y<=50,(self.n,pos,k)
            key=k,tuple(sorted(p.items()))
            if key not in indices:
                indices[key]=len(palette)
                state=dict(Name='minecraft:'+k)
                if p:
                    state['Properties']=p
                palette.append(state)
            blocks.extend([x,y,z,indices[key]])
        assert self.original!=self.b
        self.meta.update(finish='0.14',height=max(y for x,y,z in self.b),palette=palette,blocks=blocks)
        (ASSETS/FILES[self.n]).write_text(json.dumps(self.meta,separators=(',',':'))+'\n')


def oasis(h):
    n=h.n
    cream='smooth_sandstone'
    clay='red_sandstone'
    accent={10:'red',11:'blue',12:'cyan',13:'green',14:'cyan',15:'orange',16:'red',
            17:'light_blue',18:'blue',19:'cyan',20:'orange',21:'red'}[n]
    def crown(x,z,y,r,material,high=False):
        for u in range(-r,r+1):
            for v in range(-r,r+1):
                if u*u+v*v>r*r+r:
                    continue
                side=max(abs(u),abs(v))==r
                h.at(x+u,y,z+v,'chiseled_sandstone' if side else cream)
                h.at(x+u,y+1,z+v,accent+'_glazed_terracotta' if side and not u*v else 'cut_sandstone',**({'facing':N} if side and not u*v else {}))
        h.cap(x,z,y+2,r,material,high)
    def terrace(l,r,f,b,y):
        for x in range(l,r+1):
            for z in range(f,b+1):
                edge=x in (l,r) or z in (f,b)
                corner=x in (l,r) and z in (f,b)
                h.at(x,y,z,'cut_sandstone' if edge else cream)
                if corner:
                    h.box(x,y+1,z,x,y+2,z,'chiseled_red_sandstone')
                    h.slab(x,y+3,z,'smooth_sandstone_slab')
                elif edge:
                    h.slab(x,y+1,z,'cut_sandstone_slab')
                    if (x+z)%2==0:
                        h.log(x,y,z,'stripped_jungle_log','z' if z in (f,b) else 'x')
    def loggia(l,r,f,b,y):
        for x in (l,r):
            for z in (f,b):
                h.at(x,y+1,z,'chiseled_sandstone')
                h.box(x,y+2,z,x,y+3,z,'jungle_fence')
                h.stair(x,y+4,z,'smooth_sandstone_stairs',W if x==l else E,'top')
        for z in range(f,b+1):
            h.strap(l,r,y+5,z,'stripped_jungle_log')
            for x in range(l+1,r):
                h.at(x,y+5,z,(accent if (x-l)%3 else 'white')+'_wool')
            h.slab(l-1,y+5,z,'jungle_slab')
            h.slab(r+1,y+5,z,'jungle_slab')
        h.lamp((l+r)//2,y+4,f,True)
    if n==10:
        terrace(-2,2,0,5,5)
        h.fluepot(-2,1,2,9,True)
        h.shop(-2,2,3,0,accent,'jungle',['barrel',None,'smoker'])
        loggia(-2,2,2,5,5)
    if n==11:
        h.clear(-2,2,0,5,10)
        terrace(-2,2,0,5,10)
        crown(0,2,11,2,OX,True)
        for s in (-2,2):
            h.box(s,1,0,s,9,0,'cut_sandstone')
            h.box(s,1,-1,s,6,-1,'sandstone_wall',up=True)
            h.at(s,7,-1,'blue_glazed_terracotta',facing=N)
            h.slab(s,8,-1,'sandstone_slab')
        h.shop(-2,2,3,-1,accent,'jungle')
    if n==12:
        terrace(-2,3,0,4,5)
        loggia(-2,2,0,4,5)
        h.shop(-2,2,3,0,accent,'jungle',['barrel',None,'barrel'])
        for x in (3,7):
            h.box(x,6,-3,x,6,0,'smooth_red_sandstone')
            h.lamp(x,7,-2)
    if n==13:
        terrace(-4,3,0,4,6)
        loggia(-3,2,0,4,6)
        crown(-6,2,10,2,'sandstone')
        h.shop(-2,2,3,-1,'green','jungle')
    if n==14:
        terrace(-4,4,0,4,9)
        crown(-2,2,10,2,'dark_prismarine')
        loggia(0,4,0,4,9)
        for x in (-4,-2,2,4):
            h.box(x,1,-1,x,6,-1,'cut_sandstone')
            h.at(x,5,-1,'cyan_glazed_terracotta',facing=N)
            h.stair(x,7,-1,'sandstone_stairs',S)
        h.shop(-2,2,3,-1,accent,'jungle')
    if n==15:
        terrace(-3,3,0,4,5)
        loggia(-3,0,0,4,5)
        h.at(2,6,2,'terracotta')
        h.pot(2,7,2,'cactus')
        h.shop(-2,2,3,0,accent,'jungle')
    if n==16:
        terrace(-3,1,1,5,7)
        crown(-1,3,8,2,clay)
        loggia(2,5,0,3,7)
        for x in (2,5):
            h.box(x,5,0,x,7,0,'cut_sandstone')
        h.shop(-2,2,3,-1,accent,'jungle')
    if n==17:
        terrace(-2,2,0,4,6)
        crown(0,2,7,2,'sandstone')
        h.porch(0,4,-2,'jungle','chiseled_sandstone')
    if n in (18,19):
        depth=4 if n==18 else 3
        h.box(-2,5,depth-2,2,5,depth+2,cream)
        for x in (-2,2):
            for z in (depth-2,depth+2):
                h.box(x,3,z,x,5,z,'cut_sandstone')
        crown(0,depth,6,3,OX if n==18 else 'sandstone',True)
        for x in (-4,4):
            y=12 if n==18 else 8
            h.box(x-1,5,0,x+1,y,2,'cut_sandstone')
            for j in (6,y):
                h.box(x-1,j,0,x+1,j,2,'smooth_red_sandstone')
                h.at(x,j,0,accent+'_glazed_terracotta',facing=N)
            h.box(x,7,0,x,y-1,0,'cyan_stained_glass')
            h.bell(x,1,y+1,clay if n==19 else OX,'chiseled_sandstone')
        for x in range(-2,3):
            y=8-abs(x)
            h.box(x,4,-1,x,y,-1,cream)
            h.at(x,y,-1,'cut_red_sandstone')
            h.slab(x,y+1,-1,'sandstone_slab')
        h.at(0,6,-1,'blue_glazed_terracotta',facing=N)
        h.lamp(0,3,-1,True)
    if n==20:
        terrace(-2,1,0,4,5)
        loggia(-2,1,0,4,5)
        for x,t in [(2,10),(3,8)]:
            h.fluepot(x,3,5,t,True)
        h.shop(-2,2,3,-1,accent,'jungle',['anvil',None,'barrel'])
    if n==21:
        crown(-3,1,10,2,clay)
        terrace(0,3,0,5,6)
        h.fluepot(0,3,4,10,True)
        h.fluepot(1,3,4,9,True)
        h.shop(-2,2,3,0,accent,'jungle',['anvil',None,'smithing_table'])
    for (x,y,z),(k,p) in list(h.b.items()):
        if k=='cut_sandstone' and y==1 and (x+2*z)%4==0:
            h.at(x,y,z,'sandstone')
        if k=='cut_red_sandstone' and y==3 and z==0 and x%2:
            h.at(x,y,z,accent+'_glazed_terracotta',facing=N)


def pasture(h):
    n=h.n
    # Centre, rake positions, half span, spring line, cladding and orientation
    roofs={
        22:[(0,-2,7,4,5,SLATE,False)],
        23:[(2,-6,6,4,8,TILE,True),(-2,-2,3,3,9,SLATE,False)],
        24:[(0,-2,10,4,5,TILE,False)],
        25:[(0,-1,9,4,8,'mud_brick',False)],
        26:[(0,-2,7,4,5,'dark_prismarine',False)],
        27:[(0,-2,6,4,5,'spruce',False)],
        28:[(3,-6,6,4,4,'mud_brick',True),(0,-2,4,3,6,TILE,False)],
        29:[(5,-9,9,5,6,SLATE,True),(0,-1,6,4,8,OX,False)],
        30:[(2,-6,6,4,7,TILE,True),(0,-2,4,3,9,'spruce',False)],
        31:[(-1,2,12,5,4,'spruce',False),(2,-6,6,4,5,TILE,True)],
        32:[(-3,-2,6,4,4,'mud_brick',False),(3,-1,6,4,5,'spruce',False)],
        33:[(2,-7,7,4,4,RUSH,True)],
        34:[(1,-2,6,4,5,TILE,False)],
        35:[(2,-9,4,4,5,'spruce',True),(-4,-2,4,3,7,'mud_brick',False)],
        36:[(2,-7,8,4,4,RUSH,True),(3,-2,5,3,5,'spruce',False)],
        37:[(0,-1,10,4,6,SLATE,False)],
        38:[(3,-3,9,4,4,SLATE,True),(0,-2,5,3,6,'tuff_brick',False)]
    }
    start=min(v[4] for v in roofs[n])
    h.clear(-12,12,-3,h.d+1,start)
    for c,f,b,a,y,roof,rot in roofs[n]:
        h.tiles(c,f,b,a,y,roof,'white_terracotta' if n in (24,28,35) else 'calcite',rot)
    if n in (23,29,30,31,33,35,36,38):
        # Board in the short ends of the cross wings and space out the rafters.
        for c,f,b,a,y,roof,rot in roofs[n]:
            if not rot:
                continue
            for x in range(f+1,b):
                for z in range(c-a+1,c+a):
                    if h.high(x,z)<=y+1 and h.state(x,y-1,z)=='air' and h.state(x,y-2,z)!='air':
                        h.log(x,y-1,z,BEAM,'x')
            for u in range(f+1,b,3):
                h.log(u,y,c-a,BEAM,'z')
    if n in (22,24,25,38):
        x,z={22:(-2,3),24:(-2,4),25:(-1,3),38:(5,3)}[n]
        h.fluepot(x,z,6 if n==25 else 2,14 if n==25 else 11,True)
        if n in (22,38):
            h.fluepot(x,z+1,4,9,True)
            h.box(x,4,z-1,x,6,z-1,'tuff_bricks')
    if n in (26,29,37):
        h.bell(0,1 if n==37 else 5,h.high(0,1 if n==37 else 5),OX if n!=26 else SLATE,span=3 if n==37 else 2)
    if n in (23,27,28,30,31,32,34):
        x,z={23:(3,2),27:(2,2),28:(-4,3),30:(3,2),31:(-3,8),32:(-4,2),34:(3,3)}[n]
        h.fluepot(x,z,start-1,h.high(x,z)+3,n in (23,27,31,34))
    if n in (35,36):
        for x in (range(-8,4,3) if n==35 else range(-6,8,3)):
            if not x:
                continue
            h.at(x,0,-1,'cobblestone')
            h.at(x,1,-1,'tuff_bricks')
            h.post(x,-1,2,start-1,'stripped_spruce_log')
            h.stair(x,start-1,-2,'dark_oak_stairs',S,'top')
        u=-4 if n==35 else 3
        h.hoist(u,start+4,-1,2)
        for x in (u-1,u):
            h.at(x,0,-3,'coarse_dirt')
            h.at(x,1,-3,'hay_block',axis='x')
        h.at(u,2,-3,'hay_block')
        h.at(u+1,0,-3,'coarse_dirt')
        h.at(u+1,1,-3,'water_cauldron',level=3)
    elif n in (22,24,25,27,28,33,38):
        cloth,stock={22:('gray',['anvil',None,'blast_furnace']),24:('red',['barrel',None,'smoker']),
                     25:('orange',['smoker',None,'barrel']),27:('cyan',['barrel',None,'water_cauldron']),
                     28:('green',['fletching_table',None,'barrel']),33:('yellow',['loom',None,'white_wool']),
                     38:('red',['anvil',None,'smithing_table'])}[n]
        h.shop(-2,2,3,-1,cloth,'spruce',stock)
    else:
        h.porch(0,4,-2,'dark_oak','chiseled_stone_bricks')
    if n in (23,29,31,33,36):
        for u in ({23:[3],29:[-6,6],31:[-3],33:[-3,2],36:[-3]}[n]):
            dormer(h,u,start+2,-1 if n!=29 else 1,'dark_oak',TILE if n==29 else SLATE)
    for (x,y,z),(k,p) in list(h.b.items()):
        if k=='oak_log' and y<start:
            h.at(x,y,z,BEAM,**p)
        if k=='oak_planks' and y in (2,3,6,7) and (abs(x)>=2 or z<=0):
            h.at(x,y,z,'calcite' if n%2 else 'white_terracotta')
        if k=='cobblestone' and y==1 and x%3:
            h.at(x,y,z,'tuff_bricks' if z%3 else 'andesite')


def dormer(h,x,y,z,wood,roof):
    for dx in (-1,1):
        h.box(x+dx,y-1,z,x+dx,y+1,z+1,wood+'_planks')
        h.trap(x+dx,y,z-1,'spruce')
        h.stair(x+dx,y+2,z-1,roof+'_stairs',E if dx<0 else W)
        h.box(x+dx,y+2,z,x+dx,y+2,z+2,FULL[roof])
    h.box(x,y-1,z,x,y-1,z+2,wood+'_planks')
    h.slab(x,y-1,z-1,wood+'_slab','top')
    for j in range(y,y+2):
        h.pane(x,j,z,'front','light_blue_stained_glass_pane')
    h.box(x,y+2,z-1,x,y+2,z+2,wood+'_planks')
    for v in range(z-1,z+3):
        h.slab(x,y+3,v,roof+'_slab')


def savanna(h):
    n=h.n
    h.clear(-10,10,-3,h.d+1,5)
    def thatch(x,z,a,b,y,reed):
        height=min(a,b)
        for j in range(height+1):
            t=y+j
            for dx in range(j-a,a-j+1):
                for dz in range(j-b,b-j+1):
                    k=min(a-abs(dx),b-abs(dz))
                    if k>j+1 or (k==j and a-abs(dx)==b-abs(dz) and j<height-1):
                        continue
                    u,v=x+dx,z+dz
                    if j==height:
                        h.log(u,t,v,'stripped_mangrove_log','x' if a>b else 'z')
                        h.slab(u,t+1,v,'dark_oak_slab')
                    elif k>j:
                        h.at(u,t,v,'hay_block' if reed else 'red_terracotta')
                    else:
                        d=(E if dx<0 else W) if abs(dx)==a-j else (S if dz<0 else N)
                        mat='dark_oak' if j==0 else (RUSH if reed else 'acacia')
                        h.stair(u,t,v,mat+'_stairs',d)
                        if j==0 and (dx+dz)%2==0:
                            h.trap(u,t-1,v,'acacia',d,'top',False)
        h.at(x,y+height+1,z,'chiseled_red_sandstone')
        h.fence(x,y+height+2,z,'mangrove')
    for args in {
        39:[(0,2,4,4,5,False)],
        40:[(-1,4,6,4,5,True),(0,1,3,3,5,False)],
        41:[(-2,2,6,4,5,True)],
        42:[(0,2,6,4,5,False)],
        43:[(-3,5,4,4,5,False),(1,2,4,4,6,True)],
        44:[(0,2,4,4,5,True)],
        45:[(4,2,3,3,4,True),(0,2,4,4,5,False)]
    }[n]:
        thatch(*args)
    if n==39:
        h.fluepot(0,3,2,11,True)
    if n==40:
        h.fluepot(2,3,2,9,True)
    if n==42:
        h.bell(2,2,9,'red_sandstone','mud_bricks')
    if n==43:
        for x in (-1,3):
            h.post(x,0,3,6,'stripped_acacia_log')
            h.post(x,4,3,6,'stripped_acacia_log')
    if n in (39,40,41,44):
        h.shop(-2,2,3,-1,{39:'black',40:'red',41:'green',44:'cyan'}[n],'acacia',
               [{39:'anvil',40:'smoker',41:'fletching_table',44:'loom'}[n],None,'barrel'])
    else:
        h.porch(0,4,-2,'acacia','mud_bricks')
    for x in (-3,3):
        h.at(x,0,-1,'packed_mud')
        h.at(x,1,-1,'mud_bricks')
        h.log(x,2,-1,'stripped_mangrove_log')
        h.at(x,3,-1,('orange' if n%2 else 'yellow')+'_glazed_terracotta',facing=N)
        h.log(x,4,-1,'acacia_log')
        h.stair(x,4,-2,'dark_oak_stairs',S,'top')
        h.stair(x,4,0,'dark_oak_stairs',N,'top')
        h.log(x,5,-1,'acacia_log','z')
    for (x,y,z),(k,p) in list(h.b.items()):
        if k=='acacia_planks' and y<=3:
            h.at(x,y,z,('mud_bricks' if y==1 else 'yellow_terracotta' if n%2 else 'terracotta'))
        if k=='acacia_log' and y==1:
            h.at(x,y,z,'packed_mud')



def bay(h,x,y,z,roof,frame):
    # Glazed oriel on two corbels, with a projecting polygonal canopy.
    for i in (-1,0,1):
        h.stair(x+i,y-1,z,frame+'_stairs',S,'top')
        h.at(x+i,y,z,frame+'_planks')
        for j in (1,2):
            h.pane(x+i,y+j,z,'front','light_blue_stained_glass_pane')
        h.log(x+i,y+3,z,BEAM,'x')
    for s in (-2,2):
        h.box(x+s,y,z,x+s,y+3,z,BEAM)
        h.stair(x+s,y+4,z,roof+'_stairs',E if s<0 else W)
        h.stair(x+s,y-1,z,frame+'_stairs',S,'top')
        h.trap(x+s,y+2,z-1,'spruce')
    for i in range(-1,2):
        h.slab(x+i,y,z-1,frame+'_slab','top')
        h.stair(x+i,y+4,z,roof+'_stairs',S)
    h.at(x,y+1,z-1,'flowering_azalea_leaves',persistent=True)


def uplands(h):
    n=h.n
    if n in (47,62,51):
        for x in ({47:[-4,4],62:[-4,3],51:[1,6]}[n]):
            dormer(h,x,7 if n==51 else 6,0,'spruce',SLATE if n!=62 else 'mud_brick')
        if n==51:
            bay(h,-5,6,-2,'brick','dark_oak')
            h.fluepot(6,6,8,15,True)
        else:
            h.fluepot(5,4,4,10,n==47)
            h.porch(0,4,-2,'spruce','tuff_bricks')
    if n in (48,55):
        x=0
        h.hoist(x,9,-1,3)
        for s in (-1,1):
            h.log(s,7,-1,BEAM)
            h.trap(s,8,-2,'spruce')
            h.box(2*s,5,-1,2*s,6,-1,'stripped_spruce_log')
            h.stair(2*s,4,-1,'spruce_stairs',S,'top')
            h.fence(2*s,7,-1,'dark_oak')
            h.at(3*s,0,-2,'coarse_dirt')
            h.at(3*s,1,-2,'hay_block' if s<0 else 'barrel')
            h.at(3*s,2,-2,'hay_block' if s<0 else 'lantern')
        h.tiles(0,-2,3,3,8,'spruce','stripped_oak_log')
        h.hoist(0,9,-1,3)
    if n in (7,56,59,63,76,127):
        x={7:-1,56:0,59:-1,63:0,76:0,127:-1}[n]
        if n==56:
            h.tiles(0,-2,6,3,5,'mud_brick','stripped_spruce_log')
        if n in (7,59,63,76,127):
            h.tiles(x,-2,2,3,5,SLATE if n in (76,127) else 'spruce',
                    'calcite' if n!=63 else 'stripped_oak_log')
        if n in (63,7,127):
            h.fluepot(x+2,4,4,9,n!=63)
        for u in (x-2,x+2):
            if h.state(u,1,-1)=='air':
                h.at(u,0,-1,'cobblestone')
                h.at(u,1,-1,'rooted_dirt')
                h.trap(u,1,-2,'spruce')
                h.at(u,2,-1,'flowering_azalea_leaves',persistent=True)
        if n in (59,76):
            h.porch(0,4,-2,'spruce','mossy_stone_bricks')
    if n in (60,61):
        for (x,y,z),(k,p) in list(h.b.items()):
            if k=='moss_block' and h.high(x,z)==y:
                if (2*x+z)%7==0:
                    h.at(x,y+1,z,'azure_bluet' if n==60 else 'dandelion')
                elif (x-z)%3:
                    h.at(x,y+1,z,'moss_carpet')
        for x in ([-5,0,5] if n==60 else [-1]):
            z=-2 if abs(x)<2 else -1
            for s in (-1,1):
                h.box(x+2*s,1,z,x+2*s,3,z,'tuff_bricks')
                h.stair(x+2*s,4,z,'mossy_cobblestone_stairs',W if s>0 else E)
                h.log(x+s,4,z,'stripped_spruce_log')
                h.stair(x+s,5,z,'spruce_stairs',W if s>0 else E)
                h.at(x+s,4,z+1,'moss_block')
            h.log(x,4,z,BEAM,'x')
            h.pane(x,5,z,'front','gray_stained_glass_pane')
            h.at(x,6,z,'dark_oak_planks')
            h.slab(x,7,z,'dark_oak_slab')
            h.lamp(x,3,z,True)
    if n in (8,9,69,78,123,133,106):
        for x,y in {8:[(-3,8)],9:[(1,7)],69:[(-4,5),(4,5)],78:[(-3,6)],123:[(-6,4),(6,4)],
                    133:[(-6,8),(6,8)],106:[(-2,4)]}[n]:
            bay(h,x,y,-2,OX if n in (9,123,106) else SLATE,'dark_oak')
        if n in (8,78,123,133,106):
            x,y={8:(-3,17),78:(-3,14),123:(0,16),133:(0,21),106:(-2,10)}[n]
            h.hoist(x,y,-1,2)
        if n in (9,69):
            h.bell(0,7,h.high(0,7),OX if n==9 else TILE)
            for x in (-5,5):
                dormer(h,x,12 if n==69 else 10,0,'dark_oak',SLATE)
        if n==123:
            for x in (-6,6):
                for j in range(-2,3):
                    y=13-abs(j)
                    h.box(x+j,y-1,0,x+j,y,0,'bricks')
                    h.slab(x+j,y+1,0,'smooth_sandstone_slab')
    if n in (47,56,59,62,63,76,127):
        # Firewood stack with end-grain directed toward the lane.
        x=-h.a+1 if n not in (59,127) else h.a-1
        for u in (x,x+(1 if x<0 else -1)):
            h.at(u,0,-2,'gravel')
            h.log(u,1,-2,'spruce_log','z')
            h.log(u,2,-2,'oak_log','z')
            h.slab(u,3,-2,'dark_oak_slab')


def masonry(h):
    n=h.n
    if n in (50,95):
        for x in ([-2,5] if n==50 else [-3,4]):
            h.box(x,1,-1,x,9,-1,'stone_bricks')
            h.box(x,1,-2,x,3,-2,'polished_tuff')
            h.stair(x,4,-2,'tuff_brick_stairs',S)
            h.at(x,7,-2,'chiseled_stone_bricks')
            h.lamp(x,6,-2,True)
            h.at(x,10,-1,'chiseled_tuff_bricks')
            h.at(x,11,-1,'stone_brick_wall',up=True)
            h.at(x,12,-1,'lightning_rod',facing='up')
        u=1 if n==50 else 0
        y=10 if n==50 else 12
        for x in range(-3,4):
            for j in range(-3,4):
                r=x*x+j*j
                if r>10:
                    continue
                h.at(u+x,y+j,-1,'smooth_sandstone' if r>=8 else 'yellow_stained_glass' if x*j==0 else 'blue_stained_glass')
        h.at(u,y,-2,'chiseled_quartz_block')
        x,z,y=(-6,5,19) if n==50 else (-7,3,28)
        h.clear(x-3,x+3,z-3,z+3,y)
        h.box(x-2,y,z-2,x+2,y,z+2,'polished_tuff')
        for u in (x-2,x+2):
            for v in (z-2,z+2):
                h.box(u,y+1,v,u,y+4,v,'stone_bricks')
                h.at(u,y+2,v,'chiseled_stone_bricks')
        h.at(x,y+4,z,'bell',attachment='ceiling',facing=N)
        h.cap(x,z,y+5,3,OX if n==50 else SLATE,True)
    if n in (96,97,98,120,121):
        if n==96:
            h.bell(0,7,14,OX,'calcite')
        for x in ({96:[-6,6],97:[-6,6],98:[-6,6],120:[-6,6],121:[-9,9]}[n]):
            y={96:10,97:11,98:12,120:14,121:14}[n]
            z=1 if n in (98,121) else 0
            dormer(h,x,y+1,z,'dark_oak',OX if n in (98,121) else SLATE)
            for dx in (-1,1):
                h.at(x+dx,y-2,z-1,'chiseled_quartz_block')
                h.stair(x+dx,y-3,z-1,'smooth_sandstone_stairs',S,'top')
                h.lamp(x+dx,y-4,z-1,True)
        if n in (98,121):
            for s in (-1,1):
                u=6*s if n==98 else 10*s
                h.cap(u,4,h.high(u,4),2,OX,True)
        else:
            for x in (-3,3):
                h.box(x,5,-2,x,7,-2,'smooth_sandstone')
                h.at(x,8,-2,'chiseled_quartz_block')
                h.trap(x,6,-3,'waxed_oxidized_copper')
                h.lamp(x,4,-2,True)
    if n in (111,116,139,117):
        for x in (-5,5):
            if n==111:
                h.bell(x,3,13,SLATE if x<0 else TILE,'tuff_bricks')
            if n==117:
                u=-7 if x<0 else 7
                h.box(u-1,10,1,u+1,12,3,'tuff_bricks')
                h.bell(u,2,13,SLATE,'chiseled_stone_bricks')
            else:
                h.box(x,4,-2,x,9,-2,'polished_tuff')
                h.at(x,8,-2,'chiseled_tuff_bricks')
                h.stair(x,10,-2,'deepslate_brick_stairs',S)
                h.at(x,8,-3,'waxed_copper_block')
                h.lamp(x,7,-3,True)
                h.box(x,5,-3,x,6,-3,'iron_bars')
        if n in (116,139):
            for x in range(-3,4):
                y=10-abs(x)
                h.box(x,y,-1,x,y+2,1,'tuff_bricks')
                h.stair(x,y,-2,'stone_brick_stairs',S,'top')
            h.at(0,11,-2,'chiseled_stone_bricks')
    if n in (114,115,147):
        for x in (-3,3):
            h.box(x,1,-1,x,4,-1,'tuff_bricks')
            h.stair(x,5,-1,'stone_brick_stairs',S)
            h.at(x,4,-1,'chiseled_tuff_bricks')
        if n==115:
            for x in range(-3,4):
                h.stair(x,8,-1,'dark_oak_stairs',S,'top')
                h.log(x,9,-1,BEAM,'x')
                h.stair(x,10,-1,'spruce_stairs',S)
                h.log(x,10,0,BEAM,'x')
            h.lamp(0,7,-1,True)
    if n==138:
        h.clear(-2,5,11,15,26)
        h.bell(0,13,26,OX,span=3)
        for x in (-3,3):
            dormer(h,x,21,8,'spruce',SLATE)


def waterfront(h):
    n=h.n
    if n in (144,146,132):
        x,f,y={144:(-3,5,6),146:(-5,6,6),132:(-3,6,5)}[n]
        dormer(h,x,y,f,'spruce',OX if n==146 else SLATE)
        h.hoist(x,y+1,f-1,3)
        h.fluepot(x+1,f+4,4,y+3,True)
        if n==146:
            for u in (-7,-3):
                h.box(u,1,13,u,5,13,BEAM)
                h.box(u,1,16,u,5,16,BEAM)
            for u in range(-7,-2):
                h.box(u,6,13,u,6,16,'white_wool' if u%2 else 'blue_wool')
                h.trap(u,5,16,'dark_oak',S,'top',False)
            h.box(-6,1,15,-4,1,15,'barrel')
            h.at(-6,2,15,'smoker')
            h.lamp(-4,2,15)
    if n in (130,145):
        s=1 if n==130 else -1
        for z in (5,8):
            h.box(2*s,1,z,2*s,4,z,'stripped_spruce_log')
            h.stair(s,4,z,'dark_oak_stairs',E if s>0 else W,'top')
        for z in range(5,9):
            h.log(2*s,5,z,BEAM,'z')
            h.at(s,5,z,'white_wool' if z%2 else 'cyan_wool')
            h.trap(s,4,z,'spruce',W if s>0 else E,'top',False)
        h.at(2*s,1,6,'barrel')
        h.at(2*s,1,7,'water_cauldron',level=3)
        h.at(2*s,2,6,'lantern')
    for (x,y,z),(k,p) in list(h.b.items()):
        if y==2 and k in ('spruce_log',BEAM) and h.high(x,z)==2:
            h.slab(x,3,z,'waxed_weathered_cut_copper_slab')
        if y==0 and k=='spruce_planks' and z%5==0:
            h.log(x,0,z,'stripped_spruce_log','x')


def public(h):
    n=h.n
    if n==105:
        for x in (-4,4):
            for z in (3,11):
                cloth='mangrove' if x*z>0 else 'spruce'
                for u in (-2,2):
                    h.box(x+u,1,z,x+u,5,z,'stripped_spruce_log')
                h.tiles(x,z-2,z+2,3,5,cloth if cloth=='spruce' else TILE,'calcite')
                h.at(x,6,z-2,('red' if x>0 else 'green')+'_glazed_terracotta',facing=N)
                h.lamp(x,5,z-2,True)
                h.at(x-1,1,z-2,'barrel')
                h.at(x+1,1,z-2,'pumpkin' if z==3 else 'melon')
    if n==107:
        for u,v in ((-1,0),(0,-1),(1,0),(0,1)):
            h.at(u*2,3,6+v*2,'chiseled_stone_bricks')
            h.at(u*2,4,6+v*2,'waxed_oxidized_copper_grate')
            h.lamp(u*2,5,6+v*2)
        h.at(0,7,6,'waxed_oxidized_chiseled_copper')
        h.at(0,8,6,'lightning_rod',facing='up')
    if n==108:
        for x in (-2,2):
            h.box(x,1,7,x,4,7,'stripped_birch_log')
            h.at(x,5,7,'flowering_azalea_leaves',persistent=True)
            h.stair(x,4,6,'spruce_stairs',S,'top')
            h.lamp(x,3,6,True)
        for z in (7,8):
            h.strap(-3,3,5,z)
            for x in range(-3,4):
                h.at(x,6,z,'flowering_azalea_leaves' if x%2 else 'azalea_leaves',persistent=True)
    if n==109:
        for x in (-4,4):
            h.box(x,1,5,x,7,5,'stripped_spruce_log')
            h.stair(x,7,4,'spruce_stairs',S,'top')
            h.lamp(x,6,4,True)
            dormer(h,x,16,6,'spruce',TILE)
        h.at(0,16,-3,'waxed_copper_block')
        h.at(0,17,-3,'lightning_rod',facing='up')
        h.box(3,1,2,4,1,3,'hay_block',axis='x')
        h.at(3,2,3,'hay_block',axis='z')
        h.at(4,2,2,'barrel')
    if n==112:
        h.at(0,1,0,'polished_tuff_wall',up=True)
        h.fence(0,2,0,'dark_oak')
        h.at(0,3,0,'waxed_oxidized_copper_grate')
        h.slab(0,5,0,'waxed_oxidized_cut_copper_slab')
    if n==113:
        for x,z in [(-1,2),(1,2),(1,3),(-1,1)]:
            h.at(x,6,z,'flowering_azalea_leaves',persistent=True)
            h.at(x,7,z,'birch_leaves',persistent=True)
        h.trap(-1,1,1,'spruce',N)
        h.trap(1,1,1,'spruce',N)


def details(h):
    n=h.n
    if n in (130,132,144,145,146):
        waterfront(h)
    elif n in (105,107,108,109,112,113):
        public(h)
    elif n in (50,95,96,97,98,111,114,115,116,117,120,121,138,139,147):
        masonry(h)
    else:
        uplands(h)
    for (x,y,z),(k,p) in list(h.b.items()):
        if k in ('stone_bricks','cobblestone') and y>0:
            if y<=2 and (x+z)%4:
                h.at(x,y,z,'tuff_bricks' if y==1 else 'polished_tuff')
            elif (x//2+z+y*3)%11==0:
                h.at(x,y,z,'cracked_stone_bricks' if y>=6 else 'mossy_cobblestone')
        if k=='glass_pane':
            h.at(x,y,z,'gray_stained_glass_pane',**p)



def repair(h):
    if h.n in (98,121):
        for x in ((-7,-5,5,7) if h.n==98 else (-10,-8,8,10)):
            y=10 if h.n==98 else 12
            h.box(x,y,1,x,y,3,'stone_bricks')
    if h.n==107:
        h.at(0,6,6,'waxed_oxidized_copper_grate')
    if h.n in (111,116,139):
        for x in (-5,5):
            for y in (4,8):
                h.box(x,y,-1,x,y,0,'polished_tuff')
    if h.n==123:
        for x in (-8,-4,4,8):
            h.box(x,5,-1,x,5,0,BEAM)
    if h.n==117:
        for x,y,z in [(2,7,15),(2,8,16),(2,9,17),(-7,17,21),(-7,18,20),(-7,19,19),
                      (9,12,22),(9,13,21),(9,14,20),(-9,22,19),(-9,23,20),(-9,24,21),
                      (-9,12,19),(-9,13,20),(-9,14,21)]:
            h.at(x,y-1,z,'spruce_planks')
            if x in (-7,-9,9):
                h.log(-8 if x<0 else 8,y-1,z,BEAM,'x')
            if x==2 and y==7:
                h.at(x,5,z,'spruce_planks')
    if h.n in (9,51,62,63,69,76,78,123,127):
        for (x,y,z),(k,p) in list(h.b.items()):
            if k=='lantern' and p.get('hanging')=='true' and h.state(x,y+1,z) in (BEAM,'stripped_spruce_log','spruce_planks'):
                for j in range(y+2,y+10):
                    if h.state(x,j,z)!='air':
                        h.box(x,y+2,z,x,j-1,z,'iron_chain',axis='y')
                        break
    if h.n==34:
        h.at(1,1,5,'spruce_planks')
    if h.n==16:
        for x in (3,5):
            h.at(x,0,5,'sand')
    if h.n in (22,27,38,39,41,15,13,10):
        wood='jungle' if h.n<22 else 'dark_oak' if h.n in (22,38) else 'acacia' if h.n>=39 else 'spruce'
        z=-2 if h.n in (15,10) else -3
        for u in range(-2,3):
            h.at(u,5,z,None)
            h.at(u,5,z+1,None)
            h.stair(u,4,z,wood+'_stairs',S)
            h.slab(u,4,z+1,wood+'_slab','top')
            if h.n in (22,38,39):
                h.at(u,4,z+1,'polished_tuff')
                h.stair(u,4,z,'tuff_brick_stairs',S)
        h.lamp(0,3,z+1,True)
    for pos,(k,p) in h.original.items():
        if k in WORK or k.endswith(('_bed','_door')):
            h.b[pos]=(k,p)
    for (x,y,z),(k,p) in list(h.b.items()):
        if k.endswith('lantern') and p.get('hanging')=='true' and h.state(x,y+1,z)=='air':
            if h.state(x,y+2,z)!='air':
                h.at(x,y+1,z,'iron_chain',axis='y')
            else:
                h.at(x,y,z,None)
        if k.startswith('potted_') or k in ('short_grass','hay_block','lantern','oak_fence'):
            if h.state(x,y-1,z)=='air' and y<=1 and p.get('hanging')!='true':
                h.at(x,y-1,z,'grass_block' if k=='short_grass' else 'sandstone' if 10<=h.n<=21 else 'cobblestone')


def main(root):
    if root.resolve()==ASSETS.resolve() or json.loads((root/FILES[7]).read_text()).get("finish")!="0.12" or not json.loads((root/FILES[2]).read_text())["source"].endswith("0.13"):
        raise ValueError("Supply a separate unmodified 0.13 blueprint directory")
    for i,f in enumerate(FILES):
        if '0.13' in json.loads((root/f).read_text())['source']:
            continue
        h=Craft(i,root)
        if 10<=i<=21:
            oasis(h)
        elif 22<=i<=38:
            pasture(h)
        elif 39<=i<=45:
            savanna(h)
        else:
            details(h)
        repair(h)
        h.save()


if __name__=='__main__':
    main(Path(sys.argv[1]))
