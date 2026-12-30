"""Local (+z inward) authoring primitives. All numbers are blocks; y=0 is the public footway."""
from pathlib import Path
import sys,math,json
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/wards'))
import monuments as old
from citadels import Model
A=old.A
wood='dark_oak_planks'; beam='stripped_dark_oak_log'; stone='stone_bricks'; ash='polished_andesite'
cream='smooth_sandstone'; ivory='smooth_quartz'; tile='bricks'; slate='deepslate_tiles'; oak='spruce_planks'; copper='waxed_oxidized_cut_copper'; bronze='waxed_exposed_cut_copper'; sandstone='cut_sandstone'
class Civic(Model):
 ceiling=84;front=-3
 def __init__(self,id,w,d,r):super().__init__(id,w,d,r);self.name='v07_24_'+id
 def emit(self):
  b=super().save();b.update(source='Original Terra Settlements: civic ateliers, 0.25',families=['CITY24'],contexts=['city24']);return b
 def clear(self,x,y,z):self.V.pop((x,y,z),None)
 def fill(self,x0,x1,y0,y1,z0,z1,b,**props):
  op=self.put if b is not None else self.clear
  args=[b] if b is not None else []
  for x in range(x0,x1+1):
   for z in range(z0,z1+1):
    for y in range(y0,y1+1):op(x,y,z,*args,**props)
 def floor_at(self,x0,x1,z0,z1,y=0,b=ash):self.fill(x0,x1,y,y,z0,z1,b)
 def pillar(self,x,z,lo,hi,b=stone):self.fill(x,x,lo,hi,z,z,b)
 def stair(self,x,y,z,face,material='stone_brick_stairs',top=False):self.put(x,y,z,material,facing=face,half='top' if top else 'bottom',shape='straight')
 def wall(self,x0,x1,z0,z1,lo,hi,mat,basemat=None):
  for x in range(x0,x1+1):
   for z in range(z0,z1+1):
    if x in (x0,x1) or z in (z0,z1):
     for y in range(lo,hi+1):self.put(x,y,z,basemat if basemat and y in (lo,lo+1) else mat)
 def opening(self,x,z,base,rad,height,mat=cream,side=False,glass=None):
  """Semicircular arch with two shoulders; air at threshold, full backing removed."""
  for u in range(-rad,rad+1):
   spring=height-int(round(rad-math.sqrt(max(0,rad*rad-u*u))))
   a=x if side else x+u;b=z+u if side else z
   for y in range(base,base+height+2):
    if abs(u)==rad or y>=base+spring:
     self.put(a,y,b,mat)
    elif glass:self.put(a,y,b,glass)
    else:self.clear(a,y,b)
 def gable(self,x0,x1,z0,z1,eave,mat='dark_oak_stairs',wall=stone,axis='z',rise=1):
  if axis=='x':x0,x1,z0,z1=z0,z1,x0,x1
  a,b=x0,x1
  for x in range(a-1,b+2):
   offset=max(0,min(x-a+1,b+1-x));h=eave+int(offset*rise)
   for z in range(z0-1,z1+2):
    u,v=(x,z) if axis=='z' else (z,x)
    if z in (z0,z1) and a<=x<=b:self.pillar(u,v,eave,h-1,wall)
    if x in (a-1,b+1):self.put(u,h-1,v,'dark_oak_slab',type='top')
    if x*2==a+b:self.put(u,h,v,slate if 'deepslate' in mat else 'bricks' if 'brick' in mat and 'stone' not in mat else wood)
    else:self.stair(u,h,v,('east' if x*2<a+b else 'west') if axis=='z' else ('south' if x*2<a+b else 'north'),mat)
    if rise>1 and offset:self.put(u,h-1,v,slate)
 def cross(self,x,z,y,d=2):
  self.pillar(x,z,y,y+d,'dark_oak_fence');self.put(x-1,y+d-1,z,'dark_oak_fence',east='true');self.put(x+1,y+d-1,z,'dark_oak_fence',west='true');self.put(x,y+d-1,z,'dark_oak_fence',east='true',west='true')
 def lamp(self,x,y,z,chain=0):
  self.put(x,y,z,'lantern',hanging='true')
  for j in range(1,chain+1):self.put(x,y+j,z,'iron_chain')
 def reading(self,x,y,z,face='south'):
  self.put(x,y,z,'lectern',facing=face,has_book='true')
 def register(self,x,y,z):
  self.put(x,y,z,'cartography_table');self.put(x+1,y,z,'barrel',facing='up');self.reading(x-1,y,z)
 def rack(self,x,z,y,material='bookshelf',height=3,length=4,axis='z'):
  for j in range(length):
   u,v=(x,z+j) if axis=='z' else (x+j,z)
   self.pillar(u,v,y,y+height-1,material);self.put(u,y+height,v,'dark_oak_slab',type='bottom')
 def ladder(self,x,z,base,top,face='north',mat=stone):
  dx,dz={'north':(0,1),'south':(0,-1),'east':(-1,0),'west':(1,0)}[face]
  self.pillar(x+dx,z+dz,base,top,mat)
  for y in range(base,top+1):self.put(x,y,z,'ladder',facing=face)
  self.clear(x,top+1,z);self.clear(x,top+2,z)
 def walkstair(self,cx,cz,start_y,end_y,r=3,mat='stone_brick_stairs',plinth=stone):
  """One-metre clear stacked spiral stair, level corner landings. No jumps, ladders or trapdoors needed."""
  loop=[]
  for x in range(-r,r):loop.append((x,-r,'east'))
  for z in range(-r,r):loop.append((r,z,'south'))
  for x in range(r,-r,-1):loop.append((x,r,'west'))
  for z in range(r,-r,-1):loop.append((-r,z,'north'))
  i=0;y=start_y;path=[]
  while y<end_y:
   x,z,fac=loop[i%len(loop)];corner=abs(x)==r and abs(z)==r
   if not corner:y+=1
   path.append((cx+x,y,cz+z,None if corner else fac));i+=1
  x,z,_=loop[i%len(loop)];path.append((cx+x,end_y,cz+z,None))
  for x,y,z,_ in path:
   self.fill(x,x,y+1,y+3,z,z,None)
  for x,y,z,fac in path:
   if fac:self.stair(x,y,z,fac,mat);self.put(x,y-1,z,plinth)
   else:self.put(x,y,z,plinth)
  return path[-1][:3]

def thaw(fn):
 obj=fn();m=Civic(obj['id'].split('_')[-1],obj['w'],obj['d'],obj['roles'][0]);palette=[(s['Name'][10:],tuple(sorted(s['Properties'].items()))) for s in obj['palette']];m.V={(x,y,z):palette[i] for x,y,z,i in zip(*[iter(obj['blocks'])]*4)};m.floor=set(map(tuple,obj['floor_mask']));return m
