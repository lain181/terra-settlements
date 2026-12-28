"""0.13 civic interventions above the original occupied floors."""
from build import Lot, BEAM, STONE, LIME, PLASTER, N, E, S, W
from streets import read
COPPER='waxed_oxidized_cut_copper'
GOLD='yellow_terracotta'


def spire(h,x,z,start,radii,skin=COPPER):
    for y,r in enumerate(radii,start):
        for u in range(-r,r+1):
            for v in range(-r,r+1):
                if r>0 and abs(u)+abs(v)>r+r//2:
                    continue
                h.at(x+u,y,z+v,'deepslate_tiles' if y==start or r>1 and u*v==0 else skin)
    y=start+len(radii)
    h.at(x,y,z,GOLD)
    return y


def belvedere(h,c,z,bottom,top,r,stone):
    for x in range(c-r,c+r+1):
        for v in range(z-r,z+r+1):
            dx,dz=abs(x-c),abs(v-z)
            if dx==dz==r:
                continue
            h.at(x,bottom,v,stone)
            h.at(x,top,v,stone)
            if max(dx,dz)==r:
                if min(dx,dz)==r-1:
                    h.box(x,bottom+1,v,x,top-1,v,stone)
                else:
                    h.at(x,top-1,v,STONE)
                    h.at(x,bottom+1,v,'stone_brick_wall',up=True)
    h.log(c,top-1,z,BEAM,'x')
    h.at(c,top-2,z,'bell',facing=N,attachment='ceiling',powered=False)


def church(h):
    # The north-west tower ends in an open octagonal bell chamber.
    # Across the rose, a tall needle retains the old western cross.
    y=30 if h.n==140 else 25
    h.box(-13,y,-1,-5,50,7,None)
    belvedere(h,-9,3,y,y+6,3,LIME)
    for x in (-12,-6):
        for z in (0,6):
            h.box(x,y,z,x,y+4,z,PLASTER)
            h.at(x,y+5,z,'stone_brick_wall',up=True)
            h.at(x,y+6,z,GOLD)
    cap=spire(h,-9,3,y+7,[3,2,2,1,1,0])
    h.at(-9,cap+1,3,'stone_brick_wall',up=True)
    h.at(-9,cap+2,3,GOLD)
    for x in (6,12):
        for z in (0,6):
            h.box(x,y,z,x,y+4,z,LIME)
            spire(h,x,z,y+5,[1,0,0])
    for s in (-1,1):
        for x in (s*5,s*13):
            for v in range(3,18,5):
                h.at(x,v,0,'chiseled_stone_bricks')
                h.box(x,v+1,0,x,v+3,0,LIME)
                h.stair(x,v+4,0,'stone_brick_stairs',S)


def hall(h):
    # Corner turrets carried by stepped brick corbels beyond the arcade.
    for sign in (-1,1):
        c=sign*11
        for y in range(11,15):
            for dx in (-1,0,1):
                h.box(c+dx,y,max(0,14-y),c+dx,y,3,'bricks')
        h.box(c-1,15,0,c+1,24,2,'bricks')
        for y in (16,20,24):
            h.box(c-1,y,0,c+1,y,2,LIME)
        for y in (17,21):
            h.pane_run(c,y,0,1,3)
            h.pane_run(c+sign,y,1,1,3,True)
            h.box(c,y,1,c,y+2,1,'ochre_froglight')
        spire(h,c,1,25,[2,2,1,1,1,0,0])
        for x in range(5,12):
            h.stair(sign*x,6,-1,'stone_brick_stairs',S,'top')
        for x in (4,8,12):
            h.box(sign*x,3,-1,sign*x,5,-1,'red_wool')
            h.at(sign*x,6,-1,'chiseled_stone_bricks')


def keep(h):
    # A two-level projecting guard chamber crowns the central arch.
    h.box(-3,10,-1,3,16,2,STONE)
    for y in (10,14,17):
        h.strap(-3,3,y,-1)
    for x in (-3,-1,1,3):
        h.post(x,-1,10,16)
        h.stair(x,9,-1,'dark_oak_stairs',S,'top')
        h.stair(x,10,-2,'dark_oak_stairs',S,'top')
    for x in (-2,0,2):
        h.pane_run(x,11,-1,1,3)
        h.pane_run(x,15,-1,1,2)
    h.box(-2,11,0,2,16,2,None)
    h.box(-2,14,0,2,14,2,'spruce_planks')
    h.box(-2,17,0,2,17,2,'spruce_planks')
    h.box(-2,10,0,-2,16,0,'ladder',facing=S)
    h.eaves(-3,3,-1,3,18,'z','deepslate_tile',LIME,'dark_oak',steep=True)
    h.pane_run(0,18,-1,1,3)
    h.strap(-2,2,21,-1)
    for side in (-1,1):
        # Paired projecting hoardings overlooking the flanking passages.
        for z in (11,18):
            c=side*15
            for v in range(z-2,z+3):
                h.log(c+side,7,v,BEAM,'x')
                h.stair(c+side,6,v,'spruce_stairs',W if side>0 else E,'top')
                h.at(c+side,8,v,'spruce_planks')
                h.slab(c+2*side,11,v,'dark_oak_slab')
                for i in range(-2,2):
                    h.at(c+i*side,11,v,'dark_oak_planks')
                if v%2==z%2:
                    h.post(c+side,v,8,10)
            h.box(c,7,z-1,c,9,z+1,None)


def tower(h):
    start=17 if h.n==135 else 13
    h.box(-5,start,-1,5,50,9,None)
    if h.n==118:
        for x in range(-4,5):
            for z in range(9):
                if abs(x)+abs(z-4)>6:
                    continue
                h.at(x,start,z,STONE)
                if abs(x)+abs(z-4)==6 or abs(x)==4 or abs(z-4)==4:
                    h.at(x,start+1,z,STONE)
                    if (x+z)%2==0:
                        h.at(x,start+2,z,'chiseled_stone_bricks')
        spire(h,-1,4,14,[2,2,2,1,1,0],'deepslate_bricks')
        h.post(2,3,14,21)
        h.box(3,20,3,4,21,3,'red_wool')
        return
    belvedere(h,0,4,start,start+5,4,'dark_oak_planks')
    for sign in (-1,1):
        for i in (-3,0,3):
            h.post(i,4+4*sign,start+1,start+4)
            h.post(4*sign,4+i,start+1,start+4)
    top=spire(h,0,4,start+6,[4,4,3,3,2,2,2,1,1,0],'deepslate_bricks')
    h.post(0,4,top+1,top+5)
    h.box(1,top+3,4,3,top+5,4,'red_wool')
    h.box(4,top+4,4,4,top+5,4,'red_wool')
    h.at(2,top+4,4,'yellow_wool')
    for x in (-3,3):
        for z in (1,7):
            spire(h,x,z,start+6,[1,1,0])


if __name__=='__main__':
    for i,func in [(110,tower),(118,tower),(135,tower),(136,keep),(119,church),(140,church),(141,hall)]:
        h=Lot(i)
        h.b=read(i)
        h.mask=set(map(tuple,h.meta['floor_mask']))
        func(h)
        h.save()
