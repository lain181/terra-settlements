"""Compare regenerated structures and the input catalogue without writing either."""
import json
from pathlib import Path
import sys
from build15 import DESIGNS, Study, ASSETS, FILES
from craft import read, walk
from districts import study


def verify(i):
    h=Study(i)
    DESIGNS[i](h)
    assert h.b==read(i) and sorted(h.mask)==list(map(tuple,h.meta['floor_mask']))
    assert max(y for x,y,z in h.b)==h.meta['height']
    assert h.meta['finish']=='0.15'
    reached=walk({pos:v[0] for pos,v in h.b.items()})
    assert tuple(h.spawn) in reached
    if i==35:
        assert all(h.state(x,y,z)=='air' for x in (-1,0,1) for y in range(1,4) for z in range(7))
    if i==109:
        for (x,y,z),block in h.b.items():
            if z in (-2,-3) and y>6 and (x,y)!=(0,16):
                assert h.b.get((y-16,16-x,z))==block, (x,y,z)
    for (x,y,z),(name,p) in h.b.items():
        if name.endswith('_bed'):
            dx,dz={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}[p['facing']]
            if p['part']=='head':
                dx,dz=-dx,-dz
            other,opts=h.b[x+dx,y,z+dz]
            assert name==other and p['part']!=opts['part'] and opts['facing']==p['facing']
            assert h.state(x,y-1,z)!='air'
        elif name.endswith('_door'):
            dy=1 if p['half']=='lower' else -1
            other,opts=h.b[x,y+dy,z]
            assert name==other and p['half']!=opts['half'] and opts['facing']==p['facing']
        elif name=='lantern' or name.startswith('potted_'):
            dy=1 if p.get('hanging')=='true' else -1
            assert h.state(x,y+dy,z)!='air'
        elif name=='ladder':
            assert p['facing']=='north' and h.state(x,y,z+1)!='air'
            if h.state(x,y+1,z)!="ladder":
                assert all(h.state(x,y+t,z)=="air" for t in (1,2))
                assert any(h.state(x+dx,y,z+dz)!="air" and all(h.state(x+dx,y+t,z+dz)=="air" for t in (1,2)) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))
    # Every component needs contact with the foundation.
    todo=[p for p in h.b if p[1]<=0]
    seen=set(todo)
    while todo:
        x,y,z=todo.pop()
        for q in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
            if q in h.b and q not in seen:
                seen.add(q)
                todo.append(q)
    assert len(seen)==len(h.b), (h.id, h.b.keys()-seen)


if __name__=='__main__':
    assert len(FILES)==148
    for n in DESIGNS:
        verify(n)
    for scene in ('forge','mill'):
        study(scene)
    if len(sys.argv)>1:
        base=Path(sys.argv[1])
        assert json.loads((base/'index.json').read_text())==FILES
        for i,file in enumerate(FILES):
            old=(base/file).read_bytes()
            new=(ASSETS/file).read_bytes()
            if i not in DESIGNS:
                assert new==old
                continue
            a,b=json.loads(old),json.loads(new)
            for k in ('id','roles','source','families','contexts','w','d','spawn','license'):
                assert a.get(k)==b.get(k), (i,k)
            for k in ('beds','workstations'):
                assert len(a.get(k,[]))<=len(b.get(k,[]))
    print('Verified 7 studies, forge and mill streets.')
