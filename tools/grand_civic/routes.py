"""Conservative deterministic circulation, registered MC collision boxes; no jump,
no treating all stairs/furniture as passable cubes, no creative flight and no digging. Wooden doors may be opened; use the native rotated open-door collision, NOT a missing block.
Player 0.60 wide, 1.80 tall; center/edge samples (half-block walking steps).
On ladders we permit climbing in the same xz cell. Traversal samples exact block
box footprints on those centers; this is a geometric assay, not vanilla mob AI.
"""
from pathlib import Path
import numpy as np,json,sys,collections,math
from geometry import ROOT
base=ROOT/'build/civic-qa/native'
POINTS={
 'cathedral':{'nave':(0,0,20),'ambulatory':(-9,0,47),'chancel':(0,0,48),'organ loft':(-2,9,7),'south belfry':(14,38,7)},
 'palace':{'rotunda':(0,0,25),'reading room':(20,8,27),'upper conference':(-19,15,29),'rear entrance':(0,0,34)},
 'court':{'hearing':(0,5,21),'law archive':(-12,0,25),'records passage':(17,0,26),'bench':(0,5,29),'balcony':(17,14,30)},
 'exchange':{'market':(4,0,16),'looms':(8,0,23),'books':(-12,0,26),'gallery':(10,8,20),'timekeeper':(0,32,7),'rear delivery':(0,0,29)},
 'abbey':{'nave':(0,0,13),'cloister':(15,0,39),'scriptorium':(14,0,53),'choir':(-6,0,43),'ambulatory':(-6,0,51),'belfry':(-15,22,26)},
 'signoria':{'loggia':(0,0,6),'courtyard':(3,0,18),'council hall':(1,9,26),'notary':(17,9,29),'bell':(-18,42,10)},
 'assize':{'market walk':(0,0,18),'archive':(-12,0,25),'public landing':(15,8,16),'upper courtroom':(0,8,17),'recorder':(-11,8,23)},
 'fondaco':{'warehouse':(16,0,11),'court':(0,0,15),'upper loggia':(9,7,11),'clerk':(18,9,19),'cargo landing':(13,9,19),'old shop':(-8,0,15),'rear lane':(3,0,27)}}

def survey(id):
 J=json.loads((base/('v07_24_atelier_'+id+'.json')).read_text());codes=defaultdict(list)
 for x,y,z,k in J['cells']:codes[k].append((x,y,z))
 p=np.array(J['cells']);minx,minz=p[:,0].min()-1,p[:,2].min()-1;w=int((p[:,0].max()-minx+2)*2);d=int((p[:,2].max()-minz+2)*2);h=int((p[:,1].max()+5)*16);basey=0
 # Signed interval starts/ends to union the native collision boxes efficiently.
 diff=np.zeros((w,d,h+1),np.int16);lad=np.zeros((w,d,h),bool)
 for k,poss in codes.items():
  st=J['states'][k];xs,ys,zs=np.array(poss).T;sx=(xs-minx)*2;sz=(zs-minz)*2;sy=ys*16
  for x0,y0,z0,x1,y1,z1 in st.get('playerOpen',st['boxes']):
   for dx in [-1,0,1,2]:
    xx=(dx+1.)/2
    if xx+.30<=x0+1e-5 or xx-.30>=x1-1e-5:continue
    for dz in [-1,0,1,2]:
     zz=(dz+1.)/2
     if zz+.30<=z0+1e-5 or zz-.30>=z1-1e-5:continue
     # Block shape precision is preserved to 1/16 (all sampled collision boxes fit that lattice).
     np.add.at(diff,(sx+dx,sz+dz,sy+math.floor(y0*16+1e-5)),1);np.add.at(diff,(sx+dx,sz+dz,sy+math.ceil(y1*16-1e-5)),-1)
  if st['name']=='ladder':
   for x,y,z in poss:
    for dx in [0,1]:
     for dz in [0,1]:lad[int((x-minx)*2+dx),int((z-minz)*2+dz),y*16:(y+1)*16+1]=True
 occ=np.cumsum(diff[:,:,:-1],axis=2,dtype=np.int16)>0;del diff
 # 29 slices is >=1.80 blocks. Headroom starts at the proposed feet.
 s=np.cumsum(occ,axis=2,dtype=np.int16);clear=np.zeros_like(occ);clear[:,:,1:-29]=s[:,:,29:-1]-s[:,:,:-30]==0
 feet=(np.roll(occ,1,axis=2)&clear);feet[:,:,0]=False
 starts=[];allowed={};seen=set();queue=collections.deque();size=w*d
 for x in range(w):
  for z in range(d):
   sy=np.flatnonzero(feet[x,z] | (lad[x,z]&clear[x,z]&(np.arange(h)%8==0)))
   if sy.size:allowed[x*d+z]=set(map(int,sy))
   if abs((x+1.)/2+minx-.5)<.51 and abs((z+1.)/2+minz-.5)<.51:
    for y in sy:
     if 16<=y<=17:starts.append((x*d+z,int(y)))
 for st in starts:queue.append(st);seen.add(st)
 while queue:
  a,y=queue.popleft();x,z=divmod(a,d)
  for aa in [a-d,a+d,a-1,a+1]:
   if aa not in allowed:continue
   xx,zz=divmod(aa,d)
   if abs(xx-x)+abs(zz-z)!=1:continue
   for yy in allowed[aa]:
    if abs(y-yy)>9 or (aa,yy) in seen:continue
    # No stepping through an overhanging lintel when changing height.
    yh=max(y,yy)
    if not(clear[xx,zz,yh] and clear[x,z,yh]):continue
    seen.add((aa,yy));queue.append((aa,yy))
  if lad[x,z,y]:
   for yy in [y-8,y+8]:
    if yy in allowed[a] and (a,yy) not in seen and lad[x,z,min(y,yy)]:seen.add((a,yy));queue.append((a,yy))
 nodes=np.array([[(v//d+1.)/2+minx,(h/16)-1,(v%d+1.)/2+minz] for v,h in seen]); assert len(nodes)>0,(id,'no entrance')
 if __import__('os').environ.get('ROUTE_DBG'):
  np.savez_compressed(ROOT/f'build/civic-qa/{id}-graph.npz',nodes=nodes,allowed=np.array([(int(a//d),int(a%d),int(h)) for a,h in [(k,y) for k,v in allowed.items() for y in v]]),minxz=[minx,minz]);
 reached={};bad=[]
 for name,(x,y,z) in POINTS[id].items():
  # Goal is a 3-block patch at target height, not a random point in the same storey.
  sl=nodes[np.abs(nodes[:,1]-y)<.7];dist=np.hypot(sl[:,0]-(x+.5),sl[:,2]-(z+.5)) if len(sl) else []
  nearest=float(min(dist)) if len(sl) else 999; ok=nearest<=1.65
  if not ok:bad.append(name)
  reached[name]=dict(at=[x,y,z],reachable=ok,nearest=round(nearest,2))
 return dict(nodes=len(nodes),reachable=reached,failed=bad)
from collections import defaultdict
if __name__=='__main__':
 results={k:survey(k) for k in sys.argv[1:] or POINTS}
 (ROOT/'build/civic-qa/routes.json').write_text(json.dumps(results,indent=2)+'\n')
 for name,r in results.items():print(name,r['nodes'],r['failed'],[(k,v['nearest']) for k,v in r['reachable'].items() if not v['reachable']]);
 if any(r['failed'] for r in results.values()):sys.exit(1)
