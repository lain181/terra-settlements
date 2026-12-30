"""Static circulation check on generated blocks, without relying on the renderer."""
import json,collections
from houses import A,house,styles,lots
def check(m):
 a=m['w']//2;d=m['d'];key=m['id']
 blocks={(x,y,z):m['palette'][k] for x,y,z,k in zip(*[iter(m['blocks'])]*4)}
 assert len(blocks)*4==len(m['blocks'])
 def block(x,y,z):return blocks.get((x,y,z),{}).get('Name','')[10:]
 def clear(x,y,z):
  b=block(x,y,z)
  return not b or b.endswith('_door') or b=='ladder'
 def safe(x,y,z):return all(clear(x,y+j,z) for j in (1,2))
 start=(0,0,0)
 assert safe(*start) and block(0,1,0).endswith('_door')
 _,_,n,role=lots[int(key[-2:])]
 goals={(0,0,1)}
 for j in range(1,n):
  x=(a-1)*(1 if j==1 else -1);y=(j-1)*4
  goals.update([(x,y,1),(x,y+4,6)])
  for z in range(2,6):
   pt=(x,y+z-1,z)
   assert block(*pt).endswith('_stairs') and blocks[pt]['Properties']=={'facing':'south','half':'bottom'}
   assert safe(*pt), (key,pt,'clearance')
  assert any(block(u,y+5,v).endswith('_bed') for u in range(-a+1,a) for v in range(1,d-1))
  if block(0,y+5,0).endswith('_door'):goals.add((0,y+4,-1))
  if block(0,y+5,-1).endswith('_door'):goals.add((0,y+4,-2))
 if 'sun' in key:
  for h in range(4*n-3,4*n+1):
   assert block(0,h,d-2)=='ladder' and block(0,h,d-1)
  goals.add((0,4*n-4,d-2))
 # Walkable surface nodes. No hopping onto furniture or squeezing through window openings.
 nodes={(x,y,z) for (x,y,z),q in blocks.items() if -a<x<a and -2<=z<d-1 and 0<=y<=4*n-4 and safe(x,y,z) and
        (y%4==0 or block(x,y,z).endswith('_stairs') and q['Properties'].get('facing')=='south')}
 seen={start}; todo=[start]
 for x,y,z in todo:
  for dx,dz in ((1,0),(-1,0),(0,-1),(0,1)):
   for dy in (0,dz):
    pt=(x+dx,y+dy,z+dz)
    if pt in seen or pt not in nodes:continue
    if dy and not block(*(pt if dy>0 else (x,y,z))).endswith('_stairs'):continue
    if dy and not clear(x,y+3,z) and dy>0:continue
    seen.add(pt);todo.append(pt)
 assert not goals-seen,(key,goals-seen)
 for (x,y,z),q in blocks.items():
  b=block(x,y,z)
  if b.endswith('_bed') and q['Properties']['part']=='foot':
   assert any((x+u,y-1,z+v) in seen for u,v in [(0,-1),(0,2),(1,0),(-1,0),(1,1),(-1,1)]),(key,'bed',x,y,z)
  if b.endswith('_door') and q['Properties']['half']=='lower':
   assert block(x,y+1,z)==b and block(x,y-1,z)
  if b=='lantern':
   off=1 if q['Properties'].get('hanging')=='true' else -1
   assert block(x,y+off,z),(key,'lantern',x,y,z)
 return n-1
if __name__=='__main__':
 total=flights=0
 for theme in styles:
  for i in range(len(lots)):
   m=house(theme,i)
   assert m==json.loads((A/(m['id']+'.json')).read_text())
   flights+=check(m);total+=1
 print(total,'houses checked,',flights,'staircases')
