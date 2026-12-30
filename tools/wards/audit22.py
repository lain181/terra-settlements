"""Audit residential circulation, party walls and the great hall staircases."""
from audit import check,A,json
from citadels import finish,castle
from collections import Counter
def hall(m,levels):
 blocks={(x,y,z):m['palette'][i] for x,y,z,i in zip(*[iter(m['blocks'])]*4)}
 def kind(t):return blocks.get(t,{}).get('Name','')[10:]
 def free(t):return kind(t) in ('','red_carpet','ladder')
 def safe(x,y,z):return all(free((x,h,z)) for h in (y+1,y+2))
 nodes={(x,y,z) for x,y,z in blocks if safe(x,y,z) and (kind((x,y,z)).endswith('_stairs') or y%6==0 and not free((x,y,z)))}
 path=[(0,0,0)];seen=set(path)
 for x,y,z in path:
  for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)]:
   for dy in (0,dz):
    pt=(x+dx,y+dy,z+dz)
    if pt in seen or pt not in nodes:continue
    if dy:
     stair=pt if dy>0 else (x,y,z)
     if kind(stair)!='spruce_stairs' or blocks[stair]['Properties']['facing']!='south':continue
     if dy>0 and not free((x,y+3,z)):continue
    path.append(pt);seen.add(pt)
 for y in range(0,6*levels,6):
  goal=(0,y,m['d']-8)
  assert goal in seen,(m['id'],goal,Counter(p[1] for p in path))
 return len(path)
if __name__=='__main__':
 for i in range(3):
  m=castle(i)
  assert m==json.loads((A/(m['id']+'.json')).read_text())
  print(m['id'],m['w'],m['d'],m['height'],hall(m,[3,2,3][i]))
 total=stairs=0
 for path in A.glob('v22_*.json'):
  m=json.loads(path.read_text());theme,num=path.stem.split('_')[-2:]
  row=path.stem.startswith('v22_row_')
  assert m==finish(theme,int(num),row)
  if row:assert max(abs(x) for x in m['blocks'][::4])<=m['w']//2
  stairs+=check(m);total+=1
 print(total,'houses',stairs,'flights')

 for path in [*A.glob('v22_*.json'),*A.glob('v07_22_*.json')]:
  m=json.loads(path.read_text())
  V={(x,y,z):m['palette'][k] for x,y,z,k in zip(*[iter(m['blocks'])]*4)}
  for (x,y,z),s in V.items():
   b=s['Name'][10:];a=s['Properties'];p=None
   if b.startswith('potted_') or b in ('flower_pot','lantern'):
    p=x,y+(1 if a.get('hanging')=='true' else -1),z
   if b=='ladder' or b.endswith('wall_banner'):
    dx,dz=dict(north=(0,1),south=(0,-1),east=(-1,0),west=(1,0))[a['facing']];p=x+dx,y,z+dz
   if p:
    q=V[p];n=q['Name'][10:];prop=q['Properties']
    assert n not in ('air','ladder','lantern') and not n.endswith('wall_banner'),(path.name,p)
    if n.endswith('_slab'):assert prop.get('type','bottom')==('bottom' if p[1]>y else 'top')
 print('support checks passed')
