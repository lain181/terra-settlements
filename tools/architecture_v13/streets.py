"""Exhibition streets made of the exact catalogue models plus a designed landscape."""
import random
from math import sin
from build import FILES, ASSETS, Home, N, S, E, W, STONE, BEAM
import json


def read(i,root=ASSETS):
    d=json.loads((root/FILES[i]).read_text())
    return {(x,y,z):(d['palette'][j]['Name'][10:],d['palette'][j].get('Properties',{}))
            for x,y,z,j in zip(*[iter(d['blocks'])]*4)}


def scene(kind,root=ASSETS):
    rnd=random.Random(823)
    land=Home(kind,99,66,[],[])
    pine=kind=='alps'
    water=kind in ('canal','port')
    def tree(x,z,height):
        for u in (-1,0,1):
            for v in (-1,0,1):
                land.at(x+u,0,z+v,'rooted_dirt')
        def crown(cx,y,cz,w):
            r=int(w+.8)
            for u in range(-r,r+1):
                for v in range(-r,r+1):
                    if u*u+v*v>w*w+rnd.uniform(-1.6,1.8):
                        continue
                    leaf='spruce_leaves' if pine else rnd.choice(['oak_leaves','oak_leaves','dark_oak_leaves'])
                    land.at(cx+u,y,cz+v,leaf,persistent=True,distance='1')
        if pine:
            for i in range(height-3):
                crown(x,height-i,z,.45+i*.22-(i%3)*.33)
        else:
            for u,v,dy in [(1,0,1),(-1,1,0),(0,-1,-1)]:
                for k,r in enumerate([1.5,2.4,2.1,1]):
                    crown(x+u,height+dy+k-3,z+v,r)
                land.log(x+u,height-3,z+v,'oak_log')
        land.post(x,z,1,height-2,'spruce_log' if pine else 'oak_log')
        for u,v in [(1,0),(0,1),(-1,0),(1,1),(-1,-1)]:
            if rnd.random()<.6:
                land.at(x+u,1,z+v,'azalea_leaves',persistent=True)
    def light(x,z):
        land.at(x,1,z,'chiseled_stone_bricks')
        land.box(x,2,z,x,4,z,'dark_oak_fence')
        land.log(x,5,z,BEAM,'x')
        for s in (-1,1):
            land.stair(x+s,5,z,'dark_oak_stairs',W if s==1 else E,'top')
            land.lamp(x+s,4,z,True)
        land.slab(x,6,z,'dark_oak_slab')
    if kind=='canal':
        lots=[(2,-28,1),(4,-18,0),(99,-10,0),(104,-2,0),(125,7,0),(122,17,0),(72,26,1)]
        trees=[(-25,-6,9),(12,-7,11),(28,-5,9),(-14,17,15),(9,17,12)]
        lights=[(-14,-7),(3,-7),(23,-7)]
    elif kind=='port':
        lots=[(129,-29,2),(82,-16,1),(64,-5,0),(65,7,2),(75,19,0),(66,29,1)]
        trees=[(-22,5,11),(13,6,9),(25,12,10)]
        lights=[(-12,-5),(3,-5),(21,-5)]
    elif pine:
        lots=[(81,-20,4),(79,0,0),(126,18,3)]
        trees=[(-29,4,19),(-14,0,14),(-10,6,20),(-8,12,16),(8,9,14),
               (12,12,21),(27,1,15),(26,-5,9),(-26,-6,11),(-11,-10,8),(20,-8,9)]
        trees+=[(x,20,rnd.randint(12,21)) for x in range(-30,32,4)]
        lights=[]
    else:
        lots=[(88,-27,2),(67,-15,1),(87,-3,0),(94,9,1),(3,20,0),(124,31,2)]
        lights=[(-11,-6),(15,-6)]
        trees=[(-22,-7,9),(24,-6,10),(-9,12,13),(14,8,11)]
    for x in range(-37,38):
        for z in range(-37 if water else -24,24):
            if water and z<-9:
                land.at(x,-3,z,'gravel')
                land.box(x,-2,z,x,-1,z,'water',level='0')
                continue
            if pine:
                path=abs(z+6-2*sin(.14*x))<1.6 or any(abs(x-u)<=1 and -6<=z<=v for _,u,v in lots)
                mat=rnd.choice(['dirt_path','gravel','coarse_dirt']) if path else 'grass_block'
                if not path and rnd.random()<.20:
                    land.at(x,1,z,rnd.choice(['short_grass']*6+['dandelion','poppy','azure_bluet']))
            elif z>=1:
                mat='grass_block'
            elif z==-9 or z==-3:
                mat=STONE
            elif -8<=z<=-4:
                mat=rnd.choice(['andesite','cobblestone','andesite','tuff','stone'])
            else:
                mat=rnd.choice(['stone_bricks','stone_bricks','polished_andesite'])
            land.at(x,0,z,mat)
            land.at(x,-1,z,'dirt' if pine else STONE)
            if water and z==-9:
                land.box(x,-3,z,x,-1,z,'mossy_stone_bricks')
            if z==-8 and not pine:
                land.slab(x,1,z,'stone_brick_slab')
    if water:
        for x in range(-36,37,5):
            land.post(x,-10,-3,1,'spruce_log')
            land.slab(x,2,-10,'dark_oak_slab')
        for start,end,depth in ([(-21,-14,5),(16,25,5)] if kind=='canal' else [(-32,32,4),(-15,-12,16),(5,9,11),(23,27,15)]):
            for x in range(start,end+1):
                for i in range(1,depth+1):
                    land.at(x,0,-9-i,'spruce_planks')
                    if x in (start,end) and (i%4==0 or i==depth):
                        land.post(x,-9-i,-3,1,'spruce_log')
                if x in (-30,-19,-8,1,13,22,29):
                    land.at(x,1,-11,'barrel')
                    land.at(x+1,1,-11,'barrel')
                    if x%8==0:
                        land.at(x,2,-11,'barrel')
    if water:
        # Flat-bottomed tenders, benches, oarlocks, mooring posts.
        for cx,cz in ([(8,-14),(-12,-19)] if kind=='canal' else [(-6,-18),(16,-16)]):
            for x in range(-4,5):
                land.at(cx+x,-1,cz,'dark_oak_planks')
                if abs(x)==4:
                    land.stair(cx+x,0,cz,'spruce_stairs',W if x<0 else E)
                else:
                    land.at(cx+x,0,cz,'spruce_slab' if x in (-2,1) else 'air')
                    for side in (-1,1):
                        land.at(cx+x,-1,cz+side,'dark_oak_planks')
                        land.stair(cx+x,0,cz+side,'spruce_stairs',N if side<0 else S)
            land.at(cx+3,0,cz,'barrel')
            land.lamp(cx+3,1,cz)
    if kind=='port':
        # Treadwheel jib on the landing, a hanging load clear of the boat.
        land.post(8,-16,1,10)
        land.post(8,-15,1,9)
        for x in range(2,11):
            land.log(x,9,-16,BEAM,'x')
        for d in range(1,5):
            land.log(8-d,4+d,-16,BEAM)
            land.stair(8-d,5+d,-16,'spruce_stairs',W)
        land.box(2,4,-16,2,8,-16,'iron_chain',axis='y')
        land.at(2,3,-16,'barrel')
        for x in (9,10):
            land.at(x,8,-16,'polished_andesite')
        for u,v in [(0,2),(1,2),(-1,2),(0,-2),(1,-2),(-1,-2),(2,0),(2,1),(2,-1),(-2,0),(-2,1),(-2,-1)]:
            land.at(8,4+u,-16+v,'spruce_planks')
        for z in range(-17,-14):
            land.log(8,4,z,BEAM,'z')
    if not pine:
        for x in (-33,-22,-9,6,16,30):
            z=-4 if kind=='guild' else -6
            land.at(x,1,z,'barrel')
            land.at(x+1,1,z,'flowering_azalea_leaves',persistent=True)
            land.at(x,2,z,'potted_fern')
    if kind=='guild':
        for x in (-18,-4,8):
            for u in (-2,2):
                land.post(x+u,-9,1,3)
                land.post(x+u,-11,1,3)
            for u in range(-2,3):
                wool='white_wool' if u%2 else ('red_wool' if x==-4 else 'green_wool')
                for v in (-9,-10,-11):
                    land.at(x+u,4+(v==-10),v,wool)
                    if v==-10:
                        land.at(x+u,4,v,'dark_oak_planks')
                land.at(x+u,1,-10,'barrel')
                if abs(u)<2:
                    land.at(x+u,2,-10,'melon' if u else 'pumpkin')
    for placement in trees:
        tree(*placement)
    for x,z in lights:
        light(x,z)
    if pine:
        for s in (-1,1):
            for x in range(2,9):
                land.fence(s*x,1,-4,'spruce',E,W)

                land.at(s*x,2,-3,'poppy' if x%2 else 'dandelion')
                land.at(s*x,1,-3,'grass_block')
            land.lamp(s*2,2,-4)
    built=set()
    for i,dx,dz in lots:
        data=read(i,root)
        for (u,y,v),q in data.items():
            pos=(u+dx,y,v+dz)
            if root==ASSETS:
                assert pos not in built,(i,pos)
            built.add(pos)
            land.b[pos]=q
    return land.b


