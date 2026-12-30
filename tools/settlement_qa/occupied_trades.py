#!/usr/bin/env python3
"""Read only a disposable native run. Link blueprint resident UUIDs to actual
saved Villager brains, POIs and block states. No NPC spawn or loot generation.
A claimed site is not footage of an NPC navigating to it or trading there."""
import argparse, collections, functools, hashlib, json, re, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mca_reader import chunk,block
JOBS={'armorer':'blast_furnace','butcher':'smoker','cartographer':'cartography_table','cleric':'brewing_stand','farmer':'composter','fisherman':'barrel','fletcher':'fletching_table','leatherworker':'cauldron','librarian':'lectern','mason':'stonecutter','shepherd':'loom','toolsmith':'smithing_table','weaponsmith':'grindstone'}
M=(1<<64)-1
def pos(p,u,h,v):
    dx,dz=((u,v),(-v,u),(-u,-v),(v,-u))[p['Rot']]
    return p['X']+dx,p['Y']+h,p['Z']+dz
def mix(seed,a,b,c):
    s=(seed^a*0x9E3779B97F4A7C15^b*0xD6E8FEB86659FD93^c*0xA0761D6478BD642F)&M
    s=(s^(s>>30))*0xBF58476D1CE4E5B9&M;s=(s^(s>>27))*0x94D049BB133111EB&M
    return s^(s>>31)
def inside(p,q):
    u,v=q[0]-p['X'],q[2]-p['Z'];u,v=((u,v),(v,-u),(-u,-v),(-v,u))[p['Rot']]
    return abs(u)<=p['W']//2 and 0<=v<p['D'] and p['Y']<=q[1]<=p['BB'][4]
def nshort(x):return x.removeprefix('minecraft:')
def memory(e,k):
    obj=e.get('Brain',{}).get('memories',{}).get('minecraft:'+k,{}).get('value',{})
    return tuple(obj['pos']) if obj.get('dimension')=='minecraft:overworld' else None
# Bound the released JSON itself; fully explicit whitelist excludes arbitrary
# item components, nested loot tables, equipment, enchants, and custom NBT.
PANTRY=set("apple beetroot beetroot_seeds blue_dye book bowl bread brick brown_mushroom brown_wool carrot charcoal clay_ball cod cooked_chicken cookie copper_ingot dandelion flint flower_pot glass_bottle iron_nugget kelp leather oak_planks oak_slab paper potato pumpkin_seeds red_mushroom salmon spruce_planks stick string sugar terracotta torch wheat wheat_seeds white_wool yellow_dye".split())
def loot_bounds(assets):
    spans={}
    for key in sorted(assets.namelist()):
        if not re.fullmatch(r'data/terra_settlements/loot_table/chests/life_[a-z]+\.json',key):continue
        table=json.loads(assets.read(key));assert set(table)=={'type','pools'} and table['type']=='minecraft:chest' and len(table['pools'])==1
        p=table['pools'][0];assert set(p)=={'rolls','entries'} and set(p['rolls'])=={'type','min','max'} and p['rolls']['type']=='minecraft:uniform' and 1<=p['rolls']['min']<=p['rolls']['max']<=3
        mx=0
        for e in p['entries']:
            assert set(e)<={'type','name','weight','functions'} and e['type']=='minecraft:item' and e['name'] in {'minecraft:'+s for s in PANTRY}
            fs=e.get('functions',[]);assert len(fs)<=1
            q=1
            if fs:
                f=fs[0];assert set(f)=={'function','count'} and f['function']=='minecraft:set_count'
                c=f['count'];assert set(c)=={'type','min','max'} and c['type']=='minecraft:uniform' and 1<=c['min']<=c['max']<=7;q=c['max']
            mx=max(mx,q)
        spans[key.rsplit('/',1)[1][5:-5]]=mx*p['rolls']['max']
    return spans
