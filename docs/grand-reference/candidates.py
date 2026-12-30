"""Find review windows in source maps, not new licensed assets or an automatic selection."""
import os,pathlib,sys,collections,json, math
from PIL import Image,ImageDraw,ImageFont
R=pathlib.Path(__file__).parent;sys.path.insert(0,str(pathlib.Path(os.environ.get('TERRA_REPO',R.parent/'integration'))/'tools'))
import mca_reader as mc
for tag,bounds,low,hi in [('fantasy',(1460,1190,1620,1460),60,120),('port',(-390,-150,-245,-16),58,120)]:
 reg=str(R/'work'/tag); x0,z0,x1,z1=bounds; names={}; symbols=collections.defaultdict(list);strips=[]
 eligible={'loom','fletching_table','cartography_table','smoker','blast_furnace','smithing_table','grindstone','stonecutter','brewing_stand','lectern','composter','cauldron','water_cauldron','barrel','furnace','crafting_table'}
 for cz in range(z0//16,z1//16+1):
  for cx in range(x0//16,x1//16+1):
   for sy in range(low//16,hi//16+1):
    sec=mc.section(reg,cx,cz,sy)
    if not sec:continue
    pp,words=sec
    def signature(p):
     n=p.get('Name','').split(':')[-1];ps=p.get('Properties',{})
     if n.endswith('_bed') and ps.get('part')=='head':return 'bed'
     if n.endswith('_door') and ps.get('half')=='lower':return 'door'
     if n in eligible:return n
    sig={i:s for i,p in enumerate(pp) if (s:=signature(p))}
    if not sig or not words:continue
    bits=max(4,(len(pp)-1).bit_length()); per=64//bits;mask=(1<<bits)-1
    for i in range(4096):
     idx=(words[i//per]>>((i%per)*bits))&mask
     if idx not in sig:continue
     x,y,z=cx*16+i%16,sy*16+i//256,cz*16+(i//16)%16
     if x0<=x<=x1 and low<=y<=hi and z0<=z<=z1:symbols[sig[idx]].append((x,y,z))
 # Rooms grouped in xz plane. Bed-rich candidates and known crop test against nearby door and jobs, no claim of actual interiors.
 beds=symbols['bed'][:];idx=0;rows=[]
 while beds:
  cluster=[beds.pop()];count=0
  while len(cluster)>count:
   pt=cluster[count];count+=1
   for k in range(len(beds)-1,-1,-1):
    if math.hypot(pt[0]-beds[k][0],pt[2]-beds[k][2])<=7:cluster.append(beds.pop(k))
  a=min(p[0] for p in cluster);b=min(p[2] for p in cluster);c=max(p[0] for p in cluster);d=max(p[2] for p in cluster)
  around=lambda p: a-6<=p[0]<=c+6 and b-6<=p[2]<=d+6
  row={'bed_heads':len(cluster),'bbox_beds_xyz':[list(map(min,zip(*cluster))),list(map(max,zip(*cluster)))],'doors_near_6':len([k for k in symbols['door'] if around(k)]),'jobs_near_6':{key:sum(around(k) for k in v) for key,v in symbols.items() if key not in ['bed','door','barrel'] and any(around(k) for k in v)}}
  if row['doors_near_6']>0:rows.append(row)
 (R/(tag+'-candidate-survey.json')).write_text(json.dumps({'map':tag,'query_world_bounds_xz':bounds,'source_y_range':[low,hi],'groups':rows},indent=2))
 print(tag,sorted(rows,key=lambda r:-r['bed_heads'])[:8])
