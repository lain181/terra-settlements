"""Compare the checked-in data with the unchanged 0.13 blueprint directory."""
import sys
from pathlib import Path
import json
from craft import read, ASSETS, FILES, WORK, walk


def audit(root):
    assert len(FILES)==148 and json.loads((root/'index.json').read_text())==FILES
    changed=0
    old_types,new_types=set(),set()
    for i,name in enumerate(FILES):
        old=json.loads((root/name).read_text())
        data=json.loads((ASSETS/name).read_text())
        if old['source'].endswith('0.13'):
            assert (root/name).read_bytes()==(ASSETS/name).read_bytes()
            continue
        changed+=1
        assert data['finish']=='0.14'
        for key in set(old)|set(data):
            if key not in ('blocks','palette','height','finish'):
                assert old.get(key)==data.get(key),(name,key)
        a,m=read(i,root),read(i)
        old_types.update(k for k,p in a.values())
        new_types.update(k for k,p in m.values())
        assert a!=m and len(m)*4==len(data['blocks'])
        assert data['height']==max(y for x,y,z in m)<=50
        for pos,(k,p) in a.items():
            if k in WORK or k.endswith(('_door','_bed')):
                assert m[pos]==(k,p),(name,pos)
        for (x,y,z),(k,p) in m.items():
            assert abs(x)<=data['w']//2+2 and -3<=z<=data['d']+1 and y>=-3
            if k.startswith('potted_') or k.endswith(('lantern','_bed','_carpet')) or k in ('torch','bell','lightning_rod'):
                dy=1 if p.get('hanging')=='true' or p.get('attachment')=='ceiling' else -1
                assert (x,y+dy,z) in m,(name,k,x,y,z)
            if k.endswith('_door'):
                dy=1 if p['half']=='lower' else -1
                assert m[x,y+dy,z][0]==k
        missing=set(m)
        stack=[p for p in m if p[1]<=0]
        while stack:
            p=stack.pop()
            if p in missing:
                missing.remove(p)
                x,y,z=p
                stack.extend([(x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)])
        assert not missing,(i,len(missing))
        for y in (1,2):
            for z in range(-3,0):
                assert (0,y,z) not in m or (0,y,z) in a
        if data['spawn']:
            start=tuple(data['spawn'])
            before,after=(walk({p:v[0] for p,v in model.items()}) for model in (a,m))
            if start in before:
                assert start in after,(name,start)
            for x,y,z in before:
                if z>=0 and any(a.get((x+u,y,z+v),('',))[0].endswith('_bed') for u,v in ((1,0),(-1,0),(0,1),(0,-1))):
                    assert (x,y,z) in after,(name,x,y,z)
    assert changed==82
    print(changed,'updated models, block types',len(old_types),'->',len(new_types))


if __name__=='__main__':
    audit(Path(sys.argv[1]))
