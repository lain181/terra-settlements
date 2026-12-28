"""Rebuild the 0.12 catalogue from an unmodified 0.11 resource directory or jar."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
PREFIX = 'assets/terra_settlements/blueprints/'
DEST = ROOT/'src/main/resources'/PREFIX
DIR = {(0,-1):'north', (1,0):'east', (0,1):'south', (-1,0):'west'}
UNIT = {v:k for k,v in DIR.items()}
LIGHT = ('potted_fern','potted_poppy','potted_dandelion','potted_flowering_azalea_bush')
MASONRY = {'stone_bricks','cobblestone','andesite','polished_andesite','tuff','tuff_bricks',
           'cracked_stone_bricks','mossy_stone_bricks','mossy_cobblestone'}
PLASTER = {'white_terracotta','light_gray_terracotta','smooth_sandstone','cut_sandstone','calcite',
           'red_terracotta','orange_terracotta','yellow_terracotta','bricks','mud_bricks'}
CIVIC = {23,24,31,32}
DEFENCE = {36,37,38,40}
SHOPS = {14,15,16,17,18,19,20,21,26,27}
EMPTY = ('air',{})
def block(name,**props):
    if name.endswith('_slab'):
        props.setdefault('type','bottom')
    if name.endswith('_stairs'):
        props.setdefault('half','bottom')
        props.setdefault('shape','straight')
    return name,props

def shutter(wood,face):
    return block(wood+'_trapdoor',facing=face,half='bottom',open='true',powered='false',waterlogged='false')

def leaf(flower=False):
    return block('flowering_azalea_leaves' if flower else 'oak_leaves',persistent='true',distance='1',waterlogged='false')

def wall(k):
    return k in MASONRY|PLASTER or k.endswith(('_planks','_wood','_log'))

def walk(data):
    """Two-block headroom reachable from the threshold through steps and doors."""
    def solid(p):return data.get(p,'air') not in ('air','structure_void') and not data.get(p,'').endswith(('_door','_carpet','_pressure_plate'))
    todo=[(0,1,0)];seen=set()
    while todo:
        x,y,z=p=todo.pop()
        if p in seen or solid(p) or solid((x,y+1,z)):continue
        t=data.get((x,y-1,z),'air')
        if t in ('air','structure_void') or t.endswith(('_fence','_wall','_door')):continue
        seen.add(p)
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            for dy in (-1,0,1):
                if dy and not (t.endswith(('_slab','_stairs')) or data.get((x+dx,y+dy-1,z+dz),'').endswith(('_slab','_stairs'))):continue
                todo.append((x+dx,y+dy,z+dz))
    return seen

class Finish:
    def __init__(self,d):
        self.d=d
        self.id=d['id']
        self.role=d['roles'][0]
        self.h=d['height']
        self.w=d['w']//2
        self.depth=d['d']
        self.seed=zlib.crc32(self.id.encode())
        self.desert='mint_desert' in self.id
        self.savanna='mint_savanna' in self.id
        self.civic=self.role in CIVIC
        self.fort=self.role in DEFENCE
        self.port=self.role in (20,21) or any(t in self.id for t in ('coast','northsea','quay','rorbu','sailmaker','harbor'))
        self.timber='acacia' if self.savanna else 'dark_oak' if self.port or self.seed%2 else 'spruce'
        self.accent=('green','blue','red','yellow')[self.seed%4]
        self.fabric={15:'red',16:'orange',17:'red',18:'green',20:'blue',21:'blue',27:'green'}.get(self.role,self.accent)
        self.b={}
        for x,y,z,i in zip(*[iter(d['blocks'])]*4):
            q=d['palette'][i]
            self.b[x,y,z]=(q['Name'][10:],q.get('Properties',{}))
        self.old=dict(self.b)
        self.top=defaultdict(lambda:-8)
        self.door=set()
        for (x,y,z),(k,p) in self.old.items():
            if k not in ('air','structure_void'):self.top[x,z]=max(self.top[x,z],y)
            if k.endswith('_door') and p.get('half')=='lower':
                dx,dz=UNIT[p.get('facing','north')]
                for j in (-1,0,1):
                    for dy in (0,1):self.door.add((x+j*dx,y+dy,z+j*dz))
        if d.get('spawn'):
            x,y,z=d['spawn']
            self.door.update([(x,y,z),(x,y+1,z)])
        self.patterns=Counter()
        self.walk=walk({p:v[0] for p,v in self.old.items()})
        self.keep=self.walk|{(x,y+1,z) for x,y,z in self.walk}
        for (x,y,z),(k,p) in self.old.items():
            if k.endswith('_bed') or k=='ladder':
                self.keep.update([(x,y+1,z),(x,y+2,z)])

    def at(self,x,y,z):
        return self.b.get((x,y,z),EMPTY)[0]

    def empty(self,p):
        x,y,z=p
        return (3<=y<=min(49,self.h+4) and abs(x)<=self.w+2 and -3<=z<=self.depth+1
                and p not in self.keep and p not in self.door and self.at(*p)=='air')

    def group(self,name,blocks):
        if not blocks or not all(self.empty(p) for p in blocks):return False
        self.b.update(blocks)
        self.patterns[name]+=1
        return True

    def replace(self,p,v):
        self.b[p]=v if isinstance(v,tuple) else block(v)

    def skins(self):
        # Contiguous areas of dark foundation, sheltered wall and light coping.
        # Keep projected geometry and the support faces of stairs/slabs intact.
        for (x,y,z),(k,p) in self.old.items():
            if y<0:continue
            noise=(self.seed+(x//3)*17+(z//3)*11+(y//2)*7+x*y+z)%13
            sky=self.top[x,z]==y
            shell=any(self.at(x+i,y,z+j)=='air' for i,j in DIR)
            q=x,y,z
            if y==0 and self.role==8 and k in ('spruce_planks','oak_planks'):
                if (z%5 in (0,1) and abs(x)>0) or (abs(x)==1 and z%6==0):
                    self.replace(q,block('stripped_spruce_log',axis='x'))
            elif y==0 and not sky and k in ('spruce_planks','oak_planks','dark_oak_planks') and self.role not in DEFENCE:
                # A continuous centre strip and cross-laid parquet in the side aisles.
                if abs(x)==1 and z>0:self.replace(q,block('stripped_dark_oak_log',axis='z'))
                elif abs(x)>=2 and (x+z)%4 in (0,1):
                    self.replace(q,block('stripped_spruce_log',axis='x' if (x-z)%4<2 else 'z'))
            elif y==0 and sky and k in MASONRY and self.role in (7,33,34):
                if (abs(x)+abs(z-self.depth//2))%4==0:self.replace(q,'polished_andesite')
                elif abs(x)==2:self.replace(q,'tuff_bricks')
            elif shell and k in MASONRY and y>=1:
                if y==1 and k!='polished_andesite':
                    self.replace(q,'mossy_cobblestone' if noise<3 and not self.civic else 'tuff_bricks')
                elif y<=max(2,self.h//6) and noise<6:self.replace(q,'tuff' if noise<2 else 'tuff_bricks')
                elif k=='stone_bricks' and noise<2:self.replace(q,'cracked_stone_bricks' if noise else 'andesite')
                elif k=='cobblestone' and noise<5:self.replace(q,'andesite')
                elif k=='stone_bricks' and y>self.h*.58 and noise<6:self.replace(q,'polished_andesite')
            elif k=='bricks' and shell and not sky:
                if noise<3:self.replace(q,'polished_granite' if y>3 else 'granite')
                elif y==1:self.replace(q,'mud_bricks')
            elif k in ('white_terracotta','smooth_sandstone','cut_sandstone') and shell:
                if self.desert:
                    if y in (1,4,8) and k!='cut_sandstone':self.replace(q,'cut_sandstone')
                elif k=='white_terracotta' and noise<5 and y>2:self.replace(q,'smooth_sandstone')
                elif self.civic and y>3 and noise<4:self.replace(q,'calcite')
            elif k=='glass_pane' and shell:
                self.b[q]=(('yellow' if self.civic or (x//3+z//4+self.seed)%4==0 else 'light_blue')+'_stained_glass_pane',p)
            elif k.endswith(('_stairs','_slab')) and sky and y>=4:
                base,suf=k.rsplit('_',1)
                # Change the verge and ridge as continuous courses.
                edge=(z<=0 or z>=self.depth-1) if p.get('facing') in ('east','west') else abs(x)>=self.w-1
                if edge or y==self.h:
                    name={'dark_oak':'spruce','spruce':'dark_oak','oak':'dark_oak','brick':'mud_brick',
                          'deepslate_tile':'deepslate_brick','stone_brick':'polished_andesite','acacia':'dark_oak',
                          'smooth_sandstone':'red_sandstone'}.get(base)
                    if name:self.b[q]=(name+'_'+suf,p)
                elif base=='deepslate_tile' and noise<4:self.b[q]=('deepslate_brick_'+suf,p)
            elif k=='deepslate_tiles' and shell and noise<4:self.replace(q,'deepslate_bricks')
            elif k=='oak_leaves' and sky and noise<3:self.replace(q,leaf(True))

    def dormer(self,dx,dz):
        # Three exposed stair treads across and at least two rows deep.
        # The existing waterproof pitch remains underneath the little gable.
        options=[]
        for (x,y,z),(k,p) in self.old.items():
            if not k.endswith('_stairs') or y<4 or p.get('facing')!=DIR[-dx,-dz] or p.get('half')=='top':continue
            if self.top[x,z]!=y or abs(x)<2 and dx or (self.h-y)<2:continue
            def site(t,s):return x+dz*t-dx*s,z-dx*t-dz*s
            if not all(self.top[site(t,s)]==y+s and self.at(site(t,s)[0],y+s,site(t,s)[1]).endswith('_stairs')
                       for s in (0,1) for t in (-1,0,1)):continue
            if not all(self.top[site(t,-1)]==y-1 for t in (-1,0,1)):continue
            if any(self.top[site(t,2)]<y+1 for t in (-1,0,1)):continue
            centre=abs(z-self.depth*(.4 if dx>0 else .6)) if dx else abs(x)
            options.append((centre+abs(y-self.h*.69),x,y,z,k))
        for _,x,y,z,k in sorted(options):
            m={}
            def put(t,dy,s,q):m[x+dz*t-dx*s,y+dy,z-dx*t-dz*s]=q
            cap='dark_oak' if k.startswith(('brick','spruce','oak','acacia')) else 'deepslate_tile'
            for t in (-1,1):
                put(t,1,0,block('stripped_spruce_log',axis='y'))
                for s in range(2):
                    put(t,2,s,block(cap+'_stairs',facing=DIR[-dz*t,dx*t]))
            put(0,1,0,block('light_blue_stained_glass'))
            put(0,2,0,block('smooth_sandstone' if not self.port else 'red_terracotta'))
            for s in (0,1):put(0,3,s,block(cap+'_slab'))
            put(0,2,1,block(cap+'_planks' if cap=='dark_oak' else 'deepslate_tiles'))
            put(0,1,-1,block(self.timber+'_slab'))
            if self.group('dormer',m):return True
        return False

    def gable(self):
        # Paired attic shutters around a window on an otherwise blind gable.
        for side in (-1,1):
            levels=range(self.h-1,3,-1)
            for y in levels:
                found=False
                for x in (0,-1,1,-2,2):
                    zs=range(-1,3) if side<0 else range(self.depth,self.depth-5,-1)
                    for z in zs:
                        if not all(wall(self.at(x+t,y,z)) for t in range(-1,2)):continue
                        if not wall(self.at(x,y+1,z)) or not wall(self.at(x,y-1,z)):continue
                        if any('glass' in self.at(x+t,y+j,z) for j in (-1,0,1) for t in range(-2,3)):continue
                        if any(self.at(x,y,j)!='air' for j in range(z+side,-4 if side<0 else self.depth+2,side)):continue
                        if self.at(x,y,z-side) not in ('air','spruce_planks','dark_oak_planks'):continue
                        m={(x+t,y,z+side):shutter('warped' if self.port else self.timber,DIR[0,side]) for t in (-1,1)}
                        m[x,y-1,z+side]=block(self.timber+'_slab',type='top')
                        if self.group('loft window',m):
                            self.replace((x,y,z),block('light_blue_stained_glass'))
                            self.replace((x,y+1,z),block('stripped_dark_oak_log',axis='x'))
                            found=True
                            break
                    if found:break
                if found:break

    def windows(self):
        # Look at the whole envelope. Keep pairs together and leave a reveal.
        occupied=set()
        for dx,dz in DIR:
            sets=defaultdict(list)
            for (x,y,z),(k,p) in self.old.items():
                if 'glass_pane' not in k or y<4 or y>self.h-1:continue
                if not wall(self.at(x,y-1,z)) or (x,y,z) in occupied:continue
                if any(self.at(x+dx*j,y,z+dz*j)!='air' for j in range(1,5)):continue
                if dx and x*dx<2 or dz and (z-self.depth*.45)*dz<1:continue
                if not all(self.at(x+i*dz,y,z-i*dx)!='air' for i in (-1,1)):continue
                sets[y,x*dx+z*dz].append(x*dz-z*dx)
            for (y,r),cols in sorted(sets.items()):
                for t in sorted(cols):
                    if t-1 in cols:continue
                    end=t
                    while end+1 in cols:end+=1
                    if end-t>2:continue
                    def pos(i,h):return (dx*(r+1)+dz*i,h,dz*(r+1)-dx*i)
                    if self.civic:
                        sill='smooth_sandstone'
                    else:sill='spruce' if self.timber=='dark_oak' else 'dark_oak'
                    m={pos(i,y-1):block(sill+'_slab',type='top') for i in range(t,end+1)}
                    if not self.group('window ledge',m):continue
                    occupied.update((a-dx,y,c-dz) for a,b,c in m)
                    if not self.civic and (t+r+self.seed)%3!=0:
                        i=t if (r+y)%2 else end
                        self.group('planter',{pos(i,y):block(LIGHT[(i+r+self.seed)%4])})
                    for i in (t-1,end+1):
                        a,_,c=pos(i,y)
                        if not wall(self.at(a-dx,y,c-dz)):continue
                        if self.civic:
                            self.group('window trim',{pos(i,y):block('stone_brick_stairs',facing=DIR[-dx,-dz],half='top')})
                        elif not self.desert:
                            panel='warped' if self.port or self.seed%5==1 else ('mangrove' if self.seed%5==2 else self.timber)
                            self.group('shutter',{pos(i,y):shutter(panel,DIR[dx,dz])})

    def portal(self):
        if self.at(0,3,0)=='air' or self.at(0,1,0)=='water':return
        striped=self.role in SHOPS or (self.desert or self.savanna) and not self.civic
        wide=2 if self.w>3 and striped else 1
        for radius in range(wide,0,-1):
            if not all(wall(self.at(s*radius,3,0)) or wall(self.at(s*radius,4,0)) for s in (-1,1)):continue
            m={}
            for x in range(-radius,radius+1):
                if striped:
                    cloth=self.fabric if (x+radius)%2==0 else 'white'
                    m[x,4,-1]=block(cloth+'_wool')
                    m[x,4,-2]=block(cloth+'_wool')
                    m[x,3,-2]=block(self.timber+'_trapdoor',half='top',open='false',facing='north')
                else:
                    m[x,3,-1]=block(self.timber+'_stairs',facing='south')
                    if not self.civic:m[x,4,-1]=block(self.timber+'_slab')
            if striped:
                for s in (-1,1):m[s*radius,3,-1]=block(self.timber+'_stairs',facing='south',half='top')
            if self.group('awning' if striped else 'porch',m):return
        for y in (3,4):
            if not wall(self.at(0,y,0)):continue
            if self.group('lintel',{(x,y,-1):block(self.timber+'_slab',type='top') for x in (-1,0,1)}):break

    def stack(self):
        for (x,y,z),(k,p) in self.old.items():
            if self.top[x,z]!=y or y<5 or k not in ('brick_wall','stone_brick_wall','cobblestone_wall','bricks','stone_bricks'):continue
            if not all(self.at(x,y-i,z) in MASONRY|{'bricks','brick_wall','stone_brick_wall','cobblestone_wall'} for i in (1,2)):continue
            if any(self.top[x+dx,z+dz]>=y for dx,dz in DIR):continue
            if self.group('chimney cap',{(x,y+1,z):block('polished_andesite_slab')}):continue

    def bays(self):
        # Break long blank returns into framed, recessed bays. Only cut an
        # opening through a single solid course, well above the road.
        for dx in (1,-1):
            last=-6
            for z in range(2,self.depth-2):
                if z-last<4:continue
                for y in range(4,min(14,self.h-1)):
                    x=next((dx*u for u in range(self.w+1,1,-1) if self.at(dx*u,y,z)!='air'),None)
                    if x is None:continue
                    if not all(wall(self.at(x,y+i,z+t)) for t in (-1,0,1) for i in (-1,0,1)):continue
                    if self.at(x-dx,y,z)!='air' or self.at(x-dx,y-1,z)!='air':continue
                    if any('glass' in self.at(x,y+i,z+t) for t in (-2,2) for i in (-1,0,1)):continue
                    m={(x+dx,y-1,z):block(self.timber+'_slab',type='top'),
                       (x+dx,y+1,z):block(self.timber+'_stairs',facing=DIR[-dx,0],half='top')}
                    for side in (-1,1):
                        m[x+dx,y,z+side]=shutter('warped' if self.port else self.timber,DIR[dx,0])
                    if self.group('side bay',m):
                        self.replace((x,y,z),block('light_blue_stained_glass'))
                        for j in (-1,1):self.replace((x,y,z+j),block('stripped_spruce_log',axis='y'))
                        last=z
                        break

    def eaves(self):
        # Outward-facing ends of the floor joists on tall timber walls.
        for dx in (-1,1):
            for z in range(1,self.depth-1,4):
                for y in range(4,min(self.h,16),4):
                    for u in range(self.w+1,1,-1):
                        x=u*dx
                        k=self.at(x,y,z)
                        if k=='air':continue
                        if wall(k) and wall(self.at(x,y-1,z)) and wall(self.at(x,y,z+1)) and wall(self.at(x,y,z-1)):
                            self.group('bracket',{(x+dx,y,z):block('stripped_dark_oak_log',axis='x'),
                                                  (x+dx,y-1,z):block('spruce_stairs',facing=DIR[-dx,0],half='top')})
                        break

    def oasis(self):
        # Projecting rafters cast a thin shadow over small desert windows.
        for x in range(-self.w,self.w+1):
            for z in range(-1,3):
                if self.at(x,3,z)=='air':continue
                if x%2==0 and wall(self.at(x,3,z)):
                    self.group('rafter',{(x,3,z-1):block('stripped_acacia_log',axis='z')})
                break
        for sign in (-1,1):
            candidates=[(y,x,z) for (x,y,z),(k,p) in self.old.items() if sign*x>=1 and y>=3
                        and z<=3 and self.top[x,z]==y and wall(k)]
            if candidates:
                y,x,z=max(candidates)
                self.group('parapet',{(x,y+1,z):block('chiseled_red_sandstone'),(x,y+2,z):block('smooth_sandstone_slab')})

    def pennant(self,x,y,z,colour,along=False):
        dx,dz=(0,1) if along else (1 if x<=0 else -1,0)
        m={(x,y+j,z):block('dark_oak_fence') for j in range(1,4)}
        for j in (1,2):
            m[x+j*dx,y+3,z+j*dz]=block(colour+'_wool')
            m[x+j*dx,y+2,z+j*dz]=block('white_wool' if j==1 else colour+'_wool')
        return self.group('pennant',m)

    def palace(self):
        # Place vertical ribs on narrow stone piers; keep the door axis open.
        for dx,dz in DIR:
            stripes=defaultdict(list)
            for (x,y,z),(k,_) in self.old.items():
                if y<3 or k not in MASONRY|{'calcite','smooth_sandstone'}:continue
                a=x*dz-z*dx
                if dx and x*dx<self.w*.45 or dz and (z-self.depth*.45)*dz<self.depth*.24:continue
                if abs(a)%4!=2:continue
                if self.at(x+dx,y,z+dz)!='air' or self.at(x+2*dx,y,z+2*dz)!='air':continue
                stripes[x,z].append(y)
            for (x,z),ys in stripes.items():
                for h in sorted(ys):
                    if h-1 in ys or not all(h+i in ys for i in range(4)):continue
                    X,Z=x+dx,z+dz
                    if self.fort and (abs(X)>self.w or Z<0 or Z>=self.depth):continue
                    q='polished_andesite' if self.fort else 'smooth_sandstone'
                    m={(X,h,Z):block('stone_brick_stairs',facing=DIR[-dx,-dz],half='top'),
                       (X,h+1,Z):block(q),(X,h+2,Z):block('chiseled_stone_bricks'),
                       (X,h+3,Z):block('stone_brick_stairs',facing=DIR[-dx,-dz])}
                    self.group('carved pier',m)
        if self.fort:
            # Consistent dark stringcourses and pale parapets. Never extend
            # sideways beyond a modular joint or fill the wall walk.
            for (x,y,z),(k,p) in self.old.items():
                if k not in MASONRY or y<2:continue
                if not any(self.at(x+i,y,z+j)=='air' for i,j in DIR):continue
                if y in (3,7,13,19):self.replace((x,y,z),'polished_andesite' if y!=3 else 'tuff_bricks')
                if y in (4,8) and k=='polished_andesite':self.replace((x,y,z),'chiseled_stone_bricks')
            if self.role==36:
                for x in (-4,-2,0,2,4):
                    if self.at(x,9,0).endswith('_slab') and self.at(x,8,0) in MASONRY:
                        self.replace((x,8,0),'chiseled_stone_bricks')
                        self.replace((x,9,0),block('deepslate_brick_slab'))
                for x in (-3,3):
                    if self.at(x,4,0) in MASONRY:
                        self.group('guard relief',{(x,4,-1):block('chiseled_stone_bricks'),(x,3,-1):block('polished_andesite'),
                              (x,5,-1):block('stone_brick_stairs',facing='south')})
            elif self.role in (37,38):
                for x in (-self.w+1,self.w-1):
                    for y in range(9,4,-1):
                        if not all(self.at(x,t,0) in MASONRY for t in range(y-2,y+1)):continue
                        if self.group('standard',{(x,y,-1):block('stripped_dark_oak_log',axis='x'),
                                (x,y-1,-1):block('red_wool'),(x,y-2,-1):block('yellow_wool'),
                                (x,y-3,-1):block('red_wool')}):break
            elif self.role==40:
                for x in range(-self.w+1,self.w,4):
                    for z in range(-1,4):
                        if all(self.at(x,y,z) in MASONRY for y in (4,5,6)):
                            self.group('castle sconce',{(x,6,z-1):block('stone_brick_stairs',half='top',facing='south'),
                                (x,5,z-1):block('chiseled_stone_bricks'),(x,4,z-1):block('lantern',hanging='true')})
                            break
        elif self.civic:
            if self.role in (23,24):
                # Alternating gold and lapis in the lower glazing, clear above.
                for (x,y,z),(k,p) in self.old.items():
                    if 'glass_pane' in k and k not in ('yellow_stained_glass_pane','blue_stained_glass_pane') and y>2:
                        if wall(self.at(x,y-1,z)):self.b[x,y,z]=('blue_stained_glass_pane' if (abs(x)+z)%2 else 'yellow_stained_glass_pane',p)
            for side in (1,-1):
                self.dormer(side,0)
            for x in range(-self.w,self.w+1):
                if abs(x)<2 or abs(x)%3!=0:continue
                for z in range(-2,3):
                    if self.at(x,4,z)=='air':continue
                    if wall(self.at(x,4,z)) and self.at(x,3,z-1)=='air':
                        self.group('lantern bracket',{(x,4,z-1):block('chiseled_stone_bricks'),
                                   (x,3,z-1):block('lantern',hanging='true')})
                    break

    def commons(self):
        if self.role==35:
            # Keep the one-column light footprint used by the road planner.
            self.replace((0,0,0),'chiseled_stone_bricks')
            self.replace((0,1,0),'deepslate_brick_wall')
            self.replace((0,2,0),'spruce_fence')
            self.replace((0,3,0),'dark_oak_fence')
            self.replace((0,4,0),'ochre_froglight')
            self.group('lamp hood',{(0,5,0):block('deepslate_tile_slab')})
        if self.role in (33,39):
            for (x,y,z),(k,_) in self.old.items():
                if k.endswith('_leaves') and y>=3 and (x*7+y+z*2)%7<2:self.replace((x,y,z),leaf(True))
                if k.endswith('_leaves') and y>=5 and y==self.top[x,z] and (x*3+z)%5==0:
                    self.group('tree crown',{(x,y+1,z):leaf()})
        if self.role==34:
            for x in (-1,1):
                for z in (5,7):
                    if self.at(x,5,z)=='chiseled_stone_bricks':
                        self.group('fountain finial',{(x,6,z):block('oxidized_cut_copper'),(x,7,z):block('stone_brick_slab')})
        if self.role==7:
            for x in (-2,2):self.pennant(x,6,7,'red' if x<0 else 'green',True)
        if self.role==5:
            # Reinforce the mill hub with four dark iron-coloured bearings.
            for dx,dy in DIR:
                if self.at(dx,15+dy,-2).endswith('_log'):
                    self.group('mill hub',{(dx,15+dy,-3):block('polished_deepslate')})
            for (x,y,z),(k,_) in self.old.items():
                if z<0 and k=='white_wool' and (abs(x)>=7 or y>=23 or y<=8):self.replace((x,y,z),'red_wool')
            self.windows()
        if self.role==8:
            # Mark each landing from the water. Stay within the existing deck
            # width; keep ladders, open water and seabed supports unchanged.
            if self.id.endswith(('trade_quay','fishing_jetty')):
                big=self.id.endswith('trade_quay')
                x,z=(6,11) if big else (4,10)
                for i in (1,2):self.replace((x,self.h,z+i),'blue_wool' if big else 'red_wool')
                self.group('masthead',{(x,self.h+1,z):block('cut_copper'),(x,self.h+2,z):block('lantern',hanging='false')})
                for pos,(k,p) in self.old.items():
                    if k=='white_wool' and pos[1]==3:self.replace(pos,'blue_wool' if big else 'red_wool')
            else:
                x,y,z={'fishing_pier':(-2,5,5),'landing':(2,5,4),'trade_wharf':(1,7,11)}[self.id.split('port_')[1]]
                assert self.at(x,y,z)!='air'
                self.pennant(x,y,z,'blue' if self.w>2 else 'red',True)

    def guild(self):
        # A small swinging emblem hanging perpendicular to a shopfront.
        # It is legible along the street, leaving the view of the door open.
        motifs={14:'yellow_wool',15:'red_wool',16:'polished_deepslate',17:'hay_block',
                18:'stripped_oak_log',19:'orange_terracotta',20:'light_blue_wool',
                21:'stripped_spruce_log',26:'green_wool',27:'green_terracotta',22:'hay_block'}
        if self.role not in motifs:return
        side=1 if self.seed%2==0 else -1
        for sign in (side,-side):
            for u in range(2,self.w+1):
                x=u*sign
                for y in (5,6,4):
                    for z in (-1,0):
                        if not wall(self.at(x,y,z)):continue
                        if any(self.at(x,y-1,j)!='air' for j in range(-3,z)):continue
                        m={(x,y,-1):block('stripped_dark_oak_log',axis='z'),
                           (x,y,-2):block('stripped_dark_oak_log',axis='z'),
                           (x,y,-3):block(self.timber+'_slab',type='top'),
                           (x,y-1,-2):block(motifs[self.role])}
                        if z==-1:del m[x,y,-1]
                        if y>4:m[x,y-2,-2]=block('dark_oak_slab',type='top')
                        if self.group('trade sign',m):return

    def garden(self):
        # Hand-shaped clusters climb one corner only. Every stem begins
        # on a blank facade and avoids the glazing and the entrance.
        for side in (-1,1) if self.seed%2 else (1,-1):
            for u in range(self.w,1,-1):
                x=u*side
                for z in range(-1,3):
                    if not all(wall(self.at(x,j,z)) for j in (3,4)):continue
                    if any(self.at(x,j,k)!='air' for j in (3,4) for k in range(-3,z)):continue
                    if 'glass' in self.at(x,2,z):continue
                    m={(x,3,z-1):leaf(True),(x,4,z-1):leaf()}
                    for i,j in ((-side,4),(0,5),(-side,5),(-2*side,5),(side,3)):
                        if wall(self.at(x+i,j,z)) and self.empty((x+i,j,z-1)):
                            m[x+i,j,z-1]=leaf(j==5 and i==-side)
                    if len(m)>=3 and self.group('climbing roses',m):return

    def street_light(self):
        # Anchor to a full porch beam rather than the top of a stair.
        for sign in (-1,1):
            for u in range(1,self.w+1):
                x=u*sign
                for z in (-1,0,1):
                    if not wall(self.at(x,4,z)):continue
                    if any(self.at(x,3,j)!='air' or self.at(x,4,j)!='air' for j in range(-3,z)):continue
                    if 'glass' in self.at(x,3,z) or self.at(x,2,z).endswith('_door'):continue
                    m={(x,4,z-1):block('stripped_spruce_log',axis='z'),(x,3,z-1):block('lantern',hanging='true')}
                    if self.group('porch lantern',m):return

    def early_roof(self):
        # Shape the ends of short roof ridges into raised, projecting caps.
        # The two low-pitched stables instead have a small open hay vent.
        if self.role==22:
            x,y,z=max(((x,y,z) for (x,y,z),(k,p) in self.old.items() if k.endswith('_fence')),
                      key=lambda q:(q[1],-abs(q[0])))
            if y>=self.h-1:
                m={(x+i,y+1,z):block('dark_oak_fence') for i in (-1,1)}
                for i in (-1,0,1):
                    for t in (-1,0,1):
                        m[x+i,y+2,z+t]=block('dark_oak_slab') if t==0 else block('spruce_stairs',facing='north' if t==1 else 'south')
                for i in (-1,1):
                    if self.at(x+i,y,z)=='air':m[x+i,y,z]=block('stripped_spruce_log',axis='x')
                self.group('hay vent',m)
            return
        if self.desert:
            # Wrap an existing projecting shade with a second stripe.
            for x in range(-self.w,self.w+1):
                for y in range(4,self.h+1):
                    if self.at(x,y,-1)=='green_wool_slab':
                        self.group('shade fringe',{(x,y,-2):block('jungle_slab')})
            return
        if self.savanna:
            for x in range(-self.w,self.w+1):
                for z in range(-1,self.depth):
                    y=self.top[x,z]
                    k=self.at(x,y,z)
                    if y>=self.h-2 and k in ('granite_wall','acacia_fence','acacia_planks'):
                        self.group('rafter cap',{(x,y+1,z):block('dark_oak_slab')})
        if self.h<6:return
        for sign in (-1,1):
            for x in [0,-1,1,-2,2]:
                zs=range(-2,3) if sign<0 else range(self.depth,self.depth-4,-1)
                done=False
                for z in zs:
                    y=self.top[x,z]
                    if y<self.h-1 or not self.at(x,y,z).endswith(('_slab','_stairs','_planks','_wall')):continue
                    if self.top[x,z+sign]>=y or self.top[x,z-sign]<y-1:continue
                    cap='dark_oak' if not self.savanna else 'acacia'
                    m={(x,y+1,z):block(cap+'_slab'),(x,y,z+sign):block(cap+'_stairs',facing=DIR[0,-sign],half='top')}
                    if self.group('ridge cap',m):done=True;break
                if done:break

    def special(self):
        if self.id=='mint_desert_temple_1':
            for x in (-2,3):
                self.group('gate finial',{(x,7,-1):block('cut_red_sandstone'),
                       (x,8,-1):block('sandstone_wall'),(x,9,-1):block('smooth_sandstone_slab')})
            self.group('porch screen',{(i,6,-1):block('jungle_slab') for i in range(-1,3)})
        if self.id=='mint_desert_library_1':
            for x in (-2,2):
                self.group('carved entry',{(x,4,-1):block('chiseled_red_sandstone'),
                              (x,5,-1):block('smooth_sandstone_slab')})
        if self.id=='v07_arcaded_market_and_guildhall':
            for x in (-6,6):
                self.pennant(x,16,7,'red' if x<0 else 'blue',True)
        if self.id=='coastal_fishery_with_net_shed':
            # Working sailcloth hung from a spar on the annex.
            m={(-5,5,-2):block('spruce_fence'),(-5,6,-2):block('stripped_spruce_log',axis='z'),
               (-5,6,-1):block('stripped_spruce_log',axis='z')}
            for x in range(-4,-1):
                m[x,6,-2]=block('stripped_dark_oak_log',axis='x')
                m[x,5,-2]=block('white_wool' if x%2 else 'blue_wool')
            self.group('net shed',m)
        if self.id=='v07_10_bastion':
            for x in (-2,2):
                self.group('lookout lantern',{(x,13,-1):block('stripped_dark_oak_log',axis='z'),
                                               (x,12,-1):block('lantern',hanging='true')})
        if self.id in ('v07_09_street_wall','v07_10_rampart'):
            for x in (-2,2):
                if self.at(x,4,0) in MASONRY:
                    self.group('corbel',{(x,4,-1):block('chiseled_stone_bricks'),
                        (x,3,-1):block('stone_brick_stairs',facing='south',half='top')})
        if self.role==8 and self.id.endswith(('trade_quay','fishing_jetty')):
            big=self.id.endswith('trade_quay')
            x,z=(6,11) if big else (4,10)
            # Stepped tips on the yardarm and a pair of fluttering streamers.
            for sign in (-1,1):
                tip=z+sign*(4 if big else 2)
                if self.at(x,self.h-2,tip).endswith('_log'):
                    self.group('yardarm',{(x,self.h-1,tip):block('spruce_slab'),
                                          (x,self.h-2,tip+sign):block('spruce_slab',type='top'),
                                          (x,self.h-3,tip+sign):block('red_wool' if big else 'blue_wool')})

    def finish(self):
        self.skins()
        if self.role in (5,7,8,33,34,35,39):
            self.commons()
        elif self.fort:
            self.palace()
        else:
            if self.civic and not self.desert:self.palace()
            else:
                if not self.desert:
                    if not self.dormer(1,0):self.dormer(0,-1)
                    if self.depth>=12:self.dormer(-1,0)
                self.portal()
                if self.desert:self.oasis()
                if not self.desert and not self.savanna:self.gable()
                self.bays()
            self.windows()
            if not self.civic:
                self.eaves()
                self.stack()
        self.special()
        if self.role in SHOPS|{22}:self.guild()
        if self.id.startswith('mint_'):self.early_roof()
        if self.role in SHOPS|{10,13,22,29,24,23} and not self.fort:
            if not self.desert and not self.savanna and not self.civic and self.role!=16:
                self.garden()
            if not self.civic and (self.seed%2 or self.h<=12):self.street_light()
        assert self.walk <= walk({p:v[0] for p,v in self.b.items()}),self.id
        assert self.b!=self.old,self.id
        assert all(self.b.get(p)==v for p,v in self.old.items() if p in self.door or v[0].endswith(('_door','_bed'))),self.id
        # Every added component must touch the old shell or an earlier addition.
        todo={p for p in self.b if self.old.get(p,EMPTY)[0]=='air' and self.at(*p)!='air'}
        fresh=len(todo)
        while todo:
            before=len(todo)
            for x,y,z in list(todo):
                if any(q not in todo and self.at(*q) not in ('air','structure_void') for q in (
                    (x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1))):
                    todo.remove((x,y,z))
            assert len(todo)<before,(self.id,todo)
        assert fresh>0,self.id
        d=self.d
        pal=d['palette']
        indices={json.dumps(q,sort_keys=True):i for i,q in enumerate(pal)}
        out=[]
        for (x,y,z),(k,p) in self.b.items():
            state={'Name':'minecraft:'+k}
            if p:state['Properties']=p
            sig=json.dumps(state,sort_keys=True)
            if sig not in indices:
                indices[sig]=len(pal)
                pal.append(state)
            out.extend((x,y,z,indices[sig]))
        d['blocks']=out
        d['height']=max(self.h,max(y for x,y,z in self.b))
        return fresh,sum(self.b[p]!=v for p,v in self.old.items())

def run():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('base',type=Path,help='Unmodified 0.11 JAR or blueprints folder')
    cli.add_argument('--out',type=Path,default=DEST)
    args=cli.parse_args()
    base=args.base
    if base.is_file():
        jar=zipfile.ZipFile(base)
        def read(name):return json.loads(jar.read(PREFIX+name))
    else:
        def read(name):return json.loads((base/name).read_text())
    names=read('index.json')
    assert len(names)==148 and names==json.loads((DEST/'index.json').read_text())
    pending={}
    for n in names:
        d=read(n)
        assert 'finish' not in d, 'Use the unmodified 0.11 base'
        s=Finish(d)
        added,material=s.finish()
        print(d['id'],added,material,dict(s.patterns))
        d['finish']='0.12'
        pending[n]=json.dumps(d,separators=(',',':'),ensure_ascii=False)+'\n'
    args.out.mkdir(exist_ok=True,parents=True)
    for n,data in pending.items():(args.out/n).write_text(data)
if __name__=='__main__':run()