def run(root,center):
    root=root.resolve();w=root/'smoke-world/dimensions/minecraft/overworld';reg=w/'region'
    origin=chunk(reg,center[0]//16,center[1]//16)
    pieces=origin['structures']['starts']['terra_settlements:city']['Children']
    lots=[p for p in pieces if p.get('BlueprintId')];x,z=center;homes=[p for p in lots if p.get('Resident')]
    jar=root/'mods/terra-settlements.jar'
    @functools.lru_cache(None)
    def asset(s):
        base=re.sub('^v07_21_[a-z]+_','',s).removesuffix('_mirrored')
        return json.loads(assets.read('assets/terra_settlements/blueprints/'+base+'.json'))
    with zipfile.ZipFile(jar) as assets:
        caps=loot_bounds(assets)
        owners={}
        for p in homes:
            s=p['BlueprintId'];a,h,b=asset(s)['spawn'];a=-a if s.endswith('_mirrored') else a
            seed=p['Seed'];u=mix(seed,a,h,b);v=mix(seed,*pos(p,a,h,b))
            uid=(u>>32,u&0xffffffff,v>>32,v&0xffffffff)
            assert uid not in owners
            owners[uid]=p
        roles={p['BlueprintId']:asset(p['BlueprintId'])['roles'][0] for p in lots}
    xx=min(p['BB'][0] for p in lots)//16;zz=min(p['BB'][2] for p in lots)//16
    X=max(p['BB'][3] for p in lots)//16;Z=max(p['BB'][5] for p in lots)//16
    villagers={};stocks={};duplicates=collections.Counter();profs=collections.Counter();actual=collections.defaultdict(list);counts=collections.Counter()
    for cx in range(xx-1,X+2):
        for cz in range(zz-1,Z+2):
            for e in (chunk(w/'entities',cx,cz) or {}).get('Entities',[]):
                if e['id']!='minecraft:villager':continue
                uid=tuple(i&0xffffffff for i in e['UUID'])
                if uid in owners:
                    assert uid not in villagers,'duplicate native resident UUID';villagers[uid]=e
            for b in (chunk(reg,cx,cz) or {}).get('block_entities',[]):
                t=b.get('LootTable','');q=(b['x'],b['y'],b['z'])
                if t.startswith('terra_settlements:chests/life_') and any(inside(p,q) for p in lots):
                    assert q not in stocks and 'LootTableSeed' in b and not b.get('Items',[]),'ambiguous/materialised stock'
                    stocks[q]=(t.rsplit('_',1)[-1],b['LootTableSeed'])
    errors=[];claims=collections.defaultdict(list)
    for uid,e in villagers.items():
        name=nshort(e['VillagerData']['profession']);profs[name]+=1;home=owners[uid]
        remembered={k:memory(e,k) for k in ('home','job_site')};checked={}
        for k,q in remembered.items():
            if not q:continue
            counts[k+'_remembered']+=1;claims[k,q].append(uid)
            n,pr=block(reg,*q);n=nshort(n)
            records=(chunk(w/'poi',q[0]//16,q[2]//16) or {}).get('Sections',{}).get(str(q[1]//16),{}).get('Records',[])
            typ='home' if k=='home' else name
            site=[s for s in records if tuple(s['pos'])==q and nshort(s['type'])==typ]
            good=(n.endswith('_bed') and pr.get('part')=='head' if k=='home' else n==JOBS.get(name) or name=='leatherworker' and n.endswith('_cauldron'))
            if not site or not good:errors.append({'memory':k,'xyz':q,'profession':name,'block':n,'matching_poi':bool(site)})
            else:counts[k+'_block_and_poi_match']+=1
            if inside(home,q):counts[k+'_in_spawn_building']+=1
            checked[k]={'xyz':q,'block':n,'valid':bool(good and site)}
        if 'job_site' in checked:actual[checked['job_site']['xyz']].append(name)
    for (k,q),uids in claims.items():
        if len(uids)>1:duplicates[k]+=1
    # Fixed non-aesthetic sampling: nearest saved occupied source with each of
    # three trades. Archive hints / current employment play no role in selecting.
    examples=[]
    for trade,primary,station in [('weaver',26,{'loom'}),('smith',16,{'blast_furnace','smithing_table','grindstone'}),('baker',17,{'furnace','smoker'})]:
        ps=[p for p in homes if roles[p['BlueprintId']]==primary]
        if not ps:continue
        p=min(ps,key=lambda p:((p['X']-x)**2+(p['Z']-z)**2,p['X'],p['Z']));rooms=[]
        for u in range(-p['W']//2+1,p['W']//2+1):
            for v in range(p['D']):
                for h in range(1,min(24,p['BB'][4]-p['Y'])+1):
                    q=pos(p,u,h,v);n,st=block(reg,*q);n=nshort(n)
                    if n in station:rooms.append({'xyz':q,'block':n,'claimed_by_actual_professions':actual.get(q,[])})
        examples.append({'trade':trade,'id':p['BlueprintId'],'origin':[p['X'],p['Y'],p['Z']],'rot':p['Rot'],'nominal_role':p['Role'],'source_role':roles[p['BlueprintId']],'workplaces':rooms,'stocks':[{'xyz':q,'stock':t,'seed':s} for q,(t,s) in sorted(stocks.items()) if inside(p,q)]})
    summary={'jar_sha256':hashlib.sha256(jar.read_bytes()).hexdigest(),'expected_original_residents':len(owners),'matched_original_residents':len(villagers),'professions':dict(sorted(profs.items())),'memories':dict(sorted(counts.items())),'duplicate_claim_addresses':dict(duplicates),'mismatching_memory_records':errors,'stock_count':len(stocks),'theoretical_max_items_per_stock':caps,'examples':examples}
    return summary,stocks,set(owners)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--xz',nargs=2,type=int,required=True);p.add_argument('--repeat',type=Path);p.add_argument('--control',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    base,stocks,owners=run(a.run,a.xz);results={'candidate':base};ok=True
    if a.repeat:
        other,stock,ids=run(a.repeat,a.xz);results['repeat']=other;ok&=ids==owners
        results['same_deferred_table_and_seed_at_every_address']=stocks==stock
    if a.control:
        results['control'],old_stock,ids=run(a.control,a.xz);ok&=ids==owners and not old_stock
    results['same_origin_resident_ids_in_compared_runs']=ok
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({k:({f:x for f,x in v.items() if f!='examples'} if isinstance(v,dict) else v) for k,v in results.items()},indent=2))
    if any(v['mismatching_memory_records'] or v['duplicate_claim_addresses'] for v in results.values() if isinstance(v,dict)):return 1
    if not ok or any(v['matched_original_residents']!=v['expected_original_residents'] for v in results.values() if isinstance(v,dict)):return 1
    if a.repeat and (not stocks or not results['same_deferred_table_and_seed_at_every_address']):return 1
    return 0
if __name__=='__main__':sys.exit(main())
