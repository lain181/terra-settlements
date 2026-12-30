#!/usr/bin/env python3
"""Conservative, descriptive landmark rays in native FULL chunks, not a visual score.
Target coordinates are fixed parts of the original 0.24 atelier cathedral, not a box corner in the sky.
A sample is a saved road element that supports a player, in the connected main road graph.
"""
import argparse, collections, functools, json, math, sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('control',type=Path);p.add_argument('candidate',nargs='?',type=Path);p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--out',type=Path,required=True);p.add_argument('--view',type=Path,help='Optional single reproducible sightline photo specification')
a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/'tools/architecture_replay'))
import city_saved as S
from mca_reader import block, chunk
A=S.A
CX,CZ=13784,21784; OLDX,OLDZ=13766,21766
# These two upper copper crowns are broad visual forms, not one-pixel gold finials.
TARGETS=[('left',-14,67,6),('right',14,67,6)]+[('rose',u,h,1) for u in (-2,2) for h in (26,28)]
def ray(eye,goal):
    q=list(map(math.floor,eye));end=tuple(map(math.floor,goal));d=tuple(g-e for e,g in zip(eye,goal));s=tuple(1 if v>0 else -1 if v<0 else 0 for v in d)
    step=tuple(abs(1/v) if v else math.inf for v in d)
    bound=[((v+1-e) if sign>0 else (e-v))*t if sign else math.inf for v,e,sign,t in zip(q,eye,s,step)]
    for _ in range(768):
        yield tuple(q)
        if tuple(q)==end:return
        m=min(bound)
        for k in range(3):
            if bound[k]<=m+1e-12:q[k]+=s[k];bound[k]+=step[k]
    raise ValueError('ray length')
def one(run):
    reg,ps,roads,_=A.load(run,'city',CX,CZ)
    # The protected limestone variant deliberately preserves every target coordinate
    # and rotation. Recognize only that known material-only successor.
    cat=next((v for v in ps if v.get('BlueprintId') in {'v07_24_atelier_cathedral','v07_24_atelier_cathedral_dry'}),None)
    if not cat:raise SystemExit('No matching cathedral; cannot apply this particular calibration.')
    art=[v for v in ps if v.get('BlueprintId','').startswith('v26_')]
    walk={q:y for q,y in roads.items() if S.walkable(reg,*[q[0],y,q[1]])}
    connected=S.flood_road(walk,(CX,CZ))
    rows={}
    target={k:[] for k in ('left','right','rose')}
    for k,u,h,v in TARGETS:
        pt=A.world(cat,u,h,v); name,_=block(reg,*pt)
        if (k=='rose' and 'stained_glass' not in name) or (k!='rose' and 'copper' not in name):
            raise ValueError(('unexpected *actual* target',pt,name,k))
        target[k].append(pt)
    @functools.lru_cache(maxsize=300000)
    def occluder(q):
        if not S.full(reg,q[0],q[2]):raise ValueError(('unverified non-FULL ray',q))
        n,_=block(reg,*q);n=n.rsplit(':',1)[-1]
        # Include thin walls, doors, steps, leaves and glass as whole opaque voxels.
        # This pessimistically rejects valid sights rather than claiming light through foliage.
        return None if n in A.AIR else n
    def shoot(eye,coords,k):
        for xyz in coords:
            goal=tuple(n+.5 for n in xyz)
            for qr in ray(eye,goal):
                n=occluder(qr)
                if n is None:continue
                dx,dy,dz=qr[0]-cat['X'],qr[1]-cat['Y'],qr[2]-cat['Z']
                u,v=A.rot(dx,dz,-cat['Rot'])
                # A line aimed at a spire often strikes the SIDE of that very spire first.
                if k=='rose':
                    if 'stained_glass' in n and abs(u)<=6 and 20<=dy<=34 and 0<=v<=4:return True
                elif 48<=dy<=81 and -1<=v<=15 and abs(u-(14 if k=='right' else -14))<=5:return True
                break
        return False
    for x,z in sorted(connected):
        if max(abs(x-OLDX),abs(z-OLDZ))>74 or (7*(x-CX)+3*(z-CZ))%13:continue
        y=walk[x,z];eye=(x+.5,y+2.62,z+.5)
        ids=[v for v in art if abs(v['X']-x)+abs(v['Z']-z)<=12]
        visible=[k for k in ('left','right') if shoot(eye,target[k],k)]
        tower=len(visible)
        rose=shoot(eye,target['rose'],'rose')
        rows[x,z]={'floor':y,'towers':tower,'rose':rose,'near_merchant':bool(ids),'visible_crowns':visible}
    return rows,target
