"""Small public buildings for the walk. z=0 is the public street."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'facades28'))
from workshop import House,KITS,A
SERIES=['haven ferry lakeshore hillfort pass clearing grange wayside priory',
        'fish freight grain wool timber metal mercers',
        'march guild customs see crown commons']

def ruin(h,i):
    # The surviving frame of the old gateway. The object behind it
    # tells why people first came to this part of the valley.
    k=h.k
    for s in (-1,1):
        for z in range(2,6):
            h.p(2*s,1,z,k.foot if z%3 else k.dress)
            if z==5 or z==3 and i%2:h.slab(2*s,2,z,k.stone)
        for y in range(1,6+(s==1)):
            h.p(s*2,y,1,k.foot if y%3 else k.dress)
        h.stair(s*2,1,0,k.stone,'south')
        h.stair(s,4,1,k.stone,'west' if s==1 else 'east',True)
        h.p(s*2,5,1,k.dress)
        h.slab(s*2,6,1,k.stone)
        if i in (0,1,2,5,6,7):
            h.p(s*2,4,1,h.beam)
            h.p(s*2,3,1,h.beam)
    for x in (-1,0,1):
        h.p(x,5,1,h.beam if i not in (3,4,8) else k.dress,**({'axis':'x'} if i not in (3,4,8) else {}))
        h.stair(x,6,1,k.stone,'east' if x<0 else 'west')
    if i in (0,1,2,7):
        h.stair(-1,5,0,h.j,'south',True)
        h.stair(1,5,0,h.j,'south',True)
        h.p(0,5,0,'waxed_exposed_chiseled_copper')
        for x in (-1,0,1):h.stair(x,6,0,h.j,'south')
    h.p(0,6,1,k.foot)
    h.p(0,7,1,'chiseled_stone_bricks' if not h.dry else 'chiseled_sandstone')
    h.slab(0,8,1,k.stone)
    h.p(0,4,1,'bell',facing='north',attachment='ceiling')
    h.p(2,5,0,'red_wall_banner',facing='north')
    h.p(-2,4,0,h.beam,axis='z')
    h.lamp(-2,3,0)
    if i in (0,1,2):
        # Quay crane, chain ferry or two reed beds round a flood gauge.
        for x in (-1,1):
            for y in range(1,3+(x==-1)):h.p(x,y,5,h.beam)
            h.p(x,1,4,('smoker','crafting_table','packed_mud')[i])
        if i==2:
            for y in range(1,6):h.p(0,y,5,'calcite' if y%2 else 'red_terracotta')
            for x in (-1,1):h.p(x,2,4,'potted_bamboo')
        elif i==0:
            for y in range(4,8):h.p(-1,y,5,h.beam)
            for x in range(-2,2):h.p(x,7,5,h.beam,axis='x')
            for y in range(4,7):h.p(1,y,5,'iron_chain',axis='y')
            h.p(1,3,5,'lantern',hanging=True)
            h.p(0,1,5,'composter',level=3)
        else:
            for x in (-1,1):h.p(x,3,5,h.beam)
            h.p(0,3,5,'iron_chain',axis='x')
            h.p(0,1,5,h.panel)
            h.p(0,2,5,'grindstone',face='floor',facing='north')
    if i in (3,4,8):
        for x in (-1,0,1):
            peak=(5,4,7)[(3,4,8).index(i)]
            for y in range(1,peak+1-(x==1)-(x==-1)*2):
                h.p(x,y,5,k.dress if y%3 else k.foot)
            if i==8:h.p(x,3,4,'yellow_stained_glass_pane' if x else 'red_stained_glass_pane')
        if i==3:
            h.p(-1,4,5,k.foot)
            h.p(-1,5,5,k.foot)
            h.p(0,6,5,k.foot)
            h.p(-1,6,5,k.foot)
            h.p(0,1,4,'anvil')
        if i==4:
            h.p(0,5,5,'lantern')
            h.p(0,1,4,'cartography_table')
            h.p(1,2,5,h.beam,axis='x')
        if i==8:
            h.p(0,1,4,'lectern',facing='north')
            for s in (-1,1):
                h.p(s,1,4,k.dress)
                h.p(s,2,4,'candle',candles=3,lit=True)
    if i==5:
        for y in range(1,8):h.p(-1,y,4,h.beam)
        for y in range(5,9):
            for x in range(-2,3):
                for z in range(3,6):
                    if abs(x+1)+abs(z-4)+abs(y-6)<4 and h.name(x,y,z)=='air':h.foliage(x,y,z)
        h.p(1,1,4,h.beam);h.p(1,2,4,'potted_fern')
    if i==6:
        for x in (-1,0,1):
            for z in (4,5):h.p(x,1,z,'hay_block',axis='z')
            h.p(x,2,5,'hay_block')
            for z in (3,4,5):
                if x:h.stair(x,4,z,h.j,'east' if x<0 else 'west')
                else:
                    h.p(0,4,z,h.beam,axis='z')
                    h.slab(0,5,z,h.j)
        for s in (-1,1):
            for y in range(2,4):h.p(s, y,4,h.beam)
            h.p(s,2,5,h.beam)
    if i==7:
        for s in (-1,1):
            h.stair(s,1,4,h.j,'south')
            for y in range(1,4):h.rail(s,y,5)
        for x in range(-2,3):h.p(x,4,5,h.beam,axis='x')
        h.lamp(0,3,5)
        h.p(0,1,5,'cartography_table')
    h.p(1,1,1,k.dress)
    h.pot(1,2,1)

def court(h,i):
    k=h.k
    for s in (-1,1):
        for z in (1,5):
            for y in range(1,5+(i%2)):h.p(s*2,y,z,h.beam if y!=1 else k.foot)
            h.p(s*2,4,z,h.beam,axis='z')
        for z in range(1,6):h.p(s*2,4,z,h.beam,axis='z')
        for z in range(2,5):h.rail(s*2,1,z)
        h.p(s*2,4,0,'green_wall_banner',facing='north')
        h.stair(s,3,1,h.j,'west' if s==1 else 'east',True)
        h.p(s,1,3,h.panel)
        h.p(s,1,4,h.panel)
        h.p(s,1,5,('smoker','cartography_table','composter','loom','crafting_table','blast_furnace','bookshelf')[i])
        h.p(s,2,4,('cauldron','lantern','hay_block','red_wool','flower_pot','anvil','decorated_pot')[i])
        if i in (0,5):
            for y in range(3,8+(s==1)):h.p(s,y,5,k.foot)
            h.p(s,2,5,'furnace',facing='north')
            h.slab(s,8+(s==1),5,k.stone)
    for x in range(-2,3):
        h.p(x,4,1,h.beam,axis='x')
        h.p(x,4,5,h.beam,axis='x')
        for z in range(6):
            if z==5 and abs(x)==1 and i in (0,5):continue
            y=5+int(abs(x)<2)+int(x==0 and i in (0,2,5))
            h.p(x,y,z,'green_wool' if (x%2==0) else ('yellow_wool' if h.dry else 'white_wool'))
            if z==0 and abs(x)<2:h.p(x,y-1,z,'green_wool' if x==0 else 'white_wool')
            if y>=6 and z in (1,5):h.p(x,5,z,h.panel)
    h.p(0,1,5,('smoker','bookshelf','hay_block','blue_wool',h.beam,'smithing_table','bookshelf')[i])
    h.p(0,2,5,'lantern')
    h.lamp(0,3,1)
    if i in (4,5):h.p(1,1,1,'crafting_table')
    else:h.p(1,1,1,'lectern',facing='north')
    # A scalloped valance and a counter showing the goods on sale.
    for s in (-1,1):
        h.slab(2*s,2,0,h.j,True)
        h.p(2*s,1,0,h.beam)
        h.p(s,2,3,('potted_fern','flower_pot','potted_poppy','white_wool','potted_spruce_sapling','lantern','white_candle')[i])
        h.p(s*2,4,0,'green_wall_banner',facing='north')
    if i not in (0,5):
        h.p(0,4,0,h.beam,axis='z')
        h.lamp(0,3,0)
        h.V.pop((0,3,1),None)

def archive(h,i):
    k=h.k
    cap=9+(i%3)
    mat=('deepslate_tile',h.j,'dark_prismarine','brick','dark_prismarine',h.j)[i]
    if h.dry:mat='red_sandstone'
    for x in range(-2,3):
        for z in range(1,6):
            r=max(abs(x),abs(z-3))
            if r==2:
                side=min(abs(x),abs(z-3))
                for y in range(1,cap+1):
                    if y<4 and side==0 and z<5:continue
                    if y in (1,4,cap):h.p(x,y,z,k.dress)
                    elif side==2:h.p(x,y,z,h.beam if i in (1,5) else k.foot)
                    elif side==0:h.p(x,y,z,'yellow_stained_glass_pane' if y%3 else 'orange_stained_glass_pane')
                    elif y<4:h.p(x,y,z,k.foot)
                    else:h.p(x,y,z,h.wall)
            if r<2:
                for y in (4,cap):h.p(x,y,z,h.panel)
                if z==4:
                    for y in (1,2,3):h.p(x,y,4,'bookshelf')
            # Parapet or pavilion with an open lantern
            if i==0:
                if r==2 and (x+z)%2:h.p(x,cap+1,z,k.foot)
            else:
                y=cap+3-r
                if r:h.stair(x,y,z,mat,('west' if x>0 else 'east') if abs(x)>abs(z-3) else ('south' if z<3 else 'north'))
                else:h.p(x,y,z,k.dress)
                if r==1:h.p(x,y-1,z,k.foot)
    for s in (-1,1):
        h.p(s,4,0,k.dress)
        h.p(s,4,1,k.dress)
        h.stair(s*2,4,0,k.stone,'south',True)
        h.p(s*2,6,0,'blue_wall_banner',facing='north')
        h.lamp(s,3,0)
        h.p(s,1,3,'bookshelf')
        h.p(s,2,3,'candle',candles=2,lit=True)
    h.p(0,4,0,'chiseled_sandstone' if h.dry else 'chiseled_stone_bricks')
    # Projecting sill and corbelled ledge above a tall amber lancet.
    for side in (-1,1):
        h.stair(2*side,1,0,k.stone,'south')
        h.p(2*side,2,0,k.foot)
        h.slab(2*side,3,0,k.stone)
        h.p(side,5,0,k.dress)
        h.stair(side,cap-1,0,h.j,'east' if side<0 else 'west',True)
        for y in range(6,cap-1):
            h.p(side,y,0,h.j+'_fence')
        for z in (2,4):
            h.p(2*side,cap-1,z,k.dress)
            h.p(2*side,5,z,k.dress)
        h.p(2*side,cap,0,h.beam,axis='z')
        h.stair(2*side,cap-1,0,k.stone,'south',True)
        h.stair(2*side,cap+1,0,mat,'south')
        h.slab(side,cap,0,k.stone,True)
        h.stair(side,cap+1,0,mat,'south')
        h.p(side,cap,1,h.beam,axis='z')
    h.p(0,cap,0,'waxed_exposed_chiseled_copper')
    h.stair(0,cap+1,0,mat,'south')
    h.p(0,cap-1,0,'yellow_stained_glass_pane')
    h.slab(0,5,0,k.stone)
    h.p(0,1,3,'lectern',facing='north')
    h.p(1,1,2,'cartography_table')
    top=cap+(1 if i==0 else 3)
    for y in range(cap+1,top+1):h.p(0,y,3,k.dress)
    for s in (-1,1):
        if i in (2,3,4):
            h.rail(s,top,3)
            h.rail(s,top+1,3)
            h.p(s,top+2,3,h.panel)
            h.stair(s,top+3,3,mat,'east' if s==-1 else 'west')
        if i==5:
            h.rail(s*2,cap+2,3)
            h.p(s*2,cap+3,3,'lantern')
    if i in (2,3,4):
        h.lamp(0,top+1,3)
        h.p(0,top+2,3,h.panel)
        h.p(0,top+3,3,k.dress)
        top+=3
    h.rail(0,top+1,3)
    h.rail(0,top+2,3)
    h.p(0,top+3,3,'blue_wool')
    h.p(1,top+3,3,'blue_wool')
    h.p(1,top+2,3,'blue_wool')

def make(region,step,i,tag):
    h=House(json.loads((A/f'v22_{region}_{i:02}.json').read_text()))
    h.V={}
    for x in range(-2,3):
        for z in range(6):
            h.p(x,0,z,h.k.foot if abs(x)==2 or z==5 else h.k.dress if (x+z)%3 else h.wall if h.dry else 'andesite')
    (ruin,court,archive)[step](h,i)
    h.p(-1,1,1,'barrel',facing='east')
    h.connect()
    palette={};blocks=[]
    for (x,y,z),spec in sorted(h.V.items(),key=lambda kv:(kv[0][1],kv[0][2],kv[0][0])):
        blocks.extend((x,y,z,palette.setdefault(spec,len(palette))))
    return dict(id=f'v29_story_{step}_{tag}_{region}',source='Terra Settlements / the city walk 29',
                roles=[7],families=['CHRONICLE29'],contexts=['city29'],w=5,d=6,
                height=max(y for x,y,z in h.V),floor_mask=[[x,z] for x in range(-2,3) for z in range(6)],
                palette=[dict(Name='minecraft:'+b,Properties=dict(p)) for b,p in palette],blocks=blocks)
if __name__=='__main__':
    files=[f for f in json.loads((A/'index.json').read_text()) if not f.startswith('v29_story_')]
    assert len(files)==1006
    for region in KITS:
        for step,series in enumerate(SERIES):
            for i,tag in enumerate(series.split()):
                m=make(region,step,i,tag)
                name=m['id']+'.json'
                (A/name).write_text(json.dumps(m,separators=(',',':'))+'\n')
                files.append(name)
    (A/'index.json').write_text(json.dumps(files,indent=2)+'\n')
    print(len(files),'models')
