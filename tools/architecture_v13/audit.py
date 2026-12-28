"""Static regression checks for the 0.13 catalogue."""
from build import FILES, ASSETS, CANALS, GUILDS, ALPS, PORTS, walk
from streets import read, scene, city
import json

HOMES=set(CANALS)|set(GUILDS)|set(ALPS)|set(PORTS)
CHANGED=HOMES|{110,118,135,136,119,140,141}


def audit(i):
    data=json.loads((ASSETS/FILES[i]).read_text())
    m=read(i)
    assert len(m)*4==len(data['blocks'])
    assert data['id']+'.json'==FILES[i]
    assert data['source'].endswith('0.13')==(i in CHANGED)
    if i not in CHANGED:
        return
    assert max(y for x,y,z in m)==data['height']<=50
    for (x,y,z),(k,p) in m.items():
        assert abs(x)<=data['w']//2+2 and -3<=z<=data['d']+1 and y>=-3
        if k.startswith('potted_') or k=='lantern' or k.endswith('_bed'):
            dy=1 if p.get('hanging')=='true' else -1
            assert (x,y+dy,z) in m,(i,x,y,z,k)
        if k.endswith('_door'):
            dy=1 if p['half']=='lower' else -1
            assert m[x,y+dy,z][0]==k
        if k.endswith('_bed') and i in HOMES:
            dy=1 if p['part']=='foot' else -1
            assert p['facing']=='south' and m[x,y,z+dy][0]==k
    # Every component must touch the ground, including overhanging stairs.
    missing=set(m)
    todo=[p for p in m if p[1]<=0]
    while todo:
        t=todo.pop()
        if t not in missing:
            continue
        missing.remove(t)
        x,y,z=t
        todo.extend([(x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)])
    assert not missing,(i,len(missing))
    if i in HOMES:
        path=walk({pos:q[0] for pos,q in m.items()})
        assert tuple(data['spawn']) in path
        assert all((0,y,z) not in m for y in (1,2) for z in range(-3,0))
        assert any(k.endswith('_bed') for k,p in m.values())


if __name__=='__main__':
    for i in range(len(FILES)):
        audit(i)
    for name in ('alps','port','guild','canal'):
        scene(name)
    city()
    print(len(FILES),'models,',len(CHANGED),'changed,',len(HOMES),'residential and commercial lots')