def tally(rows):
    a=collections.Counter()
    for r in rows:
        a['stations']+=1
        if r['towers']:a['one_or_both_crowns']+=1
        if r['towers']==2:a['both_crowns']+=1
        if r['rose']:a['rose']+=1
        if r['towers'] and not r['rose']:a['crown_without_rose']+=1
        if not r['towers'] and not r['rose']:a['hidden']+=1
    return dict(a)
def examples(rows):
    return [dict(x=x,z=z,**v) for (x,z),v in rows.items() if v['near_merchant'] and v['towers'] and not v['rose']][:8]
co,tc=one(a.control)
out={'anchor':[CX,CZ],'frame':[OLDX,OLDZ,74],'road_lattice':'(7*(x−13784)+3*(z−21784))%13=0; Chebyshev radius 74 from old anchor; saved support + 2.62, same-elevation intersection for comparisons','strictness':'Every non-air/plant voxel is treated as opaque; a ray is not a continuous view or proof of attractive or uninterrupted skyline. Approximation, not a client framebuffer.','control':{'world_targets':tc,'all':tally(co.values())}}
if a.candidate:
    ca,ta=one(a.candidate)
    common=sorted(q for q,r in co.items() if q in ca and ca[q]['floor']==r['floor'])
    common_keys=set(common)
    out.update(candidate={'world_targets':ta,'all':tally(ca.values()),'samples_near_new_dwellings':tally(v for v in ca.values() if v['near_merchant']),'examples_near_new_dwellings':examples(ca)},same_ground_control=tally(co[q] for q in common),same_ground_candidate=tally(ca[q] for q in common),candidate_only_or_changed_ground=tally(v for q,v in ca.items() if q not in common_keys),transitions={'at_least_one_crown_gained':sum(bool(ca[q]['towers']) and not co[q]['towers'] for q in common),'at_least_one_crown_lost':sum(bool(co[q]['towers']) and not ca[q]['towers'] for q in common)})
    if a.view:
        # FIRST in X,Z order, not the prettiest image. Low enough angle to keep the near street and spire in one shot.
        eligible=[]
        for (x,z),v in sorted(ca.items()):
            if not v['near_merchant'] or v['rose'] or not v['towers']:continue
            eye=[x+.5,v['floor']+2.62,z+.5];tower=ta[v['visible_crowns'][0]][0]
            dx,dy,dz=[u+.5-w for u,w in zip(tower,eye)]
            flat=math.hypot(dx,dz);elevation=math.degrees(math.atan2(dy,flat))
            if 25<elevation<=43 and 1<flat<=115:
                aimed=[eye[0]+dx,eye[1]+flat*math.tan(math.radians(elevation/2)),eye[2]+dz]
                eligible.append((x,z,eye,aimed,flat,elevation))
        if eligible:
            x,z,eye,aim,flat,elevation=eligible[0]
            spec={'name':'crown-from-merchant-lane','eyeXZ':[x,z],'fixedEye':eye,'target':aim,'far':math.ceil(flat)+7,'height':88,'fov':78}
            a.view.parent.mkdir(parents=True,exist_ok=True);a.view.write_text(json.dumps([spec],indent=2)+'\n')
            out['first_eligible_landmark_view']={'pose':spec,'elevation_deg':round(elevation,2),'same_floor_in_control':(x,z) in common_keys}
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
