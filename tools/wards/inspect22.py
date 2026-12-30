"""Check plots in the exported planner fixtures. Run from the repository root."""
from pathlib import Path
from collections import Counter
import math
styles=dict(COAST='quay',ALPINE='crest',VALLEY='guild',DESERT='sun',TAIGA='pine',JUNGLE='lagoon')
def load(f):
 return [(*map(int,a[:7]),a[7]=='true',a[8]) for a in [row.split() for row in Path(f).read_text().splitlines()]]
def world(x,z,r,u,v):
 dx,dz=[(u,v),(-v,u),(-u,-v),(v,-u)][r]
 return x+dx,z+dz
def validate(theme,seed):
 rows=load('build/'+theme+str(seed)+'.tsv')
 roads={(x,z):y for role,x,y,z,*rest in rows if role==12}
 seen=set();used=Counter();access=[]
 for role,x,y,z,r,w,d,res,bp in rows:
  if bp.startswith(('v07_09_', 'v07_10_')) and role in {7,23,24,31,32,33,34,36,37,38,40}:
   raise AssertionError(('missed regional finish',bp))
  if bp.startswith('v07_21_'):assert bp.startswith('v07_21_'+styles[theme]+'_')
  if not res:continue
  assert bp.replace('v22_row_', 'v22_').startswith('v22_'+styles[theme]+'_'),bp
  used[bp]+=1
  assert roads.get(world(x,z,r,0,-1))==y,(theme,seed,x,y,z,'threshold')
  access.append(world(x,z,r,0,-1))
  for u in range(-(w//2),w//2+1):
   for v in range(d):
    pos=world(x,z,r,u,v)
    assert pos not in seen and pos not in roads,(theme,seed,bp,pos,'overlap')
    if theme=='COAST':assert pos[1]<33+int(4*math.sin(pos[0]/26)),(theme,seed,bp,pos,'wet')
    seen.add(pos)
 assert used and max(used.values())<=5
 nodes=[min(roads,key=lambda p:abs(p[0])+abs(p[1]))];visited=set(nodes)
 for x,z in nodes:
  for p in [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]:
   if p in roads and p not in visited and abs(roads[p]-roads[x,z])<=1:
    nodes.append(p);visited.add(p)
 assert set(access)<=visited, (theme,seed,'disconnected',set(access)-visited)
 print(theme,seed,len(access),len(used),max(used.values()))
 return len(access)
import json,functools
from houses import A
@functools.lru_cache(None)
def blueprint(bp):
 if bp.startswith('v07_21_'):bp=bp.split('_',3)[3]
 mirror=bp.endswith('_mirrored')
 m=json.loads((A/(bp.removesuffix('_mirrored')+'.json')).read_text())
 return m,-1 if mirror else 1
def inspect(theme,seed):
 rows=load('build/'+theme+str(seed)+'.tsv')
 road={(x,z):y for role,x,y,z,*rest in rows if role==12}
 curtain=set();gates=[];homes=[];occupied={};columns={};ornaments=0
 for role,x,y,z,r,w,d,res,bp in rows:
  if res:homes.append((x,z,r,w))
  if 'v07_22_stall' in bp:ornaments+=1
  if bp=='-' or not (res or role in [36,37,38,40]):continue
  m,side=blueprint(bp)
  if role==38:
   gates.append((x,z))
   for i in range(-2,3):
    for j in range(9):
     q=world(x,z,r,i,j)
     assert q in road and abs(road[q]-y)<=2,(bp,q,'gate')
     curtain.add(q)
  for u,v in m['floor_mask']:
   q=world(x,z,r,u*side,v)
   if role in [36,37,38]:curtain.add(q)
   assert q not in occupied,('floor',bp,occupied.get(q),q)
   assert q not in road,('street',bp,q)
   occupied[q]=bp
  for u,h,v,k in zip(*[iter(m['blocks'])]*4):
   q=world(x,z,r,u*side,v)
   if q in road and 0<y+h-road[q]<3:raise AssertionError(('low obstruction',bp,q,h,m['palette'][k]))
   xyz=(*q,y+h)
   assert xyz not in columns,('voxel',bp,columns.get(xyz),xyz)
   columns[xyz]=bp
 if curtain:
  assert len(gates)==4
  todo=[(0,0)];seen=set(todo)
  for x,z in todo:
   assert max(abs(x),abs(z))<104,('leak',theme,seed,x,z)
   for q in [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]:
    if q not in seen and q not in curtain:seen.add(q);todo.append(q)
 joins=sum(1 for x,z,r,w in homes for a,b,t,l in homes if r==t and abs(world(0,0,-r%4,x-a,z-b)[1])<=4 and world(0,0,-r%4,x-a,z-b)[0]==(w+l)//2)
 return len(gates),joins,ornaments
if __name__=='__main__':
 base=[(t,s) for t in styles for s in [12345,654]]
 extra=[('VALLEY',1),('VALLEY',3),('ALPINE',9),('VALLEY',28),('TAIGA',14)]
 for t,seed in base+extra:
  validate(t,seed)
  print('gates / adjoining pairs / stalls',inspect(t,seed))
