#!/usr/bin/env python3
"""Measure the reviewed model share and usable entrances in a freshly saved start."""
import argparse, collections, json, math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('metrics',type=Path)
p.add_argument('--approved',type=Path,default=Path(__file__).resolve().parents[1]/'src/main/resources/assets/terra_settlements/architecture-approved.tsv')
p.add_argument('--output',type=Path);p.add_argument('--demand-reviewed',action='store_true',help='Require all, not merely one, residential lots in the covered witness to be signed off')
o=p.parse_args()
a=set(l.split()[0] for l in o.approved.read_text().splitlines() if l.strip() and not l.startswith('#'))
d=json.loads(o.metrics.read_text());lots=d['lots'];homes=[x for x in lots if x['resident']];checks=d['residence_checks']
def counts(selected):
    return dict(sorted(collections.Counter(v['id'] for v in selected).items()))
approved=[x for x in homes if x['id'] in a];lost=[x for x in homes if x['id'] not in a];ap=[x for x in lots if x['id'] in a]
retired=[x['id'] for x in lots if x['id'].startswith(('v07_16_','v16_mit_port_','v17_','v07_17_')) and x['id'] not in a]
rs=[]
for j,q in enumerate(approved):
    for t in approved[:j]:
        if t['id']==q['id']:
            rs.append((math.hypot(q['door'][0]-t['door'][0],q['door'][2]-t['door'][2]),q['id'],q['door'],t['door']))
r={'at':[d['city'][0],d['center_y'],d['city'][1]],'sha256_mod':d['archive_sha256'],'residences':len(homes),
   'flat_or_natural':'See the corresponding inputs.json from native generation.',
   'approved_residences':len(approved),'approved_distinct_residences':len(counts(approved)),'approved_residence_ids':counts(approved),'other_residences':counts(lost),
   'other_public_service':counts([x for x in lots if not x['resident'] and x['id'] not in a]),'approved_public':counts([x for x in ap if not x['resident']]),
   'retired_016_or_unreviewed_017_in_new_generation':retired,'failed_road_door_bed':d['failed_residence'],'overlaps':d['above_ground_shared_structure_voxels'],
   'footprint_overlaps':d['core_occupied_lot_xz_overlap'],'closest_duplicate_residential_doors':min(rs) if rs else None,
   'num_residents':len(homes),'entrances_connected_to_real_doors_and_beds':checks['resident_door_and_reachable_bed_from_main_road'],
   'disconnected_walkable_road_cells':d['roads']['disconnect_walkable'],'model_road_intrusions':d['roads']['model_intrusions'],
   'actual_approved_material_pct':{x['id']+str(x['door']):x['saved_material_matches']['same_material_pct'] for x in ap},
   'full_lots_missing':checks['missing_full_lots'],'role_paths':{k:v for k,v in checks.items() if 'jobs' in k},
   'approved_entrances':[dict(id=x['id'],role=x['role'],door=x['door'],rotation=x['rot'],jobs=[x['jobs_reachable'],x['total_jobs']],beds=[x['reachable_beds'],x['total_beds']]) for x in ap]}
report=json.dumps(r,indent=2);print(report)
if o.output:o.output.write_text(report+'\n')
if o.demand_reviewed and (not approved or lost or retired or r['failed_road_door_bed'] or r['overlaps'] or r['footprint_overlaps'] or r['full_lots_missing']
                      or checks['resident_reachable_jobs_count']!=checks['resident_total_jobs_count'] or r['entrances_connected_to_real_doors_and_beds']!=len(homes)):
    raise SystemExit('Saved-world architecture gate failed; inspect report')
