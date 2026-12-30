#!/usr/bin/env python3
"""Read the actual visible flank at three reported natural door anchors in two saved ordinary city seeds.
The measured windows are selected by model coordinates, not visually similar ored/bricked blocks elsewhere.
Outputs *block types*, not an aesthetic score, door/route proof, or generic all-city test."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('first',type=Path);p.add_argument('revised',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/'tools/architecture_replay'));import city_saved as S
checks=[('chartmaker-72-road-eyes',13765,21769,-1),('chartmaker-103-road-eyes',13779,21734,-1),('printer-7-road-eyes',13745,21737,1)]
def get(run):
 reg,ps,_,_=S.A.load(run,'city',13784,21784);hs={};mods=list((run/'mods').glob('*[Ss]ettlements*.jar'))
 if len(mods)!=1:raise SystemExit(f'Expected a single production mod in {run.name}, found {len(mods)}')
 for label,x,z,side in checks:
  h=next(v for v in ps if v['X']==x and v['Z']==z and v.get('BlueprintId','').startswith('v26_'));u=side*(h['W']//2)
  def vt(local):return [S.name(reg,*S.A.world(h,*pt)) for pt in local]
  if h['BlueprintId'].startswith('v26_chart'):
   hi=[(u,y,v) for y in (6,7) for v in (3,6)]
   low=[(u-side,y,v) for y in (2,3) for v in (3,4)];aperture=[(u,y,v) for y in (2,3) for v in (3,4)];gate=[(u,1,10)]
  else:
   # Raised printer uses v=1,3; a full-end printer v=2,4. Measure in distinct groups rather than selecting winner.
   hi=[(u,y,v) for y in (5,6) for v in (1,2,3,4)]
   low=[(u,y,3) for y in (2,3)];aperture=low;gate=[(u,1,8)]
  hs[label]=dict(door=[x,h['Y'],z],structural_id=h['BlueprintId'],local_side=side,exterior_upper_states=vt(hi),lower_recessed_or_surface_states=vt(low),exterior_lower_states=vt(aperture),local_wicket=vt(gate))
 return dict(jar_sha256=hashlib.sha256(mods[0].read_bytes()).hexdigest(),three_flanks=hs)
a.out.write_text(json.dumps({'first':get(a.first),'revised':get(a.revised)},indent=2)+'\n')
