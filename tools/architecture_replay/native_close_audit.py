#!/usr/bin/env python3
"""Independent close-up audit of saved Minecraft blocks. No source/world mutations.
Navigation checks are conservative block-grid approximations, not the client physics engine.
"""
from pathlib import Path
import sys,json,collections,argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mca_reader import block,chunk
NAMES='cottage longhouse workshop hall farm mill watchtower market dock lighthouse barn square road townhouse merchant inn smithy bakery carpenter pottery fishery warehouse stable chapel guildhall bathhouse weaver apothecary granary edge_cottage field'.split()
JOB={
0:{'crafting_table','furnace'},1:{'crafting_table','furnace'},2:{'stonecutter','crafting_table'},13:{'crafting_table','furnace'},14:{'cartography_table','lectern'},15:{'smoker'},16:{'blast_furnace','smithing_table','grindstone','anvil'},17:{'smoker','furnace'},18:{'fletching_table','crafting_table'},19:{'stonecutter','furnace'},20:{'barrel','smoker'},21:{'barrel','chest'},22:{'hay_block','cauldron','composter'},23:{'brewing_stand','bell','lectern'},24:{'lectern','cartography_table','bell'},25:{'cauldron','furnace'},26:{'loom'},27:{'brewing_stand','cauldron'},28:{'hay_block','composter'},29:{'crafting_table','furnace'}}
AIR={'air','cave_air','void_air','short_grass','tall_grass','fern','large_fern','bush','dead_bush','leaf_litter','vine','dandelion','poppy','cornflower','oxeye_daisy','allium','lily_of_the_valley','azure_bluet','snow','seagrass','tall_seagrass'}
NATURAL={'dirt','grass_block','stone','sand','gravel','podzol','rooted_dirt','coarse_dirt','clay','red_sand','mycelium','snow_block','deepslate'}
DIR=(1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,1,0),(0,-1,0)
def rot(u,v,r):return ((u,v),(-v,u),(-u,-v),(v,-u))[r&3]
def world(p,u,h,v):
    dx,dz=rot(u,v,p['Rot']);return p['X']+dx,p['Y']+h,p['Z']+dz
def b(reg,pos):
    n,st=block(reg,*pos);return n.split(':')[-1],dict(st)
def role(p):return NAMES[p['Role']] if p['Role']<len(NAMES) else str(p['Role'])
def passable(n):
    return n in AIR or n in {'ladder','torch','wall_torch','soul_torch','soul_wall_torch','chain','lantern','soul_lantern'} or n.endswith(('_door','_fence_gate','_wall_sign','_sign','_hanging_sign','_banner','_carpet'))
def support(n):
    return not passable(n) and not n.endswith(('_fence','_wall','_pane','_trapdoor','_bed')) and n not in {'water','lava','chain','iron_bars','flower_pot','chest','torch','lantern','bell','campfire','soul_campfire','cake','anvil','brewing_stand','pointed_dripstone'}
def family(n):
    for suffix in ('_stairs','_slab','_fence_gate','_fence','_wall','_pane','_trapdoor','_door','_wall_sign','_hanging_sign','_sign','_banner','_bed','_carpet'):
        if n.endswith(suffix):return suffix[1:]
    if n.startswith('potted_'):return 'potted_plant'
    if n in {'barrel','chest','lantern','soul_lantern','chain','iron_bars','bell','flower_pot','pointed_dripstone','campfire','bookshelf','ladder','flowering_azalea','stonecutter','anvil','smithing_table','crafting_table','fletching_table','brewing_stand','loom','lectern','cauldron','hay_block','composter','blast_furnace','furnace','smoker'}:return n
    return None
