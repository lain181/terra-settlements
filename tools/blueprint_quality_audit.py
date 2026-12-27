#!/usr/bin/env python3
"""Read back native structure pieces; inspect actual irregular plan and authored assets.
Unlike the rectangular v0.3 grade audit, unused corners of L-shaped lots are not walls."""
import pathlib,sys,json,collections
from mca_reader import chunk,block
NATURAL={'minecraft:dirt','minecraft:grass_block','minecraft:stone','minecraft:sand','minecraft:gravel','minecraft:podzol','minecraft:rooted_dirt','minecraft:coarse_dirt','minecraft:clay','minecraft:red_sand','minecraft:mycelium','minecraft:snow_block','minecraft:deepslate'}
AIR={'minecraft:air','minecraft:cave_air','minecraft:void_air','minecraft:water','minecraft:lava'}
ROLES='cottage longhouse workshop hall farm mill watchtower market dock lighthouse barn square road townhouse merchant inn smithy bakery carpenter pottery fishery warehouse stable chapel guildhall bathhouse weaver apothecary granary edge_cottage field'.split()
def rx(u,v,r):return [u,-v,-u,v][r]
def rz(u,v,r):return [v,u,-v,-u][r]
root=pathlib.Path(sys.argv[1]).resolve(); assets=pathlib.Path(__file__).resolve().parents[1]/'src/main/resources/assets/terra_settlements/blueprints'
reg=str(root/'smoke-world/dimensions/minecraft/overworld/region')
for what,px,pz in json.loads((root/'points.json').read_text()):
    starts=[]
    for cx in range(px//16-1,px//16+2):
        for cz in range(pz//16-1,pz//16+2):
            c=chunk(reg,cx,cz) or {};st=c.get('structures',{}).get('starts',{}).get(f'terra_settlements:{what}')
            if st and st.get('id')!='INVALID': starts.append(st)
    assert len(starts)==1,(what,px,pz,len(starts))
    pieces=starts[0]['Children']
    buildings=[p for p in pieces if p['Role'] not in (11,12,30)]
    design=collections.Counter(); originals=collections.Counter();licensed=collections.Counter();stats=collections.Counter();all_details=[]
    for p in buildings:
        bid=p.get('BlueprintId','')
        if not bid:continue
        mirror=bid.endswith('_mirrored');original=bid.removesuffix('_mirrored')
        bp=json.loads((assets/(original+'.json')).read_text());source=bp['source']
        design[bid]+=1
        (originals if source.lower().startswith('original') else licensed)[original]+=1
        sign=-1 if mirror else 1
        x,y,z,r=[p[k] for k in ('X','Y','Z','Rot')]
        local=lambda u,h,v:(x+rx(u,v,r),y+h,z+rz(u,v,r))
        floor={(sign*u,v) for u,v in bp['floor_mask']}
        palette=bp['palette'];blocks=bp['blocks'];expected={(sign*u,h,v):palette[i]['Name'] for u,h,v,i in zip(*[iter(blocks)]*4)}
        unsupported=contacts=obscured=actual_beds=expected_beds=missing_full=0; observed=set(); missing=[]
        for u,v in floor:
            name,_=block(reg,*local(u,-1,v));unsupported+=name in AIR
            c=chunk(reg,*[a//16 for a in (local(u,0,v)[0],local(u,0,v)[2])]) or {};missing_full+=c.get('Status') not in ('full','minecraft:full')
        for (u,h,v),n in expected.items():
            if n.endswith('_bed'):
                expected_beds+=1;actual_beds+=block(reg,*local(u,h,v))[0].endswith('_bed')
            if h<1 or h>3 or n in AIR or (u,v) not in floor: continue
            actual,_=block(reg,*local(u,h,v))
            if actual in AIR:continue
            for du,dv in ((1,0),(-1,0),(0,1),(0,-1)):
                uu,vv=u+du,v+dv
                if (uu,vv) in floor or (uu,h,vv) in expected or (uu,h,vv) in observed:continue
                q,_=block(reg,*local(uu,h,vv))
                if q in NATURAL:
                    contacts+=1;obscured+='glass' in actual;observed.add((uu,h,vv))
        stat=dict(unsupported_floor_columns=unsupported,terrain_contacts=contacts,obscured_windows=obscured,expected_bed_blocks=expected_beds,actual_bed_blocks=actual_beds,nonfull_floor_columns=missing_full,irregular_floor_area=len(floor))
        stats.update(stat);stats['resident_blueprints']+=bool(p.get('Resident'))
        if source.lower().startswith('original'): stats['resident_originals']+=bool(p.get('Resident'))
        all_details.append(dict(id=bid,role=ROLES[p['Role']],xyz=[x,y,z],rotation=r,resident=bool(p.get('Resident')),**stat))
    result=dict(id=what,center=[px,pz],building_count=len(buildings),blueprint_buildings=sum(design.values()),unique_designs=len(design),original_buildings=sum(originals.values()),licensed_buildings=sum(licensed.values()),original_designs=originals,licensed_designs=licensed,designs=design,**stats,buildings=all_details)
    print(json.dumps(result,ensure_ascii=False))

