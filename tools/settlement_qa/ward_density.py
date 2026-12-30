#!/usr/bin/env python3
'''Read-only occupancy and repetition in a true saved native city & independent source projection of its unpersisted prebuilding charter. No circular city or adjective-based grouping.''' 
import argparse,sys,math,json,collections,gzip,csv,hashlib,zipfile,functools,re
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('run',type=Path);P.add_argument('--repo',type=Path,required=True);P.add_argument('--xz',nargs=2,type=int,required=True);P.add_argument('--wards',type=Path,required=True);P.add_argument('--base-terrain',required=True);P.add_argument('--out',type=Path,required=True);o=P.parse_args();sys.path.insert(0,str(o.repo.resolve()/'tools/architecture_replay'));import city_saved as S;from PIL import Image,ImageDraw
cx,cz=o.xz;r,ps,roads,_=S.A.load(o.run,'city',cx,cz);z=zipfile.ZipFile(o.run/'mods/terra-settlements.jar');heads={};anchors={0:{},1:{}};wet=set();ground={}
for l in o.wards.read_text().splitlines():
 if 'QA_ANCHOR ' in l:
  a,w,x,y=l.split('QA_ANCHOR ')[-1].split();anchors[int(a)][w]=int(x),int(y)
 if 'QA_WARD ' in l:
  a,org,eco,char,stage,nwet=l.split('QA_WARD ')[-1].split();heads[int(a)]=dict(origin=org,economy=eco,charter=char,stage=int(stage),wet_samples=int(nwet));
if o.base_terrain!='flat':
 with gzip.open(o.base_terrain,'rt') as f:
  for v in csv.DictReader(f,delimiter='\t'):
   pt=(int(v['x']),int(v['z']));ground[pt]=int(v['ground']);
   if int(v['top'])>int(v['ground']):wet.add(pt)
# Convex urbanized envelope including actual empty gardens/streets/alleys, bounded by corners of real built lots, not the serialized groundworks extent.
def hull(nodes):
 q=sorted(set(nodes));
 def side(q):
  H=[]
  def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
  for n in q:
   while len(H)>1 and cross(H[-2],H[-1],n)<=0:H.pop()
   H.append(n)
  return H
 return side(q)[:-1]+side(list(reversed(q)))[:-1]
# Shell equivalence disregards all palette substitutions, mirrors and orientations; ordinary interiors/fixtures not counted for outer-solid skyline.
@functools.lru_cache(None)
def forms(id):
 id=id.removesuffix('_mirrored');ref='assets/terra_settlements/blueprints/'+id+'.json';j=json.loads(z.read(ref));pal=[v['Name'].split(':')[-1] for v in j['palette']];pts={};
 for x,y,v,n in zip(*[iter(j['blocks'])]*4):
  m=pal[n];
  if y<1 or m in S.AIR or S.A.passable(m) or m.endswith(('_pane','_chain','_flower','_button','_lantern','_trapdoor','_fence','_fence_gate','_sign','_wall','_button','_candle','_bed','_carpet','_roots')) or m.startswith('potted_') or m in ('torch','lantern','iron_bars','flower_pot','barrel','lectern','bookshelf','ladder','brewing_stand','loom','chest','campfire','crafting_table','furnace','smoker'):continue
  pts[x,v]=max(y,pts.get((x,v),0))
 def canon(mask):
  variants=[]
  for flip in [-1,1]:
   for turn in range(4):
    arr=[(*S.A.rot(u*flip,v,turn),h) for (u,v),h in mask.items()];U=min(x for x,_,_ in arr);V=min(y for _,y,_ in arr);variants.append(repr(sorted((x-U,y-V,k) for x,y,k in arr)).encode())
  return hashlib.sha256(min(variants)).hexdigest()[:16]
 h=canon(pts);bound=canon({k:1 for k,v in pts.items() if v>=4});return h,bound
from collections import Counter as C
roof=set(); corners=[];parcels=set();homes=[]
for p in ps:
 if p['Role'] in S.OMIT or not (p.get('BlueprintId') or 0<p['W']<120 and 0<p['D']<120):continue
 rr,_=S.building_body(r,p);roof|=rr;a=p['W']//2;corners+= [(b[0],b[2]) for u in (-a,a) for v in (0,p['D']-1) for b in [S.A.world(p,u,0,v)]];parcels.update((b[0],b[2]) for u in range(-a,a+1) for v in range(p['D']) for b in [S.A.world(p,u,0,v)]);
 if p.get('Resident')==1:
  id=p.get('BlueprintId','');hs,plan=forms(id) if id else ('unknown','unknown');homes.append((p['X'],p['Z'],id,hs,plan))
