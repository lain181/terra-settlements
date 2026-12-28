"""Six street studies. Buildings use their actual states from the catalogue."""
from craft import Home, ASSETS, FILES, read, BEAM, N, W, S, E
from math import sin
from random import Random
from pathlib import Path
import json
import sys
from streets import scene,city
from export import save

LOTS={
    'forge':[(25,-29,3),(33,-17,2),(22,-5,0),(23,7,1),(26,19,2),(31,31,1),(37,-1,17),(30,15,17)],
    'reed':[(41,-29,2),(43,-13,4),(44,0,0),(42,12,2),(40,27,4),(39,2,18),(45,-20,17)],
    'oasis':[(13,-29,2),(11,-17,0),(14,-6,2),(18,7,0),(15,19,2),(17,28,0),
             (16,-17,13),(21,-2,12),(19,16,15),(10,30,14)],
    'mill':[(36,-28,2),(34,-11,3),(109,4,1),(35,24,4),(32,-14,18),(37,15,19)],
    'croft':[(61,-28,3),(47,-12,1),(60,6,3),(76,22,1),(63,34,2)],
    'hall':[(78,-30,2),(69,-12,0),(121,11,2),(8,33,3)]
}


def study(kind,root=ASSETS):
    r=Random(864)
    h=Home(kind,91,67,[],[])
    lots=LOTS[kind]
    dry=kind in ('oasis','reed')
    town=kind in ('forge','hall')
    def tree(x,z,height):
        palm=kind=='oasis'
        pine=kind=='croft'
        if palm:
            for dx,dz in ((0,1),(0,-1),(1,0),(-1,0),(1,-1),(-1,-1),(1,1),(-1,1)):
                for j in range(4 if dx*dz else 5):
                    h.at(x+j*dx,height+1-max(0,j-2),z+j*dz,'jungle_leaves',persistent=True)
                h.at(x+dx,height,z+dz,'jungle_leaves',persistent=True)
            h.at(x,height+2,z,'jungle_leaves',persistent=True)
        else:
            for j in range(-height+3 if pine else -3,3):
                a=1+int((2-j)*.27) if pine else (4 if dry and j==-1 else 3 if j<1 else 2)
                if dry and j not in (-2,-1,0):
                    continue
                for u in range(-a,a+1):
                    for v in range(-a,a+1):
                        if u*u+v*v<=a*a+r.uniform(-2,2):
                            leaf='spruce' if pine else 'acacia' if dry else r.choice(['oak','oak','dark_oak','birch'])
                            h.at(x+u,height+j,z+v,leaf+'_leaves',persistent=True)
        wood='jungle_log' if palm else 'acacia_log' if dry else 'spruce_log' if pine else 'oak_log'
        h.post(x,z,1,height-1 if dry and not palm else height,wood)
    for x in range(-44,45):
        for z in range(-29,35):
            path=abs(z+6-1.9*sin(x/8))<=2 or any(abs(x-u)<=1 and -7<=z<=f for _,u,f in lots)
            if kind=='oasis':
                k=r.choice(['sandstone','smooth_sandstone','cut_sandstone']) if path else 'sand'
            elif town:
                k=r.choice(['stone','andesite','stone_bricks','cobblestone']) if z<0 else 'grass_block'
                if z in (-3,-10):
                    k='polished_andesite'
            else:
                k=r.choice(['dirt_path','gravel','coarse_dirt']) if path else 'grass_block'
                if not path and r.random()<.29 and z<0:
                    h.at(x,1,z,r.choice(['short_grass']*7+['poppy','dandelion','azure_bluet']))
            h.at(x,0,z,k)
            h.at(x,-1,z,'sandstone' if kind=='oasis' else 'dirt')
    if kind=='oasis':
        for x in range(-44,45):
            for z in range(-17,-11):
                if z in (-17,-12) or abs(x+1)<=2 or abs(x-18)<=1 or abs(x+22)<=2:
                    h.at(x,0,z,'smooth_sandstone')
                    if z in (-17,-12) and x%5==0:
                        h.at(x,1,z,'cut_sandstone')
                        h.lamp(x,2,z)
                else:
                    h.at(x,0,z,'water',level=0)
            if x%8==0:
                h.at(x,1,-3,'terracotta')
                h.pot(x,2,-3,'cactus')
        for p in [(-24,-2,12),(-11,-3,10),(-9,-4,7),(1,1,11),(15,-2,12),(25,-3,7),(-17,-18,13),(20,-18,11)]:
            tree(*p)
    else:
        for x in range(-42,43,5):
            tree(x,r.randint(26,29),r.randint(12,20))
        for x,z,t in {
            'forge':[(-25,-5,10),(-11,4,9),(14,-1,11),(25,0,9),(-21,-13,8),(31,-15,10)],
            'mill':[(-22,-3,10),(-4,3,9),(16,2,14),(36,0,9),(-29,-17,8)],
            'reed':[(-23,2,13),(-6,-3,9),(6,3,12),(23,0,10),(-17,-13,10),(16,-13,11)],
            'croft':[(-35,-4,15),(-21,1,14),(-4,9,18),(-3,13,12),(16,-1,16),(15,8,20),(27,7,11)],
            'hall':[(-21,-5,12),(-2,-4,9),(26,-6,13),(-36,-13,10),(33,-14,13)]
        }[kind]:
            tree(x,z,t)
    if kind=='mill':
        for x in range(-38,39):
            for z in range(-27,-11):
                if abs(x+2+3*sin(z/6))<2:
                    h.at(x,1,z,None)
                    h.at(x,0,z,'dirt_path')
                elif x%9==0:
                    h.at(x,1,z,None)
                    h.at(x,0,z,'water',level=0)
                else:
                    h.at(x,0,z,'farmland',moisture=7)
                    h.at(x,1,z,'wheat',age=r.choice([6,7,7,7]))
            if abs(x)>4:
                h.fence(x,1,-11,'spruce',E,W)
        for x in (-14,12,24):
            h.box(x,1,-10,x+2,1,-9,'hay_block',axis='z')
            h.at(x+1,2,-10,'hay_block')
    if town:
        for x in range(-36,37,10):
            h.at(x,1,-10,'chiseled_stone_bricks')
            h.box(x,2,-10,x,4,-10,'dark_oak_fence')
            h.box(x-1,5,-10,x+1,5,-10,BEAM,axis='x')
            for s in (-1,1):
                h.lamp(x+s,4,-10,True)
                h.slab(x+s,6,-10,'waxed_oxidized_cut_copper_slab')
            h.at(x,6,-10,'waxed_oxidized_cut_copper')
            for u in (x-2,x-1,x+1,x+2):
                h.at(u,1,-10,'flowering_azalea_leaves',persistent=True)
    if kind in ('croft','reed'):
        for x in range(-34,35):
            if min(abs(x-u) for _,u,_ in lots)>2:
                if kind=='croft':
                    h.at(x,1,-4,'mossy_cobblestone' if x%4 else 'tuff')
                else:
                    h.fence(x,1,-4,'acacia',E,W)
            if x%9==0:
                h.at(x,1,-3,'barrel')
                h.lamp(x,2,-3)
    used=set()
    for i,dx,dz in lots:
        for (x,y,z),state in read(i,root).items():
            pos=(dx+x,y,dz+z)
            assert pos not in used,(kind,i,pos)
            used.add(pos)
            h.b[pos]=state
    return h.b


def export(folder):
    manifest=[]
    for i,name in enumerate(FILES):
        m=json.loads((ASSETS/name).read_text())
        entry=save(folder/'catalogue'/name.replace('.json','.schem'),read(i))
        entry.update(source=m['source'],roles=m['roles'],edition=m.get('finish','0.13'))
        manifest.append(entry)
    for key in LOTS:
        manifest.append(save(folder/'streets'/(key+'.schem'),study(key)))
    for key in ('canal','guild','port','alps'):
        manifest.append(save(folder/'streets'/(key+'.schem'),scene(key)))
    manifest.append(save(folder/'streets'/'fort-105-6.schem',city()))
    (folder/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    for src,dst in [('SCHEMATICS.txt','README.txt'),('references.md','references.md')]:
        (folder/dst).write_bytes(Path(__file__).with_name(src).read_bytes())
    notice='LICENSE-Chekmate90-MIT.txt'
    (folder/notice).write_bytes((ASSETS/notice).read_bytes())


if __name__=='__main__':
    export(Path(sys.argv[1]))
