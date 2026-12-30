"""Audit the entire curtain WALK on actually saved native blocks, rather than a top-down polyline.
Supply the 26.3 static vanilla collision-box registry (QA CollisionPalette). No climbing assumed."""
import argparse,sys,gzip,json,collections,functools,math
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('save',type=Path);P.add_argument('x',type=int);P.add_argument('z',type=int);P.add_argument('--shapes',type=Path,required=True);P.add_argument('--output',type=Path,required=True);o=P.parse_args()
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
from mca_reader import block,chunk
reg=str(o.save/'smoke-world/dimensions/minecraft/overworld/region');A=root/'src/main/resources/assets/terra_settlements/blueprints'
registry=json.load(gzip.open(o.shapes))
@functools.lru_cache(maxsize=16384)
def shapes(n,props):
 s=registry['defaults'][n]|dict(props)
 ix=registry['states'][n][','.join(k+'='+v for k,v in sorted(s.items()))]
 return registry['shapes'][ix]
@functools.lru_cache(maxsize=160000)
def geom(x,y,z):
 id,props=block(reg,x,y,z);return shapes(id.split(':')[-1],tuple(sorted(props.items())))
def ov(a,b,c,d):return a<d-1e-6 and b>c+1e-6
def supported(x,y,z):
 return any(a<=.5<=d and c<=.5<=f and abs(e-1)<1e-6 for a,b,c,d,e,f in geom(x,y-1,z))
def clear(x,z,y,h,dx=0,dz=0,lx=.2,rx=.8,lz=.2,rz=.8):
 for Y in range(math.floor(y)-1,math.ceil(y+h)):
  for a,b,c,d,e,f in geom(x+dx,Y,z+dz):
   if ov(Y+b,Y+e,y,y+h) and ov(a+dx,d+dx,lx,rx) and ov(c+dz,f+dz,lz,rz):return False
 return True
def w(p,x,z):
 r=p['Rot'];dx,dz=((x,z),(-z,x),(-x,-z),(z,-x))[r];return p['X']+dx,p['Z']+dz
def bp(id):
 name=id.split('_',3)[3] if id.startswith('v07_21_') else id;mir=name.endswith('_mirrored')
 return json.loads((A/(name.removesuffix('_mirrored')+'.json')).read_text()),-1 if mir else 1
