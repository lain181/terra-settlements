#!/usr/bin/env python3
"""Read only actual saved FULL chunks and asserted natural Terra Settlements starts."""
import collections,json,math,sys,pathlib
from mca_reader import chunk,block
from collections import Counter
ROLES='cottage longhouse workshop hall farm mill watchtower market dock lighthouse barn square road townhouse merchant inn smithy bakery carpenter pottery fishery warehouse stable chapel guildhall bathhouse weaver apothecary granary edge_cottage field'.split()
PASS={'minecraft:air','minecraft:cave_air','minecraft:void_air','minecraft:short_grass','minecraft:tall_grass','minecraft:fern','minecraft:large_fern','minecraft:snow','minecraft:leaf_litter','minecraft:moss_carpet'}
def rx(u,v,r):return [u,-v,-u,v][r]
def rz(u,v,r):return [v,u,-v,-u][r]
def get(s,*ks):
    for k in ks:
        if k in s:return s[k]
    return {}
root=pathlib.Path(sys.argv[1]).resolve(); world=root/'smoke-world/dimensions/minecraft/overworld'
region=str(world/'region'); ent=str(world/'entities')
pts=json.loads((root/'points.json').read_text())
for what,px,pz in pts:
    starts=[]
    for cx in range(px//16-1,px//16+2):
        for cz in range(pz//16-1,pz//16+2):
            c=chunk(region,cx,cz)
            if not c:continue
            for id,st in get(get(c,'structures','Structures'),'starts','Starts').items():
                if id==f'terra_settlements:{what}':starts.append(st)
    assert len(starts)==1,(what,px,pz,len(starts))
    pieces=get(starts[0],'Children','children')
    center=next(p for p in pieces if p['Role']==11);x,y,z=center['X'],center['Y'],center['Z']
    role_counts=Counter(ROLES[p['Role']] if p['Role']<len(ROLES) else str(p['Role']) for p in pieces)
    buildings=[p for p in pieces if p['Role'] not in (11,12,30)]
    resident=[p for p in buildings if p.get('Resident',0)]
    road={}; roadstyle={}; fields={}
    def isfull(xx,zz):
        cc=chunk(region,xx//16,zz//16);return cc and cc.get('Status') in ('full','minecraft:full')
    for p in pieces:
        if p['Role'] not in (12,30):continue
        for i in range(0,len(p['Cells']),4):
            xx,yy,zz,sty=p['Cells'][i:i+4]
            if p['Role']==12:road[xx,zz]=yy;roadstyle[xx,zz]=sty
            else:fields[xx,zz]=(yy,sty)
    walkable={}
    for (xx,zz),yy in road.items():
        if not isfull(xx,zz):continue
        floor=block(region,xx,yy,zz)[0]
        if floor in PASS or floor=='minecraft:water':continue
        if all(block(region,xx,yy+h,zz)[0] in PASS for h in (1,2)):walkable[xx,zz]=yy
    def graph(nodes):
        if not nodes:return set()
        start=min(nodes,key=lambda a:abs(a[0]-x)+abs(a[1]-z))
        seen={start};todo=[start]
        while todo:
            a=todo.pop();ex,ez=a
            for b in [(ex-1,ez),(ex+1,ez),(ex,ez-1),(ex,ez+1)]:
                if b not in seen and b in nodes and abs(nodes[a]-nodes[b])<=1:
                    seen.add(b);todo.append(b)
        return seen
    planned=graph(road);connected=graph(walkable)
    overlaps=0
    for i,b in enumerate(buildings):
        bb=b['BB']
        for d in buildings[i+1:]:
            db=d['BB']
            overlaps+=bb[0]<=db[3] and bb[3]>=db[0] and bb[2]<=db[5] and bb[5]>=db[2]
    entrances=reachable=planned_reachable=actual_beds=0;bad=[];core=0;core_radius=50 if any(p.get('Detail',0) for p in resident) else 37;extent=core_radius+3;apron_unsafe=0
    for p in resident:
        bx,by,bz,r=p['X'],p['Y'],p['Z'],p['Rot'];ids=[block(region,bx,by+i,bz)[0] for i in (1,2)]
        if ids[0].endswith('_door') and ids[0]==ids[1]:entrances+=1
        front=(bx+rx(0,-1,r),bz+rz(0,-1,r));pfront=front in planned and abs(road[front]-by)<=1
        afront=front in connected and abs(walkable[front]-by)<=1
        planned_reachable+=pfront;reachable+=afront
        if not afront:bad.append((ROLES[p['Role']],bx,by,bz,front,road.get(front),tuple(block(region,*[front[0],road.get(front,by)+h,front[1]])[0] for h in (0,1,2))))
        for j in ((1,2,3) if p.get('Detail',0) else (1,2)):
            q=(bx+rx(0,-j,r),bz+rz(0,-j,r))
            if (road.get(q,by)!=by if p.get('Detail',0) else road.get(q,by)>by):apron_unsafe+=1
        bb=p['BB'];hasbed=False
        for xx in range(bb[0],bb[3]+1):
            for zz in range(bb[2],bb[5]+1):
                for yy in range(by+1,min(bb[4],by+20)+1):
                    if block(region,xx,yy,zz)[0].endswith('_bed'):hasbed=True;break
                if hasbed:break
            if hasbed:break
        actual_beds+=hasbed
        d=max(abs(bx+rx(0,p['D']//2,r)-x),abs(bz+rz(0,p['D']//2,r)-z))
        core+=d<=core_radius;extent=max(extent,d)
    bounds=[min(p['BB'][0] for p in pieces),min(p['BB'][2] for p in pieces),max(p['BB'][3] for p in pieces),max(p['BB'][5] for p in pieces)]
    mobs=Counter();uuid=set();full=loot=0;pois=Counter()
    for i in range(bounds[0]//16-1,bounds[2]//16+2):
        for j in range(bounds[1]//16-1,bounds[3]//16+2):
            c=chunk(region,i,j);full+=bool(c and c.get('Status') in ('full','minecraft:full'))
            for be in (c or {}).get('block_entities',[]):
                if str(be.get('LootTable','')).startswith('terra_settlements:'):loot+=1
            for e in get(chunk(ent,i,j) or {},'Entities','entities') or []:
                eid=e.get('id');mobs[eid]+=1
                if eid=='minecraft:villager':uuid.add(tuple(e.get('UUID',e.get('uuid',[]))))
            for s in get(chunk(str(world/'poi'),i,j) or {},'Sections','sections').values():
                for a in get(s,'Records','records') or []:pois[a.get('type')]+=1
    core_density=core/(4*core_radius*core_radius);outer_density=(len(resident)-core)/(4*(extent*extent-core_radius*core_radius))
    core_area=outer_area=0;area_extent=core_radius+3
    for p in buildings:
        d=max(abs(p['X']+rx(0,p['D']//2,p['Rot'])-x),abs(p['Z']+rz(0,p['D']//2,p['Rot'])-z))
        area_extent=max(area_extent,d)
        if d<=core_radius:core_area+=p['W']*p['D']
        else:outer_area+=p['W']*p['D']
    core_coverage=core_area/(4*core_radius*core_radius);outer_coverage=outer_area/(4*(area_extent*area_extent-core_radius*core_radius))
    field_overlap=sum((xx,zz) in road or any(b['BB'][0]<=xx<=b['BB'][3] and b['BB'][2]<=zz<=b['BB'][5] for b in buildings) for xx,zz in fields)
    crops=sum(block(region,xx,yy+1,zz)[0] in ('minecraft:wheat','minecraft:carrots','minecraft:potatoes') for (xx,zz),(yy,sty) in fields.items() if sty in (5,6,7))
    planned_crops=sum(sty in (5,6,7) for _,sty in fields.values())
    moisture=Counter(); irrigation=0; irrigation_actual=0; crop_tree_columns=0; trunk_columns=0
    for (xx,zz),(yy,sty) in fields.items():
        name,props=block(region,xx,yy,zz)
        if sty in (5,6,7):
            if name=='minecraft:farmland':moisture[props.get('moisture','?')]+=1
            overhead=[block(region,xx,yy+h,zz)[0] for h in range(2,15)]
            crop_tree_columns+=any(n.endswith('_leaves') for n in overhead)
            trunk_columns+=any(n.endswith(('_log','_wood','_stem','_hyphae')) for n in overhead)
        elif sty==8:
            irrigation+=1;irrigation_actual+=props.get('waterlogged')=='true'
    bridge=sum(sty==3 for sty in roadstyle.values())
    bridge_water=sum(block(region,xx,road[xx,zz]-2,zz)[0]=='minecraft:water' for (xx,zz),sty in roadstyle.items() if sty==3)
    print(json.dumps(dict(id=what,center=[x,y,z],bounds=bounds,buildings=len(buildings),roles=role_counts,residences=len(resident),inner=core,outer=len(resident)-core,core_density=core_density,outer_density=outer_density,core_coverage=core_coverage,outer_coverage=outer_coverage,mean_home_area=round(sum(p['W']*p['D'] for p in resident)/max(1,len(resident)),1),detailed_homes=sum(bool(p.get('Detail')) for p in resident),crafted_homes=sum(bool(p.get('CraftVersion')) for p in resident),planned_field_cells=len(fields),field_overlap=field_overlap,planned_crops=planned_crops,actual_crops=crops,farmland_moisture=moisture,planned_irrigation=irrigation,waterlogged_irrigation=irrigation_actual,crop_overhead_leaf_columns=crop_tree_columns,crop_overhead_trunk_columns=trunk_columns,bridge_deck_cells=bridge,water_under_bridge=bridge_water,roads=len(road),planned_connected=len(planned),walkable_cells=len(walkable),actual_connected=len(connected),planned_reachable_residences=planned_reachable,actual_reachable_residences=reachable,actual_doors=entrances,actual_bedded_homes=actual_beds,overlap=overlaps,unsafe_aprons=apron_unsafe,full_chunks=full,loot_chests=loot,nearby_villager_uuids=len(uuid),poi=pois,disconnected_or_blocked_door_examples=bad[:12]),ensure_ascii=False))
