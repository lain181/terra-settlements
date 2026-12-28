#!/usr/bin/env python3
"""Read only actual 26.3 Anvil + embedded JAR blueprints. Do not equate asset
inspection with an actual regional street or with in-game AI pathfinding."""
from pathlib import Path
import math,collections,sys,json,zipfile,hashlib,argparse
sys.path.insert(0,str(Path(__file__).parent/'architecture_replay'));import city_saved as S
p=argparse.ArgumentParser();p.add_argument('witness',type=Path);p.add_argument('jar',type=Path);p.add_argument('metrics',type=Path);p.add_argument('out',type=Path);p.add_argument('--style',required=True,choices=['alpine','dutch','flemish']);a=p.parse_args()
what,x,z=json.loads((a.witness/'points.json').read_text())[0];reg,ps,roads,_=S.A.load(a.witness,what,x,z);style=a.style;d=json.loads(a.metrics.read_text());assert hashlib.file_digest(open(a.jar,'rb'),'sha256').hexdigest()==d['archive_sha256']
zipf=zipfile.ZipFile(a.jar);ledger={t.split()[0]:t.split()[1] for t in zipf.read('assets/terra_settlements/architecture-approved.tsv').decode().splitlines() if t.strip() and not t.startswith('#')}
local={(p['X'],p['Y'],p['Z']):p for p in ps if p.get('BlueprintId','').startswith('v19_trek_')};km='v19_trek_'
assert all(c['BlueprintId'].startswith(km) for c in local.values()),'cross-region leak'
homes=[p for p in ps if p.get('Resident')==1];hr=[p for p in homes if p.get('BlueprintId','').startswith(km)]
allids=collections.Counter();tests=[];reasons=[]
for lot in d['lots']:
 door=tuple(lot['door']);q=local.get(door)
 if not q:continue
 id=q['BlueprintId'];raw=zipf.read('assets/terra_settlements/blueprints/'+id+'.json');assert hashlib.sha256(raw).hexdigest()==ledger[id]
 bp=json.loads(raw);allids[id]+=1;bad=[]
 stat=lot['saved_material_matches'];assert stat is not None
 if stat['same_material_pct']<98.0:bad.append('saved_material<98%')
 if not lot['to_front_door']:bad.append('front_not_reached_from_main_road')
 if q['Resident'] and not lot['route_via_door']['beds_reached_after_real_door']:bad.append('no_real_door_to_bed')
 if lot['jobs_reachable']!=lot['total_jobs']:bad.append('unreachable_job')
 if lot['reachable_beds']!=lot['total_beds']:bad.append('unreachable_bed')
 floors=bp['floor_mask'];gaps=[]
 for u,v in floors:
  if S.A.b(reg,S.A.world(q,u,-1,v))[0] in S.AIR|{'water','lava'}:gaps.append([u,v])
 if gaps:bad.append('foundation_under_floor_air_or_fluid')
 grade=q.get('GradeCells',[]);relief=[-g for u,v,g,k in zip(*[iter(grade)]*4) if k==1 and g<0]
 geometry={'floor_mask_columns':len(floors),'unsupported':gaps,'max_graded_fill':max(relief,default=0),'marked_apron_connected':lot['to_front_door'],'saved_materials':stat['same_material_pct'],'beds_reachable_total':[lot['reachable_beds'],lot['total_beds']],'jobs_reachable_total':[lot['jobs_reachable'],lot['total_jobs']],'sha256':ledger[id],'source_above_floor_voxels':stat['source_voxels'],'actual_xyz':door,'rotation':q['Rot'],'role':lot['role'],'resident':bool(q['Resident']),'problems':bad}
 tests.append({'id':id,**geometry});reasons+=bad
if len(hr)<2:reasons.append('fewer_than_two_regional_homes')
if len(allids)<2:reasons.append('only_one_local_building_type')
if len(hr)<len(homes)*.40:reasons.append('less_than_40pct_local_homes')
checks=d['residence_checks'];report={'status':'pass' if not reasons else 'attention','issues':dict(collections.Counter(reasons)),'placement':what,'seed':json.loads((a.witness/'inputs.json').read_text())['seed'],'mod_sha256':d['archive_sha256'],'spawn_or_center':[x,d['center_y']+1,z],'style':style,'all_residences':len(homes),'author_map_regional_residences':len(hr),'distinct_regionals':len(allids),'all_regional_lots':dict(allids),'other_regions':[],'stable_road_to_door_to_bed_all_homes':[checks['resident_door_and_reachable_bed_from_main_road'],len(homes)],'road_intrusions':d['roads']['model_intrusions'],'disconnected_walk_cells':d['roads']['disconnect_walkable'],'source_overlaps':d['above_ground_shared_structure_voxels'],'footprint_overlaps':d['core_occupied_lot_xz_overlap'],'missing_fully_loaded_lots':checks['missing_full_lots'],'regional_checks':tests}
a.out.write_text(json.dumps(report,indent=2));print(style,what,[x,z],len(hr),'/',len(homes),'res',dict(allids),'issues',report['issues'])
