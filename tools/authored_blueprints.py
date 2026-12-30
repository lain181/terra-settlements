#!/usr/bin/env python3
"""Original voxel-built irregular architecture, no external schematic contents.
All coordinates and architectural motifs were authored for Terra Settlements 0.5.
"""
import json, math
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
N,E,S,W='north','east','south','west'
class House:
    def __init__(self,id,w,d,families,roles):
        self.id,self.w,self.d,self.families,self.roles=id,w,d,families,roles
        self.b={};self.mask=set();self.spawn=[0,1,2]
    def at(self,x,y,z,name,**p):
        if name is None:self.b.pop((x,y,z),None);return
        self.b[x,y,z]=(name,{k:str(v).lower() if isinstance(v,bool) else str(v) for k,v in p.items()})
    def box(self,x0,y0,z0,x1,y1,z1,name,**p):
        for x in range(x0,x1+1):
         for y in range(y0,y1+1):
          for z in range(z0,z1+1):self.at(x,y,z,name,**p)
    def floor(self,x0,x1,z0,z1,material='spruce_planks',footing='cobblestone',y=0):
        self.box(x0,y,z0,x1,y,z1,material)
        if y==0:
            self.mask.update((x,z) for x in range(x0,x1+1) for z in range(z0,z1+1))
            for x in range(x0,x1+1):
             for z in range(z0,z1+1):
              self.at(x,-1,z,footing)
              if x in (x0,x1) or z in (z0,z1):self.at(x,-2,z,footing)
    def stair(self,x,y,z,name,facing,half='bottom'):
        self.at(x,y,z,name,facing=facing,half=half,shape='straight',waterlogged=False)
    def slab(self,x,y,z,name,type='bottom'):self.at(x,y,z,name,type=type,waterlogged=False)
    def log(self,x,y,z,name='stripped_dark_oak_log',axis='y'):self.at(x,y,z,name,axis=axis)
    def fence(self,x,y,z,wood='spruce',*directions):
        self.at(x,y,z,wood+'_fence',north=N in directions,east=E in directions,south=S in directions,west=W in directions,waterlogged=False)
    def door(self,x,y,z,wood='spruce',facing=N):
        for dy,half in enumerate(('lower','upper')):self.at(x,y+dy,z,wood+'_door',facing=facing,half=half,hinge='left',open=False,powered=False)
    def trap(self,x,y,z,wood='spruce',facing=N,half='bottom',open=True):
        self.at(x,y,z,wood+'_trapdoor',facing=facing,half=half,open=open,powered=False,waterlogged=False)
    def pane(self,x,y,z,side='front',name='glass_pane'):
        self.at(x,y,z,name,north=side=='side',south=side=='side',east=side=='front',west=side=='front',waterlogged=False)
    def win(self,x,y,z,width=1,height=2,side='front',out=-1,glass='glass_pane',shutters=False,wood='spruce',sill='stone_brick_slab',head='spruce_stairs'):
        # Real opening and thin stone sill supported by wall below. Side=plane x.
        for i in range(width):
            u=x+(i if side=='front' else 0);v=z+(i if side=='side' else 0)
            for j in range(height):self.pane(u,y+j,v,side,glass)
            ox=u+(out if side=='side' else 0);oz=v+(out if side=='front' else 0)
            self.slab(ox,y-1,oz,sill,'top')
            if head:
                facing=(S if out==-1 else N) if side=='front' else (E if out==-1 else W)
                self.stair(ox,y+height,oz,head,facing,'top')
        if shutters:
            for i in (-1,width):
                u=x+(i if side=='front' else 0)+(out if side=='side' else 0);v=z+(i if side=='side' else 0)+(out if side=='front' else 0)
                facing=(N if out==-1 else S) if side=='front' else (W if out==-1 else E)
                for j in range(height):self.trap(u,y+j,v,wood,facing)
    def walls(self,x0,x1,z0,z1,y0,y1,block,corners=None,frame=None):
        for x in range(x0,x1+1):
         for z in range(z0,z1+1):
          if x not in (x0,x1) and z not in (z0,z1):continue
          for y in range(y0,y1+1):
           if corners and x in(x0,x1) and z in(z0,z1):self.log(x,y,z,corners)
           elif frame and y in (y0,y1):self.log(x,y,z,frame,'x' if z in(z0,z1) else 'z')
           else:self.at(x,y,z,block)
    def gable(self,x0,x1,z0,z1,eave,material,stairs,slab,wall,axis='v',over=1,steep=False,trim='dark_oak_stairs'):
        # Non-overlapping side volumes each have their own roof. Main steep
        # roof has shallow bottom run and steeper central rise (extra full tile
        # below stair). Fully closed gable ends and continuous waterproof cover.
        if axis=='v':
            for x in range(x0-over,x1+over+1):
                distance=min(x-(x0-over),(x1+over)-x);h=eave+distance+((max(0,distance-2)+1)//2 if steep else 0)
                face=E if x<(x0+x1)/2 else W
                mid=(x-(x0-over)==(x1+over)-x)
                for z in range(z0-over,z1+over+1):
                    if mid:self.at(x,h,z,material)
                    else:self.stair(x,h,z,trim if z in(z0-over,z1+over) else stairs,face)
                    if distance>0:
                        self.at(x,h-1,z,material)
                    if steep and distance>2:self.at(x,h-2,z,material)
                if x0<=x<=x1:
                    for z in(z0,z1):
                        for yy in range(eave,max(eave,h-(2 if steep and distance>2 else 1))):self.at(x,yy,z,wall)
            # ridge cap on single or double centre rows, never unsupported
            for x in range(x0,x1+1):
                if abs(x-(x0+x1)/2)<=.5:
                    dy=min(x-(x0-over),(x1+over)-x);h=eave+dy+((max(0,dy-2)+1)//2 if steep else 0)
                    for z in range(z0,z1+1):
                        self.at(x,h,z,material)
                        self.slab(x,h+1,z,slab)
        else:
            for z in range(z0-over,z1+over+1):
                distance=min(z-(z0-over),(z1+over)-z);h=eave+distance
                face=S if z<(z0+z1)/2 else N
                mid=(z-(z0-over)==(z1+over)-z)
                for x in range(x0-over,x1+over+1):
                    if mid:self.at(x,h,z,material)
                    else:self.stair(x,h,z,trim if x in(x0-over,x1+over) else stairs,face)
                    if distance>0:self.at(x,h-1,z,material)
                if z0<=z<=z1:
                    for x in(x0,x1):
                        for yy in range(eave,max(eave,h-1)):self.at(x,yy,z,wall)
    def lean(self,x0,x1,z0,z1,high,material,stairs,wall,over=1):
        # roof falls toward right, from masonry/main wall into open work bay.
        for x in range(x0,x1+over+1):
            h=max(4,high-(x-x0)//2)
            for z in range(z0-over,z1+over+1):
                self.stair(x,h,z,stairs,W)
                if x>x0:self.at(x,h-1,z,material)
            for z in(z0,z1):
                if x>x0 and x<=x1:
                    for yy in range(3,h):self.at(x,yy,z,wall)
    def lamp(self,x,y,z,hanging=False):self.at(x,y,z,'lantern',hanging=hanging,waterlogged=False)
    def bed(self,x,y,z,colour='red',facing=S):
        dx,dz={N:(0,-1),S:(0,1),E:(1,0),W:(-1,0)}[facing]
        self.at(x,y,z,colour+'_bed',part='foot',facing=facing,occupied=False)
        self.at(x+dx,y,z+dz,colour+'_bed',part='head',facing=facing,occupied=False)
    def chest(self,x,y,z,facing=N):self.at(x,y,z,'chest',facing=facing,type='single',waterlogged=False)
    def chimney(self,x,z,top,brick='stone_bricks',wall='stone_brick_wall'):
        self.box(x,1,z,x,top,z,brick)
        self.at(x,top+1,z,wall,north='none',south='none',east='none',west='none',up=True,waterlogged=False)
    def stairrun(self,x,z,y=0,steps=4,wood='spruce'):
        # straightforward southbound stair; remove floor/ceiling over each step
        for i in range(steps):
            h=y+i+1;v=z+i
            self.stair(x,h,v,wood+'_stairs',S)
            self.box(x,h+1,v,x,h+3,v,None)
            if i>0:self.box(x,y+1,v,x,h-1,v,wood+'_planks')
    def pot(self,x,y,z,plant='poppy'):self.at(x,y,z,'potted_'+plant)
    def to_dict(self):
        palette=[];index={};blocks=[];a=self.w//2
        for (u,h,v),(name,p) in sorted(self.b.items()):
            assert -a-2<=u<=a+2 and -3<=v<=self.d+1 and -2<=h<=36,(self.id,u,h,v,name)
            key=(name,tuple(sorted(p.items())))
            if key not in index:
                index[key]=len(palette);state={'Name':'minecraft:'+name}
                if p:state['Properties']=p
                palette.append(state)
            blocks.extend([u,h,v,index[key]])
        out=dict(id=self.id,source='original',roles=self.roles,families=self.families,w=self.w,d=self.d,height=max(y for _,y,_ in self.b),spawn=self.spawn,floor_mask=sorted(self.mask),palette=palette,blocks=blocks)
        assert self.b[0,1,0][0].endswith('_door') and self.b[0,2,0][0].endswith('_door')
        assert self.b.get(tuple(self.spawn),('air',))[0]=='air'
        return out
    def export(self):
        out=self.to_dict()
        p=ROOT/(self.id+'.json');p.write_text(json.dumps(out,separators=(',',':'),ensure_ascii=False))
        return out
def alpine():
    h=House('alpine_jettied_l_cottage',11,14,['ALPINE','SNOW','VALLEY','TAIGA','BIRCH'],[29])
    rock='cobblestone';dress='stone_bricks';timber='stripped_dark_oak_log';plaster='calcite';floor='spruce_planks';roof='deepslate_tiles';rs='deepslate_tile_stairs';rl='deepslate_tile_slab'
    # Actual L footprint. Left side sleeping hall elevated above stone base;
    # rear right pantry/workroom, front right unbuilt garden.
    h.floor(-5,1,0,13,floor,rock);h.floor(1,5,6,13,floor,rock)
    h.walls(-5,1,0,13,1,3,rock)
    for x,z in [(-5,0),(1,0),(-5,13),(1,13)]:
        h.box(x,1,z,x,3,z,dress)
    # Dressed lower course and three true shallow windows, not copied grid.
    h.door(0,1,0)
    h.win(-4,2,0,2,1,shutters=True,wood='spruce',head='stone_brick_stairs')
    h.win(-5,2,3,1,1,'side',-1,shutters=True,head='stone_brick_stairs')
    h.win(-5,2,9,2,1,'side',-1,head='stone_brick_stairs')
    h.win(-3,2,13,2,1,out=1,head='stone_brick_stairs')
    # occupied projecting first floor, proper jetty, consoles and floor beams
    h.floor(-6,1,-1,13,floor,y=4)
    for x in(-6,-3,1):
        h.log(x,4,-1,timber,'z');h.stair(x,3,-1,'dark_oak_stairs',S,'top')
    for z in(1,5,9,12):
        h.log(-6,4,z,timber,'x');h.stair(-6,3,z,'dark_oak_stairs',E,'top')
    h.walls(-6,1,-1,13,5,7,plaster,timber,timber)
    # Facade asymmetry: a paired window and slender door onto side balcony,
    # visible uninterrupted timber post and structural sill.
    h.win(-5,5,-1,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-1,5,-1,1,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True,wood='spruce')
    for y in range(5,8):h.log(-2,y,-1,timber)
    for y in range(5,8):h.log(-6,y,6,timber)
    h.win(-6,5,2,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-6,5,9,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-3,5,13,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(1,5,2,2,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    # Narrow continuous occupied eaves, main roof deliberately steep above
    # low secondary wing. Front gable truss uses real panes, beam and braces.
    h.gable(-6,1,-1,13,8,roof,rs,rl,plaster,steep=True)
    for y in range(8,13):h.log(-2,y,-1,timber)
    h.pane(-3,10,-1);h.pane(-3,11,-1)
    h.log(-4,8,-1,timber,'x');h.log(-3,8,-1,timber,'x')
    h.stair(-5,9,-2,'dark_oak_stairs',E,'top');h.stair(0,9,-2,'dark_oak_stairs',W,'top')
    # True lower wing, eave below main second-storey window. Separate cross
    # roof ends against vertical wall of main house; open shared passage.
    h.walls(1,5,6,13,1,3,'spruce_planks','stripped_spruce_log')
    h.box(1,1,8,1,2,9,None);h.door(1,1,8,'spruce',E)
    h.win(3,2,6,1,1,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    h.win(5,2,9,2,1,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.gable(2,5,6,13,4,roof,rs,rl,'spruce_planks',axis='u')
    # chimney rooted behind kitchen furnace, smaller ridge from connected annex
    h.chimney(-4,11,15,'stone_bricks','stone_brick_wall')
    # Half porch on door side, real light, step and narrow flower trough.
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.slab(0,3,-2,'dark_oak_slab','top');h.slab(1,3,-2,'dark_oak_slab','top')
    h.at(1,0,-2,dress);h.fence(1,1,-2);h.fence(1,2,-2)
    h.at(1,1,-1,'stone_bricks');h.lamp(1,2,-1)
    h.at(-4,0,-2,'spruce_planks');h.pot(-4,1,-2)
    # a real front courtyard with modest fenced planter (no rectangular slab).
    for x in range(3,5):
        h.at(x,0,2,'mossy_cobblestone');h.pot(x,1,2,'fern')
    h.at(2,0,2,dress);h.fence(2,1,2,'spruce')
    h.at(3,0,1,dress);h.fence(3,1,1,'spruce',E)
    h.at(4,0,1,dress);h.fence(4,1,1,'spruce',W)
    # connected interior: hall, stair on west edge, kitchen/storage wing.
    h.stairrun(-4,3)
    h.at(-3,1,10,'crafting_table');h.at(-4,1,10,'furnace',facing=N,lit=False)
    h.at(-2,1,10,'barrel',facing=N,open=False)
    h.chest(-4,1,12)
    h.at(4,1,8,'barrel',facing=W,open=False);h.chest(4,1,12,W)
    h.at(3,1,11,'smoker',facing=N,lit=False)
    h.bed(-4,5,11,'red',S);h.bed(-2,5,11,'white',S)
    h.chest(-2,5,1,S);h.at(0,5,10,'bookshelf')
    h.slab(-4,6,1,'spruce_slab');h.at(-4,5,1,'spruce_fence',north=False,east=False,south=False,west=False,waterlogged=False)
    h.lamp(-1,7,4,True)
    # hang the upper lamp from a supported beam, not air in attic.
    h.log(-1,8,4,timber,'x')
    return h
def fishery():
    h=House('coastal_fishery_with_net_shed',13,15,['COAST','ATLANTIC','MARSH','VALLEY','TAIGA'],[20])
    main=(-6,1,0,14);rock='mossy_cobblestone';wall='spruce_planks';timber='stripped_dark_oak_log';roof='dark_oak_planks';rs='dark_oak_stairs';rl='dark_oak_slab'
    h.floor(*main,'spruce_planks',rock)
    # offset working cabin with rough stone shore foundation, timber-and-pale
    # upper floors projecting only on street half. Open right-hand shed.
    h.floor(1,6,3,11,'spruce_planks',rock)
    h.walls(*main,1,3,'cobblestone')
    h.door(0,1,0);h.win(-4,2,0,2,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(-6,2,3,2,1,'side',-1);h.win(-6,2,10,1,1,'side',-1)
    h.floor(-6,1,-1,14,'spruce_planks',y=4)
    h.walls(-6,1,-1,14,5,7,'white_terracotta',timber,timber)
    for x in (-6,-2,1):
        h.log(x,4,-1,timber,'z');h.stair(x,3,-1,'dark_oak_stairs',S,'top')
    h.win(-5,5,-1,2,2,shutters=True,head='dark_oak_stairs',sill='dark_oak_slab')
    h.win(-1,5,-1,1,2,head='dark_oak_stairs',sill='dark_oak_slab')
    h.win(-6,5,2,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-6,5,9,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-3,5,14,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(1,5,12,1,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.gable(-6,1,-1,14,8,roof,rs,rl,wall,steep=False)
    h.pane(-3,10,-1);h.log(-2,8,-1,timber,'x')
    # Shed is an operational working bay, not decorative wall, with side posts
    # on grounded masonry pads; high lean-to locks below main eaves.
    for z in (3,7,11):
        h.at(6,0,z,rock);h.log(6,1,z,timber);h.log(6,2,z,timber);h.log(6,3,z,timber)
        if z!=7:h.log(2,1,z,timber);h.log(2,2,z,timber);h.log(2,3,z,timber)
    h.box(1,1,5,1,2,6,None);h.box(1,1,9,1,2,10,None)
    h.lean(1,6,3,11,6,roof,rs,wall)
    for z in (3,7,11):h.log(6,3,z,timber,'z')
    # Open loading rail, net rack, two work counters, barrels and actual
    # fisherman POI; cut transverse beams won't block the opening.
    h.at(5,1,4,'barrel',facing=N,open=False);h.at(4,1,4,'barrel',facing=N,open=False)
    h.at(5,1,9,'barrel',facing=W,open=False);h.at(2,1,10,'smoker',facing=N,lit=False)
    h.chest(5,1,10,W)
    for x in (3,4,5):h.slab(x,2,4,'spruce_slab','top')
    for z in (6,7,8):
        h.trap(4,3,z,'spruce',E,open=True)
        h.fence(5,3,z,'spruce',*([N] if z>6 else [])+([S] if z<8 else []))
    h.log(5,4,6,timber,'z');h.log(5,4,7,timber,'z');h.log(5,4,8,timber,'z')
    # roof support for hanging lamps, actual back work door and chimney
    h.log(5,4,3,timber,'x');h.lamp(5,3,3,True)
    h.chimney(-5,12,13,'stone_bricks','stone_brick_wall')
    h.stairrun(-4,3)
    h.bed(-4,5,11,'blue',S);h.chest(-3,5,2,S)
    h.at(-3,1,11,'crafting_table');h.at(0,1,12,'barrel',facing=N,open=False)
    h.chest(-4,1,13);h.stair(0,0,-1,'stone_brick_stairs',S)
    h.at(-4,0,-2,'spruce_planks');h.at(-4,1,-2,'barrel',facing=N,open=False)
    return h
def merchant():
    h=House('medieval_merchant_corner_house',15,17,['VALLEY','BIRCH','ALPINE','COAST','CHERRY','SAVANNA'],[13,14])
    # Dominant tall narrow street gable on the left; asymmetrical two-story
    # shop wing set back from street and lower yard. Deep 2-story overhanging
    # facade breaks uniform cubic outline; attic + lower cross wing.
    a,b,c,d=-7,2,0,13;timber='stripped_dark_oak_log';plaster='white_terracotta';stone='stone_bricks';floor='spruce_planks';roof='bricks';rs='brick_stairs';rl='brick_slab'
    h.floor(a,b,c,d,floor,'cobblestone');h.floor(b,7,4,16,floor,'cobblestone')
    h.walls(a,b,c,d,1,3,'cobblestone')
    h.door(0,1,0,'dark_oak')
    # actual open shop-front aperture with shutters and protected counter
    for x in range(-5,-1):
        h.at(x,1,0,stone);h.at(x,2,0,None);h.at(x,3,0,None)
        h.slab(x,1,-1,'dark_oak_slab','top')
    h.log(-6,1,0,timber);h.log(-6,2,0,timber);h.log(-6,3,0,timber)
    h.log(-1,1,0,timber);h.log(-1,2,0,timber);h.log(-1,3,0,timber)
    h.win(a,2,5,2,1,'side',-1,head='stone_brick_stairs')
    h.win(a,2,10,1,1,'side',-1,head='stone_brick_stairs')
    h.win(-4,2,d,2,1,out=1,head='stone_brick_stairs')
    # broad, occupied jettied upper façade; two floor level offsets.
    h.floor(a-1,b,-1,d,floor,y=4)
    h.walls(a-1,b,-1,d,5,7,plaster,timber,timber)
    h.floor(a-1,b,-2,d,floor,y=8)
    h.walls(a-1,b,-2,d,9,11,plaster,timber,timber)
    for x in (a-1,-4,-1,b):
        h.log(x,4,-1,timber,'z');h.stair(x,3,-1,'dark_oak_stairs',S,'top')
        h.log(x,8,-2,timber,'z');h.stair(x,7,-2,'dark_oak_stairs',S,'top')
    for z in (1,5,9,12):
        h.log(a-1,4,z,timber,'x');h.stair(a-1,3,z,'dark_oak_stairs',E,'top')
    for y in range(5,8):h.log(-4,y,-1,timber);h.log(-1,y,-1,timber)
    for y in range(9,12):h.log(-4,y,-2,timber);h.log(-1,y,-2,timber)
    h.win(-7,5,-1,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-3,5,-1,1,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    h.win(0,5,-1,1,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-7,9,-2,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-3,9,-2,1,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(0,9,-2,1,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    for y in(5,9):
        for z in(2,8,11):h.win(a-1,y,z,2 if z==2 else 1,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
        h.win(-4,y,d,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(2,5,2,1,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(2,9,3,2,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(2,9,10,1,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.gable(a-1,b,-2,d,12,roof,rs,rl,plaster,steep=True)
    # Genuine connected perpendicular roof dormer above side courtyard. The
    # floor rests on the roof/beam line, and its gable joins the main pitch.
    h.box(0,14,7,2,17,9,None)
    h.floor(0,2,7,9,'spruce_planks',y=13)
    h.box(0,14,7,2,15,7,plaster);h.box(0,14,9,2,15,9,plaster)
    h.box(2,14,7,2,15,9,plaster)
    h.log(2,14,7,timber);h.log(2,15,7,timber)
    h.log(2,14,9,timber);h.log(2,15,9,timber)
    h.pane(2,14,8,'side');h.pane(2,15,8,'side')
    h.slab(3,13,8,'dark_oak_slab','top')
    h.gable(0,2,7,9,16,roof,rs,rl,plaster,axis='u')

    for y in range(12,18):h.log(-3,y,-2,timber)
    h.pane(-4,14,-2);h.pane(-4,15,-2)
    # Lower connected shop/kitchen wing with offset perpendicular gable.
    h.walls(b,7,4,16,1,3,'stone_bricks')
    h.box(b,1,7,b,2,8,None);h.door(b,1,7,'dark_oak',E)
    h.floor(b,7,4,16,floor,y=4);h.walls(b,7,4,16,5,7,'light_gray_terracotta',timber,timber)
    h.win(4,2,4,2,1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(4,5,4,2,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    h.win(7,2,7,2,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(7,5,10,2,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    # Roof axis along v here; separately lower second main gable, not huge
    # continuous roof connecting arbitrary buildings. 
    h.gable(3,7,4,16,8,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','light_gray_terracotta',steep=False)
    h.box(b,5,7,b,6,8,None)
    # Street awning covering actual shop, support on stone piers and columns.
    for x in range(-6,-1):
        h.slab(x,3,-3,'dark_oak_slab','top')
        h.at(x,4,-3,'red_carpet' if x%2==0 else 'white_carpet')
    for x in(-6,-2):
        h.at(x,0,-3,stone);h.fence(x,1,-3,'dark_oak');h.fence(x,2,-3,'dark_oak')
    h.lamp(-1,3,-1,True)
    h.log(-1,4,-1,timber,'z')
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.at(1,1,-1,'barrel',facing=N,open=False)
    # courtyard separate lower annex access; goods stack and actual market
    # counter with slatted shelves, not copied decorative random blocks.
    h.at(5,0,2,stone);h.at(5,1,2,'barrel',facing=N,open=False)
    h.at(6,0,2,stone);h.at(6,1,2,'barrel',facing=N,open=False)
    h.at(4,0,3,stone);h.at(4,1,3,'decorated_pot')
    h.stairrun(-5,3);h.stairrun(-6,8,4)
    h.at(-3,1,5,'cartography_table');h.at(-4,1,7,'crafting_table');h.at(-3,1,7,'lectern',facing=N,has_book=False,powered=False)
    h.chest(-4,1,10);h.at(-4,1,12,'barrel',facing=N,open=False)
    h.at(4,1,11,'smoker',facing=N,lit=False);h.chest(6,1,15,W)
    h.bed(-4,5,11,'red',S);h.bed(0,5,11,'white',S)
    h.chest(-6,5,1,S);h.at(5,5,13,'bookshelf')
    # Upper storeroom and second bedroom; accessible top stair landing.
    h.bed(-3,9,11,'blue',S);h.chest(-5,9,2,S)
    h.at(-7,9,9,'bookshelf');h.at(0,9,12,'barrel',facing=N,open=False)
    h.chimney(5,14,14,'bricks','brick_wall')
    h.chimney(-6,12,19,'bricks','brick_wall')
    return h

def inn():
    h=House('three_wing_hillside_inn',17,19,['VALLEY','ALPINE','BIRCH','TAIGA','COAST','CHERRY'],[15])
    floor='spruce_planks';beam='stripped_dark_oak_log';stone='stone_bricks';plaster='calcite'
    # Two distinct structures joined: tall narrow three-storey guest lodging
    # and broad lower common hall opening onto an actual rear kitchen court.
    # Common room at street side centered entry, side guest tower asymmetric.
    h.floor(-8,-1,0,18,floor,'cobblestone')
    h.floor(-1,8,0,12,floor,'cobblestone')
    h.floor(1,8,12,18,floor,'cobblestone')
    h.walls(-8,-1,0,18,1,3,'cobblestone')
    h.walls(-1,8,0,12,1,4,'stone_bricks')
    h.walls(1,8,12,18,1,3,'mossy_cobblestone')
    # Main hall has a long street-facing stone bay, broad arched entrance.
    h.door(0,1,0,'dark_oak')
    h.win(3,2,0,2,2,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(6,2,0,1,2,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(8,2,4,2,2,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(8,2,9,2,2,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.box(-1,1,3,-1,3,5,None);h.box(-1,1,9,-1,2,10,None)
    h.box(3,1,12,4,2,12,None)
    # First guest wing overhang. Its upper rooms have independent windows
    # and outward projecting occupied oriel over the stone entrance level.
    h.floor(-9,-1,-1,18,floor,y=4);h.walls(-9,-1,-1,18,5,7,plaster,beam,beam)
    h.floor(-9,-1,-1,18,floor,y=8);h.walls(-9,-1,-1,18,9,11,'light_gray_terracotta',beam,beam)
    for x in (-9,-5,-1):
        h.log(x,4,-1,beam,'z');h.stair(x,3,-1,'dark_oak_stairs',S,'top')
    for y in(5,9):
        for z in(2,7,13,16):h.win(-9,y,z,1,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
        h.win(-8,y,-1,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
        h.win(-3,y,-1,1,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
        for sy in range(y,y+3):h.log(-5,sy,-1,beam)
    h.win(-7,2,0,2,1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(-8,2,7,2,1,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.gable(-9,-1,-1,18,12,'deepslate_tiles','deepslate_tile_stairs','deepslate_tile_slab',plaster,steep=False)
    h.pane(-5,14,-1);h.pane(-5,15,-1)
    # Broad main hearth hall roof at lower level, ridge runs across width.
    # Complete front hall gable differs from lodging and rear kitchen roof.
    for x in range(0,9):h.log(x,5,0,beam,'x')
    for z in range(1,12):h.log(8,5,z,beam,'z')
    h.gable(0,8,0,12,5,'bricks','brick_stairs','brick_slab','stone_bricks',axis='u')
    # kitchen rear smaller low roof and side ventilation under main hall.
    h.win(8,2,15,2,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(4,2,18,2,1,out=1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.gable(1,8,13,18,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','spruce_planks',axis='v')
    # Asymmetric blue slate entrance canopy, two stone-footed posts.
    for x in range(0,4):
        h.slab(x,4,-2,'dark_oak_slab','top')
        h.slab(x,3,-3,'dark_oak_slab','top')
    h.at(3,0,-3,stone);h.fence(3,1,-3,'dark_oak');h.fence(3,2,-3,'dark_oak')
    h.at(0,0,-3,stone);h.fence(0,1,-3,'dark_oak');h.fence(0,2,-3,'dark_oak')
    # preserve center lane: canopy left actually braced from side at u=-1
    h.at(0,0,-3,None);h.at(0,1,-3,None);h.at(0,2,-3,None)
    h.at(-1,0,-3,stone);h.fence(-1,1,-3,'dark_oak');h.fence(-1,2,-3,'dark_oak');h.slab(-1,3,-3,'dark_oak_slab','top')
    h.stair(0,0,-1,'stone_brick_stairs',S);h.at(3,1,-1,'barrel',facing=N,open=False)
    h.at(6,0,-1,stone);h.pot(6,1,-1,'poppy')
    # Actual spacious common hall dining layout around one central aisle.
    for x in(3,6):
        for z in(3,7):
            h.fence(x,1,z,'oak');h.slab(x,2,z,'spruce_slab')
            h.stair(x-1,1,z,'spruce_stairs',E);h.stair(x+1,1,z,'spruce_stairs',W)
    h.log(5,5,6,beam,'x');h.lamp(5,4,6,True)
    h.at(6,1,15,'smoker',facing=N,lit=False);h.at(7,1,15,'furnace',facing=N,lit=False)
    h.at(7,1,16,'barrel',facing=W,open=False);h.chest(6,1,17,W)
    h.chimney(7,14,12,'bricks','brick_wall')
    # Visitor entrance links to guest wing. Three upper rooms share real stair
    # corridor; beds and a chest on each floor.
    h.stairrun(-7,3);h.stairrun(-7,10,4)
    h.bed(-5,5,15,'red',S);h.bed(-3,5,15,'white',S);h.chest(-3,5,3,S)
    h.bed(-5,9,15,'blue',S);h.bed(-3,9,15,'white',S);h.chest(-3,9,4,S)
    h.at(-4,1,13,'crafting_table');h.chest(-7,1,17)
    h.at(-4,1,16,'barrel',facing=N,open=False)
    return h

def chapel():
    h=House('stone_chapel_with_offset_bell_tower',17,19,['VALLEY','ALPINE','HIGHLAND','ATLANTIC','TAIGA','BIRCH','COAST','SNOW','CHERRY'],[23])
    stone='stone_bricks';rough='andesite';roof='deepslate_tiles';rs='deepslate_tile_stairs';rl='deepslate_tile_slab'
    # A real tall nave, lower eastern apsidal chancel, and attached west
    # bell tower base occupying its own footprint, visible asymmetry.
    h.floor(-4,7,0,14,'polished_andesite',rough)
    h.floor(-2,5,14,18,'polished_andesite',rough)
    h.floor(-8,-4,3,7,'polished_andesite',rough)
    h.walls(-4,7,0,14,1,7,stone)
    h.walls(-2,5,14,18,1,5,stone)
    h.walls(-8,-4,3,7,1,18,stone)
    # Rubble base and dressed stone buttresses, true support down to floor.
    for x in(-4,7):
        o=x+(-1 if x<0 else 1)
        for z in(2,6,10,13):
            h.at(o,0,z,rough);h.box(o,1,z,o,3,z,stone)
            h.stair(o,4,z,'stone_brick_stairs',E if x<0 else W)
    # Tall lancets. Multicolored glazing is thin, framed by solid pilasters.
    for x in(-4,7):
        for z in(3,8,11):
            for dy in (2,3,4,5):h.pane(x,dy,z,'side','yellow_stained_glass_pane' if dy in(2,5) else 'blue_stained_glass_pane')
            h.stair(x+(-1 if x<0 else 1),6,z,'stone_brick_stairs',E if x<0 else W,'top')
    h.box(-4,1,4,-4,3,5,None);h.box(-1,1,14,2,4,14,None)
    h.door(0,1,0,'dark_oak');h.door(1,1,0,'dark_oak')
    # Rounded pointed front doorway read as masonry reveal, not massive hole.
    for u in(-1,2):
        h.box(u,1,-1,u,3,-1,stone);h.stair(u,4,-1,'stone_brick_stairs',E if u<0 else W,'top')
    h.at(0,4,-1,stone);h.at(1,4,-1,stone)
    for u in(-2,4):
        for y in range(2,6):h.pane(u,y,0,'front','yellow_stained_glass_pane' if y in(2,5) else 'blue_stained_glass_pane')
        h.slab(u,1,-1,'stone_brick_slab','top')
    # Central rose-like window cross on the masonry gable.
    h.gable(-4,7,0,14,8,roof,rs,rl,stone,steep=True,trim='deepslate_tile_stairs')
    for x,y in[(1,10),(0,11),(1,11),(2,11),(1,12)]:h.pane(x,y,0,'front','blue_stained_glass_pane' if y==11 else 'yellow_stained_glass_pane')
    h.gable(-2,5,15,18,6,roof,rs,rl,stone,axis='u',trim='deepslate_tile_stairs')
    # Bell tower with three tall open belfry apertures on each visible side,
    # full stone lintels over corner columns. Four-sided pyramidal spire.
    for x in (-8,-4):
      for z in(4,5,6):
        for y in(15,16,17):h.at(x,y,z,None)
    for z in (3,7):
      for x in(-7,-6,-5):
        for y in(15,16,17):h.at(x,y,z,None)
    h.box(-8,14,3,-4,14,7,stone);h.box(-8,18,3,-4,18,7,stone)
    # Floor-mounted actual bell inside belfry, not floating ornament.
    h.at(-6,15,5,'bell',facing=N,attachment='floor',powered=False)
    # Cornice and true stepped pyramidal roof, physically stacked.
    for k in range(4):
        lo,hi=-9+k,-3-k;zlo,zhi=2+k,8-k;y=19+k
        h.box(lo,y,zlo,hi,y,zhi,roof)
        if lo<hi:
            for x in range(lo,hi+1):
                h.stair(x,y,zlo,rs,S);h.stair(x,y,zhi,rs,N)
            for z in range(zlo+1,zhi):
                h.stair(lo,y,z,rs,E);h.stair(hi,y,z,rs,W)
    h.at(-6,23,5,'deepslate_tile_wall',north='none',south='none',east='none',west='none',up=True,waterlogged=False)
    # tower access with continuous wall-attached ladder, ladder top/door clear.
    for y in range(1,15):h.at(-7,y,4,'ladder',facing=E,waterlogged=False)
    h.at(-7,14,4,None)
    # Altar and genuinely clear aisle, pews with prayer/study lectern +
    # brewer/cleric workbench. No resident sleep here.
    for z in (4,7,10):
        for x in(-2,-1):h.stair(x,1,z,'dark_oak_stairs',S)
        for x in(3,4,5):h.stair(x,1,z,'dark_oak_stairs',S)
    h.at(1,0,15,'chiseled_stone_bricks');h.at(1,1,15,'lectern',facing=N,has_book=False,powered=False)
    h.at(4,1,16,'brewing_stand',has_bottle_0=False,has_bottle_1=False,has_bottle_2=False)
    h.chest(-1,1,17,E);h.at(2,1,17,'bookshelf')
    h.at(4,0,14,'stone_bricks');h.lamp(4,1,14)
    h.stair(0,0,-1,'stone_brick_stairs',S);h.stair(1,0,-1,'stone_brick_stairs',S)
    h.at(-3,0,-1,stone);h.lamp(-3,1,-1)
    h.at(5,0,-1,stone);h.lamp(5,1,-1)
    return h

def bakery():
    h=House('brick_oven_bakery_and_shop',13,14,['VALLEY','BIRCH','ALPINE','COAST','TAIGA','CHERRY','SAVANNA'],[17])
    stone='stone_bricks';beam='stripped_dark_oak_log';floor='spruce_planks';plaster='white_terracotta';brick='bricks';rs='brick_stairs';rl='brick_slab'
    # Low, broad street-facing shop, tall rear living gable on the left,
    # separate brick oven kitchen behind right with visible twin chimneys.
    h.floor(-6,6,0,6,floor,'cobblestone');h.floor(-6,0,6,13,floor,'cobblestone');h.floor(0,6,6,11,floor,'cobblestone')
    h.walls(-6,6,0,6,1,3,stone)
    h.walls(-6,0,6,13,1,3,'cobblestone')
    h.walls(0,6,6,11,1,3,'bricks')
    h.door(0,1,0,'dark_oak')
    # Genuine glazing and shuttered bread counter, active street front.
    for x in(-5,-4,-3,2,3,4,5):h.pane(x,2,0);h.pane(x,3,0)
    for x in(-6,-2,1,6):
        for y in range(1,4):h.log(x,y,0,beam)
    for x in range(-5,-2):
        h.slab(x,1,-1,'dark_oak_slab','top')
        h.log(x,4,0,beam,'x')
    for x in range(2,6):h.slab(x,1,-1,'dark_oak_slab','top')
    h.win(-6,2,2,1,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(6,2,3,2,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    # Low counter hall with lateral roof; actual red stripe canopy supported
    # by masonry/wood posts, not entire wool blocks.
    h.gable(-6,6,0,6,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab',plaster,axis='u')
    for x in range(2,6):
        h.slab(x,3,-2,'dark_oak_slab','top')
        h.at(x,4,-2,'red_carpet' if x%2==0 else 'white_carpet')
    for x in(2,5):
        h.at(x,0,-2,stone);h.fence(x,1,-2,'spruce');h.fence(x,2,-2,'spruce')
    h.at(-5,1,-1,'cake',bites=0)
    h.at(-3,0,-1,'spruce_planks');h.pot(-3,1,-1,'poppy')
    h.stair(0,0,-1,'stone_brick_stairs',S)
    # Broad central passage links separate working and living rooms.
    h.box(-4,1,6,-3,2,6,None);h.box(3,1,6,4,2,6,None);h.box(0,1,9,0,2,10,None)
    h.floor(-6,0,6,13,floor,y=4)
    h.walls(-6,0,6,13,5,7,plaster,beam,beam)
    h.win(-6,5,8,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-3,5,13,2,2,out=1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(0,5,10,1,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.gable(-6,0,6,13,8,brick,rs,rl,plaster)
    h.pane(-3,10,6)
    # Oven annex: lower roof crosses at right. Real full brick chimneys root
    # behind two accessible stove blocks, obvious bakery silhouette.
    h.win(6,2,7,1,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.gable(1,6,7,11,4,'bricks','brick_stairs','brick_slab','bricks',axis='u',trim='brick_stairs')
    h.chimney(5,9,10,'bricks','brick_wall');h.chimney(5,10,12,'bricks','brick_wall')
    h.at(4,1,9,'smoker',facing=W,lit=False);h.at(4,1,10,'furnace',facing=W,lit=False)
    h.at(3,1,10,'crafting_table');h.at(5,1,8,'barrel',facing=W,open=False)
    h.chest(4,1,11,W)
    # actual working counter inside shop, stair in rear living room.
    for x in(2,3,4):h.at(x,1,2,'spruce_planks')
    h.at(2,2,2,'cake',bites=0);h.at(4,2,2,'flower_pot')
    h.at(-5,1,4,'barrel',facing=N,open=False)
    h.stairrun(-5,7)
    h.bed(-3,5,11,'white',S);h.chest(-5,5,12,E)
    h.lamp(-1,4,3,True);h.log(-1,5,3,beam,'x')
    return h

def guildhall():
    h=House('merchant_guildhall_and_council_tower',19,21,['VALLEY','BIRCH','ALPINE','COAST','HIGHLAND','TAIGA','CHERRY','SAVANNA'],[24])
    beam='stripped_dark_oak_log';stone='stone_bricks';floor='spruce_planks';plaster='calcite';brick='bricks';rs='brick_stairs';rl='brick_slab'
    # A horizontal public hall with arcade and three masses: central assembly
    # hall, projecting side civic registry tower, lower rear council chamber.
    h.floor(-5,8,0,15,'polished_andesite','cobblestone')
    h.floor(-9,-5,4,12,floor,'cobblestone')
    h.floor(-3,5,15,20,floor,'cobblestone')
    h.walls(-5,8,0,15,1,7,stone)
    h.walls(-9,-5,4,12,1,11,'andesite')
    h.walls(-3,5,15,20,1,3,'stone_bricks')
    # Public hall façade with differentiated ground floor columns/high arches.
    h.door(0,1,0,'dark_oak');h.door(1,1,0,'dark_oak')
    for x in(-4,-2,3,6):
        h.at(x,0,-1,stone);h.box(x,1,-1,x,4,-1,'polished_andesite')
        h.stair(x,5,-1,'stone_brick_stairs',S,'top')
    for x in(-3,4):
        for y in(2,3,4):h.pane(x,y,0)
        h.slab(x,1,-1,'stone_brick_slab','top')
    h.win(-4,6,0,2,1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(5,6,0,2,1,sill='stone_brick_slab',head='stone_brick_stairs')
    for z in(3,7,11):
        h.win(8,3,z,2,3,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.box(-5,1,6,-5,3,7,None);h.box(-1,1,15,2,3,15,None)
    # Main roof oriented along street: horizontal silhouette rather than yet
    # another narrow residential gable. A real central projecting pediment.
    h.gable(-5,8,0,15,8,brick,rs,rl,plaster,axis='u',trim='brick_stairs')
    h.box(-2,8,0,3,10,0,stone)
    h.gable(-2,3,-1,2,11,brick,rs,rl,plaster,axis='v',trim='brick_stairs')
    h.pane(0,9,0);h.pane(1,9,0)
    # Side registry tower taller than rear council wing with split roof levels.
    for z in(5,9):
        h.win(-9,2,z,1,2,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
        h.win(-9,6,z,1,2,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    for y in (9,10):
        for z in(6,7):h.pane(-9,y,z,'side','yellow_stained_glass_pane')
    for x in(-8,-7):h.win(x,5,4,1,2,sill='stone_brick_slab',head='stone_brick_stairs')
    h.floor(-9,-5,4,12,floor,y=4)
    h.floor(-9,-5,4,12,floor,y=8)
    h.gable(-9,-5,4,12,12,'deepslate_tiles','deepslate_tile_stairs','deepslate_tile_slab',stone,axis='v',trim='deepslate_tile_stairs')
    # Council room at rear, distinct lower stone-to-plaster body.
    h.win(-1,2,20,2,1,out=1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(5,2,17,2,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.gable(-3,5,16,20,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab',plaster,axis='u')
    # Real assembly benches and guild work stations; centre aisle navigable.
    for z in(5,9,12):
        for x in(-3,-2,4,5,6):h.stair(x,1,z,'dark_oak_stairs',S)
    h.at(2,1,13,'lectern',facing=N,has_book=False,powered=False)
    h.at(-2,1,13,'cartography_table');h.chest(-4,1,14,E)
    h.at(4,1,18,'cartography_table');h.chest(4,1,19,W)
    h.at(0,1,18,'bookshelf')
    h.log(3,8,7,beam,'x');h.lamp(3,7,7,True)
    h.at(7,0,-1,stone);h.lamp(7,1,-1)
    h.at(-5,0,-1,stone);h.lamp(-5,1,-1)
    h.stair(0,0,-1,'stone_brick_stairs',S);h.stair(1,0,-1,'stone_brick_stairs',S)
    # Actual accessible registry office staircase with protected upper landing.
    h.stairrun(-8,5);h.stairrun(-7,8,4)
    h.at(-6,5,10,'lectern',facing=N,has_book=False,powered=False);h.chest(-8,5,11,E)
    h.at(-6,9,10,'barrel',facing=N,open=False)
    return h

def courtyard_townhouse():
    h=House('paired_gable_courtyard_townhouse',13,15,['VALLEY','BIRCH','ALPINE','COAST','TAIGA','CHERRY','SAVANNA'],[13])
    stone='stone_bricks';beam='stripped_dark_oak_log';floor='spruce_planks';plaster='calcite';brick='bricks'
    # Two narrow wings, deliberately staggered at the street, genuinely open
    # interior court. A gatehouse connects them at ground level, rear gallery
    # is the second point of connection. Not a three-storey merchant tower.
    h.floor(-6,-1,0,14,floor,'cobblestone')
    h.floor(1,6,2,14,floor,'cobblestone')
    h.floor(-1,1,0,4,'polished_andesite','cobblestone')
    h.floor(-1,1,8,14,floor,'cobblestone')
    h.walls(-6,-1,0,14,1,3,'stone_bricks')
    h.walls(1,6,2,14,1,3,'cobblestone')
    h.walls(-1,1,0,4,1,3,'stone_bricks')
    h.walls(-1,1,8,14,1,3,'spruce_planks')
    h.door(0,1,0,'dark_oak')
    h.box(-1,1,2,-1,2,3,None);h.box(1,1,3,1,2,4,None);h.box(0,1,4,0,2,4,None)
    h.box(-1,1,9,-1,2,10,None);h.box(1,1,9,1,2,10,None)
    # Paved little internal court with open sky, access to both wings.
    for z in range(5,8):h.at(0,0,z,'stone_bricks')
    h.at(-1,0,6,'stone_bricks');h.pot(-1,1,6,'fern')
    h.at(1,0,6,'stone_bricks');h.pot(1,1,6,'poppy')
    h.door(0,1,8,'dark_oak',S)
    # narrow street wing with deep upper oriel attached to actual rooms.
    h.win(-5,2,0,2,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    h.win(-6,2,5,1,1,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(-6,2,10,2,1,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.floor(-7,-1,-1,14,floor,y=4);h.walls(-7,-1,-1,14,5,7,plaster,beam,beam)
    for x in(-7,-4,-1):
        h.log(x,4,-1,beam,'z');h.stair(x,3,-1,'dark_oak_stairs',S,'top')
    for z in(2,7,12):
        h.log(-7,4,z,beam,'x');h.stair(-7,3,z,'dark_oak_stairs',E,'top')
    # Genuine occupied narrow front oriel, contains window-seat alcove.
    h.floor(-6,-3,-2,-1,'spruce_planks',y=4)
    h.box(-6,5,-2,-3,7,-2,plaster);h.log(-6,5,-2,beam);h.log(-6,6,-2,beam);h.log(-6,7,-2,beam)
    h.log(-3,5,-2,beam);h.log(-3,6,-2,beam);h.log(-3,7,-2,beam)
    h.box(-5,5,-1,-4,7,-1,None);h.pane(-5,5,-2);h.pane(-4,5,-2);h.pane(-5,6,-2);h.pane(-4,6,-2)
    for x in(-6,-5,-4,-3):
        h.stair(x,3,-2,'dark_oak_stairs',S,'top');h.slab(x,8,-2,'dark_oak_slab','top')
    h.win(-7,5,2,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-7,5,9,2,2,'side',-1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-1,5,5,1,2,'side',1,sill='dark_oak_slab',head='dark_oak_stairs')
    h.gable(-7,-1,-1,14,8,brick,'brick_stairs','brick_slab',plaster,trim='dark_oak_stairs')
    h.pane(-4,10,-1)
    # Recessed right wing, lower terracotta and wood façade with different
    # pitch and a one-block-setback entrance facing a tiny forecourt.
    h.win(2,2,2,2,1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(6,2,8,2,1,'side',1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.floor(1,6,1,14,floor,y=4);h.walls(1,6,1,14,5,7,'light_gray_terracotta','stripped_spruce_log','stripped_spruce_log')
    h.win(2,5,1,2,2,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.win(6,5,4,1,2,'side',1,sill='spruce_slab',head='spruce_stairs')
    h.win(6,5,10,2,2,'side',1,sill='spruce_slab',head='spruce_stairs')
    h.win(1,5,6,1,2,'side',-1,sill='spruce_slab',head='spruce_stairs')
    h.gable(1,6,1,14,8,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','light_gray_terracotta')
    h.pane(3,10,1)
    # Centre gatehouse and rear connecting gallery are occupied low volumes.
    # An unobstructed door from the street opens into the enclosed side hall.
    for x in (-1,0,1):
        for z in range(-1,5):h.slab(x,4,z,'stone_brick_slab','top')
    for z in range(8,15):
        for x in(-1,0,1):
            h.slab(x,4,z,'dark_oak_slab','top')
    h.at(-1,0,-1,stone);h.at(1,0,-1,stone)
    h.lamp(-1,1,-1);h.lamp(1,1,-1)
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.at(4,0,0,'spruce_planks');h.pot(4,1,0,'poppy')
    # independent real stair access and bedroom/work areas in both wings.
    h.stairrun(-5,4);h.stairrun(5,4)
    h.at(-4,1,11,'crafting_table');h.chest(-5,1,13,E)
    h.at(3,1,11,'furnace',facing=N,lit=False);h.chest(5,1,13,W)
    h.bed(-4,5,11,'red',S);h.bed(3,5,11,'white',S)
    h.chest(-5,5,1,S);h.chest(5,5,9,W)
    h.chimney(-5,12,12,'bricks','brick_wall');h.chimney(5,12,12,'stone_bricks','stone_brick_wall')
    return h

def shallow_roof(h,x0,x1,z0,z1,eave,material,stairs,slab,wall,trim='dark_oak_slab',over=2):
    """Broad chalet/coastal roof, alternating half-block courses and exposed
    rafter ends. Physically closed slopes, full ridge, lower eaves than gables.
    """
    for x in range(x0-over,x1+over+1):
        dist=min(x-x0+over,x1+over-x);y=eave+dist//2
        for z in range(z0-over,z1+2):
            edge=z in(z0-over,z1+1)
            if dist==0:
                h.slab(x,y,z,trim,'bottom')
            elif dist%2==0:
                h.slab(x,y,z,slab,'bottom')
                if dist>=2:h.at(x,y-1,z,material)
            else:
                h.slab(x,y,z,slab,'top')
                if dist>=3:h.at(x,y-1,z,material)
            if edge and dist>0:
                # The fascia is wood at eave/gable only; cap courses are slate.
                h.slab(x,y-1,z,trim,'top')
        if x0<=x<=x1:
            for z in(z0,z1):
                for yy in range(eave,y):h.at(x,yy,z,wall)
    # Continuous full block ridge under shallow cap with subtle height changes.
    for x in range(x0,x1+1):
        if abs(x-(x0+x1)/2)<=.5:
            dist=min(x-x0+over,x1+over-x);y=eave+dist//2
            for z in range(z0-1,z1+1):
                h.at(x,y,z,material);h.slab(x,y+1,z,slab)
    # visible rafter tails under lower eaves, anchored to wall.
    for z in range(z0,z1+1,3):
        for x,dx in((x0,-1),(x1,1)):
            h.log(x+dx,eave-1,z,'stripped_spruce_log','x')
            h.stair(x+dx,eave-2,z,'spruce_stairs',E if dx<0 else W,'top')

def weather_and_plinth(h,rough='cobblestone',dress='stone_bricks',moss='mossy_cobblestone',weather='cracked_stone_bricks'):
    # No plank strip touching the ground: masonry at exposed perimeter
    # (interior boards remain). Variations concentrated in base courses,
    # corner stones and reinforced wall bases, not random color confetti.
    m=h.mask
    for x,z in m:
        if any((x+dx,z+dz) not in m for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))):
            state=h.b.get((x,0,z),('',{}))[0]
            if state.endswith('_planks') or state=='polished_andesite':
                h.at(x,0,z,moss if (x//3+z//4)%4==0 else rough)
    original=list(h.b.items())
    for (x,y,z),(n,p) in original:
        if n not in (rough,dress,'cobblestone','stone_bricks','andesite','polished_andesite') or p or not 1<=y<=3:continue
        if not any((x+dx,y,z+dz) not in h.b for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))):continue
        # A few darker courses near damp footing, coherent small 2–3m patches.
        q=(x//2+2*(z//3))%7
        if y==1 and q in (0,1):h.at(x,y,z,moss)
        elif y<=2 and q==4:h.at(x,y,z,rough)
        elif y in (2,3) and q==6:h.at(x,y,z,weather)
def roof_course_variation(h,kind='slate'):
    # Coherent patches over courses using same material family and state
    # geometry. Color changes are subtle; orientation/half remains exact.
    for (x,y,z),(n,p) in list(h.b.items()):
        if y<5:continue
        q=(x//3+2*(z//4)+y//3)%11
        if kind=='slate' and q in(2,3):
            repl={'deepslate_tiles':'deepslate_bricks','deepslate_tile_stairs':'deepslate_brick_stairs','deepslate_tile_slab':'deepslate_brick_slab'}
        elif kind=='clay' and q==4:
            repl={'bricks':'mud_bricks','brick_stairs':'mud_brick_stairs','brick_slab':'mud_brick_slab'}
        elif kind=='wood' and q in(1,2):
            repl={'dark_oak_planks':'spruce_planks','dark_oak_stairs':'spruce_stairs','dark_oak_slab':'spruce_slab'}
        else:continue
        if n in repl:h.at(x,y,z,repl[n],**p)
def alpine_refined():
    h=House('alpine_jettied_l_cottage',15,15,['ALPINE','SNOW','TAIGA','BIRCH','VALLEY'],[29])
    rock='cobblestone';stone='stone_bricks';beam='stripped_spruce_log';wall='spruce_planks';floor='spruce_planks';roof='deepslate_tiles';rs='deepslate_tile_stairs';rl='deepslate_tile_slab'
    # Authentic broad low chalet, 11-wide main volume, full balcony facing
    # street, sheltered lower service volume. Broad roof projects well clear
    # of wall and balcony, not a narrow towering medieval gable.
    h.floor(-7,3,0,13,floor,rock);h.floor(3,7,7,14,floor,rock)
    h.walls(-7,3,0,13,1,3,rock)
    for x in(-7,3):
        for z in(0,13):
            h.box(x,1,z,x,3,z,'polished_andesite')
    h.door(0,1,0,'dark_oak')
    for x in(-1,1):h.box(x,1,0,x,2,0,'stone_bricks')
    h.log(0,3,0,'stripped_dark_oak_log','x')
    for x in(-5,-3,2):
        h.win(x,2,0,1,1,sill='stone_brick_slab',head='stone_brick_stairs',shutters=True)
    for z in(3,8,11):h.win(-7,2,z,1,1,'side',-1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(-4,2,13,1,1,out=1,sill='stone_brick_slab',head='stone_brick_stairs')
    h.win(-2,2,13,1,1,out=1,sill='stone_brick_slab',head='stone_brick_stairs')
    # Balcony/gallery across the FRONT, a usable room extension; exposed
    # cantilever joists and diagonal consoles supporting actual occupied deck.
    h.floor(-7,3,0,13,floor,y=4)
    h.floor(-7,3,-2,-1,floor,y=4)
    h.walls(-7,3,0,13,5,7,wall,beam)
    for x in range(-7,4):
        h.log(x,4,-2,beam,'z' if x in(-7,-4,-1,3) else 'x')
        if x in (-7,-4,-1,3):
            h.stair(x,3,-1,'spruce_stairs',S,'top');h.stair(x,3,-2,'spruce_stairs',S,'top')
            if x in(-7,3):h.at(x,0,-2,stone);h.log(x,1,-2,beam);h.log(x,2,-2,beam);h.log(x,3,-2,beam)
        directions=[]
        if x>-7:directions.append(W)
        if x<3:directions.append(E)
        if x in(-7,3):directions.append(S)
        h.fence(x,5,-2,'spruce',*directions)
    h.fence(-7,5,-1,'spruce',N,S);h.fence(3,5,-1,'spruce',N,S)
    # rail ends actually connect to the house wall, no decorative floating arm.
    h.door(0,5,0,'spruce')
    h.win(-6,5,0,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(-3,5,0,2,2,sill='dark_oak_slab',head='dark_oak_stairs')
    h.win(2,5,0,1,2,sill='dark_oak_slab',head='dark_oak_stairs',shutters=True)
    for x in(-7,-4,1,3):
        for y in(5,6):
            if h.b.get((x,y,0),('',{}))[0]=='spruce_planks':h.at(x,y,0,'white_terracotta')
    h.at(-6,5,-1,'spruce_planks');h.pot(-6,6,-1,'poppy')
    for z in(3,7,11):
        h.win(-7,5,z,1,2,'side',-1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.win(3,5,2,1,2,'side',1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    # Structural horizontal wall log bands and light gable vent, contrasted
    # by deep slate eave/ridge rather than repetitive vertical full beams.
    for z in range(1,13):
        h.log(-7,7,z,beam,'z');h.log(3,7,z,beam,'z')
    for x in range(-7,4):h.log(x,7,0,beam,'x')
    shallow_roof(h,-7,3,0,13,8,roof,rs,rl,'spruce_planks','dark_oak_slab',over=2)
    # Low, separate stone/timber utility wing with connected room and its own
    # rafter roof meeting main wall below second floor, not decorative annex.
    h.walls(3,7,7,14,1,3,'spruce_planks',beam)
    h.box(3,1,9,3,2,10,None);h.door(3,1,9,'spruce',E)
    h.win(5,2,7,1,1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.win(7,2,11,1,1,'side',1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.gable(4,7,7,14,4,roof,rs,rl,'spruce_planks',axis='u',trim='spruce_stairs')
    # Clear approach stone steps, sheltered wood store bench and planted yard.
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.at(-4,0,-1,stone);h.at(-4,1,-1,'barrel',facing=N,open=False)
    h.at(-6,0,-1,stone);h.pot(-6,1,-1,'poppy')
    h.log(3,3,-1,beam,'z');h.lamp(3,2,-1,True)
    h.log(-7,3,-1,beam,'z');h.lamp(-7,2,-1,True)
    for x,z in((5,2),(6,2),(5,3)):
        h.at(x,0,z,'mossy_cobblestone');h.pot(x,1,z,'fern' if z==2 else 'poppy')
    for x in (4,5,6):
        h.log(x,0,5,beam,'x')
        h.log(x,1,5,beam,'x')
    h.slab(4,2,5,'spruce_slab');h.slab(5,2,5,'spruce_slab');h.slab(6,2,5,'spruce_slab')
    # Main kitchen under stone hearth with real ventilating chimney.
    h.chimney(-6,11,12,'stone_bricks','stone_brick_wall')
    h.at(-5,1,11,'furnace',facing=N,lit=False);h.at(-4,1,11,'crafting_table')
    h.at(6,1,11,'barrel',facing=W,open=False);h.chest(6,1,13,W)
    h.stairrun(-5,4)
    h.bed(-4,5,11,'red',S);h.bed(1,5,11,'white',S);h.chest(-5,5,2,S)
    h.chest(-5,1,12)
    h.lamp(-2,7,5,True);h.log(-2,8,5,beam,'x')
    # Balcony breakfast nook without blocking centre door lane.
    h.fence(-5,5,-1,'spruce');h.slab(-5,6,-1,'spruce_slab')
    h.stair(-4,5,-1,'spruce_stairs',W)
    weather_and_plinth(h);roof_course_variation(h,'slate')
    return h

def fishery_refined():
    h=House('coastal_fishery_with_net_shed',13,15,['COAST','ATLANTIC','MARSH','VALLEY','TAIGA'],[20])
    # A true low broad fisherman's longhouse, rough stone at ground, worn
    # vertical boards. Large open side working/boat shed and real quay deck.
    stone='mossy_cobblestone';beam='stripped_spruce_log';roof='dark_oak_planks';rs='dark_oak_stairs';rl='dark_oak_slab'
    h.floor(-6,1,0,14,'spruce_planks','cobblestone');h.floor(1,6,3,11,'spruce_planks','cobblestone')
    h.walls(-6,1,0,14,1,3,'spruce_planks','stripped_spruce_log')
    for x in range(-6,2):
        h.at(x,1,0,'cobblestone')
        if x in(-6,-3,1):h.log(x,2,0,beam);h.log(x,3,0,beam)
    h.door(0,1,0,'spruce')
    h.win(-5,2,0,1,1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    h.win(-3,2,0,1,1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    for z in(3,8,11):h.win(-6,2,z,1,1,'side',-1,sill='spruce_slab',head='spruce_stairs',shutters=True)
    # weathered tall vertical boarding at gable ends, low roof, not a second
    # storey imitation of merchant townhouse.
    shallow_roof(h,-6,1,0,14,4,roof,rs,rl,'spruce_planks','spruce_slab',over=1)
    h.pane(-3,5,0);h.log(-4,5,0,beam)
    # Side open net shed extends from actual lower main eave; no fake facade.
    for z in(3,7,11):
        h.at(6,0,z,'cobblestone')
        for y in range(1,4):h.log(6,y,z,beam)
        h.stair(6,3,z,'spruce_stairs',W,'top')
    h.box(1,1,5,1,2,6,None);h.box(1,1,9,1,2,10,None)
    for x in range(1,8):
        units=max(8,11-(x-1));y=units//2;half='top' if units%2 else 'bottom'
        for z in range(2,13):
            h.slab(x,y,z,'spruce_slab' if z in(2,12) or x==7 else 'dark_oak_slab',half)
            if x>1:h.at(x,y-1,z,'dark_oak_planks')
    for z in(3,7,11):h.log(6,3,z,beam,'z')
    # Long working deck facing open yard, grounded timber piles, racks and
    # storage clusters keep walking lane open. Real role identification.
    for z in range(1,12):
        h.at(6,0,z,'spruce_planks');h.at(6,-1,z,'mossy_cobblestone')
    for x,z in((3,4),(4,4),(5,4),(5,10)):
        h.at(x,1,z,'barrel',facing=N,open=False)
    h.at(3,1,10,'smoker',facing=N,lit=False);h.chest(4,1,10,W)
    # Hanging nets/rack visually light, three horizontal trapdoor lattices
    # tied to grounded exterior posts and beam. Open shed stays walkable.
    for z in(6,8):
        h.log(5,1,z,beam);h.log(5,2,z,beam);h.log(5,3,z,beam)
    for z in range(6,9):h.log(5,4,z,beam,'z')
    for z in(6,7,8):h.trap(4,2,z,'oak',E,open=True)
    h.fence(4,3,6,'spruce',S);h.fence(4,3,7,'spruce',N,S);h.fence(4,3,8,'spruce',N)
    h.log(6,4,3,beam,'z');h.lamp(6,3,3,True)
    # open front landing beyond door, low stone step with goods outside
    h.stair(0,0,-1,'stone_brick_stairs',S)
    h.at(-4,0,-1,'mossy_cobblestone');h.at(-4,1,-1,'barrel',facing=N,open=False)
    h.at(-5,0,-1,'spruce_planks');h.slab(-5,1,-1,'spruce_slab')
    h.log(2,0,1,beam,'z');h.log(3,0,1,beam,'z');h.log(4,0,1,beam,'z')
    for x in(3,5):
        h.at(x,0,2,'mossy_cobblestone');h.log(x,1,2,beam);h.log(x,2,2,beam)
    for x in range(3,6):h.log(x,3,2,beam,'x')
    h.trap(4,2,2,'spruce',N,open=True);h.trap(5,2,1,'spruce',N,open=True)
    h.at(3,1,1,'barrel',facing=N,open=False)
    h.chimney(-5,12,8,'cobblestone','cobblestone_wall')
    # Living cabin genuinely occupied at ground level, bed, stove, bench.
    h.at(-4,1,10,'furnace',facing=N,lit=False);h.at(-3,1,10,'crafting_table')
    h.bed(-4,1,5,'blue',S);h.chest(-4,1,13,E);h.at(-2,1,12,'barrel',facing=N,open=False)
    h.log(-2,4,6,beam,'x');h.lamp(-2,3,6,True)
    weather_and_plinth(h);roof_course_variation(h,'wood')
    return h

def merchant_refined():
    h=merchant()
    # Coherent layered masonry, real lower shop display in shadowed arcade,
    # upper rooms remain the tall jettied mass. Side dormer now visibly reads
    # as a smaller perpendicular roof attached to tile roof.
    weather_and_plinth(h);roof_course_variation(h,'clay')
    for x in(-6,-2):h.at(x,3,-3,'dark_oak_planks')
    # darker, continuous shingle ridge; tile cap is still solidly supported.
    ridge=max(y for (x,y,z),(n,p) in h.b.items() if n=='brick_slab')
    for (x,y,z),(n,p) in list(h.b.items()):
        if y>=ridge-1 and n=='brick_slab':h.slab(x,y,z,'dark_oak_slab',p.get('type','bottom'))
    for x in(-5,-3):
        h.at(x,0,-1,'stone_bricks')
    h.at(-5,1,-1,'barrel',facing=N,open=False)
    h.at(-3,1,-1,'spruce_planks');h.pot(-3,2,-1,'fern')
    # signboard as clearly supported real horizontal projecting panel plus
    # banner backed by solid timber. No floating freestanding pasted sign.
    h.log(-1,3,-1,'stripped_dark_oak_log','z')
    h.at(-1,2,-2,'red_wall_banner',facing=N)
    h.log(-1,2,-1,'stripped_dark_oak_log')
    # Reduce over-thick toy framing by using a recessed lighter timber field
    # between windows and genuine exposed peg/beam courses.
    for y in(5,9):
        z=-1 if y==5 else -2
        for x in(-4,-1):
            h.log(x,y,z,'stripped_spruce_log')
    # Low stone landing on street, deliberately soften lower stone corners.
    h.stair(-6,0,-1,'stone_brick_stairs',S)
    h.stair(2,0,-1,'stone_brick_stairs',S)
    # One utility doorway with visible head lintel at base of rear wing.
    h.log(2,3,7,'stripped_dark_oak_log','z')
    return h

def planter(h,x,y,z,wood='spruce',front=N):
    # Authentic small planter: contiguous timber box with thin trapdoor
    # sides and supported pots, no solitary pot floating in street.
    h.at(x,y,z,'spruce_planks');h.pot(x,y+1,z,'poppy')
    dz=-1 if front==N else 1
    h.trap(x,y,z+dz,wood,front,open=True)
def banner(h,x,y,z,color='red',front=N):
    # Actual wall banner, backed by supported full timber/masonry.
    h.at(x,y,z,color+'_wall_banner',facing=front)
def polished(fn):
    h=fn()
    weather_and_plinth(h)
    roof_course_variation(h,'slate' if 'chapel' in h.id or 'inn' in h.id else 'clay')
    if h.id=='brick_oven_bakery_and_shop':
        h.at(-5,0,-1,'stone_bricks') # full block under actual pastry display
        for x in(2,5):h.at(x,3,-2,'dark_oak_planks') # canopy meets both posts
        # A practical sheltered fuel pile outside the brick oven room.
        for x in (4,5):
            for z in (12,13):
                h.log(x,0,z,'stripped_spruce_log','x');h.log(x,1,z,'stripped_spruce_log','x')
        for x in (4,5):
            for z in (12,13):h.slab(x,2,z,'dark_oak_slab','top')
        h.at(-1,2,-1,'brown_wall_banner',facing=N)
        h.at(-1,2,0,'stripped_dark_oak_log')
        h.log(5,4,-1,'stripped_dark_oak_log','z');h.lamp(5,3,-1,True)
        h.at(3,0,-1,'barrel',facing=N,open=False)
    elif h.id=='three_wing_hillside_inn':
        for x in(-1,3):h.at(x,3,-3,'dark_oak_planks') # canopy meets both posts
        # Readable social façade: big sheltered benches and short display
        # board. Sign board attached to full support, no random ground poles.
        h.stair(-6,1,-1,'spruce_stairs',S);h.stair(-5,1,-1,'spruce_stairs',S)
        h.at(-7,0,-1,'stone_bricks');planter(h,-7,1,-1)
        h.log(2,4,-1,'stripped_dark_oak_log','z');h.lamp(2,3,-1,True)
        h.at(3,2,-1,'red_wall_banner',facing=N)
        h.at(3,2,0,'stripped_dark_oak_log')
        # Practical common-hall forecourt display seating near entry.
        h.stair(5,1,-1,'spruce_stairs',S);h.stair(6,1,-1,'spruce_stairs',S)
        h.at(7,0,-1,'stone_bricks');planter(h,7,1,-1)
        # Rafter corbels at deep front eaves, coherent wood/clay accents.
        for x in(0,3,6,8):
            h.log(x,4,-1,'stripped_dark_oak_log','z')
            h.stair(x,3,-1,'dark_oak_stairs',S,'top')
    elif h.id=='stone_chapel_with_offset_bell_tower':
        # Width from stone buttresses is intentional: lower flights step back
        # in two courses, with dress stone cap rather than blank vertical box.
        for x,dx in((-8,-1),(-4,1)):
            for z in(3,7):
                xx=x+dx
                h.box(xx,-1,z,xx,2,z,'andesite');h.at(xx,3,z,'stone_bricks')
                h.stair(xx,4,z,'stone_brick_stairs',E if dx<0 else W)
        # Tall narrow recessed lancets, stone lintel and half-depth sill.
        for x,out in((-4,-1),(7,1)):
            for z in(3,8,11):
                h.slab(x+out,1,z,'stone_brick_slab','top')
                h.stair(x+out,6,z,'stone_brick_stairs',E if out<0 else W,'top')
        # Graduated masonry footing around bell-tower base and spire finial.
        for z in range(3,8):
            h.at(-9,0,z,'mossy_stone_bricks' if z in(3,7) else 'stone_bricks')
        h.at(-6,24,5,'iron_bars',north=False,east=False,south=False,west=False,waterlogged=False)
        # Decorative narrow banners beside actual arched nave entry.
        h.at(-3,4,-1,'blue_wall_banner',facing=N);h.at(-3,4,0,'stone_bricks')
        h.at(5,4,-1,'yellow_wall_banner',facing=N);h.at(5,4,0,'stone_bricks')
    elif h.id=='merchant_guildhall_and_council_tower':
        # Civic hall with restrained flag pair and carved stepped pediment.
        h.at(-4,4,-1,'blue_wall_banner',facing=N);h.at(-4,4,0,'stone_bricks')
        h.at(6,4,-1,'red_wall_banner',facing=N);h.at(6,4,0,'stone_bricks')
        for x in(-2,3):
            h.stair(x,10,-1,'stone_brick_stairs',S,'top')
        # Side tower dressed corners break monotone mass into structural bays.
        for x,z in((-9,4),(-9,12),(-5,4),(-5,12)):
            for y in(1,2,5,6,9,10):h.at(x,y,z,'polished_andesite')
        h.at(5,0,-2,'stone_bricks');planter(h,5,1,-2)
    elif h.id=='paired_gable_courtyard_townhouse':
        # Real braces and planter on two distinct recessed façades, front
        # gatehouse lantern attached to its roof beam. More shadow-depth.
        h.log(0,4,-1,'stripped_dark_oak_log','z');h.lamp(0,3,-1,True)
        h.at(-5,0,-1,'stone_bricks');planter(h,-5,1,-1)
        h.at(4,0,0,'stone_bricks');planter(h,4,1,0)
        for x in(-6,-3):
            h.log(x,4,-2,'stripped_dark_oak_log','z')
    return h
if __name__=='__main__':
    for fn in (alpine_refined,fishery_refined,merchant_refined,lambda:polished(inn),lambda:polished(chapel),lambda:polished(bakery),lambda:polished(guildhall),lambda:polished(courtyard_townhouse)):
        obj=fn();out=obj.export()
        print(out['id'],obj.w,obj.d,'height',out['height'],'blocks',len(obj.b),'states',len(out['palette']),'ground',len(obj.mask),'spawn',obj.spawn)
