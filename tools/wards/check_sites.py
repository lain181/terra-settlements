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
  assert bp.startswith('v21_'+styles[theme]+'_'),bp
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
if __name__=='__main__':
 print('site seed homes models peak')
 print(sum(validate(t,s) for t in styles for s in [12345,654]),'connected residential thresholds')
