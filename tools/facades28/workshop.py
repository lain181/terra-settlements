"""Street houses 28. Original voxel construction in local lot coordinates.
The 22 catalogue is read only for the lot contract (id, use, plan, beds, spawn).
Positive z runs away from the street. Every façade is authored before siting.
"""
from pathlib import Path
import json
from dataclasses import dataclass

ROOT=Path(__file__).resolve().parents[2]
A=ROOT/'src/main/resources/assets/terra_settlements/blueprints'
DIR={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
SIDES=(-1,1)
@dataclass(frozen=True)
class Kit:
    wood:str
    joinery:str
    shutters:str
    foot:str
    dress:str
    stone:str
    plaster:str
    roofs:str
    textiles:str
    plants:str

KITS={
 'guild':Kit('dark_oak','spruce','spruce','stone_bricks','polished_andesite','stone_brick',
  'white_terracotta calcite white_terracotta yellow_terracotta calcite',
  'brick deepslate_tile brick brick dark_oak','red blue green red',
  'poppy fern cornflower oxeye_daisy'),
 'crest':Kit('spruce','dark_oak','oak','cobblestone','stone_bricks','cobblestone',
  'stripped_oak_wood white_terracotta spruce_planks calcite',
  'spruce deepslate_tile dark_oak spruce','red red green blue',
  'fern poppy white_tulip spruce_sapling'),
 'pine':Kit('dark_oak','spruce','spruce','tuff_bricks','polished_tuff','tuff_brick',
  'stripped_spruce_wood spruce_planks stripped_oak_wood white_terracotta',
  'deepslate_tile dark_prismarine spruce deepslate_brick','green cyan red',
  'fern spruce_sapling lily_of_the_valley'),
 'quay':Kit('dark_oak','spruce','warped','stone_bricks','smooth_quartz','smooth_quartz',
  'bricks white_terracotta bricks red_terracotta polished_granite',
  'deepslate_tile deepslate_brick brick deepslate_tile','blue cyan red blue',
  'pink_tulip white_tulip cornflower'),
 'sun':Kit('acacia','jungle','acacia','cut_sandstone','smooth_sandstone','smooth_sandstone',
  'smooth_sandstone white_terracotta cut_sandstone',
  'red_sandstone','cyan orange red',
  'cactus dead_bush acacia_sapling'),
 'lagoon':Kit('mangrove','jungle','jungle','mud_bricks','smooth_sandstone','mud_brick',
  'white_terracotta yellow_terracotta stripped_jungle_log white_terracotta',
  'dark_prismarine jungle brick dark_prismarine','orange cyan blue',
  'bamboo flowering_azalea_bush blue_orchid jungle_sapling')
}
# Each address has its own massing brief. A letter describes an inhabited upper
# front (oriel, loggia, paired windows, gallery, or triplet), not a paint scheme.
#           home baker merc inn forge loom herb craft kiln home merc fish cottage ...
FRONT='opogplbpttobptgpoplbtptllobt'
CROSS={4,7,9,13,17,21,24,26}
JETTY={1,2,5,6,9,11,13,15,16,18,19,21,22,25,26}
STATION={13:'bookshelf',14:'cartography_table',15:'smoker',16:'blast_furnace',17:'smoker',
        18:'crafting_table',19:'furnace',20:'barrel',26:'loom',27:'brewing_stand',29:'composter'}
DECOR={13:'potted_fern',14:'bookshelf',15:'candle',16:'anvil',17:'hay_block',18:'flower_pot',
       19:'decorated_pot',20:'potted_blue_orchid',26:'wool',27:'potted_flowering_azalea_bush',29:'potted_poppy'}
ROOF_BLOCK={'brick':'bricks','deepslate_tile':'deepslate_tiles','deepslate_brick':'deepslate_bricks',
            'dark_oak':'dark_oak_planks','jungle':'jungle_planks','spruce':'spruce_planks',
            'dark_prismarine':'dark_prismarine','waxed_oxidized_cut_copper':'waxed_oxidized_cut_copper'}
def choose(values,i):
    a=values.split()
    return a[i%len(a)]

class House:
    def __init__(self, base):
        self.base=base
        _,self.region,num=base['id'].replace('_row_','_').split('_')
        self.row='_row_' in base['id']
        i=self.i=int(num)
        self.job=base['roles'][0]
        self.a=base['w']//2
        self.d=base['d']
        self.H=12 if i in (2,3,9,10,16,18,22,24) else 8
        self.V={}
        k=self.k=KITS[self.region]
        self.port=self.region=='quay'
        self.dry=self.region=='sun'
        self.alp=self.region=='crest'
        self.lagoon=self.region=='lagoon'
        self.pine=self.region=='pine'
        self.mason=self.port or self.dry
        self.form=FRONT[i]
        if self.alp and i%3!=1:self.form='g' if i%2 else 'b'
        if self.lagoon and i%4!=3:self.form='l' if i%3 else 'g'
        if self.port:self.form='p' if i%3 else 't'
        self.f=-int(not self.mason and (i in JETTY or self.alp))
        self.wood=k.wood
        self.beam=k.wood+'_log'
        self.j=k.joinery
        self.panel=k.joinery+'_planks'
        self.wall=choose(k.plaster,i+i//3)
        self.roof=choose(k.roofs,i+i//4)
        if self.alp and i in (0,2,5,6,7,9,13,16,19,23,26):
            self.roof='deepslate_tile' if i%2 else 'deepslate_brick'
        if self.region=='guild' and i in (0,5,16,19,21):self.roof='deepslate_tile'
        if self.region=='guild' and i in (6,13,17,25):self.roof='dark_oak'
        self.color=choose(k.textiles,i+i//2)
        self.glass='light_gray_stained_glass_pane' if self.pine or self.port else 'glass_pane'
        self.cross=i in CROSS and not self.port and not self.dry
        self.xs=range(-self.a,self.a+1)
    def p(self,x,y,z,b,**props):
        self.V[x,y,z]=(b,tuple(sorted((k,str(v).lower()) for k,v in props.items())))
    def name(self,x,y,z):
        return self.V.get((x,y,z),('air',()))[0]
    def stair(self,x,y,z,mat,face,up=False):
        self.p(x,y,z,mat+'_stairs',facing=face,half='top' if up else 'bottom')
    def slab(self,x,y,z,mat,up=False):
        self.p(x,y,z,mat+'_slab',type='top' if up else 'bottom')
    def door(self,x,y,z,face='north'):
        for h,part in enumerate(('lower','upper')):
            self.p(x,y+h,z,self.j+'_door',facing=face,hinge='right' if self.i%2 else 'left',half=part)
    def shutter(self,x,y,z,face,wood=None):
        self.p(x,y,z,(wood or self.k.shutters)+'_trapdoor',facing=face,open=True,half='bottom')
    def pot(self,x,y,z):
        self.p(x,y,z,'potted_'+choose(self.k.plants,self.i+x+z))
    def foliage(self,x,y,z):
        self.p(x,y,z,'flowering_azalea_leaves' if (x+self.i)%3==0 else 'azalea_leaves',persistent=True)
    def lamp(self,x,y,z):
        self.p(x,y,z,'lantern',hanging=True)
    def rail(self,x,y,z):
        self.p(x,y,z,self.j+'_fence')
    def floor(self):
        a,d,k=self.a,self.d,self.k
        for y in range(0,self.H+1,4):
            f=self.f if y else 0
            for x in self.xs:
                for z in range(f,d):
                    end=z in (f,d-1)
                    if abs(x)==a or end:
                        if not y:self.p(x,y,z,k.foot)
                        elif self.mason:self.p(x,y,z,k.dress if self.port else 'cut_sandstone')
                        else:self.p(x,y,z,self.beam,axis='x' if end else 'z')
                    else:
                        edge=abs(x)==a-1 or z in (f+1,d-2)
                        self.p(x,y,z,('smooth_sandstone' if self.dry else 'oak_planks') if not edge else self.panel)
    def sides(self):
        a,d,i,k=self.a,self.d,self.i,self.k
        for h in range(0,self.H,4):
            f=self.f if h else 0
            for s in SIDES:
                x=s*a
                # A continuous party wall with articulated blind panels. A
                # detached end has actual glazing, eaves and supported planters.
                piers=[f, (f+d)//2, d-1]
                for z in range(f+1,d-1):
                    for dy in (1,2,3):
                        b=self.wall if h else k.foot
                        if self.port and not h:b='bricks'
                        if z in piers:b=k.dress if self.mason else self.beam
                        elif dy==3 and self.row and h and not self.mason:b=self.panel
                        elif self.row and h and dy==1 and (z==f+1 or z==d-2):
                            b=k.dress if self.mason else 'stripped_'+self.wood+'_log'
                        elif not h and (z*5+dy+i+s)%8==0:b=k.dress
                        self.p(x,h+dy,z,b)
                if self.row:continue
                for l,r in zip(piers,piers[1:]):
                    z=(l+r)//2
                    if h==0 and s==-1 and z<=3:continue
                    for y in (h+1,h+2):self.p(x,y,z,self.glass)
                    self.slab(x+s,h+3,z,self.j,True)
                    if h:
                        self.stair(x+s,h,z,self.j,'west' if s>0 else 'east',True)
                        if (i+s+h//4+z)%3==0:self.pot(x+s,h+1,z)
                        if r-l>=4:
                            for dy in (1,2):self.shutter(x+s,h+dy,z+1,'east' if s>0 else 'west')
                if h and not self.mason:
                    self.stair(x+s,h-1,piers[1],self.wood,'west' if s>0 else 'east',True)
    def rear(self):
        a,d,k=self.a,self.d,self.k
        for h in range(0,self.H,4):
            for x in self.xs:
                for dy in (1,2,3):
                    b=self.wall if h else k.foot
                    if abs(x)==a or (x==0 and not self.mason):
                        b=k.dress if self.mason else self.beam
                    if dy==3 and self.mason:b=k.dress
                    self.p(x,h+dy,d-1,b)
            for s in SIDES:
                x=s*max(1,a-2)
                for y in (h+1,h+2):self.p(x,y,d-1,self.glass)
                self.slab(x,h+3,d,self.j,True)
                if h:
                    self.stair(x,h,d,self.j,'north',True)
                    if s==1:self.pot(x,h+1,d)
                    if a>=3:
                        for y in (h+1,h+2):self.shutter(x+s,y,d,'south')
            if h:
                for s in SIDES:self.stair(a*s,h-1,d,self.wood,'north',True)
                if a>2:
                    self.p(0,h,d,self.beam,axis='z')
                    self.lamp(0,h-1,d)
    def shop(self):
        a,k,i,r=self.a,self.k,self.i,self.job
        hot=r in (15,16,17,19)
        awning=r in (14,15,17,20,26,27) or self.lagoon or self.dry
        # The door opens onto a clear central aisle. Lower plinths, counter and
        # displays are inside the parcel, even where the eave crosses a road.
        for x in self.xs:
            self.p(x,1,0,k.foot if abs(x)==a else k.dress)
            self.p(x,2,0,k.foot)
            if self.mason:self.p(x,3,0,k.dress)
            else:self.p(x,3,0,self.beam,axis='x')
            if abs(x)==a or (abs(x)==1 and a>=3):
                for h in (1,2,3):
                    b=self.beam if h>1 and not self.mason else k.dress if h==1 or self.dry else self.wall
                    self.p(x,h,0,b)
            elif x:
                self.p(x,2,0,'iron_bars' if r==16 else self.glass)
                if a>2 and (x<0 or r in (14,26,27)):self.p(x,1,0,self.glass)
        # At a recessed stall the outer counter lives in the wall and the
        # merchandise sits one block behind it. Nothing rests on the pavement.
        if a==2 or r in (16,18,19,29):
            self.p(1-a,1,0,'bricks' if hot else self.panel)
        if r in (13,29) and a>=3:
            for x in (-a+1,a-1):
                self.p(x,1,0,k.foot)
                if self.name(x,2,0)==k.foot:self.p(x,2,0,self.glass)
        self.door(0,1,0)
        self.p(0,3,0,k.dress if self.mason else 'stripped_'+self.wood+'_log',**({} if self.mason else {'axis':'x'}))
        # Stepped voussoirs around the entrance, end grain in the cantilever.
        for s in SIDES:
            self.stair(s,3,-1,k.stone if self.mason or hot else self.j,'west' if s<0 else 'east',True)
            if a>2:self.stair(a*s,3,-1,self.wood,'south',True)
        self.slab(0,3,-1,k.stone if self.mason else self.j,True)
        # A long hanging lantern over one pier, never across the centre of a door.
        lamp=a-1 if a>2 else 1
        self.p(lamp,4,-1,self.beam,axis='z')
        self.lamp(lamp,3,-1)
        if awning and a>=3:
            for x in range(-a,-1):
                self.p(x,3,-1,self.color+'_wool' if x%2==0 else 'white_wool')
                if x==-a:
                    self.p(x,3,-1,self.beam,axis='z')
                    if r==15:
                        # Keep the inn bell high and within a short bracket.
                        # Long flags at the very corner can hit a climbing road.
                        self.slab(x,3,-2,self.j,True)
                    elif r in (17,26):
                        self.p(x,3,-2,self.color+'_wool')
                        self.p(x,3,-3,self.color+'_wall_banner',facing='north')
                    else:self.p(x,3,-2,self.color+'_wall_banner',facing='north')
                else:self.slab(x,3,-2,self.j)
            if a>=4:
                for x in range(2,a+1):
                    self.slab(x,3,-1,self.wood,True)
                self.lamp(lamp,3,-1)
        elif a>2:
            for x in range(-a+1,-1):self.slab(x,3,-1,k.stone if hot else self.j,True)
            if r in (16,18,19):
                self.p(-a,4,-1,self.beam,axis='z')
                self.p(-a,3,-2,('black' if r==16 else self.color)+'_wall_banner',facing='north')
                self.p(-a,3,-1,self.beam,axis='z')
        if a==2 and r not in (13,29):
            self.p(-1,3,-1,self.color+'_wool')
            if r in (26,17,20):self.p(-1,3,-2,self.color+'_wall_banner',facing='north')
            else:self.slab(-1,3,-2,self.j,True)
        if r==15:
            self.p(1-a,4,-1,self.beam,axis='z')
            self.p(1-a,3,-1,'bell',facing='north',attachment='ceiling')
        # A working bench and a small shop display, visible at street height.
        sx=1-a
        self.p(sx,1,1,self.panel if not hot else k.foot)
        show=DECOR[r]
        if show=='wool':show=self.color+'_wool'
        if show=='candle':self.p(sx,2,1,show,candles=3,lit=True)
        else:self.p(sx,2,1,show)
        # A service opening has a solid plinth at the property line and a
        # work surface immediately behind it. The actual work station stays
        # reachable from the aisle. Recesses never claim the walking surface.
        if r not in (13,29) or i in (0,12,22,23):
            counter={14:'bookshelf',15:'barrel',16:'smithing_table',17:'barrel',
                     19:'bricks',20:'barrel',26:self.color+'_wool',
                     27:'bookshelf'}.get(r,self.panel)
            self.p(sx,1,0,counter,**({'facing':'north'} if counter=='barrel' else {}))
            if r==17:self.p(sx,2,0,'cake')
            elif r==16:self.p(sx,2,0,'anvil')
            elif r==19:self.p(sx,2,0,'decorated_pot')
            elif r==14:
                self.p(sx,2,0,'candle',candles=3,lit=True)
                self.p(sx,2,1,'bookshelf')
            elif r==15:
                self.p(sx,2,0,'lantern')
                self.p(sx,2,1,'barrel',facing='north')
            elif r==26:
                self.p(sx,2,0,'white_carpet')
                self.p(sx,2,1,'white_wool')
            elif r==20:self.p(sx,2,0,'potted_blue_orchid')
            elif r==18:self.p(sx,2,0,'stonecutter',facing='north')
            else:self.pot(sx,2,0)
            if r in (16,18,19,20,27,13,29):self.p(sx,2,1,self.glass)
            if r in (14,17,26) and a>=4:
                self.p(sx+1,1,0,self.panel)
                self.pot(sx+1,2,0)
        if a>=4:
            self.slab(sx+1,1,1,self.j,True)
            self.pot(sx+1,2,1)
    def upper(self,h):
        a,k,i,f=self.a,self.k,self.i,self.f
        form=self.form if h==4 else ('t' if self.form in ('o','g','p') else 'p')
        for x in self.xs:
            for dy in (1,2,3):
                if abs(x)==a or (x==0 and not self.mason):
                    b=k.dress if self.mason and dy!=2 else self.wall if self.mason else self.beam
                else:b=self.wall
                if dy==3 and self.port and abs(x)<a:b='bricks' if self.wall!='bricks' else k.dress
                self.p(x,h+dy,f,b)
        # Full and half loggias. The inner strip stays clear from the door
        # through to the rail. All corner posts carry a beam, including at a step.
        if form in ('g','l'):
            left=-a if form=='g' else max(-a,1-a)
            right=a if form=='g' else max(1,a-2)
            self.door(0,h+1,f)
            for x in range(left,right+1):
                self.p(x,h,f-1,self.panel)
                self.slab(x,h,f-2,self.j,True)
                if x in (left,right):
                    for dy in (1,2,3):self.rail(x,h+dy,f-1)
                    self.rail(x,h+1,f-2)
                    if self.name(x,h-1,f-1) in ('air',self.wood+'_stairs'):
                        self.stair(x,h-1,f-1,self.wood,'south',True)
                elif x and (x==left+1 or x==right-1) and not self.dry:
                    self.foliage(x,h+1,f-2)
                elif self.alp and x%2==0:self.shutter(x,h+1,f-2,'north',self.j)
                else:self.rail(x,h+1,f-2)
                self.p(x,h+4,f-1,self.beam,axis='x')
                self.slab(x,h+4,f-2,self.wood)
            for s in SIDES:
                x=s*max(1,a-2)
                for dy in (1,2):self.p(x,h+dy,f,self.glass)
            if a>2:
                self.p(0,h+4,f-1,self.beam,axis='z')
                self.lamp(0,h+3,f-1)
            if form=='l' and a>=3:
                for dy in (1,2):self.shutter(a,h+dy,f-1,'north')
            return
        if form=='o':
            # Real bay. Remove the old window line, project the glazing and
            # return the two ends into the wall. The player can enter the bay.
            centre=-1 if a>=3 and not i%2 else 0
            rad=2 if a>=4 else 1
            for x in range(centre-rad,centre+rad+1):
                self.p(x,h,f-1,self.beam,axis='x')
                for dy in (1,2):
                    if abs(x-centre)==rad:
                        self.p(x,h+dy,f-1,self.beam if not self.dry else k.dress)
                        self.p(x,h+dy,f,self.glass if x else self.beam)
                    else:
                        self.V.pop((x,h+dy,f),None)
                        self.p(x,h+dy,f-1,self.glass)
                self.p(x,h+3,f-1,self.panel)
                self.slab(x,h+3,f-2,self.j)
                if abs(x-centre)==rad and self.name(x,h-1,f-1) in ('air',self.wood+'_stairs'):
                    self.stair(x,h-1,f-1,self.wood,'south',True)
            self.slab(centre,h,f-2,self.j,True)
            self.pot(centre,h+1,f-2)
            for s in SIDES:
                x=s*(a-1)
                if abs(x-centre)<=rad:continue
                for dy in (1,2):
                    self.p(x,h+dy,f,self.glass)
                    self.shutter(s*a,h+dy,f-1,'north')
                self.slab(x,h,f-1,self.j,True)
            return
        # A triplet alternates with a mullioned pair. Slim homes have either
        # one broad light or a pair with a genuine timber pier between them.
        lights=[]
        if form=='t' and a<=3:
            lights=[-1,0,1]
        elif form=='t':
            lights=[-a+1,0,a-1]
        else:
            for s in SIDES:
                lights.extend([s*j for j in range(1,1+min(2,a-1))])
        for x in lights:
            for dy in (1,2):self.p(x,h+dy,f,self.glass)
            if form!='b':
                self.slab(x,h,f-1,k.stone if self.mason else self.j,True)
                if not self.port or i%2:
                    self.slab(x,h+3,f-1,k.stone if self.mason else self.j,False)
            if form=='t' and a>3:
                self.p(x,h+3,f,k.dress if self.mason else self.panel)
        for s in SIDES:
            edge=max(lights)*s+s
            if abs(edge)>a:continue
            if not self.port or i%4!=1:
                shutter='spruce' if self.port and i%3==0 else None
                for dy in (1,2):self.shutter(edge,h+dy,f-1,'north',shutter)
            if a>2 and not self.mason and h==4:
                self.stair(a*s,h+3,f-1,self.wood,'south',True)
        if form=='b':
            for x in range(1-a,a):
                self.slab(x,h,f-1,self.j,True)
                if abs(x)==a-1 and not self.dry:self.foliage(x,h+1,f-1)
                else:self.rail(x,h+1,f-1)
                if a>2:self.slab(x,h+3,f-1,self.j)
        elif not self.port or self.i%3:
            x=lights[-1] if i%2 else lights[0]
            self.pot(x,h+1,f-1)
            if len(lights)>3 and i%3==0 and not self.dry:
                self.foliage(-x,h+1,f-1)
        if 0 not in lights and a>=3 and h==4 and not self.port:
            self.p(0,h+3,f-1,self.beam,axis='z')
            self.lamp(0,h+2,f-1)
    def rooms(self):
        a,d,k,i,r=self.a,self.d,self.k,self.i,self.job
        x=1-a
        job=STATION[r]
        opts={'facing':'east'} if job in ('smoker','furnace','blast_furnace','loom') else {}
        self.p(x,1,2,job,**opts)
        self.p(x,1,3,'barrel',facing='east')
        # Furnish the work wall by trade. Never cover the lid of a chest.
        if r in (15,16,17,19):
            self.p(-a,2,2,'bricks')
            self.stair(x,2,2,'brick','west',True)
            self.p(x,3,2,'bricks')
            self.p(x,2,3,'flower_pot' if r==19 else 'potted_fern' if r==15 else 'iron_bars' if r==16 else 'hay_block')
        elif r in (14,13):
            self.p(x,2,2,'bookshelf')
            self.p(x,2,3,'candle',lit=True,candles=2)
        elif r==26:
            self.p(x,2,3,self.color+'_wool')
            self.p(x,3,3,'white_wool')
        elif r in (27,29):self.pot(x,2,3)
        if a>=3:
            self.p(x,1,4,{16:'smithing_table',19:'cauldron',17:'crafting_table',26:'loom',27:'cauldron',15:'smoker'}.get(r,'crafting_table'))
            self.p(x,1,5,'chest',facing='east')
            # Hearth seating against the far wall, outside the foot of the stairs.
            if d>=9 or a>=4:
                self.p(0,1,d-2,'barrel',facing='up')
                self.p(0,2,d-2,'candle',lit=True,candles=2)
                for s in SIDES:self.stair(s,1,d-2,self.j,'west' if s<0 else 'east')
            if a>=4:
                self.p(a-1,1,d-2,'bookshelf' if r in (13,14,26) else self.panel)
                self.pot(a-1,2,d-2)
        elif r in (18,29,17):
            self.slab(x,1,4,self.j,True)
            self.pot(x,2,4)
        # Keep the canonical sleeping positions and all bed heads. In the
        # narrowest three-storey house a flight runs on each side of the landing.
        for u,y,v,idx in zip(*[iter(self.base['blocks'])]*4):
            q=self.base['palette'][idx]
            if q['Name'].endswith('_bed'):
                self.p(u,y,v,q['Name'][10:],**q['Properties'])
        for h in range(0,self.H,4):
            self.lamp(0,h+3,4)
            if not h:continue
            if a>2:
                self.p(0,h+1,d-2,'bookshelf' if r in (13,14,26) else self.panel)
                self.p(0,h+2,d-2,'lantern')
                self.stair(1,h+1,d-2,self.j,'east')
                self.p(-1,h+1,d-2,'barrel',facing='up')
                if i%2:self.pot(-1,h+2,d-2)
                # Reserve the opposite side to the stairwell. In a third
                # storey the flight has reversed, so the furniture swaps too.
                if self.H==8 or h==8:
                    desk=(a-1)*(1 if h==8 else -1)
                    if r in (27,29):
                        self.p(desk,h+1,3,'bookshelf')
                        self.p(desk,h+2,3,'potted_fern')
                        self.slab(desk,h+1,4,self.j,True)
                        self.pot(desk,h+2,4)
                        self.p(desk,h+1,5,self.panel)
                        self.p(desk,h+2,5,'potted_cactus' if self.dry else 'potted_lily_of_the_valley')
                    elif r in (26,20,18):
                        self.p(desk,h+1,3,'barrel',facing='east' if desk<0 else 'west')
                        self.p(desk,h+2,3,self.color+'_wool' if r==26 else 'flower_pot')
                        self.p(desk,h+1,4,'crafting_table')
                        if r==26:self.p(desk,h+2,4,'white_carpet')
                    else:
                        self.p(desk,h+1,3,'bookshelf')
                        self.p(desk,h+2,3,'bookshelf' if r in (13,14,17) else 'flower_pot')
                        self.slab(desk,h+1,4,self.j,True)
                        self.p(desk,h+2,4,'candle',candles=2,lit=True)
                        self.stair(desk,h+1,5,self.j,'south')
                if a>=4:
                    self.p(1-a,h+1,1,'bookshelf')
                    self.pot(1-a,h+2,1)
            elif self.H==8:
                self.p(-1,h+1,d-2,'barrel',facing='up')
                self.pot(-1,h+2,d-2)
            # Cloth on the floor only where there is a solid floor clear of
            # steps, door sweeps, the spawn column and both ends of a bed.
            if a>=3:
                for z in range(2,5):
                    if self.name(1,h+1,z)=='air':self.p(1,h+1,z,self.color+'_carpet')
        for h in range(0,self.H-4,4):
            x=(a-1)*(1 if h==0 else -1)
            for z in range(2,6):
                y=h+z-1
                for yy in range(y+1,y+4):self.V.pop((x,yy,z),None)
                self.stair(x,y,z,self.j,'south')
            for z,base in ((1,h),(6,h+4)):
                for dy in (1,2):self.V.pop((x,base+dy,z),None)
    def terrace(self):
        # A usable flat roof. Landing and first two ladder blocks are inside
        # the upper room, against a solid rear pier. Shaded pergola at front.
        a,d,h=self.a,self.d,self.H
        for y in range(h-3,h+2):
            self.p(0,y,d-1,'cut_sandstone')
            self.p(0,y,d-2,'ladder',facing='north')
        for x in self.xs:
            self.slab(x,h,-1,'smooth_sandstone',True)
            for z in range(d):
                if abs(x)==a or z in (0,d-1):
                    self.p(x,h+1,z,'cut_sandstone' if (x+z+self.i)%3==0 else 'sandstone_wall')
        for x in (-a,a):
            for z in (0,d-1):
                self.p(x,h+1,z,'red_sandstone')
                self.slab(x,h+2,z,'smooth_red_sandstone')
        self.p(0,h+1,d-1,'cut_sandstone')
        end=4 if self.i%2 else 3
        for x in (1-a,a-1):
            for z in (1,end):
                for y in range(h+1,h+4):self.rail(x,y,z)
            for z in range(1,end+1):self.p(x,h+4,z,self.beam,axis='z')
        for x in range(2-a,a-1):
            for z in range(1,end+1):
                if (x+self.i)%3==0:self.p(x,h+4,z,self.color+'_wool')
                else:self.slab(x,h+4,z,'smooth_sandstone')
        self.p(1-a,h+1,d-3,'decorated_pot')
        if a>=3:self.stair(a-1,h+1,d-3,self.j,'east')
        # A light at the top of the roof stair.
        self.p(1,h+1,d-1,'cut_sandstone')
        self.p(1,h+2,d-1,'lantern')
    def dutch(self):
        # Vary the profile of the raised brick wall: crow steps, low shoulders
        # with a high neck, or a narrow curving bell under a hoist timber.
        a,h,k=self.a,self.H,self.k
        typ=self.i%3
        for x in self.xs:
            n=a-abs(x)
            rise=(n+1 if typ==0 else (1 if n==0 else n+1+int(abs(x)<=1)) if typ==1 else 1+(n//2)*2)
            if x==0:rise=max(rise,4)
            top=h+rise
            for y in range(h+1,top+1):
                block=self.wall
                if y==top or (y==h+1 and x!=0 and typ==1):block=k.dress
                self.p(x,y,-1,block)
            if typ==0 and x:
                self.stair(x,top+1,-1,k.stone,'east' if x<0 else 'west')
            else:self.slab(x,top+1,-1,k.stone)
            self.p(x,h,-1,k.dress)
            self.slab(x,h,-2,k.stone,True)
        for y in (h+1,h+2):
            self.p(0,y,-1,self.glass)
            self.p(0,y,0,'glass')
            for x in (-1,1):
                if self.name(x,y,-1)=='air':self.p(x,y,-1,k.dress)
        if self.i%2:
            for z in (-1,-2,-3):self.p(0,h+3,z,self.beam,axis='z')
            self.p(0,h+2,-3,'iron_chain',axis='y')
            self.lamp(0,h+1,-3)
        else:
            self.stair(0,h+3,-2,k.stone,'south',True)
            for x in (-1,1):
                self.shutter(x,h+1,-2,'north')
        if a>2:
            for s in SIDES:
                self.p(a*s,h,-1,k.dress)
                self.p(a*s,h+1,-1,'chiseled_quartz_block' if typ==0 else k.dress)
    def dormer(self,x,back=False):
        h=self.H
        front=self.d if back else self.f-1
        sign=-1 if back else 1
        # Dormer cheeks cut into the transverse pitch and meet the front wall.
        cap='waxed_oxidized_cut_copper' if self.pine else self.wood
        for z in (front,front+sign,front+2*sign):
            for t in (-1,0,1):
                for y in range(h+1,h+3):
                    self.p(x+t,y,z,self.beam if t else self.wall)
                if z==front and not t:self.p(x,h+1,z,self.glass)
                if t:self.stair(x+t,h+3,z,cap,'east' if t<0 else 'west')
                else:
                    self.p(x,h+3,z,ROOF_BLOCK[cap] if cap in ROOF_BLOCK else self.panel)
                    self.slab(x,h+4,z,cap)
        self.slab(x,h,front-sign,self.j,True)
        for t in (-1,1):self.stair(x+t,h+2,front-sign,self.j,'north' if back else 'south',True)
    def pitched(self):
        a,d,f,h,i=self.a,self.d,self.f,self.H,self.i
        over=0 if self.row else 1
        cross=self.cross
        # Distance in from the eaves controls the pitch. The ridge can be
        # two blocks wide on even-length roofs. Keep a sealed ceiling below.
        low=self.alp and i%3!=1
        steep=self.pine and i%2==0 and not cross
        copper=self.pine or self.lagoon
        rim='waxed_oxidized_cut_copper' if copper and i%3==2 else self.wood
        ridge=rim if i%2 or copper else self.roof
        for x in range(-a-over,a+over+1):
            for z in range(f-1,d+1):
                step=min(z-f,d-1-z) if cross else a-abs(x)
                onwall=abs(x)==a if cross else z in (f,d-1)
                edge=abs(x)==a+over if cross else z in (f-1,d)
                peak=step==((d-1-f)//2 if cross else a)
                direction=('south' if z<(f+d-1)/2 else 'north') if cross else ('east' if x<0 else 'west')
                inner={'north':'south','south':'north','west':'east','east':'west'}[direction]
                rise=step//2 if low else (step*3//2 if steep and step>0 else step)
                y=h+1+rise
                if onwall and step>=0:
                    for m in range(h+1,y):
                        post=peak or (m==h+2 and step>1 and not self.port)
                        self.p(x,m,z,self.beam if post and not self.port else self.wall)
                    if peak and rise>0 and (not cross or not self.row):
                        for m in range(h+1,min(h+3,y)):self.p(x,m,z,self.glass)
                mat=rim if edge else self.roof
                if peak:self.slab(x,y,z,ridge)
                elif low:self.slab(x,y,z,mat,step%2==1)
                else:self.stair(x,y,z,mat,direction)
                if steep and step>0 and step%2==0 and not onwall:
                    self.p(x,y-1,z,ROOF_BLOCK.get(mat,self.panel))
                if edge and not self.port and step>0 and not low and (not cross or not self.row):
                    if peak:
                        self.p(x,y-1,z,self.beam,axis='x' if cross else 'z')
                        if i%3==0:self.slab(x,y,z,self.j,True)
                    else:self.stair(x,y-1,z,self.j,inner,True)
        if self.port:self.dutch()
        elif cross:
            if a>=4:
                self.dormer(-2)
                self.dormer(2)
            else:self.dormer(0)
            if self.d>=9 and self.i%2:self.dormer(0,True)
        elif not low and a>=3:
            # One carved lintel and a short sill frame the attic opening.
            self.slab(0,h,f-1,self.j,True)
            if self.i%3==0:self.pot(0,h+1,f-1)
            for s in SIDES:
                if self.name(s,h+1,f-1)=='air':self.shutter(s,h+1,f-1,'north')
        # A brick or stone flue, corbelled cap, occasionally a second pot.
        # It rises from the roof space above the stove or the rear stair.
        sx=1-a if self.job in (15,16,17,19) or i%2 else a-1
        sz=2 if self.job in (15,16,17,19) else d-3
        flue='stone_bricks' if self.alp or self.pine else 'bricks'
        cap='cobblestone_wall' if self.alp else 'brick_wall' if flue=='bricks' else 'stone_brick_wall'
        stack=[sz,sz+1] if i in (1,3,4,8,17,24,25) else [sz]
        top=max(y for x,y,z in self.V if x==sx and z in stack)+2
        for z in stack:
            for y in range(h,top):
                self.p(sx,y,z,flue if y!=top-1 or i%2==0 else self.k.foot)
            if len(stack)>1 or i%2==0:self.p(sx,top,z,cap)
            else:self.slab(sx,top,z,'stone_brick')
            if len(stack)==1 and i%2==0:self.slab(sx,top+1,z,'stone_brick')
    def connect(self):
        for (x,y,z),(b,props) in list(self.V.items()):
            wall=b.endswith('_wall')
            pane=b.endswith('_pane') or b=='iron_bars'
            if not (wall or pane or b.endswith('_fence')):continue
            links={}
            for face,(dx,dz) in DIR.items():
                n=self.name(x+dx,y,z+dz)
                thin=n.endswith(('_stairs','_slab','_door','_trapdoor','_bed','_carpet','_banner','_wall','_fence','_pane','lantern','leaves')) or n.startswith('potted_') or n in ('air','iron_bars','iron_chain','ladder','candle','brewing_stand','flower_pot','decorated_pot','anvil')
                if not thin or n==b or (pane and n.endswith('_pane')):
                    links[face]='low' if wall else 'true'
            self.p(x,y,z,b,**links)
    def build(self):
        self.floor()
        self.sides()
        self.rear()
        self.rooms()
        self.shop()
        for h in range(4,self.H,4):self.upper(h)
        if self.dry:self.terrace()
        else:self.pitched()
        # A window sill can intersect the lantern bracket on the floor
        # below. Complete that piece of the cornice with one solid joist.
        for (x,y,z),(b,attrs) in list(self.V.items()):
            if b in ('lantern','bell') and attrs and self.name(x,y+1,z).endswith('_slab'):
                if self.mason:self.p(x,y+1,z,self.k.dress)
                else:self.p(x,y+1,z,self.beam,axis='z')
        self.connect()
        m=dict(self.base)
        m.update(id=m['id'].replace('v22_','v28_'),families=['WARD28'],contexts=['ward28'],
                 source='Terra Settlements / original street houses 28',height=max(y for x,y,z in self.V))
        palette={}
        m['blocks']=[]
        for (x,y,z),spec in sorted(self.V.items(),key=lambda kv:(kv[0][1],kv[0][2],kv[0][0])):
            m['blocks'].extend([x,y,z,palette.setdefault(spec,len(palette))])
        m['palette']=[dict(Name='minecraft:'+b,Properties=dict(p)) for b,p in palette]
        return m

def main():
    files=[f for f in json.loads((A/'index.json').read_text()) if not f.startswith('v28_')]
    old={b['Name'][10:] for f in files for b in json.loads((A/f).read_text())['palette']}
    models=[House(json.loads((A/f).read_text())).build() for f in files if f.startswith('v22_')]
    assert len(models)==282
    print('Block types new to catalogue:',sorted({b['Name'][10:] for m in models for b in m['palette']}-old))
    for m in models:
        file=m['id']+'.json'
        files.append(file)
        (A/file).write_text(json.dumps(m,separators=(',',':'))+'\n')
    (A/'index.json').write_text(json.dumps(files,indent=2)+'\n')
    print(len(models),'houses,',len(files),'catalogue entries')

if __name__=='__main__':main()
