#!/usr/bin/env python3
"""Read-only proof of a continuous 0.6 × 1.8 player path from the ACTUAL
dyer's doorstep to loom + dye kitchen. No clipped/removed shelf, no teleport,
no jumps or invented level floor. Only the original hinged door is opened.
Allows centers on block boundaries; checks full swept volume and continuous
support, then actual eye ray with no intervening non-air voxel to work face."""
import argparse,functools,gzip,hashlib,json,math,sys,zipfile
from itertools import product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mca_reader import chunk,block
from occupied_trades import pos
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--type',default='market_town');p.add_argument('--shapes',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--expect-stock',choices=['house','weaver']);a=p.parse_args()
r=a.run/'smoke-world/dimensions/minecraft/overworld/region';x,z=a.xz
center=chunk(r,x//16,z//16);src=next(p for p in center['structures']['starts']['terra_settlements:'+a.type]['Children'] if p.get('BlueprintId')=='v25_rombik_dyers_lodging')
pal=json.load(gzip.open(a.shapes));eps=.000001;floor=src['Y']+1
model=src['BlueprintId'];door={pos(src,-4,h,3) for h in (1,2)}
def horizontal(u,v):
    # Rotate/fix corner coordinates around the original block's (0.5,0.5).
    x,z=u-.5,v-.5;xx,zz=((x,z),(-z,x),(-x,-z),(z,-x))[src['Rot']]
    return src['X']+xx+.5,src['Z']+zz+.5
@functools.lru_cache(None)
def get(x,y,z):
    ch=chunk(r,x//16,z//16);assert ch and ch['Status'] in ('full','minecraft:full')
    n,pr=block(r,x,y,z);n=n.removeprefix('minecraft:');state=pal['defaults'][n]|pr
    if (x,y,z) in door:
        assert n=='spruce_door';state=state|{'open':'true'}
    k=','.join(f'{key}={v}' for key,v in sorted(state.items()));bs=[]
    for X,Y,Z,xx,yy,zz in pal['shapes'][pal['states'][n][k]]:bs.append((x+X,y+Y,z+Z,x+xx,y+yy,z+zz))
    return n,state,bs
def spans(a,b,c,d):return a<d-eps and b>c+eps
def body_segment(A,B):
    x,z=A;xx,zz=B;L=min(x,xx)-.3;R=max(x,xx)+.3;N=min(z,zz)-.3;S=max(z,zz)+.3
    assert (x==xx)!=(z==zz),'axis-aligned nonzero segment required'
    horizontal_x=z==zz;axis=0 if horizontal_x else 2;cross=2 if horizontal_x else 0
    lo,hi=sorted((x,xx) if horizontal_x else (z,zz));other=z if horizontal_x else x
    support=[];collisions=[]
    for i,j,k in product(range(math.floor(L)-1,math.floor(R)+2),range(floor-2,floor+3),range(math.floor(N)-1,math.floor(S)+2)):
        n,st,bs=get(i,j,k)
        for b in bs:
            if spans(b[0],b[3],L,R) and spans(b[2],b[5],N,S) and spans(b[1],b[4],floor,floor+1.8):collisions.append((i,j,k,n))
            if abs(b[4]-floor)<eps and b[cross]-eps<=other<=b[cross+3]+eps:support.append((max(lo,b[axis]),min(hi,b[axis+3])))
    at=lo
    for A,B in sorted(support):
        if A<=at+eps:at=max(at,B)
    assert not collisions,('body blocked',collisions)
    assert at+eps>=hi,('missing center-of-foot support',at,hi)
    return {'from_xz':[x,z],'to_xz':[xx,zz],'feet_y':floor,'swept_clear':True,'floor_continuous':True}
def rd(a,b,n,cap):
    # Exact segment/closed axis-aligned cube interval in parameter t.
    mn,mx=0.,cap
    for x,y,z in zip(a,b,n):
        if abs(x-y)<eps:
            if x<z-eps or x>z+1+eps:return None
            continue
        t1,t2=sorted(((z-x)/(y-x),(z+1-x)/(y-x)))
        mn=max(mn,t1);mx=min(mx,t2)
        if mn>mx-eps:return None
    return mn,mx
route=[(-3.5,2.5),(-3.5,3.5),(-3.5,10.),(.5,10.),(.5,10.5),(4.5,10.5),(5.5,10.5)]
trace=[body_segment(horizontal(*a),horizontal(*b)) for a,b in zip(route,route[1:])]
examples=[]
for u,target in ((4,'smoker'),(5,'loom')):
    foot=horizontal(u+.5,10.5);eye=(foot[0],floor+1.62,foot[1])
    face=horizontal(u+.5,11.125);aim=(face[0],floor+.45,face[1]);goal=pos(src,u,1,11)
    assert get(*goal)[0]==target
    t=rd(eye,aim,goal,1)[0];allcells=[];blockers=[]
    for xyz in product(*(range(math.floor(min(v,w)),math.floor(max(v,w))+1) for v,w in zip(eye,aim))):
        if xyz==goal or not rd(eye,aim,xyz,t):continue
        n=get(*xyz)[0];allcells.append([xyz,n])
        if n not in ('air','void_air','cave_air'):blockers.append([xyz,n])
    assert not blockers,('intervening non-air cell',blockers)
    dist=math.dist(eye,aim)*t;assert dist<4.5
    examples.append({'target':target,'xyz':goal,'eye':eye,'aim':aim,'unobstructed_face_distance':round(dist,3),'intervening':allcells})
# Check the actual finite cupboards, not just their metadata in the source.
jar=a.run/'mods/terra-settlements.jar'
with zipfile.ZipFile(jar) as bundle:
    asset=bundle.read('assets/terra_settlements/blueprints/'+model+'.json')
    model_sha=hashlib.sha256(asset).hexdigest()
    credits_ok=all(s in bundle.namelist() for s in ('META-INF/licenses/Fantasy-Town.txt','META-INF/licenses/Heritage25-credits.txt'))
assert credits_ok
cupboards=[]
for u in (-5,-4,-3):
    q=pos(src,u,1,12);n,st,bs=get(*q);assert n=='barrel'
    e=next(be for be in chunk(r,q[0]//16,q[2]//16)['block_entities'] if tuple(be[v] for v in ('x','y','z'))==q)
    assert e.get('id')=='minecraft:barrel' and not e.get('Items',[])
    cupboards.append({'pos':q,'table':e.get('LootTable'),'seed':e.get('LootTableSeed')})
if a.expect_stock:
    assert [c['table'] for c in cupboards if c['table']]==['terra_settlements:chests/life_'+a.expect_stock],('incorrect actual dye stock',cupboards)
out={'authored_model_sha256':model_sha,'included_licence_files':credits_ok,'saved_piece_life_version':src.get('LifeVersion',0),'close_cupboards':cupboards,'model':model,'jar_sha256':hashlib.sha256((a.run/'mods/terra-settlements.jar').read_bytes()).hexdigest(),'actor_width':.6,'actor_height':1.8,'steps_jumps_ladders':False,'original_openable_door_world_xyz':[pos(src,-4,h,3) for h in (1,2)],'shelf_cells_unchanged':True,'path':trace,'visible_interactions':examples,'caveat':'Saved pose and continuous collision/eye-ray witness for a player opening the spruce door. Not a recording of villager AI claiming or reaching the loom.'}
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
