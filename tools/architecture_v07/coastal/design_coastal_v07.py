#!/usr/bin/env python3
"""Original northern maritime vernacular blueprints, deliberately scaled from
Orkney, Hebridean and Hitra building forms. No schematic/third-party assets.
Each model has its own sectional profile, useful interior, and road door.
"""
from pathlib import Path
import math,json,sys
# Keep the original House voxel serializer and block state utilities.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authored_blueprints import House,N,E,S,W
OUT=Path(__file__).parent
RURAL=['hamlet','village','edge']
PORT=['village','town','city','edge']
def model(name,w,d,families,roles,ctx):
    h=House('v07_'+name,w,d,families,roles);h.contexts=ctx;h.spawn=[0,1,1]
    return h
def export(h):
    # House serializer writes beside this imported helper. Context data is
    # consumed by the Java catalog. Keep new assets prefix-restricted.
    obj=h.to_dict();obj['contexts']=h.contexts;obj['source']='original-v07-vernacular'
    (OUT/(h.id+'.json')).write_text(json.dumps(obj,separators=(',',':')))
    return obj
def name(h,x,y,z):return h.b.get((x,y,z),('air',{}))[0]
def door(h,x,z,wood='spruce',facing=N):
    h.door(x,1,z,wood,facing)
def threshold(h,x,z,facing=N,mat='cobblestone'):
    h.at(x,0,z,mat);h.at(x,-1,z,mat)
    h.stair(x,0,z-1 if facing==N else z+1,'stone_brick_stairs',S if facing==N else N)
def window(h,x,y,z,axis='front'):
    # Small, deliberately irregular slit window. No protruding thick frame.
    h.pane(x,y,z,axis)
