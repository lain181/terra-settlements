#!/usr/bin/env python3
'''Conservative cardinal centerline paths through saved vanilla 26.3 collision boxes, 0.60×1.80 player. Closed wooden doors/gates evaluated as opened; iron doors never magically open. No world writes or entity assumptions. Reports conservative false negatives for non-center walkways, crouches, swim/climb specials. A reachable neighboring work/bed means within 1.65 blocks by level, not proof villager AI chose it. Tests native vanilla static registered shapes, not bounding-box labels.''' 
import argparse,collections,functools,sys,json,gzip,math,time
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('run',type=Path);P.add_argument('--repo',type=Path,required=True);P.add_argument('--type',default='city');P.add_argument('--xz',nargs=2,type=int,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--ids',nargs='*');P.add_argument('--shapes',type=Path,default=Path(__file__).with_name('shape26.3.json.gz'));o=P.parse_args();sys.path.insert(0,str(o.repo.resolve()/'tools/architecture_replay'));import native_close_audit as A;from mca_reader import block,chunk
pal=json.load(gzip.open(o.shapes));reg,ps,roads,_=A.load(o.run,o.type,*o.xz);eps=.00001;DIR=((0,-1),(0,1),(-1,0),(1,0)); JOB={'crafting_table','furnace','blast_furnace','cartography_table','brewing_stand','loom','fletching_table','grindstone','lectern','smithing_table','stonecutter','barrel','composter','smoker','cauldron','anvil'};SEAT={'lectern','bell','bookshelf','decorated_pot','chest'};absent=set();dyn={'scaffolding','powder_snow','lava','water','big_dripleaf','piston_head'}
@functools.lru_cache(maxsize=16384)
def boxes(id,p):
 if id not in pal['states']:absent.add(id);return [(0,0,0,1,1,1)]
 state=pal['defaults'][id]|dict(p)
 if id!='iron_door' and id.endswith(('_door','_fence_gate')):state['open']='true'
 ix=pal['states'][id].get(','.join(k+'='+v for k,v in sorted(state.items())))
 if ix is None:absent.add((id,tuple(p)));return [(0,0,0,1,1,1)]
 return pal['shapes'][ix]
@functools.lru_cache(maxsize=420000)
def get(x,y,z):
 id,st=block(reg,x,y,z);name=id.split(':')[-1];return name,st,boxes(name,tuple(sorted(st.items())))
def ov(a,b,c,d):return a<d-eps and b>c+eps
def test(p):
 a=p['W']//2;d=p['D'];h0=p['Y'];maxh=min(p['BB'][4]+2,h0+87);stats=collections.Counter();obj={'bed':[],'job':[],'interest':[]};ds=set();cols={};stnds={};local={};center=(p['X'],p['Z']);world=lambda u,v: (lambda b:(b[0],b[2]))(A.world(p,u,0,v));front=world(0,-1)
 for u in range(-a-1,a+2):
  for v in range(-2,d+1):
   x,z=world(u,v);local[x,z]=(u,v);column=[];surfaces=set();
   if (chunk(reg,x//16,z//16) or {}).get('Status') not in ('full','minecraft:full'):return {'id':p.get('BlueprintId'),'unknown':'non-FULL'}
   for y in range(h0-2,maxh+1):
    n,st,bs=get(x,y,z)
    if n=='ladder':stats['ladder_blocks']+=1
    if n in dyn:stats['dynamic_caution']+=1
    if n.endswith('_door') and st.get('half',pal['defaults'].get(n,{}).get('half'))=='lower':ds.add((x,y,z))
    if v>=0 and abs(u)<=a and y>=h0:
     if n.endswith('_bed') and st.get('part',pal['defaults'].get(n,{}).get('part'))=='foot':obj['bed'].append((x,y,z,n))
     if n in JOB:obj['job'].append((x,y,z,n))
     if n in SEAT:obj['interest'].append((x,y,z,n))
    for ax,ay,az,bx,by,bz in bs:
     if (n=='water' or n in {'lava','fire','soul_fire'}):continue
     low,high=y+ay,y+by
     column.append((ax,az,bx,bz,low,high))
     if ax<=.5+eps and bx>=.5-eps and az<=.5+eps and bz>=.5-eps and high-low>eps:surfaces.add(high)
   center_occ=[(y,Y) for ax,az,bx,bz,y,Y in column if ov(ax,bx,.2,.8) and ov(az,bz,.2,.8)];cols[x,z]=column
   stnds[x,z]=sorted(y for y in surfaces if h0-1.6<y<maxh and not any(ov(lo,hi,y,y+1.8) for lo,hi in center_occ))
 @functools.lru_cache(None)
 def sweep(x,z,dx,dz,at):
  for cx,cz in [(x,z),(x+dx,z+dz)]:
   ax,bx=min(x,x+dx)+.2-cx,max(x,x+dx)+.8-cx;az,bz=min(z,z+dz)+.2-cz,max(z,z+dz)+.8-cz
   for X,Z,XX,ZZ,lo,hi in cols[cx,cz]:
    if ov(lo,hi,at,at+1.8) and ov(X,XX,ax,bx) and ov(Z,ZZ,az,bz):return False
  return True
 start=[(front[0],y,front[1]) for y in stnds.get(front,[]) if abs(y-(h0+1))<=1.05];q=collections.deque(start);seen=set(start);reached_doors=set();via={};
 while q:
  x,y,z=q.popleft();
  for dy in (0,-1):
   D=(x,math.floor(y+eps)+dy,z)
   if D in ds:reached_doors.add(D)
  for dx,dz in DIR:
   for h in stnds.get((x+dx,z+dz),[]):
    if abs(y-h)>1.00001:continue
    n=x+dx,h,z+dz
    if n in seen:continue
    # Lift on the starting supporting surface, then sweep the native-sized box at the higher feet height (cardinal jump max 1).
    if sweep(x,z,dx,dz,max(y,h)):q.append(n);seen.add(n)
 def accessible(pt):
  x,y,z,_=pt
  return any((X,Z) in stnds and any((X,h,Z) in seen and abs(y+.5-h)<1.65 for h in stnds[X,Z]) for X,Z in [(x,z)]+[(x+dx,z+dz) for dx,dz in DIR])
 out={g:{'reached':sum(accessible(v) for v in arr),'total':len(arr),'unreached_examples':[v for v in arr if not accessible(v)][:3]} for g,arr in obj.items()};inner=[(x,y,z) for x,y,z in seen if (q0:=local[x,z])[1]>=max(3,d//3) and q0[1]<d-1 and abs(q0[0])<a-1];ys=[y for _,y,_ in inner];return {'id':p.get('BlueprintId') or '(recipe)','at':[p['X'],h0,p['Z']],'rot':p['Rot'],'res':bool(p.get('Resident')),'role':p['Role'],'front_start':bool(start),'entered_middle':bool(inner),'walk_height_relative':list(map(lambda v:round(v-h0,2),(min(ys),max(ys)))) if ys else [],'crossable_door_tiles':len(reached_doors),'interactions':out,'route_nodes':len(seen),'cautions':dict(stats)}
ps=[p for p in ps if p.get('BlueprintId') and (o.ids and p.get('BlueprintId') in o.ids or not o.ids and (p.get('Resident') or p.get('Role') in (23,24,31,32)))];reports=[];start=time.time();
for i,p in enumerate(ps):
 v=test(p);reports.append(v)
 if i%10==0:print(i+1,'/',len(ps),v['id'],'seconds',round(time.time()-start,1),flush=True)
o.out.parent.mkdir(parents=True,exist_ok=True);o.out.write_text(json.dumps({'method':'Full saved chunk block collision shapes, cardinal centerline reach; 0.60×1.80 with optional 1-block jump. Openable wooden doors/fence gates considered opened. No swimming/climbing/ladders, crouching or sideways shuffling; failures require review. Static game-registered collision boxes; no mob AI or GPU game capture. Job reach tests adjacency, not whether villager claimed it.','unknown_states':[str(x) for x in absent],'lots':reports},indent=2));print('DONE',o.out,flush=True)
