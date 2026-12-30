"""Geometry and street access tests for the capital fixtures."""
from inspect22 import load,world,blueprint,A,json,Counter,Path
import sys
def validate_hall(m):
 name=m['id']
 V={(x,y,z):m['palette'][k] for x,y,z,k in zip(*[iter(m['blocks'])]*4)}
 connected=[p for p in V if p[1]==0];touch=set(connected)
 for x,y,z in connected:
  for n in [(x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)]:
   if n in V and n not in touch:touch.add(n);connected.append(n)
 assert len(touch)==len(V),(name,'detached geometry',len(V)-len(touch))
 def block(p):return V.get(p,{}).get('Name','')[10:]
 for (x,y,z),state in V.items():
  b=block((x,y,z));prop=state['Properties'];at=None
  if b.startswith('potted_') or b=='lantern':at=x,y+(1 if prop.get('hanging')=='true' else -1),z
  if b=='ladder' or b.endswith('wall_banner'):
   u,v=dict(north=(0,1),south=(0,-1),west=(1,0),east=(-1,0))[prop['facing']]
   at=x+u,y,z+v
  if not at:continue
  n=block(at)
  assert n not in ('','air','ladder','lantern') and not n.endswith('wall_banner'),(name,(x,y,z),b,at,n)
  if n.endswith('_slab'):assert V[at]['Properties'].get('type','bottom')==('bottom' if at[1]>y else 'top')
 if name.endswith('_fountain') or '_orchard_' in name:return
 def free(p):return block(p) in ('','red_carpet','green_carpet','dark_oak_door','ladder')
 nodes={(x,y,z) for x,y,z in V if not free((x,y,z)) and (y in (0,5,8,14,15) or block((x,y,z)).endswith('_stairs')) and free((x,y+1,z)) and free((x,y+2,z))}
 start=(0,1,0) if name.endswith("court") else (0,0,0);assert start in nodes,name
 queue=[start];seen=set(queue)
 for x,y,z in queue:
  for u,v in [(1,0),(-1,0),(0,1),(0,-1)]:
   for dh in (0,v):
    pos=x+u,y+dh,z+v
    if pos in seen or pos not in nodes:continue
    if dh:
     stair=pos if dh>0 else (x,y,z)
     if not block(stair).endswith('_stairs') or V[stair]['Properties']['facing']!='south':continue
     if dh>0 and not free((x,y+3,z)):continue
    seen.add(pos);queue.append(pos)
 goals={
  'cathedral':[(0,0,49),(-14,0,15),(14,0,15)],
  'palace':[(0,0,26),(14,8,19),(-14,8,19),(14,15,23),(-14,15,23)],
  'exchange':[(0,0,24),(0,8,20)],
  'court':[(0,5,28),(17,14,29),(-17,14,29)]}
 for goal in goals[name.split('_')[-1]]:
  assert goal in seen,(name,goal,Counter(y for x,y,z in queue))
 for pos in V:
  if block(pos)=='dark_oak_stairs' and V[pos]['Properties']['facing']=='south':assert pos in seen,(name,pos)
 print(name,len(V),'blocks',len(seen),'accessible cells')
def validate(tag):
 rows=load('build/'+tag+'.tsv')
 roads={(x,z):y for role,x,y,z,*_ in rows if role==12}
 fields={(x,z) for role,x,_,z,*_ in rows if role==30}
 assert not fields.intersection(roads)
 start=(7,0);todo=[start];visited=set(todo)
 for x,z in todo:
  for p in [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]:
   if p in roads and p not in visited and abs(roads[p]-roads[x,z])<=1:
    todo.append(p);visited.add(p)
 assert len(visited)==len(roads),(tag,len(roads)-len(visited))
 floors={};occupied={};homes=0;crofts=0;civic=set()
 for role,x,y,z,r,w,d,res,bp in rows:
  if bp=='-':continue
  house=bp.startswith('v07_23_croft_')
  hall=bp in ['v07_24_'+s for s in ['court','exchange','cathedral','palace']]
  if hall:civic.add(bp)
  if res or hall:
   homes+=res;crofts+=house
   entrance=world(x,z,r,0,-1)
   assert entrance in visited and roads[entrance]==y,(tag,bp,entrance,roads.get(entrance),y)
   if res:assert '_guild_' in bp or house,bp
  m,flip=blueprint(bp)
  for u,v in m['floor_mask']:
   p=world(x,z,r,u*flip,v)
   assert p not in roads and p not in fields and p not in floors,(tag,'foundation',bp,p,floors.get(p),p in roads,p in fields)
   floors[p]=bp
  for u,h,v,k in zip(*[iter(m['blocks'])]*4):
   p=world(x,z,r,u*flip,v);q=(*p,y+h)
   assert q not in occupied,(tag,'collision',bp,q,occupied.get(q))
   assert p not in roads or y+h-roads[p] not in [1,2],(tag,'clearance',bp,q)
   occupied[q]=bp
 assert len(civic)==4 and homes>=175 and crofts>=6 and len(fields)>=300
 print(tag,'all connected',len(roads),'street cells',homes,'homes',crofts,'crofts',len(fields),'field cells',len(occupied),'voxels')
if __name__=='__main__':
 for f in sorted(A.glob('v07_24_*.json')):validate_hall(json.loads(f.read_text()))
 for tag in sys.argv[1:]:validate(tag)