def stone_wall(h,x0,x1,z0,z1,top,seed=0,atlantic=False):
    for x in range(x0,x1+1):
      for z in range(z0,z1+1):
        if x not in(x0,x1) and z not in(z0,z1):continue
        for y in range(1,top+1):
            # Nearby shade clusters rather than independent random blocks;
            # dark wet base, dry upper lime/lichen flecks.
            hsh=(x*17+z*13+seed+y*5)
            cluster=((x//2)*7+(z//3)*11+seed)%11
            if y==1:
                b='mossy_cobblestone' if cluster in (0,1) else 'tuff' if cluster in (2,3,4) else 'cobblestone'
            else:
                b=('andesite' if atlantic else 'cobblestone')
                if cluster in(0,1) and y<=2:b='tuff'
                elif cluster in(3,4):b='andesite'
                elif cluster==6 and y>=2:b='cobblestone'
            h.at(x,y,z,b)
        h.at(x,0,z,'mossy_cobblestone' if cluster in (0,1) else 'tuff' if atlantic else 'cobblestone')
def ring(h,coords):
    cells=set(coords)
    for x,z in sorted(cells):
      if name(h,x,0,z)=='air':h.at(x,0,z,'cobblestone');h.at(x,-1,z,'cobblestone')
      p={d:'low' if (x+dx,z+dz) in cells else 'none' for d,dx,dz in ((N,0,-1),(E,1,0),(S,0,1),(W,-1,0))}
      h.at(x,1,z,'cobblestone_wall',up=True,waterlogged=False,**p)
def roof(h,x0,x1,z0,z1,eave,material,stairs,cap,wall,axis='z',over_s=1,over_e=1,weather=None):
    """Thin 1:1 gable profile: only the roof skin, no opaque solid wedge.
    End walls fill below the roof. Full blocks under stair rows only where
    needed to close the voxel seams. Gables never made artificially taller.
    """
    if axis=='x':a,b,c,d=z0,z1,x0,x1
    else:a,b,c,d=x0,x1,z0,z1
    def xyz(t,s):return (s,t) if axis=='x' else (t,s)
    for t in range(a-over_s,b+over_s+1):
        rise=min(t-(a-over_s),b+over_s-t);y=eave+rise
        ridge=abs(t-(a+b)/2)<=.5
        facing=(S if t<(a+b)/2 else N) if axis=='x' else (E if t<(a+b)/2 else W)
        for s in range(c-over_e,d+over_e+1):
            x,z=xyz(t,s)
            if ridge:
                h.at(x,y-1,z,material);h.slab(x,y,z,cap,'bottom')
            else:
                q=stairs
                if weather and (s==c+3 and rise==0 or s==c+4 and rise<=1):q=weather
                h.stair(x,y,z,q,facing)
            if (s in(c,d) and a<=t<=b) or (t in(a,b) and c<=s<=d):
                for yy in range(eave-1,y):
                    if name(h,x,yy,z)=='air':h.at(x,yy,z,wall)
            # Structural rafter bases at ends and inner two cross frames only.
            if rise>0 and s in(c+1,d-1,(c+d)//2):
                h.log(x,y-1,z,'stripped_spruce_log','x' if axis=='x' else 'z')
def turf_roof(h,x0,x1,z0,z1,eave,seed=0):
    """Low turf slopes, dark timber verge at front, continuous soil/moss.
    No random bright rooftop blobs: green skin runs back as one contiguous
    turf mass over underlying wooden structure.
    """
    mid=(x0+x1)/2
    for x in range(x0,x1+1):
        step=min(x-x0,x1-x);y=eave+step
        face=E if x<mid else W
        for z in range(z0-1,z1+2):
            verge=z in(z0-1,z0,z1,z1+1)
            if x==mid:
                h.at(x,y,z,'dark_oak_planks' if verge else 'moss_block')
                if verge:
                    h.at(x,y,z,'dark_oak_planks')
            elif verge:h.stair(x,y,z,'dark_oak_stairs',face)
            else:
                h.at(x,y,z,'moss_block' if ((x//2+z//4+seed)%6)!=0 else 'rooted_dirt')
                h.at(x,y-1,z,'dark_oak_planks')
            if z in(z0,z1):
                for yy in range(eave-1,y):
                    if name(h,x,yy,z)=='air':
                        h.at(x,yy,z,'spruce_planks')
def smoke(h,x,z,top,mat='cobblestone'):
    # Actual hearth is below, chimney breach continuous to outside.
    h.chimney(x,z,top,mat,'cobblestone_wall')
def hearth(h,x,z,face=N,kind='furnace'):
    h.at(x,1,z,kind,facing=face,lit=False)
    h.at(x,2,z,'cobblestone')
def rafters(h,x0,x1,zs,y,wood='stripped_spruce_log'):
    for z in zs:
        for x in range(x0,x1+1):
            h.log(x,y,z,wood,'x')
def workbench(h,x,z,face=N):
    h.at(x,1,z,'crafting_table');h.at(x+1,1,z,'barrel',facing=face,open=False)
def shieling():
    # 7 x 11 stone dwelling, compact for narrow rural frontage. Low roof,
    # narrow side windows, worn step and integral hearth/gable chimney.
    h=model('highland_shieling',9,11,['HIGHLAND'],[29],RURAL)
    h.floor(-3,3,0,10,'spruce_planks','cobblestone')
    stone_wall(h,-3,3,0,10,3,11)
    door(h,0,0,'spruce');threshold(h,0,0)
    window(h,-2,2,0);window(h,3,2,4,'side');window(h,-3,2,6,'side');window(h,1,2,10)
    # Recessed front entrance under gable, stone lintel.
    h.log(0,3,0,'stripped_spruce_log','x')
    roof(h,-3,3,0,10,4,'spruce_planks','spruce_stairs','spruce_slab','cobblestone')
    # Gable chimney on rear wall, not center of main room.
    smoke(h,-1,10,7);hearth(h,-1,9)
    h.bed(2,1,7,'white',N);h.chest(2,1,5,W);h.at(-2,1,2,'crafting_table')
    h.at(-2,1,3,'barrel',facing=E,open=False);h.at(2,1,2,'spruce_stairs',facing=S,half='bottom',shape='straight',waterlogged=False)
    h.at(1,1,3,'spruce_fence',north=False,east=False,south=False,west=False,waterlogged=False);h.trap(1,2,3,'spruce',N,'bottom',False)
    h.lamp(0,3,5,True);h.log(0,4,5,'stripped_spruce_log','x')
    # Thin stacked firewood and small boundary-return outside side.
    for z in (7,8):h.log(-4,1,z,'spruce_log','z');h.at(-4,0,z,'coarse_dirt')
    h.slab(-4,2,7,'spruce_slab','bottom');h.slab(-4,2,8,'spruce_slab','bottom')
    return h
def croft():
    # Historic long low croft/byre: one long room chain, elongated axis
    # along street. Main entrance in long wall, two shared functions.
    h=model('hebridean_long_croft',15,9,['HIGHLAND'],[29],RURAL)
    h.floor(-7,7,0,7,'spruce_planks','cobblestone')
    stone_wall(h,-7,7,0,7,3,31)
    door(h,0,0);threshold(h,0,0)
    window(h,-4,2,0);window(h,-1,2,0);window(h,5,2,0);window(h,-7,2,4,'side')
    window(h,-4,2,7);window(h,5,2,7)
    roof(h,-7,7,0,7,4,'spruce_planks','spruce_stairs','spruce_slab','cobblestone' ,'x',1,1)
    # Entry central, family room left, byre right with genuine rear gate.
    h.box(3,1,1,3,3,6,'spruce_planks');h.box(3,1,3,3,2,4,None)
    h.door(5,1,7,'spruce',S)
    h.bed(-5,1,5,'white',N);h.bed(-2,1,5,'brown',N)
    h.chest(-6,1,5,E);workbench(h,-6,2,E)
    smoke(h,-7,4,8);h.at(-6,1,4,'furnace',facing=E,lit=False)
    h.at(6,1,2,'cauldron');h.at(6,1,3,'hay_block',axis='y')
    h.at(6,1,5,'barrel',facing=W,open=False);h.at(4,1,2,'composter',level=2)
    h.log(0,4,3,'stripped_spruce_log','x');h.lamp(0,3,3,True)
    # Flagstone and dry stone boundary returns, shelter from Atlantic winds.
    h.at(-2,0,-1,'andesite');h.at(-1,0,-1,'andesite')
    ring(h,[(-7,-2),(-6,-2),(-5,-2),(7,8),(6,8)])
    return h
def turf_compact():
    # Icelandic compact earth-sheltered farm: two low offset timber gables,
    # one room wide and small pantry bay. Stone side/back walls only.
    h=model('atlantic_turf_cottage',9,11,['ATLANTIC'],[29],RURAL)
    h.floor(-4,1,0,10,'spruce_planks','tuff');h.floor(2,4,2,9,'spruce_planks','tuff')
    stone_wall(h,-4,1,0,10,3,8,True)
    stone_wall(h,2,4,2,9,3,5,True)
    for x in range(-4,2):
        for y in range(1,4):h.at(x,y,0,'spruce_planks')
    h.log(-4,1,0,'stripped_spruce_log');h.log(1,1,0,'stripped_spruce_log')
    h.log(-4,3,0,'stripped_spruce_log');h.log(1,3,0,'stripped_spruce_log')
    for x in range(2,5):
        for y in (1,2,3):h.at(x,y,2,'dark_oak_planks')
    door(h,0,0);threshold(h,0,0)
    window(h,-2,2,0);window(h,3,2,2);window(h,-4,2,5,'side')
    turf_roof(h,-4,1,0,10,4,3);turf_roof(h,2,4,2,9,3,7)
    # Connected sheltered passage, secondary pantry/front window.
    h.box(1,1,4,2,2,4,None);h.door(1,1,4,'spruce',E)
    h.bed(-3,1,7,'white',N);h.chest(-2,1,8,N);workbench(h,-3,2,E)
    h.at(3,1,7,'barrel',facing=N,open=False);h.chest(3,1,3,S)
    smoke(h,-4,8,7,'tuff');hearth(h,-3,8,E)
    h.log(-1,4,3,'stripped_spruce_log','x');h.lamp(-1,3,3,True)
    # Evident turf retaining returns at the base, not burial of openings.
    for z in range(2,10):
        h.at(-5,0,z,'tuff');h.at(-5,1,z,'moss_block')
    h.at(5,0,8,'tuff');h.at(5,1,8,'moss_block')
    return h
def turf_triple():
    # Three gables at different depths (central dwelling, side sleeping bay
    # and dairy/store). Real Icelandic farmhouse morphology, no square villa.
    h=model('atlantic_three_bay_turf_farm',15,12,['ATLANTIC'],[29],RURAL)
    for x0,x1,z0,z1,e,s in [(-2,2,0,11,4,2),(-7,-3,2,10,3,7),(3,7,1,9,3,3)]:
        h.floor(x0,x1,z0,z1,'spruce_planks','tuff');stone_wall(h,x0,x1,z0,z1,3,s,True)
        for x in range(x0,x1+1):
            for y in range(1,4):h.at(x,y,z0,'spruce_planks' if x in(x0,x1) else 'dark_oak_planks')
        turf_roof(h,x0,x1,z0,z1,e,s)
    door(h,0,0,'spruce');threshold(h,0,0)
    window(h,-1,2,0);window(h,-5,2,2);window(h,5,2,1)
    h.box(-3,1,5,-2,2,5,None);h.door(-2,1,5,'spruce',W)
    h.box(2,1,5,3,2,5,None);h.door(2,1,5,'spruce',E)
    h.bed(-6,1,7,'white',N);h.bed(-4,1,7,'brown',S)
    h.chest(-5,1,3,S);h.at(4,1,7,'barrel',facing=N,open=False);h.chest(6,1,6,W)
    h.at(4,1,3,'cauldron');h.at(6,1,4,'barrel',facing=W,open=False)
    workbench(h,-1,3,E);h.at(1,1,9,'furnace',facing=N,lit=False)
    smoke(h,2,10,7,'tuff')
    h.log(0,4,4,'stripped_spruce_log','x');h.lamp(0,3,4,True)
    # Muted retaining bank continues roof towards ground. Doors/side
    # openings are kept exposed; no grass wall conceals living rooms.
    for x in (-8,8):
        for z in range(4,9):h.at(x,0,z,'tuff');h.at(x,1,z,'moss_block')
    return h
def maritime_walls(h,x0,x1,z0,z1,top,palette='spruce_planks',post='stripped_spruce_log'):
    h.walls(x0,x1,z0,z1,1,top,palette)
    for x in range(x0,x1+1):
        for z in range(z0,z1+1):
            if x in(x0,x1) or z in(z0,z1):h.at(x,0,z,'cobblestone')
    for x in (x0,x1):
        for z in (z0,z1):
            for y in range(1,top+1):h.log(x,y,z,post)
    # Real narrow board ends at plinth (wood protected from wet ground),
    # upper wood uninterrupted. Corner posts and beams, no generic grid.
    for x in range(x0+1,x1):
        for z in(z0,z1):h.log(x,1,z,post,'x')
    for z in range(z0+1,z1):
        for x in(x0,x1):h.log(x,1,z,post,'z')
def sea_shed():
    # Hitra-type single-storey naust: a narrow simple boat hall, long
    # axis to water-facing rear gable opening; road/service door front.
    h=model('northsea_naust_boat_house',7,13,['COAST','ATLANTIC','HIGHLAND'],[21],PORT)
    h.floor(-3,3,0,11,'spruce_planks','cobblestone')
    maritime_walls(h,-3,3,0,11,3,'stripped_spruce_wood')
    door(h,0,0,'spruce');threshold(h,0,0)
    window(h,-2,2,0);window(h,-3,2,5,'side')
    h.box(-1,1,11,1,3,11,None)
    # Timber head over broad rear opening, open rail doors flush at jamb.
    for x in(-2,-1,0,1,2):h.log(x,4,11,'stripped_spruce_log','x')
    for x in(-2,2):
        for y in range(1,4):h.trap(x,y,11,'spruce',W if x<0 else E)
    roof(h,-3,3,0,11,4,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','stripped_spruce_wood',weather='spruce_stairs')
    # Timber ramp points outward to water, 3-block navigable open route.
    for x in range(-1,2):
        h.at(x,0,12,'spruce_planks');h.at(x,-1,12,'stripped_spruce_log',axis='y')
        h.stair(x,0,13,'spruce_stairs',N)
    for z in (3,7):
        h.at(-2,1,z,'barrel',facing=E,open=False);h.at(2,1,z,'barrel',facing=W,open=False)
    h.chest(-2,1,9,E);h.at(2,1,2,'crafting_table')
    # Repair bench and transverse restrained tie beams, rope/net posts.
    rafters(h,-3,3,[4,8],3)
    h.lamp(0,2,4,True);h.lamp(0,2,8,True)
    return h
def fisherman():
    # Hitra net shed + compact inhabited wing. Separate gable volumes with
    # a shared sheltered working area; rear doors to hypothetical wharf.
    h=model('northsea_fisher_net_cottage',11,15,['HIGHLAND','COAST','ATLANTIC','MARSH'],[20],PORT)
    h.floor(-5,0,0,10,'spruce_planks','cobblestone');h.floor(1,5,3,13,'spruce_planks','cobblestone')
    maritime_walls(h,-5,0,0,10,4,'spruce_planks')
    maritime_walls(h,1,5,3,13,3,'stripped_dark_oak_wood','stripped_dark_oak_log')
    door(h,0,0);threshold(h,0,0);window(h,-3,2,0)
    h.box(0,1,1,0,2,1,None)
    window(h,-5,2,4,'side');window(h,-5,2,7,'side');window(h,-2,2,10)
    window(h,3,2,3);window(h,5,2,7,'side')
    h.box(0,1,6,1,2,6,None);h.door(0,1,6,'spruce',E)
    roof(h,-5,0,0,10,5,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','spruce_planks',over_s=0,over_e=1)
    roof(h,1,5,3,13,4,'spruce_planks','spruce_stairs','spruce_slab','stripped_dark_oak_wood',over_s=0,over_e=1)
    h.door(3,1,13,'spruce',S)
    h.at(3,0,14,'spruce_planks');h.at(3,-1,14,'stripped_spruce_log',axis='y')
    h.stair(3,0,15,'spruce_stairs',N)
    # Front fisher court with net drying frame: real supports and a
    # horizontal cross-timber over storage. No decorative frame on house.
    for x in(2,5):
        h.at(x,0,0,'cobblestone')
        for y in(1,2,3):h.log(x,y,0,'stripped_spruce_log')
    for x in range(2,6):h.log(x,3,0,'stripped_spruce_log','x')
    # Iron bars evoke net lattice on short portions, not blocking entry.
    for x in(4,):h.at(x,2,0,'iron_bars',north=False,east=False,south=False,west=False,waterlogged=False)
    
    for x in range(1,6):
        for z in range(1,3):h.at(x,0,z,'coarse_dirt');h.at(x,-1,z,'cobblestone')
    h.at(2,1,1,'barrel',facing=N,open=False)
    h.bed(-4,1,7,'blue',N);h.chest(-4,1,9,E);workbench(h,-4,2,E)
    smoke(h,-5,9,8);h.at(-4,1,8,'furnace',facing=E,lit=False)
    h.at(4,1,5,'smoker',facing=W,lit=False);h.at(4,1,8,'barrel',facing=W,open=False)
    h.at(2,1,10,'barrel',facing=E,open=False);h.chest(4,1,12,W)
    rafters(h,-5,0,[4],4);h.lamp(-2,3,4,True)
    rafters(h,1,5,[9],3,'stripped_dark_oak_log');h.lamp(3,2,9,True)
    return h
def warehouse():
    # Hitra brygge/warehouse: longer and taller than boat shed; timber
    # upper store, lower stone/wood loading bays, projecting loading loft.
    h=model('northsea_brygge_loading_warehouse',9,15,['COAST','ATLANTIC','HIGHLAND','MARSH'],[21,14],PORT)
    h.floor(-4,4,0,12,'spruce_planks','cobblestone')
    stone_wall(h,-4,4,0,12,2,24,True)
    for x in(-4,4):
        for z in range(0,13,4):h.box(x,1,z,x,3,z,'stone_bricks')
    h.walls(-4,4,0,12,3,6,'stripped_spruce_wood','stripped_dark_oak_log')
    for z in(0,12):
        for x in range(-4,5):h.log(x,3,z,'stripped_dark_oak_log','x')
    for x in(-4,4):
        for z in range(13):h.log(x,3,z,'stripped_dark_oak_log','z')
    door(h,0,0);threshold(h,0,0)
    for x in(-2,2):window(h,x,2,0);window(h,x,5,0)
    for z in(4,9):
        window(h,-4,2,z,'side');window(h,4,5,z,'side')
    h.door(0,1,12,'spruce',S)
    h.floor(-4,4,0,12,'spruce_planks',y=4)
    h.stairrun(-3,3,0,4,'spruce')
    roof(h,-4,4,0,12,7,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','stripped_spruce_wood')
    # Hoisting bay and gallery on projecting rear gable facing the water.
    # Gallery underfloor support follows actual post line, not arbitrary
    # Minecraft fence decoration; lateral railing leaves central drive open.
    for x in(-2,-1,0,1,2):
        for z in(13,14):h.at(x,0,z,'spruce_planks');h.at(x,4,z,'spruce_planks')
    for x in(-2,2):
        for z in(13,14):
            h.log(x,-1,z,'stripped_spruce_log');h.log(x,-2,z,'stripped_spruce_log')
            for y in(1,2,3):h.log(x,y,z,'stripped_spruce_log')
        h.fence(x,5,14,'spruce',E if x==-2 else W)
    h.fence(-1,5,14,'spruce',W);h.fence(1,5,14,'spruce',E)
    h.door(0,5,12,'spruce',S)
    h.log(0,8,13,'stripped_spruce_log','z');h.log(0,8,14,'stripped_spruce_log','z')
    h.at(0,7,14,'iron_chain',axis='y',waterlogged=False)
    h.at(0,6,14,'iron_chain',axis='y',waterlogged=False)
    # Merchant/warehouse role shares a storeroom and narrow upper clerk's
    # lodging, useful as a real occupied administrative warehouse.
    h.at(-3,1,2,'barrel',facing=E,open=False);h.at(3,1,3,'barrel',facing=W,open=False)
    h.at(3,1,7,'barrel',facing=W,open=False);h.chest(3,1,10,W)
    h.bed(3,5,2,'white',S);h.chest(3,5,6,W)
    h.at(3,5,10,'barrel',facing=W,open=False);h.at(-2,5,9,'barrel',facing=E,open=False)
    h.at(1,5,4,'cartography_table');h.at(1,5,5,'crafting_table')
    rafters(h,-4,4,[2,8],7);h.lamp(0,6,8,True)
    h.log(0,4,7,'stripped_spruce_log','x');h.lamp(0,3,7,True)
    return h
def orkney_cottage():
    # Low harled croft with slate roof. Differentiated lived-in volume:
    # white lime mortar, exposed stone plinth/quoins, stone kitchen lean-to
    # at rear, asymmetric openings grounded in the room arrangement.
    h=model('orkney_harled_crofthouse',9,12,['HIGHLAND','COAST'],[29],RURAL)
    h.floor(-4,3,0,8,'spruce_planks','cobblestone')
    h.floor(-4,0,9,11,'spruce_planks','cobblestone')
    stone_wall(h,-4,3,0,8,3,22)
    # Limewashed field with unpainted dry base and rough stone corner.
    for x,z in [(x,z) for x in range(-4,4) for z in range(9) if x in(-4,3) or z in(0,8)]:
        if x in(-4,3) and z in(0,8):continue
        for y in(2,3):h.at(x,y,z,'calcite' if (x+2*z)%7 else 'white_terracotta')
    door(h,0,0,'spruce');threshold(h,0,0)
    window(h,-2,2,0);h.slab(-2,1,-1,'stone_brick_slab','top')
    window(h,2,2,0);h.slab(2,1,-1,'stone_brick_slab','top')
    window(h,-4,2,4,'side');h.slab(-5,1,4,'stone_brick_slab','top')
    window(h,3,2,6,'side');h.slab(4,1,6,'stone_brick_slab','top')
    roof(h,-4,3,0,8,4,'deepslate_tiles','deepslate_tile_stairs','deepslate_tile_slab','calcite',weather='polished_deepslate_stairs')
    # Rear pantry under the low roof. Opening into main kitchen, instead of
    # ornamental house attachment without any circulation.
    stone_wall(h,-4,0,9,11,3,10)
    h.box(-2,1,8,-2,2,9,None);h.door(-2,1,8,'spruce',S)
    for x in range(-5,1):
        for z in range(8,13):
            y=4+(11-z)//2 if z<11 else 4
            if z>=9:h.at(x,y,z,'deepslate_tiles')
            if z==12:h.slab(x,4,z,'deepslate_tile_slab','bottom')
    # Fill small annex sides below roof, leave central passage clear.
    for x in(-4,0):
        for z in range(9,12):
            h.at(x,4,z,'cobblestone')
    h.bed(2,1,4,'white',N);h.chest(2,1,6,W);workbench(h,-3,2,E)
    h.at(-3,1,7,'furnace',facing=E,lit=False);smoke(h,-4,7,8)
    h.at(-3,1,10,'barrel',facing=E,open=False)
    h.chest(-1,1,10,W)
    h.log(0,4,4,'stripped_spruce_log','x');h.lamp(0,3,4,True)
    return h
def rorbu():
    # Ochre-red Norwegian fisher's cottage: red cladding, narrow white
    # trim, dark timber roof, back working deck anchored into the ground.
    h=model('northsea_red_rorbu',9,12,['COAST','ATLANTIC'],[29,20],PORT)
    h.contexts=RURAL+['town','city']
    h.floor(-3,3,0,9,'spruce_planks','cobblestone')
    h.walls(-3,3,0,9,1,4,'mangrove_planks')
    for x in range(-3,4):
        for z in range(10):
            if x in(-3,3) or z in(0,9): h.at(x,0,z,'cobblestone')
    for x in(-3,3):
        for z in(0,9):
            for y in(1,2,3,4):h.log(x,y,z,'stripped_dark_oak_log')
    h.door(0,1,0,'birch');threshold(h,0,0)
    # True tiny window with thin pale trim. Birch trap panels flank opening,
    # no log-heavy generic framing. Glass recessed between dark siding.
    for x in(-2,2):
        window(h,x,2,0);h.slab(x,1,-1,'birch_slab','top')
        h.stair(x,3,-1,'birch_stairs',S,'top')
    window(h,-3,2,4,'side');h.slab(-4,1,4,'birch_slab','top')
    window(h,3,2,6,'side');h.slab(4,1,6,'birch_slab','top')
    h.door(0,1,9,'spruce',S)
    roof(h,-3,3,0,9,5,'dark_oak_planks','dark_oak_stairs','dark_oak_slab','mangrove_planks',weather='spruce_stairs')
    # Boardwalk/rear net landing instead of a pointless random balcony.
    for x in range(-3,4):
        for z in range(10,12):
            h.at(x,0,z,'spruce_planks');h.at(x,-1,z,'stripped_spruce_log',axis='y')
    for x in(-3,3):
        h.log(x,-2,11,'stripped_spruce_log')
        h.log(x,1,11,'stripped_spruce_log')
        h.fence(x,1,10,'spruce',S)
    h.fence(-2,1,11,'spruce',E,W);h.fence(-1,1,11,'spruce',W)
    h.fence(2,1,11,'spruce',E,W);h.fence(1,1,11,'spruce',E)
    h.stair(0,0,12,'spruce_stairs',N)
    h.at(-2,1,10,'barrel',facing=E,open=False)
    h.bed(-2,1,6,'blue',S);h.chest(-2,1,4,E)
    h.at(2,1,2,'crafting_table');h.at(2,1,3,'barrel',facing=W,open=False)
    h.at(2,1,7,'smoker',facing=W,lit=False);smoke(h,3,7,8)
    rafters(h,-3,3,[4],4);h.lamp(0,3,4,True)
    return h
if __name__=='__main__':
    docs=[export(f()) for f in (shieling,croft,turf_compact,turf_triple,sea_shed,fisherman,warehouse,orkney_cottage,rorbu)]
    print(json.dumps([{k:o[k] for k in ('id','w','d','height','roles','families','contexts')} for o in docs],indent=2))
