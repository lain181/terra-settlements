#!/usr/bin/env python3
"""Independent regression probe on *saved* Terra settlement starts and blocks.

Two complementary checks:
1. Reuse an existing signed baseline's OLD charter and urban-land mask (including
its roads/water). The candidate cannot gain any percentage here by adding roads,
constricting its envelope, or relabelling land.
2. Check actual row contacts at street level. Full-block contact requires matching
authored and saved solid masonry/timber on both sides, not overlapping planner boxes.

Read-only. See --help. No client gameplay, inventory or NPC conclusions.
"""
import argparse
import collections
import csv
import functools
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import zipfile

from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'architecture_replay'))
import city_saved as S

NEW = ('v26_cloth_factors_house','v26_bakers_passage',
       'v26_chartmakers_gable','v26_printers_court')
END_TREATMENTS = {'', '_both_ends', '_west_end', '_east_end', '_west_upper',
                  '_east_upper', '_both_upper', '_west_end_east_upper', '_west_upper_east_end'}
def new_family(identity):
    ident=identity.removesuffix('_mirrored')
    # Never count an end treatment, or a mirrored end treatment, as an extra original.
    return next((family for family in NEW if ident.startswith(family) and
                 ident[len(family):] in END_TREATMENTS),None)
def new(p):
    return new_family(p.get('BlueprintId','')) is not None

def hull(points):
    p=sorted(set(points))
    def half(points):
        h=[]
        for c in points:
            while len(h)>1:
                a,b=h[-2:]
                if (b[0]-a[0])*(c[1]-a[1])>(b[1]-a[1])*(c[0]-a[0]):
                    break
                h.pop()
            h.append(c)
        return h[:-1]
    return half(p)+half(reversed(p))

def authored_lots(pieces):
    return [p for p in pieces if p['Role'] not in S.OMIT and
            (p.get('BlueprintId') or 0<p['W']<120 and 0<p['D']<120)]

def envelope(lots):
    corners=[]
    for p in lots:
        a=p['W']//2
        for u in (-a,a):
            for v in (0,p['D']-1):
                x,_,z=S.A.world(p,u,0,v)
                corners.append((x,z))
    h=hull(corners)
    x0,z0=map(min,zip(*h)); x1,z1=map(max,zip(*h))
    im=Image.new('1',(x1-x0+1,z1-z0+1))
    ImageDraw.Draw(im).polygon([(x-x0,z-z0) for x,z in h],fill=1)
    return {(x,z) for x in range(x0,x1+1) for z in range(z0,z1+1)
            if im.getpixel((x-x0,z-z0))}