def city():
    """Flat fixture dump from Survey 105/6. Hand-picked field and street materials."""
    from pathlib import Path
    from functools import lru_cache
    cached=lru_cache(None)(read)
    ids={name[:-5]:i for i,name in enumerate(FILES)}
    dirs=(N,E,S,W)
    streets=Path(__file__).with_name('105-6.txt').read_text().splitlines()
    result={(x,0,z):('grass_block',{}) for x in range(-102,103) for z in range(-102,103)}
    for line in streets:
        c=line.split()
        if c[0]!='c':
            continue
        x,y,z,t=map(int,c[1:])
        assert y==80
        if t==5:
            result[x,0,z]='farmland',{'moisture':'7'}
            result[x,1,z]='wheat',{'age':'7'}
        elif t==8:
            result[x,0,z]='spruce_slab',{'type':'bottom','waterlogged':'true'}
        else:
            result[x,0,z]={1:'andesite',2:'stone_bricks',9:'coarse_dirt'}[t],{}
    occupied=set()
    for line in streets:
        c=line.split()
        if c[0]!='b':
            continue
        x,y,z,rotation,role,w,d=map(int,c[1:8])
        assert y==80
        if role==11:
            continue
        mirrored=c[8].endswith('_mirrored')
        def rotate(k):
            if k in dirs:
                return dirs[(rotation+dirs.index(k)*(-1 if mirrored else 1))%4]
            return k
        for (u,height,v),(block,props) in cached(ids[c[8].removesuffix('_mirrored')]).items():
            if mirrored:
                u=-u
            for _ in range(rotation):
                u,v=-v,u
            key=x+u,height,z+v
            if block in ('air','structure_void'):
                continue
            assert key not in occupied,(c,key)
            occupied.add(key)
            state={rotate(k):rotate(value) for k,value in props.items()}
            if rotation%2 and state.get('axis') in ('x','z'):
                state['axis']='x' if state['axis']=='z' else 'z'
            if mirrored:
                for k in ('hinge','shape','type'):
                    if k in state:
                        state[k]=state[k].replace('left','@').replace('right','left').replace('@','right')
            result[key]=(block,state)
    return result
