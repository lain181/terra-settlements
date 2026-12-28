"""Test the exact exported assets incl. strict directional full-height navigation.
python tools/architecture_v16/verify.py [--base /path/to/0.15/blueprints]
"""
import argparse,json
from collections import deque
from pathlib import Path
from close import ASSETS, DESIGNS, JOBS, STEP

def navigable(c):
 def empty(p):
    n=c.get(p,('air',{}))[0]
    return n=='air' or n.endswith(('_door','_carpet','_pressure_plate'))
 def floor(x,y,z):
    return c.get((x,y-1,z),('air',{}))
 def stand(p):
    x,y,z=p;k,b=floor(x,y,z)
    return empty(p) and empty((x,y+1,z)) and k!='air' and not k.endswith(('_door','_fence','_wall','_pane','_trapdoor','_bed'))
 def slopes_on(x,y,z,dx,dz):
    k,b=floor(x,y,z)
    return k.endswith('_stairs') and b.get('half')=='bottom' and STEP.get(b.get('facing'))==(dx,dz)
 q=deque([(0,1,0)]);vis=set()
 while q:
    p=q.popleft()
    if p in vis or not stand(p):continue
    vis.add(p);x,y,z=p
    for dx,dz in STEP.values():
        X,Z=x+dx,z+dz
        q.append((X,y,Z))
        if slopes_on(X,y+1,Z,dx,dz) and empty((x,y+2,z)):q.append((X,y+1,Z))
        if slopes_on(x,y,z,-dx,-dz) and empty((X,y+1,Z)):q.append((X,y-1,Z))
 return vis

def check(h):
 j=h.data();fq=ASSETS/(h.id+'.json')
 assert j==json.loads(fq.read_text()),h.id
 # JSON serializes all recipes deterministically: it is the data the mod reads.
 assert fq.read_text()==json.dumps(j,separators=(',',':'))+'\n'
 assert h.w%2 and (0,0) in h.mask and all((x,0,z) in h.b for x,z in h.mask)
 assert all(abs(x)<=h.w//2+2 and -3<=z<=h.d+1 and -3<=y<=j['height'] for x,y,z in h.b)
 assert all(h.state(0,y,z)=='air' for y in (1,2) for z in range(-3,0))
 nav=navigable(h.b)
 assert tuple(h.spawn) in nav
 for label,p in h.checkpoints.items():assert p in nav, (h.id,label,p)
 for (x,y,z),(k,p) in h.b.items():
    if k in JOBS or k=='chest' or (k.endswith('_bed') and p['part']=='foot'):
        assert any((x+dx,y,z+dz) in nav for dx,dz in STEP.values()), (h.id,k,x,y,z)
    if k.endswith('_bed'):
        dx,dz=STEP[p['facing']];sgn=1 if p['part']=='foot' else -1
        k2,p2=h.b[x+dx*sgn,y,z+dz*sgn]
        assert k2==k and p2['part']!=p['part'] and p2['facing']==p['facing']
    if k.endswith('_door'):
        dy=1 if p['half']=='lower' else -1
        k2,p2=h.b[x,y+dy,z];assert k2==k and p2['half']!=p['half'] and p2['facing']==p['facing']
 # Face-connected every voxel to some footing, not just an apparent contact
 # in a projection. Native audit separately checks support-sensitive states.
 seen={s for s in h.b if s[1]<=0};q=deque(seen)
 while q:
    x,y,z=q.popleft()
    for n in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
        if n in h.b and n not in seen:q.append(n);seen.add(n)
 assert len(seen)==len(h.b),(h.id,h.b.keys()-seen)
 print(h.id, 'w/d/h:',h.w,h.d,j['height'],'blocks:',len(h.b),'reachable:',len(nav),
       'beds:',len(j['beds']),'POIs:',len(j['workstations']),'room checks:',len(h.checkpoints))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path);base=p.parse_args().base
 ix=json.loads((ASSETS/'index.json').read_text())
 assert len(ix)==len(set(ix))
 assets=[f() for f in DESIGNS]
 assert ix[-len(assets):]==[h.id+'.json' for h in assets]
 if base:
    orig=json.loads((base/'index.json').read_text());assert ix[:-len(assets)]==orig
    assert all((base/file).read_bytes()==(ASSETS/file).read_bytes() for file in orig)
 for h in assets:check(h)