g=chunk(reg,o.x//16,o.z//16)['structures']['starts']['terra_settlements:city'];ps=[p for p in g['Children'] if p.get('Role') in (36,37,38)]
G=collections.defaultdict(set);owners=collections.defaultdict(set);rows=[];solid=set();gates=[];coord_set=set();N=len(ps)
for i,p in enumerate(ps):
 b,s=bp(p['BlueprintId']);FY=p['Y'];role=p['Role'];nodes=set();rows.append((i,p['BlueprintId'],[p['X'],FY,p['Z']],p['Rot']))
 if role==38:gates.append(i)
 for u,v in b['floor_mask']:solid.add(w(p,s*u,v))
 if role==38:
  # Edge slabs are on the gate, not in this synthetic closure. This only tests enclosure in plan.
  for u in range(-2,3):
   for v in range(1,8):solid.add(w(p,u,v))
 for u,h,v,idx in zip(*[iter(b['blocks'])]*4):
  if h!=8:continue
  x,z=w(p,s*u,v);y=FY+9
  if (chunk(reg,x//16,z//16) or {}).get('Status')!='minecraft:full':raise ValueError(('missing/FULL',x,z))
  if not supported(x,y,z) or not clear(x,z,y,1.8):continue
  G[x,z].add(y);nodes.add((x,y,z));owners[x,y,z].add(i)
 if not nodes:raise AssertionError(('no actual deck',rows[i]))
# Traverse cardinally with a swept 0.6×1.8 body on true surfaces.
start=next((k for k,s in owners.items() if gates[0] in s),None)
if start is None:raise AssertionError('no gate walk')
queue=collections.deque([start]);seen={start};reached=set()
while queue:
 x,y,z=queue.popleft();reached|=owners[x,y,z]
 for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
  for Y in G.get((x+dx,z+dz),[]):
   k=x+dx,Y,z+dz
   if k in seen or abs(Y-y)>1:continue
   lx,rx=min(0,dx)+.2,max(0,dx)+.8;lz,rz=min(0,dz)+.2,max(0,dz)+.8
   if clear(x,z,max(Y,y),1.8,0,0,lx,rx,lz,rz) and clear(x,z,max(Y,y),1.8,dx,dz,lx,rx,lz,rz):seen.add(k);queue.append(k)
# Prove the fixed climb from the street itself, not just flood all wall tops
# from a point already on the parapet. Each authored flight has two columns
# and eight genuine, correctly oriented consecutive stair blocks.
climbs=[];booths=[];mouths=[]
for i,p in enumerate(ps):
 b,sign=bp(p['BlueprintId']);fy=p['Y'];id=p['BlueprintId']
 if 'fort_' in id and not 'fort_bay_' in id:
  orient=['north','east','south','west'][p['Rot']]
  for u in (4,5):
   X,Z=w(p,sign*u,12);assert clear(X,Z,fy+1,1.8) and supported(X,fy+1,Z),(id,'stair bottom',u,X,Z)
   for step in range(1,9):
    X,Z=w(p,sign*u,12-step);n,st=block(reg,X,fy+step,Z)
    assert n.endswith('_stairs') and st.get('facing',registry['defaults'][n.split(':')[-1]].get('facing'))==orient,(id,'step',step,n,st)
    assert clear(X,Z,fy+step+1,1.8),(id,'headroom',step)
   X,Z=w(p,sign*u,4);assert (X,fy+9,Z) in seen,(id,'flight does not reach curtain',u)
  climbs.append([id,p['X'],p['Z'],8])
 if p['Role']==38:
  width=2 if 'fort_market' in id else 1;cross=[]
  for v in range(-2,10):
   line=[]
   for u in range(-width,width+1):
    x,z=w(p,u,v);ys=[fy+k for k in (0,1,2) if supported(x,fy+k,z) and clear(x,z,fy+k,1.8)]
    if not ys:raise AssertionError(('portal not physically usable',id,x,z))
    line.append(ys)
   cross.append(line)
  mouths.append([id,p['X'],p['Z'],2*width+1,len(cross)])
 if 'fort_bay_' in id:
  rise=int(id.split('_bay_')[1].split('_')[0]);center=4+round(rise/2)
  # Walk across the real threshold (local +Z), stop within reach of worktop;
  # back wall must still physically close the perimeter at the same X.
  for v in (center+1,center+2,center+3):
   X,Z=w(p,0,v);assert clear(X,Z,fy+1,1.8) and supported(X,fy+1,Z),(id,'arcade room',X,Z)
  X,Z=w(p,0,center-1);assert not clear(X,Z,fy+1,1.8),(id,'punched through')
  booths.append([id,p['X'],p['Z']])
# Dormer trim can touch in plan without blocking a real walk; conversely a missing wall is not a closed site.
todo=collections.deque([(o.x,o.z)]);visited={(o.x,o.z)};sealed=True
while todo:
 x,z=todo.popleft()
 if max(abs(x-o.x),abs(z-o.z))>106:sealed=False;break
 for a in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
  if a not in visited and a not in solid:visited.add(a);todo.append(a)
report={'method':'Unaltered saved blocks with native 26.3 collision boxes; cardinal swept 0.6 x 1.8 envelope, max. one block height difference. Deck checked at the authored Y+8 top, no climbing/teleport. Plan closure separately assumes each real gate closed.','start':[o.x,o.z],'parts':N,'gates':len(gates),'two_wide_flows_up_8_stairs':climbs,'usable_portal_width_and_depth':mouths,'active_customs_rooms':booths,'gate_origins':[rows[i][2] for i in gates],'deck_reachable_parts':len(reached),'deck_reached_positions':len(seen),'missing_parts':[rows[i] for i in range(N) if i not in reached],'sealed_on_plan':sealed,'sealed_inner_area':len(visited) if sealed else None,'parts_manifest':rows}
print({k:v for k,v in report.items() if k not in ('parts_manifest','method')});o.output.parent.mkdir(exist_ok=True,parents=True);o.output.write_text(json.dumps(report,indent=2));assert len(reached)==N and sealed
