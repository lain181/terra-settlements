#!/usr/bin/env python3
"""Independent vanilla/Fabric saved city check. Never edits chunks.
Reader dependencies from provided replay harness, not a terrain/planner simulator.
Usage: city_saved.py RUN --src CHECKOUT --out LABEL [--render]
"""
import sys,json,argparse,math,collections,statistics,itertools,functools
from pathlib import Path
Q=Path(__file__).resolve().parent
W=Q.parent
sys.path.insert(0,str(Q))
import native_close_audit as A
from mca_reader import block,chunk
ROLES=('cottage longhouse workshop hall farm mill watchtower market dock lighthouse barn square roads townhouse merchant inn smithy bakery carpenter pottery fishery warehouse stable chapel guildhall bathhouse weaver apothecary granary edge_cottage field courthouse parliament park fountain lamp curtain_wall bastion gate tree castle reserved41 reserved42 reserved43 reserved44 reserved45 reserved46 garden_plot').split()
OMIT={4,8,11,12,30,33,34,35,36,37,38,39,47} # cultivated/open/circulation/fortification, reported separately.
AIR={'air','cave_air','void_air','structure_void'}
CHANGED15={'mint_plains_armorer_house_1','mint_plains_big_house_1','mint_plains_cartographer_1','mint_plains_shepherds_house_1','mint_plains_small_house_8','mint_plains_stable_1','v07_09_place_windmill'}
N4=((1,0),(0,1),(-1,0),(0,-1))
def arche(s):return (s or '@recipe').removesuffix('_mirrored')
def is_new(s):return arche(s).startswith(('v07_16_','v16_mit_port_'))
def name(reg,x,y,z):return block(reg,x,y,z)[0].split(':')[-1]
def full(reg,x,z):return (chunk(reg,x//16,z//16) or {}).get('Status') in ('full','minecraft:full')
def walkable(reg,x,y,z):
 return full(reg,x,z) and A.support(name(reg,x,y,z)) and all(A.passable(name(reg,x,y+h,z)) for h in (1,2))
def flood_road(roads,center):
 if not roads:return set()
 r=min(roads,key=lambda p:math.dist(p,center));todo=[r];seen={r}
 while todo:
  x,z=todo.pop()
  for dx,dz in N4:
   q=x+dx,z+dz
   if q not in seen and q in roads and abs(roads[q]-roads[x,z])<=1:seen.add(q);todo.append(q)
 return seen
def qtile(v,f):
 if not v:return None
 v=sorted(v);i=(len(v)-1)*f;return round(v[int(i)]+(v[math.ceil(i)]-v[int(i)])*(i%1),2)
def span(v):return {k:qtile(v,e) for k,e in [('p10',.1),('median',.5),('p90',.9)]}
def building_body(reg,p):
 # Roofed height mask, LIMITED to ground parcel. Require 3 blocks at Y+2 or
 # higher incl. vertical mass >3; exclude tree foliage, furniture and ornaments.
 # Includes chimneys and gables; this is not a claim of detected roof material.
 s=set();heads=[]
 for u in range(-(p['W']//2),p['W']//2+1):
  for v in range(p['D']):
   x,_,z=A.world(p,u,0,v)
   if not full(reg,x,z):continue
   high=[]
   for h in range(1,min(49,p['BB'][4]-p['Y'])+1):
    n=name(reg,x,p['Y']+h,z)
    if (n in AIR or A.passable(n) or n.endswith(('_leaves','_pane','_wall','_fence','_bed','_chain','_sapling','_flower','_sign','_rail','_log')) or n in {'iron_bars','flower_pot','chain','water','bamboo','bell','cobweb','lantern','campfire','soul_campfire'} or n.startswith('potted_')):continue
    high.append(h)
   if high and high[-1]>=4 and (len(high)>=3 or any(name(reg,x,p['Y']+h,z).endswith(('_stairs','_slab','_tiles','_shingles')) for h in high if h>=4)):
    s.add((x,z));heads.append(high[-1])
 return s,span(heads)
def door_path(reg,p):
 # Some courtyard lots deliberately have an open front arch and TWO recessed
 # doors. Do not confuse "door exactly on v=0" with "no front access".
 a=p['W']//2;d=p['D'];mh=min(45,p['BB'][4]-p['Y'])
 @functools.lru_cache(None)
 def mat(u,h,v):return A.b(reg,A.world(p,u,h,v))
 def kind(u,h,v):return mat(u,h,v)[0]
 def door(q):
  u,h,v=q;n,s=mat(u,h,v);m,t=mat(u,h+1,v)
  return n.endswith('_door') and n==m and s.get('half','lower')=='lower' and t.get('half','lower')=='upper'
 def stand(q):
  u,h,v=q
  return -a<=u<=a and 0<=v<d and 1<=h<mh and A.passable(kind(u,h,v)) and A.passable(kind(u,h+1,v)) and (A.support(kind(u,h-1,v)) or kind(u,h,v)=='ladder')
 start=(0,1,0);todo=[(start,door(start))] if stand(start) else [];seen=set();doors=set();beds=set()
 while todo:
  pos,through=todo.pop()
  if (pos,through) in seen:continue
  seen.add((pos,through));u,h,v=pos
  if door(pos):doors.add(pos)
  for du,dv in N4:
   for dy in (0,1,-1):
    q=(u+du,h+dy,v+dv);nm,pr=mat(*q)
    if through and nm.endswith('_bed') and pr.get('part','foot')=='foot':beds.add(q)
    if not stand(q):continue
    if dy==1 and not A.passable(kind(u,h+2,v)) and not (kind(u,h-1,v).endswith('_stairs') or kind(q[0],q[1]-1,q[2]).endswith('_stairs')):continue
    if dy==-1 and not A.passable(kind(q[0],h+1,q[2])):continue
    state=q,through or door(q)
    if state not in seen:todo.append(state)
  if kind(u,h,v)=='ladder' or kind(u,h-1,v)=='ladder':
   for dh in (-1,1):
    q=(u,h+dh,v);state=q,through or door(q)
    if stand(q) and state not in seen:todo.append(state)
 return {'front_clear':stand(start),'door_on_boundary':door(start),'reached_2high_doors':sorted(doors),'beds_reached_after_real_door':sorted(beds)}
def hull_area(cells):
 q=sorted(set(cells))
 if len(q)<3:return 0.0
 def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
 def side(q):
  h=[]
  for x in q:
   while len(h)>=2 and cross(h[-2],h[-1],x)<=0:h.pop()
   h.append(x)
  return h
 h=side(q)[:-1]+side(list(reversed(q)))[:-1]
 return abs(sum(x[0]*y[1]-x[1]*y[0] for x,y in zip(h,h[1:]+h[:1])))/2
def exact_clearances(reg,p,new_source,cache):
 base=arche(p.get('BlueprintId'))
 if base=='@recipe':return None
 if base not in cache:
  sub='assets/terra_settlements/blueprints/'+base+'.json'
  if new_source.is_file():
   import zipfile
   with zipfile.ZipFile(new_source) as zf:
    if sub not in zf.namelist():return None
    j=json.loads(zf.read(sub))
  else:
   path=new_source/'src/main/resources'/sub
   if not path.exists():return None
   j=json.loads(path.read_text())
  sk=[]
  for u,h,v,pi in zip(*[iter(j['blocks'])]*4):
   nm=j['palette'][pi]['Name'].split(':')[-1]
   if h>=1 and nm not in AIR:sk.append((u,h,v,nm))
  cache[base]=sk
 mirrored=p['BlueprintId'].endswith('_mirrored')
 return {(x,y,z):nm for u,h,v,nm in cache[base] for x,y,z in [A.world(p,-u if mirrored else u,h,v)]}
def make_plan(reg,ps,walk,roads,city,rings,structures,roof,src,bld,save):
 from PIL import Image,ImageDraw,ImageFont
 c=city;R=99;S=3;L=(R*2+1)*S;I=Image.new('RGB',(L,L),(224,221,202));d=ImageDraw.Draw(I)
 def pp(x,z):return (x-c[0]+R)*S,(z-c[1]+R)*S
 def px(x,z,col):
  if abs(x-c[0])<=R and abs(z-c[1])<=R:
   xx,zz=pp(x,z);d.rectangle((xx,zz,xx+S-1,zz+S-1),fill=col)
 for p in ps:
  if p['Role']==30:
   for x,y,z,t in zip(*[iter(p['Cells'])]*4):px(x,z,(157,165,102))
 for x,z in roads:px(x,z,(158,142,117) if (x,z) in walk else (193,106,86))
 for i,(p,shape) in enumerate(zip(bld,structures)):
  col=(92,105,110) if p['Role'] in (23,24,31,32,40) else (106,91,80)
  if is_new(p.get('BlueprintId')):col=(38,124,113)
  for x,z in shape:px(x,z,col)
  x,_,z=A.world(p,0,0,0);px(x,z,(215,130,47))
 for p in ps:
  if p['Role']==39:px(p['X'],p['Z'],(59,100,61))
 for idx,(r0,r1) in enumerate(rings):
  if r1!=32:continue
  x,z=pp(c[0],c[1]);rad=r1*S
  for theta in range(0,360,12):d.arc((x-rad,z-rad,x+rad,z+rad),start=theta,end=theta+7,fill=(180,109,52),width=2)
 I.save(save)
def native_center(pieces,roads,xz):
 # 0.24 monumental plazas have no COURTYARD piece. Their fountain has a
 # facade anchor displaced from the geographic center: never mistake it for
 # the city center. Use the actual, known start anchor and a saved road height.
 sq=next((p for p in pieces if p['Role']==11),None)
 if sq is not None:return sq
 x,z=xz
 if not roads or not any(p.get('BlueprintId','').startswith('v07_24_') for p in pieces):raise ValueError('No verified plaza marker or monumental plaza')
 q=min(roads,key=lambda pt:((pt[0]-x)**2+(pt[1]-z)**2,pt))
 return dict(X=x,Y=roads[q],Z=z)

def analyse(run,src,save,typ='city',x=None,z=None):
 reg,pieces,roads,where=A.load(run,typ,x,z);center=native_center(pieces,roads,where);C=(center['X'],center['Z'])
 walk={a:y for a,y in roads.items() if walkable(reg,*[a[0],y,a[1]])};conn=flood_road(walk,C)
 bld=[p for p in pieces if p['Role'] not in OMIT];res=[p for p in bld if p.get('Resident')]
 cache={};occupied={};ex={};claimed={};approx={};camera_points=[]
 N=collections.Counter;dupes=N();maskdupes=N();lots=[];sums=N();allroof=set();shapes=[]
 nearroof=[];nearwalls=[];errs=[];roles=N(p['Role'] for p in pieces)
 for i,p in enumerate(bld):
  role=ROLES[p['Role']];key=arche(p.get('BlueprintId'));label=f'{i}:{role}({p["X"]},{p["Z"]})';x0,y0,z0=p['X'],p['Y'],p['Z'];a=p['W']//2;half={(x,z) for u in range(-a,a+1) for v in range(p['D']) for x,_,z in [A.world(p,u,0,v)]}
  xs=exact_clearances(reg,p,src,cache)
  raster_evidence=None
  if xs is not None:
   mismatch=N();actual_air=0
   for q,nm in xs.items():
    actual=name(reg,*q)
    if nm!=actual:mismatch[(nm,actual)]+=1
    if actual in AIR:actual_air+=1
   raster_evidence={'source_voxels':len(xs),'same_saved_material':len(xs)-mismatch.total(),'missing_air':actual_air,'same_material_pct':round(100*(1-mismatch.total()/max(1,len(xs))),2),'exceptions':[[a,b,n] for (a,b),n in mismatch.most_common(4)]}
   ex[i]=xs
   for q in xs:
    for j in occupied.get(q,()):dupes[j,i]+=1
    occupied.setdefault(q,[]).append(i)
  for q in half:
   for j in claimed.get(q,()):maskdupes[j,i]+=1
   claimed.setdefault(q,[]).append(i)
  shape,h=building_body(reg,p);shapes.append(shape);allroof.update(shape)
  pgal=A.test(p,reg,roads);front=A.world(p,0,0,-1);adj=(front[0],front[2])
  enters=adj in conn
  route=enters and abs(walk[adj]-y0)<=1
  rr=bool(p.get('Resident'));doorwalk=door_path(reg,p) if rr else None
  if rr:
   sums['residential']+=1
   sums['resident_front_road_reachable']+=bool(route)
   sums['resident_2high_door']+=pgal.get('door',False)
   sums['resident_has_reached_2high_door']+=bool(doorwalk['reached_2high_doors'])
   sums['resident_door_and_reachable_bed_from_main_road']+=bool(route and doorwalk['beds_reached_after_real_door'])
   sums['resident_has_reachable_bed_inside']+=bool(pgal.get('bed_reachable',0))
   sums['resident_reachable_jobs_count']+=pgal.get('jobs_reachable',0);sums['resident_total_jobs_count']+=pgal.get('jobs_total',0)
   if not (route and doorwalk['beds_reached_after_real_door']):errs.append([key,x0,y0,z0,route,doorwalk])
  sums['missing_full_lots']+=not pgal.get('full')
  lots.append(dict(id=key,role=role,rot=p['Rot'],door=[x0,y0,z0],resident=rr,to_front_door=route,two_high_door_at_boundary=pgal.get('door'),route_via_door=doorwalk,saved_material_matches=raster_evidence,reachable_beds=pgal.get('bed_reachable'),total_beds=pgal.get('bed_total'),jobs_reachable=pgal.get('jobs_reachable'),total_jobs=pgal.get('jobs_total'),closed_shop_chest_access=[pgal.get('chests_reachable'),pgal.get('chests_total')],ridge_h_spread=h,roofed_columns=len(shape),sky_columns_in_central_aisle=len(pgal.get('central_sky_columns',[])),actual_families_at_front=pgal.get('family_count')))
 rings=((0,32),(32,65),(65,95));rad=[];C0,C1=C
 for inner,outer in rings:
  area={(x,z) for x in range(C0-outer,C0+outer+1) for z in range(C1-outer,C1+outer+1) if inner**2<=(x-C0)**2+(z-C1)**2<outer**2}
  fullarea={q for q in area if full(reg,*q)};rs=len(fullarea&allroof);street=len(fullarea&set(conn));rad.append(dict(radius=[inner,outer],full_columns=len(fullarea),area=len(area),roofed_pct=round(100*rs/max(1,len(fullarea)),1),connected_walk_pct=round(100*street/max(1,len(fullarea)),1),doors=sum((p['X'],p['Z']) in fullarea for p in res)))
 # Gap from each resident door straight OUT to next true architecture in another
 # parcel at approximately human head height. Reject unrelated grass paths by
 # requiring at least one connected public road cell before the opposite wall.
 gaps=[];none_found=0
 for i,p in enumerate(bld):
  if not p.get('Resident'):continue
  traverses=False;hit=None
  for n in range(1,36):
   x,_,z=A.world(p,0,0,-n);q=x,z;traverses|=q in conn
   if not traverses or not any(j!=i for j in claimed.get(q,())):continue
   by=p['Y'];g=[name(reg,x,by+h,z) for h in (1,2,3)]
   if sum(not A.passable(v) or v.endswith(('_door','_fence_gate')) for v in g)<2:continue
   hit=n-1;break
  lots[i]['opposite_body_gap']=hit
  if hit is None:none_found+=1
  else:gaps.append(hit)
 slopes=[l['ridge_h_spread']['p90']-l['ridge_h_spread']['p10'] for l in lots if l['resident'] and l['ridge_h_spread']['p10'] is not None]
 frontages=dict(facing_other_built_edge_within35=len(gaps),none_within35=none_found,clear_horizontal_blocks=span(gaps),buildings_6to10_blocks=sum(6<=x<=10 for x in gaps))
 cityarea=hull_area(allroof);rd_d=[math.dist((p['X'],p['Z']),C) for p in bld if p.get('Resident')]
 morphology=dict(residence_roofed_column_height_spread=span(slopes),cross_street_wall_gap_from_resident_door=frontages,roofed_column_count=len(allroof),area_inside_outer_building_convex_hull=cityarea,mass_coverage_within_hull_pct=round(100*len(allroof)/max(1,cityarea),1),resident_distance_to_square=span(rd_d))
 # The post and trees are pieces but NEVER buildings/urban collisions. Exact above-grade footprint comparison ignores shared parcel grading and surrounding air. 
 road_blockers=N();structure_blocks_in_road=[]
 for (x,z),y in roads.items():
  if (x,z) in walk:continue
  for h in (1,2):
   yy=y+h;nn=name(reg,x,yy,z)
   if A.passable(nn):continue
   road_blockers[nn]+=1
   owners=occupied.get((x,yy,z),[])
   if owners:structure_blocks_in_road.append({'xyz':[x,yy,z],'block':nn,'buildings':[lots[j]['id'] for j in owners]})
 ids=N(l['id'] for l in lots);names={i:l['id']+' at '+str(l['door']) for i,l in enumerate(lots)}
 def pairs(d):return [{'a':names[a],'b':names[b],'cells':n} for (a,b),n in sorted(d.items(),key=lambda v:-v[1])]
 import hashlib
 jar_sha256=hashlib.sha256(src.read_bytes()).hexdigest() if src.is_file() else None
 rep=dict(archive_sha256=jar_sha256,city=list(C),center_y=center['Y'],roles={ROLES[k]:v for k,v in sorted(roles.items())},building_count=len(bld),exact_blueprints=len(ex),recipe_lots_unattributed=len(bld)-len(ex),per_archetype=ids,uses_actual_v16=sum(n for id,n in ids.items() if is_new(id)),uses_authored_v16=sum(n for id,n in ids.items() if id.startswith('v07_16_')),uses_licensed_v16=sum(n for id,n in ids.items() if id.startswith('v16_mit_port_')),uses_7_inplace_015=sum(ids[id] for id in CHANGED15),roads=dict(serialized=len(roads),full_walkable=len(walk),actually_center_connected=len(conn),disconnect_walkable=len(walk)-len(conn),saved_floor_materials=dict(N(name(reg,x,y,z) for (x,z),y in roads.items())),headroom_obstructions=dict(road_blockers),model_intrusions=structure_blocks_in_road),residence_checks=sums,street_and_silhouette=morphology,failed_residence=errs,above_ground_shared_structure_voxels=pairs(dupes),core_occupied_lot_xz_overlap=pairs(maskdupes),radial=rad,lots=lots,notes=['All inputs are saved blocks in FULL chunks from native no-edit/force-gen test.','Exact overlaps use rotated and, when needed, mirrored above-floor authored voxel positions; no lamp, tree, park, field, road or apron counts. They are intended position overlaps, flagged for inspection; procedural recipe lots report separately.','Roof proxy counts verified raised architectural columns in the real parcel; not a roof-material classifier; central public squares intentionally contribute zero. Fixed radius bins in blocks.','Door/bed checks use walkable floor, two-cell clearance and stairs/openable door approximation, not mob pathfinder.'])
 save.mkdir(parents=True,exist_ok=True);(save/'metrics.json').write_text(json.dumps(rep,indent=2));make_plan(reg,pieces,walk,roads,C,rings,shapes,allroof,src,bld,save/'measured-plan.png')
 print(json.dumps({k:v for k,v in rep.items() if k not in ('lots','per_archetype','notes','core_occupied_lot_xz_overlap','above_ground_shared_structure_voxels')},indent=1),flush=True)
 return reg,pieces,roads,C
def render_views(run,save,typ='city',x=None,z=None,custom=None,width=800):
 sys.path.insert(0,str(Q))
 import native_textured as T
 # 26.3 Anvil palette may store a string for the registered DEFAULT state.
 # Vanilla JSON 'first variant' is often not that default (notably log axis, stair
 # half/shape/facing, door side). Restore from actual volatile runtime registry.
 fallback=(Q/'vanilla-defaults.json')
 if not fallback.exists():raise FileNotFoundError('First run VanillaDefaults.java in the target game runtime.')
 defaults=json.loads(fallback.read_text())
 reg,ps,roads,where=A.load(run,typ,x,z)
 city=native_center(ps,roads,where);cx,cz=city['X'],city['Z'];k={q:y for q,y in roads.items() if walkable(reg,q[0],y,q[1])};connected=flood_road(k,(cx,cz))
 # Same requested anchor/azimuth for both generations. Snap only if no saved traversable street at exact anchor. Record displacement; not an identical XYZ unless displacement=0 both.
 views=custom or [('north-trades',-3,-52,-0.83,-.30,0.16,32,85),('civic-lane',0,7,-.91,.35,.17,42,87)]
 records=[]
 for tag,dx,dz,vx,vz,pitch,far,fov in views:
  x0,z0=cx+dx,cz+dz;x,z=min(connected,key=lambda p:((p[0]-x0)**2+(p[1]-z0)**2,p));y=k[x,z];eye=(x+.5,y+2.62,z+.5);aim=(eye[0]+vx*18,eye[1]+pitch*18,eye[2]+vz*18);v=T.collect(reg,eye,aim,far);v={q:(n,{**defaults.get(n,{}),**p}) for q,(n,p) in v.items()}
  im,n=T.render(v,eye,aim,W=width,H=round(width*.635),fov=fov);save.mkdir(parents=True,exist_ok=True);im.save(save/(tag+'.jpg'),quality=92)
  rec=dict(name=tag,eye=eye,aim=aim,requested_anchor=[x0,z0],anchor_shift_xz=[x-x0,z-z0],saved_cells=len(v),rendered_faces=n,fov=fov,vanilla_textures='Mojang 26.3 client; registered default states expanded');records.append(rec);print(tag,rec,flush=True)
 (save/'cameras.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('run',type=Path);a.add_argument('--src',type=Path,default=W/'base',help='Exact matching mod JAR (preferred) or corresponding checkout');a.add_argument('--out',type=Path,required=True);a.add_argument('--type',default='city');a.add_argument('--x',type=int);a.add_argument('--z',type=int);a.add_argument('--render',action='store_true');a.add_argument('--render-only',action='store_true');a.add_argument('--cameras',type=Path);a.add_argument('--width',type=int,default=800)
 o=a.parse_args()
 if not o.render_only:analyse(o.run,o.src,o.out,o.type,o.x,o.z)
 if o.render or o.render_only:render_views(o.run,o.out,o.type,o.x,o.z,json.loads(o.cameras.read_text()) if o.cameras else None,o.width)