def public_land(pieces,roads):
    public=set(roads)
    for p in pieces:
        if p['Role']!=11:
            continue
        if p.get('Cells'):
            public.update((x,z) for x,_,z,_ in zip(*[iter(p['Cells'])]*4))
        else:
            public.update((p['X']+u,p['Z']+v) for u in range(-p['W']//2+1,p['W']//2+1)
                          for v in range(-p['D']//2+1,p['D']//2+1))
    return public

def roofs(reg,lots):
    roofs=set()
    for p in lots:
        roofs.update(S.building_body(reg,p)[0])
    return roofs

def frozen(old,new_run,ref,axis,terrain):
    info_old=json.loads((old/'inputs.json').read_text())
    info_new=json.loads((new_run/'inputs.json').read_text())
    for run,info in [(old,info_old),(new_run,info_new)]:
        with (run/'mods/terra-settlements.jar').open('rb') as binary:
            materialized=hashlib.file_digest(binary,'sha256').hexdigest()
        if info['sha256']!=materialized:raise ValueError('server actually loaded a different JAR than the receipt')
    if (info_old['seed'], info_old['sha256'])!=(ref['seed'],ref['jar_sha256']):
        raise ValueError('baseline seed/JAR SHA does not match reference report')
    if (info_old['seed'], info_old['type'])!=(info_new['seed'],info_new['type']):
        raise ValueError('seed/world type differs from baseline')
    x,z=ref['xz']
    ro,po,roads_o,_=S.A.load(old,'city',x,z)
    rn,pn,roads_n,_=S.A.load(new_run,'city',x,z)
    lo,ln=map(authored_lots,(po,pn))
    ward=next(p for p in ref['historical_ward_projections'] if p['survey_axis']==axis)
    anchor=ward['anchors']; stages=ward['stage']
    active=['OLD','CROFT','YARD','EXCHANGE'][:4 if stages>=3 else 3 if stages==2 else 2]
    en=envelope(lo)
    if terrain=='flat':
        wet=set()
        if info_old['type']!='minecraft:flat':raise ValueError('flat mask used on native terrain')
    else:
        with gzip.open(terrain,'rt') as f:
            ground={(int(row['x']),int(row['z'])):int(row['top'])>int(row['ground'])
                    for row in csv.DictReader(f,delimiter='\t')}
        if not en.issubset(ground):
            raise ValueError('terrain survey does not cover the original urban aperture')
        wet={pt for pt,v in ground.items() if v}
    if not all(S.full(reg,px,pz) for reg in (ro,rn)
               for px,pz in {(x//16*16,z//16*16) for x,z in en}):
        raise ValueError('1 or more aperture chunks are missing or partial')
    dry=en-wet-public_land(po,roads_o)
    own=lambda q:min(active,key=lambda k:abs(q[0]-anchor[k][0])+abs(q[1]-anchor[k][1])+(7 if k=='CROFT' else 0))
    land={p for p in dry if own(p)=='OLD'}
    ap={p for p in land if math.dist(p,anchor['OLD'])<=32}
    o=roofs(ro,lo)
    n=o if old.resolve()==new_run.resolve() else roofs(rn,ln)
    m=ward['occupancy']['OLD']
    if (len(land),len(ap),len(land&o),len(ap&o))!=(m['whole_land'],m['anchor_radius32_land'],
                                                        m['whole_covered'],m['anchor_radius32_covered']):
        raise ValueError('frozen baseline count failed to reproduce the signed reference: '+
                          str((len(land),len(ap),len(land&o),len(ap&o))))
    def counts(mask):
        return dict(denominator=len(mask),before=len(mask&o),after=len(mask&n),
                    before_pct=round(100*len(mask&o)/len(mask),2),
                    after_pct=round(100*len(mask&n)/len(mask),2),
                    newly_covered=len((mask&n)-o),no_longer_covered=len((mask&o)-n),
                    net=len(mask&n)-len(mask&o))
    return dict(seed=info_new['seed'],world_type=info_new['type'],xz=[x,z],survey_axis=axis,
                baseline_jar_sha256=info_old['sha256'],candidate_jar_sha256=info_new['sha256'],
                OLD=counts(land),OLD_R32=counts(ap)),(rn,pn,roads_n)

SOLIDS={'stone','bricks','mud_bricks','red_nether_bricks','cobblestone','mossy_cobblestone',
        'deepslate','cobbled_deepslate','andesite','diorite','granite','calcite','tuff',
        'sandstone','red_sandstone','terracotta','basalt','smooth_stone','quartz_block','packed_mud',
        'polished_granite','polished_andesite','polished_diorite'}
def hard(n):
    return n in SOLIDS or n.endswith(('_bricks','_tiles','_planks','_hyphae','_log','_wood',
                       '_terracotta','_concrete','_sandstone','_quartz','_basalt'))
def skin(n):
    return hard(n) or n.endswith(('_stairs','_slab'))
def glazing(n):
    return n=='glass' or n.endswith(('stained_glass','glass_pane','_door'))

def inrow(p):
    return new(p) or p.get('BlueprintId','').startswith('v22_row_')
def tag(p):
    return [p.get('BlueprintId','@recipe'),p['X'],p['Y'],p['Z']]
def streak(seq):
    best=cur=0
    for v in seq:
        cur=cur+1 if v else 0; best=max(best,cur)
    return best

def frontage(run,reg,pieces,roads):
    archive=zipfile.ZipFile(run/'mods/terra-settlements.jar'); keys=set(archive.namelist())
    @functools.lru_cache(maxsize=None)
    def template(ident):
        flip=-1 if ident.endswith('_mirrored') else 1
        path='assets/terra_settlements/blueprints/'+ident.removesuffix('_mirrored')+'.json'
        if path not in keys and ident.startswith('v07_21_') and '_v07_' in ident:
            # BlueprintCatalog.cityFinishes copies positions/floor byte-for-byte, changing
            # palette only. Other pieces use this solely for cross-lot structural clearance.
            underlying='v07_'+ident.removesuffix('_mirrored').split('_v07_',1)[1]
            path='assets/terra_settlements/blueprints/'+underlying+'.json'
        if path not in keys:return {}
        src=json.loads(archive.read(path)); pal=[v['Name'].split(':')[-1] for v in src['palette']]
        return {(u*flip,h,v):pal[i] for u,h,v,i in zip(*[iter(src['blocks'])]*4)
                if pal[i] not in S.AIR}
    rows=[p for p in pieces if inrow(p)]
    # For clip checks index *each* resolvable piece's authored structural coordinates,
    # including non-row neighbors, then intersect the *other* piece's persisted grade writes.
    owned=collections.defaultdict(list);missing_src=set()
    for i,p in enumerate(pieces):
        ident=p.get('BlueprintId','')
        if not ident:continue
        model=template(ident)
        if not model:missing_src.add(ident);continue
        for (u,h,v),n in model.items():
            if h>=1 and skin(n):
                owned[S.A.world(p,u,h,v)].append(i)
    collisions=[]; ncoll=0
    for pos,owners in owned.items():
        if len(owners)>1 and any(new(pieces[i]) for i in owners):
            ncoll+=1
            if len(collisions)<5:collisions.append([pos,[tag(pieces[i]) for i in owners]])
    clip=[];nclip=0
    for i,p in enumerate(pieces):
        for u,v,rel,kind in zip(*[iter(p.get('GradeCells',[]))]*4):
            if not p.get('Contour'):continue
            if kind==1:
                hs=range(max(-2,min(0,rel))+1,max(3,rel+1)+1)
            elif kind==2 and rel>=2:
                hs=range(0,min(3,rel))
            else:continue
            for h in hs:
                pt=S.A.world(p,u,h,v)
                for k in owned.get(pt,()):
                    if k==i or not (new(p) or new(pieces[k])):continue
                    nclip+=1
                    if len(clip)<5:clip.append([pt,tag(p),tag(pieces[k]),kind])
    missing=collections.Counter(); examples=[]; checked=0;bad_entries=[]
    name_swaps=collections.Counter(); names_checked=0; name_examples=[]

    side_open_count=0; upper_glass_rays=0; upper_glass_occluded=[]; buried_openings=[]; shade_only=[]
    for p in rows:
        if not new(p):continue
        model=template(p['BlueprintId']);a=p['W']//2
        for sign in (-1,1):
            apertures=[(u,h,v) for (u,h,v),n in model.items() if u==a*sign and h>=1 and
                       (glazing(n) or n.endswith('_fence_gate'))]
            for u,h,v in apertures:
                side_open_count+=1
                # Every new upper flank window (including a full-end treatment) gets an independent
                # straight line check through both outside columns. Plants such as dandelions do not
                # block daylight; opaque building skin, leaves, or soil directly in the view do.
                material=model[(u,h,v)]
                if h>=4 and ('glass' in material):
                    upper_glass_rays+=1
                    for distance in (1,2):
                        check=S.A.world(p,u+distance*sign,h,v);second=S.name(reg,*check)
                        if skin(second) or second.endswith('_leaves') or second in ('dirt','coarse_dirt','grass_block','sand','gravel','clay'):
                            upper_glass_occluded.append([tag(p),list(S.A.world(p,u,h,v)),list(check),second])
                            break
                pt=S.A.world(p,u+sign,h,v);obstruction=S.name(reg,*pt)
                if hard(obstruction) or obstruction in ('dirt','coarse_dirt','grass_block','sand','gravel','clay'):
                    buried_openings.append([tag(p),list(S.A.world(p,u,h,v)),obstruction])
            if not apertures:
                exposed=[]
                for v in range(p['D']):
                    wall=sum(hard(model.get((a*sign,h,v),'air')) for h in (1,2,3))>=2
                    clear=all(S.name(reg,*S.A.world(p,u,h,v)) in S.AIR
                              for u in (sign*(a+1),sign*(a+2)) for h in (2,3))
                    exposed.append(wall and clear)
                run_length=streak(exposed)
                if run_length>=6:shade_only.append([tag(p),sign,run_length])
    for p in rows:
        if not new(p):continue
        for (u,h,v),expected in template(p['BlueprintId']).items():
            pt=S.A.world(p,u,h,v)
            if not S.full(reg,pt[0],pt[2]):raise ValueError('candidate row in missing chunk')
            actual=S.name(reg,*pt);names_checked+=1
            # These authored originals opt out of every regional material replacement.
            # Test ALL exact block names, independent of whether both blocks look structural.
            # Properties updated by neighbors, loot contents and entities are not ID changes.
            if expected!=actual:
                name_swaps[(expected,actual)]+=1
                if len(name_examples)<24:name_examples.append([list(pt),expected,actual,tag(p)])
            if h<1 or not skin(expected):continue
            checked+=1
            if not skin(actual):
                missing[(expected,actual)]+=1
                if len(examples)<8:examples.append([pt,expected,actual,tag(p)])
        at=S.door_path(reg,p)
        if not (at['front_clear'] and at['reached_2high_doors'] and at['beds_reached_after_real_door']):
            bad_entries.append([tag(p),at])
    contacts=[]; sides=[]
    for i,p in enumerate(rows):
        a=p['W']//2
        for q in rows[i+1:]:
            b=q['W']//2
            if p['Rot']!=q['Rot']:continue
            du,dv=S.A.rot(q['X']-p['X'],q['Z']-p['Z'],-p['Rot'])
            if abs(du)!=a+b+1:continue
            sign=1 if du>0 else -1
            lo,hi=max(0,dv),min(p['D'],dv+q['D'])
            if lo>=hi:continue
            pm=template(p['BlueprintId']); qm=template(q['BlueprintId'])
            both=[]; blocked=[]; base_y=max(p['Y'],q['Y'])
            for v in range(lo,hi):
                hits=0
                for y in range(base_y+1,base_y+5):
                    ps=(sign*a,y-p['Y'],v); qs=(-sign*b,y-q['Y'],v-dv)
                    lp=pm.get(ps,'air'); lq=qm.get(qs,'air')
                    pa=S.A.world(p,*ps); qa=S.A.world(q,*qs)
                    if abs(pa[0]-qa[0])+abs(pa[2]-qa[2])!=1 or pa[1]!=qa[1]:
                        raise AssertionError('contact geometry')
                    if hard(lp) and hard(lq) and hard(S.name(reg,*pa)) and hard(S.name(reg,*qa)):hits+=1
                for y in range(base_y+1,min(p['BB'][4],q['BB'][4])+1):
                    ps=(sign*a,y-p['Y'],v);qs=(-sign*b,y-q['Y'],v-dv)
                    lp=pm.get(ps,'air'); lq=qm.get(qs,'air')
                    if glazing(lp) and skin(lq) or glazing(lq) and skin(lp):
                        pa=S.name(reg,*S.A.world(p,*ps));qa=S.name(reg,*S.A.world(q,*qs))
                        if glazing(pa) and skin(qa) or glazing(qa) and skin(pa):blocked.append(S.A.world(p,*ps))
                both.append(hits>=3)
            hit=streak(both); anynew=new(p) or new(q)
            contacts.append(dict(lots=[tag(p),tag(q)],involves_new=anynew,
                  overlapping_front_to_back_extent=hi-lo,length_with_solid_low_wall=sum(both),
                  longest_consecutive_solid_low_wall=hit,blocked_flank_window_or_door_voxels=len(blocked)))
            if anynew and blocked:sides.append([tag(p),tag(q),blocked[:4]])
    practical=[c for c in contacts if c['longest_consecutive_solid_low_wall']>=3]
    archive.close()
    return dict(new_ids_by_lots=dict(collections.Counter(p['BlueprintId'] for p in rows if new(p))),
        new_originals_by_family=dict(collections.Counter(new_family(p['BlueprintId']) for p in rows if new(p))),
        nominal_side_neighbors=len(contacts),sustained_native_wall_pairs=len(practical),
        checked_flank_window_door_and_gate_voxels=side_open_count,
        upper_flank_windows_with_two_column_sightline_checked=upper_glass_rays,
        blocked_upper_flank_sightlines=len(upper_glass_occluded),blocked_upper_flank_examples=upper_glass_occluded[:12],
        land_or_wall_against_new_flank_openings=len(buried_openings),outside_new_flank_aperture_examples=buried_openings[:8],
        blind_unbroken_flanks_with_two_clear_blocks_outside=shade_only,
        blind_flank_note='Candidate clue only: an aperture-free flank with >=6 consecutive wall columns and two empty columns outside at levels 2 and 3. May be a legitimate firebreak; not a hard fail.',
        sustained_pairs_involving_new=sum(c['involves_new'] for c in practical),
        contact_note='Count distinct touching houses, not shared voxels. >=3 successive depth columns; >=3/4 low storey levels per column solid on BOTH sides in BOTH original building geometry and native save. Not proof of a structural fire rating.',
        contact_pairs_involving_new=[c for c in contacts if c['involves_new']],
        blocked_flank_examples_involving_new=sides,structural_block_positions_requiring_two_pieces_involving_new=ncoll,
        overlap_examples=collisions,other_grade_operations_touching_authored_structure_involving_new=nclip,
        grade_examples=clip,new_saved_structure_cells_checked=checked,
        new_source_structure_now_non_structure_cells=sum(missing.values()),missing_examples=examples,
        new_nonair_source_block_ids_checked=names_checked,new_exact_block_id_mismatches=sum(name_swaps.values()),
        block_id_changes=[[a,b,n] for (a,b),n in name_swaps.most_common()],block_id_change_examples=name_examples,
        new_unreachable_bed_or_front_entrances_grid_check=bad_entries,
        unresolved_asset_identifiers_outside_authored_index=sorted(missing_src),
        scope='Contour apron kinds 1/2 and original masonry, timber, stairs and slab voxels. Player door-to-bed test is the legacy 2-block grid verifier; pair with registered collision shapes and reverse chunk-order comparison. Omitted unresolved synthetic palette aliases, non-modelled structures and furniture.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path)
    p.add_argument('--reference',type=Path,required=True,help='ward_density JSON previously recorded on the original seed and SHA')
    p.add_argument('--survey-axis',type=int,required=True,choices=(0,1))
    p.add_argument('--base-terrain',required=True,help='native TSV.GZ, or flat on a validated flat save')
    p.add_argument('--out',type=Path)
    p.add_argument('--gate',action='store_true',help='fail on missing new lots or genuine sustained pairing, non-positive fixed-land gains, accessible-bed failure, blocked party apertures, damaged skin or conflicting writes')
    p.add_argument('--min-fixed-old',type=float,help='optional fixed OLD threshold; 0-100')
    p.add_argument('--min-fixed-r32',type=float,help='optional fixed R32 threshold; 0-100')
    a=p.parse_args()
    f,(reg,pieces,roads)=frozen(a.baseline,a.candidate,json.loads(a.reference.read_text()),a.survey_axis,a.base_terrain)
    report={'frozen_mask':f,'frontage':frontage(a.candidate,reg,pieces,roads)}
    t=report['frontage']; flags=[]
    if a.gate:
        checks={
            'no naturally accepted original':bool(t['new_ids_by_lots']),
            'no sustained new wall contact':t['sustained_pairs_involving_new']>0,
            'no fixed-OLD gain':f['OLD']['net']>0,
            'no fixed-R32 gain':f['OLD_R32']['net']>0,
            'blocked native contact flank glazed opening or door':not t['blocked_flank_examples_involving_new'],
            'unrelated masonry or soil against an opened flank window, door or gate':t['land_or_wall_against_new_flank_openings']==0,
            'two-column window view blocked on an upper storey':t['blocked_upper_flank_sightlines']==0,
            'authored structure overlap':t['structural_block_positions_requiring_two_pieces_involving_new']==0,
            'cross-lot grade write':t['other_grade_operations_touching_authored_structure_involving_new']==0,
            'missing originally structural cell':t['new_source_structure_now_non_structure_cells']==0,
            'exact block-ID swap in new original':t['new_exact_block_id_mismatches']==0,
            'unreached resident bed beyond a real door':not t['new_unreachable_bed_or_front_entrances_grid_check'],
        }
        flags.extend(k for k,passed in checks.items() if not passed)
    for group,minimum in [('OLD',a.min_fixed_old),('OLD_R32',a.min_fixed_r32)]:
        if minimum is not None and 100*f[group]['after']<minimum*f[group]['denominator']:
            flags.append(f'{group} below fixed {minimum}%')
    report['gate_enabled']=a.gate
    report['failed_checks']=flags
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({**f,'native_wall_pairs':report['frontage']['sustained_native_wall_pairs'],
                      'new_wall_pairs':report['frontage']['sustained_pairs_involving_new'],
                      'new_clip':report['frontage']['other_grade_operations_touching_authored_structure_involving_new'],
                      'new_overlap':report['frontage']['structural_block_positions_requiring_two_pieces_involving_new'],
                      'missing_new_structure_cells':report['frontage']['new_source_structure_now_non_structure_cells'],
                      'new_exact_block_id_swaps':report['frontage']['new_exact_block_id_mismatches']},
                     indent=2))
    if flags:
        raise SystemExit('REJECT: '+', '.join(flags))
if __name__=='__main__':main()
