"""Measure the two author cuts from actual Fantasy Town MCA blocks and count
what remained of the previously licensed parcel after joining the civic campus.
Pass extracted official regions from Fantasy Town v1, SHA in licensed_fantasy/README.
Outputs numeric observations, NOT map assets or bundled textures.
"""
from geometry import ROOT,A,json,Counter
from assemblies import author_wing
from geometry import Civic
import sys
sys.path.insert(0,str(ROOT/'tools'));import mca_reader
cuts=json.loads((ROOT/'tools/licensed_fantasy/cuts.json').read_text());region=sys.argv[1];answer={}
for role,model,transform in [('chapel','bell_chapel',(0,1,0)),('exchange','cloth_exchange',(-4,15,1))]:
 src=next(cut for cut in cuts if cut['id']=='v17_fantasy_'+model);f,t=src['source_floor'],src['source_top'];recs=src['rectangles'];columns={(x,z) for a,b,c,d in recs for x in range(a,c+1) for z in range(b,d+1)};mat=Counter();windows=Counter();doors=[]
 for x,z in columns:
  for y in range(f,t+1):
   name,props=mca_reader.block(region,x,y,z);name=name.removeprefix('minecraft:')
   if name.endswith('air') or name in ('structure_void','jigsaw','structure_block','light','barrier'):continue
   mat[name]+=1
   if 'glass' in name:windows[y-f]+=1
   if name.endswith('_door') and props.get('half')=='lower':doors.append([x,y,z]);
 target='v07_24_atelier_'+('abbey' if role=='chapel' else 'fondaco');j=json.loads((A/(target+'.json')).read_text());pal=[(st['Name'].split(':')[-1],tuple(sorted(st['Properties'].items()))) for st in j['palette']];vox={(x,y,z):pal[k] for x,y,z,k in zip(*[iter(j['blocks'])]*4)};tmp=Civic('tmp',55,60,24);total=author_wing(tmp,model,*transform);same=sum(vox.get(k)==v for k,v in tmp.V.items());coords=len(vox.keys()&tmp.V.keys());
 answer[model]={'upstream_cut_source_floor':f,'source_xyz_bounds_incl_turf':[min(x for x,z in columns),f,min(z for x,z in columns),max(x for x,z in columns),t,max(z for x,z in columns)],'source_nonair_in_union_incl_turf':sum(mat.values()),'unique_nonair_materials_incl_turf':len(mat),'windows_by_source_y':dict(sorted(windows.items())),'door_lower_halves':sorted(doors),'work_blocks':{n:mat[n] for n in ('lectern','loom','barrel','bell','cartography_table','cauldron') if mat[n]},'this_compound':target,'licensed_cut_positions':total,'compound_retained_cut_positions':coords,'compound_retained_exact_rotated_cut_states':same,'prior_cut_source_data':src['id']}
print(json.dumps(answer,indent=2))