def load(run,what,x,z):
    reg=str(run/'smoke-world/dimensions/minecraft/overworld/region')
    if x is None:
        _,x,z=next(v for v in json.loads((run/'points.json').read_text()) if v[0]==what)
    start=next(s for cx in range(x//16-2,x//16+3) for cz in range(z//16-2,z//16+3)
        if (n:=chunk(reg,cx,cz)) for k,s in n.get('structures',{}).get('starts',{}).items() if k==f'terra_settlements:{what}' and s.get('id')!='INVALID')
    road={}
    for p in start['Children']:
        if p['Role']==12:
            it=iter(p['Cells'])
            for xx,y,zz,t in zip(it,it,it,it):road[xx,zz]=y
    return reg,start['Children'],road,(x,z)
def test(p,reg,road):
    a=p['W']//2;d=p['D'];bb=p['BB'];by=p['Y'];res=collections.Counter();coords=collections.defaultdict(list);states={}
    # Read actual floor/room volume including architectural projections; all
    # involved chunks must be FULL. Existing grading data remains authoritative.
    for u in range(-a-2,a+3):
      for v in range(-3,d+2):
        x,_,z=world(p,u,0,v)
        c=chunk(reg,x//16,z//16)
        if not c or c.get('Status') not in ('full','minecraft:full'):return {'role':role(p),'xyz':[p['X'],by,p['Z']],'full':False}
        for h in range(-3,min(36,bb[4]-by)+1):
          n,st=b(reg,world(p,u,h,v));states[u,h,v]=(n,st)
          if h>=1 and abs(u)<a and 0<v<d-1:
            if n.endswith('_bed') and st.get('part','foot')=='foot':coords['beds'].append((u,h,v))
            if n in JOB.get(p['Role'],set()):coords['jobs'].append((u,h,v,n))
            if n=='chest':coords['chests'].append((u,h,v))
    def n(u,h,v):return states.get((u,h,v),('void_air',{}))[0]
    def s(u,h,v):return states.get((u,h,v),('void_air',{}))[1]
    # Ground-floor eye-level facade: count material forms, not just colors.
    forms=collections.Counter();materials=collections.Counter()
    for u in range(-a-2,a+3):
      for v in range(-3,1):
        for h in range(1,7):
          t=n(u,h,v)
          if t in AIR or t in NATURAL or t.endswith('_leaves'):continue
          materials[t]+=1
          k=family(t)
          if k:forms[k]+=1
    # Candidate entry-plane convention maintained for deterministic road joins.
    en=[n(0,h,0) for h in (1,2)]
    door=all(v.endswith('_door') for v in en) or p['Role'] in (21,22,28) and all(passable(v) for v in en)
    # Road approach actual road surface, 2 clear cells, steps no greater than one.
    approach=[];last=by
    for v in range(-1,-5,-1):
        x,_,z=world(p,0,0,v);ry=road.get((x,z))
        if ry is None:continue
        pos=world(p,0,0,v);h=ry-by
        foot,head=b(reg,(pos[0],ry+1,pos[2]))[0],b(reg,(pos[0],ry+2,pos[2]))[0]
        approach.append((v,ry,abs(last-ry)<=1 and passable(foot) and passable(head)));last=ry
    def stand(u,h,v):
        if not (-a-1<=u<=a+1 and -2<=v<=d and 1<=h<bb[4]-by):return False
        return passable(n(u,h,v)) and passable(n(u,h+1,v)) and (support(n(u,h-1,v)) or n(u,h,v)=='ladder')
    todo=[(0,1,0)] if stand(0,1,0) else []
    reachable=set()
    while todo:
        u,h,v=todo.pop()
        if (u,h,v) in reachable:continue
        reachable.add((u,h,v))
        for du,dv in ((1,0),(-1,0),(0,1),(0,-1)):
            for dy in (0,-1,1):
                q=(u+du,h+dy,v+dv)
                if q in reachable or not stand(*q):continue
                if dy==1 and not passable(n(u,h+2,v)) and not (n(u,h-1,v).endswith('_stairs') or n(*[q[0],q[1]-1,q[2]]).endswith('_stairs')):continue
                if dy==-1 and not passable(n(u+du,h+1,v+dv)):continue
                todo.append(q)
        if n(u,h,v)=='ladder' or n(u,h-1,v)=='ladder':
            for dy in (-1,1):
                q=u,h+dy,v
                if q not in reachable and stand(*q):todo.append(q)
    def can_reach(t):
        u,h,v=t[:3]
        return any((u+du,h+dy,v+dv) in reachable for du,dv in ((1,0),(-1,0),(0,1),(0,-1)) for dy in (-1,0,1))
    beds=[list(q) for q in coords['beds'] if can_reach(q)]
    jobs=[list(q) for q in coords['jobs'] if can_reach(q)]
    chests=[list(q) for q in coords['chests'] if can_reach(q)]
    # True unrooted exterior isolated single blocks. Diagonal-adjacent stair
    # courses are allowed; foliage and flowers are not treated as ornaments.
    floating=[]
    for (u,h,v),(name,st) in states.items():
        if h<2 or abs(u)<=a and 0<=v<d:continue
        if name in AIR or name in NATURAL or name.endswith(('_leaves','_log')):continue
        if not family(name):continue
        if all(n(u+dx,h+dy,v+dz) in AIR for dx,dy,dz in DIR):
            if name.endswith(('_stairs','_slab')) and any(n(u+dx,h+dy,v+dz) not in AIR for dx in (-1,0,1) for dy in (-1,0,1) for dz in (-1,0,1) if abs(dx)+abs(dy)+abs(dz)==2):continue
            floating.append([u,h,v,name])
    # Roof cover above central occupied zone; not every plot column necessarily
    # belongs to a building footprint. Empty sky columns in the central aisle
    # are marked for visual review rather than called a collision failure.
    sky=[]
    for u in (-1,0,1):
        for v in range(2,min(d-1,8)):
            if not any(n(u,h,v) not in AIR and not n(u,h,v).endswith('_leaves') for h in range(4,min(36,bb[4]-by)+1)):
                sky.append([u,v])
    return {'full':True,'role':role(p),'xyz':[p['X'],by,p['Z']],'size':[p['W'],d],'resident':bool(p.get('Resident')),'door':door,'saved_approach':approach,'blocked_approach':sum(not a[2] for a in approach),'reachable_cells':len(reachable),'bed_total':len(coords['beds']),'bed_reachable':len(beds),'jobs_total':len(coords['jobs']),'jobs_reachable':len(jobs),'chests_total':len(coords['chests']),'chests_reachable':len(chests),'ground_families':dict(forms),'family_count':len(forms),'material_count':len(materials),'isolated_ornaments':floating[:12],'central_sky_columns':sky[:12]}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('run',type=Path);a.add_argument('--type',default='village');a.add_argument('--x',type=int);a.add_argument('--z',type=int);a.add_argument('--out',type=Path)
    arg=a.parse_args();reg,pieces,road,coords=load(arg.run,arg.type,arg.x,arg.z)
    ps=[p for p in pieces if p.get('Detail') or p.get('GradeVersion') and p['Role'] not in (4,7,8,11,12,30)]
    vals=[test(p,reg,road) for p in ps];valid=[v for v in vals if v['full']]
    summary={'buildings':len(vals),'full':len(valid),'door_valid':sum(v['door'] for v in valid),'blocked_approach_cells':sum(v['blocked_approach'] for v in valid),'roles':dict(collections.Counter(v['role'] for v in valid)),'beds_total':sum(v['bed_total'] for v in valid),'beds_reachable':sum(v['bed_reachable'] for v in valid),'jobs_total':sum(v['jobs_total'] for v in valid),'jobs_reachable':sum(v['jobs_reachable'] for v in valid),'chests_total':sum(v['chests_total'] for v in valid),'chests_reachable':sum(v['chests_reachable'] for v in valid),'mean_eye_level_detail_families':round(sum(v['family_count'] for v in valid)/max(1,len(valid)),2),'mean_eye_level_block_ids':round(sum(v['material_count'] for v in valid)/max(1,len(valid)),2),'isolated_ornament_candidates':sum(len(v['isolated_ornaments']) for v in valid),'central_sky_columns':sum(len(v['central_sky_columns']) for v in valid)}
    report={'summary':summary,'buildings':vals,'note':'Read-only saved blocks; grid navigation heuristic and unsupported ornament candidates require manual visual review.'}
    print(json.dumps(report,indent=2))
    if arg.out:arg.out.write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