HH=hull(corners);x0=min(x for x,_, in HH);x1=max(x for x,_ in HH);z0=min(z for _,z in HH);z1=max(z for _,z in HH);im=Image.new('1',(x1-x0+1,z1-z0+1));ImageDraw.Draw(im).polygon([(x-x0,z-z0)for x,z in HH],fill=1);env={(x,z) for x in range(x0,x1+1) for z in range(z0,z1+1) if im.getpixel((x-x0,z-z0))};sq=set();
for p in ps:
 if p['Role']!=11:continue
 if p.get('Cells'):sq.update((x,z) for x,y,z,t in zip(*[iter(p['Cells'])]*4))
 else:sq.update((p['X']+i,p['Z']+j) for i in range(-p['W']//2+1,p['W']//2+1) for j in range(-p['D']//2+1,p['D']//2+1))
# Serializable public square / apron paving is also contained in road cells; remove union, not the geometric plaza twice.
public=set(roads)|sq;dry=env-wet-public
def fit(x,z):
 if o.base_terrain=='flat':return True
 for ax,bz in [(3,4),(4,3)]:
  area=[(x+i,z+j) for i in range(-ax,ax+1) for j in range(-bz,bz+1)];
  if any(k in wet or k not in ground for k in area):continue
  h=[ground[k] for k in area];
  if max(h)-min(h)<=3:return True
 return False
fitland={p for p in dry if fit(*p)}
report=dict(seed=json.loads((o.run/'inputs.json').read_text())['seed'],jar_sha256=json.loads((o.run/'inputs.json').read_text())['sha256'],xz=o.xz,urban_domain=dict(convex_lot_envelope=len(env),wet_inside=len(env&wet),public_road_and_square_cells_inside=len(env&public),dry_land_excl_public=len(dry),roofed_dry=len(dry&roof),roofed_pct=round(100*len(dry&roof)/len(dry),2)),areas={},historical_ward_projections=[],homes=len(homes),notes=['Denominator is dry land inside the convex hull of actual built parcels, excluding serialized public roads and square. It is not a claim that every free cell passes engineering subsoil/window/grade constraints. Sparse outlier lots and empty gardens remain in denominator; we give a second bounded core aperture.','The additional small-house-grade denominator requires an all-dry 7×9 or 9×7 centered window of the original terrain and <=3 block variation over EVERY column; this is a geometric proxy, not a claim about cave bearing, future streets, doors and allowable cut/fill.', 'Ward anchors use the exact build charter evaluated on the native base terrain. They are NOT persisted in Anvil: report both plausible survey axes unless proven separately. Formal ward does not imply the dedicated capital placer honored every ward.','Roof mask uses verified actual raised architectural columns, *not* full rectangular plot or tree cover. Shape hashes normalize rotation/reflection and omit materials/furniture. Exact structural-top height grids group compatible silhouettes, not similarity judgments. The coarser frontage-outline signature ignores height entirely, so it is only a countercheck and does not claim each group looks identical.']);
for rad in (24,32,48,64):
 sub={pos for pos in dry if math.dist(pos,o.xz)<=rad};report['areas'][str(rad)]={'denominator_dry_nonpublic':len(sub),'roofed':len(sub&roof),'roofed_pct':round(100*len(sub&roof)/max(len(sub),1),2)}
for axis in [0,1]:
 an=anchors[axis];hd=heads[axis];active=['OLD','CROFT','YARD','EXCHANGE'][:4 if hd['stage']>=3 else 3 if hd['stage']==2 else 2];wards={k:set()for k in active}
 for x,y in dry:
  ward=min(active,key=lambda k:abs(an[k][0]-x)+abs(an[k][1]-y)+(7 if k=='CROFT' else 0));wards[ward].add((x,y))
 metrics={};
 for k,sub in wards.items():
  aperture={p for p in sub if math.dist(p,an[k])<=32};metrics[k]={'whole_land':len(sub),'whole_covered':len(sub&roof),'whole_pct':round(100*len(sub&roof)/max(1,len(sub)),2),'anchor_radius32_land':len(aperture),'anchor_radius32_covered':len(aperture&roof),'anchor_radius32_pct':round(100*len(aperture&roof)/max(1,len(aperture)),2),'eligible_small_house_grade_land':len(sub&fitland),'eligible_small_house_grade_covered':len(sub&fitland&roof),'eligible_small_house_grade_pct':round(100*len(sub&fitland&roof)/max(1,len(sub&fitland)),2)}
 report['historical_ward_projections'].append(dict(survey_axis=axis,**hd,anchors=an,occupancy=metrics))
reprs={};
for i,key in enumerate(('model_id','structural_topography_groups','material_free_footprint_groups'),start=2):
 counts=C(t[i] for t in homes);ds=[];adj=Counter=C();worst=None
 for k,t in enumerate(homes):
  for t2 in homes[k+1:]:
   if t2[i]!=t[i]:continue
   d=math.dist(t[:2],t2[:2]);ds.append(d)
   if d<=20:adj[t[i]]+=1
   if worst is None or d<worst[0]:worst=(d,t,t2)
 reprs[key]=dict(distinct=len(counts),five_most_common=counts.most_common(5),same_family_pairs_within_20_blocks=sum(adj.values()),closest_repeat=None if not worst else dict(entrance_distance=round(worst[0],2),homes=[worst[1][:3],worst[2][:3]]));
report['residential_repetition']=reprs;o.out.parent.mkdir(parents=True,exist_ok=True);o.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'areas':report['areas'],'wards':[f['occupancy']['OLD']for f in report['historical_ward_projections']],'repetition':reprs}));
