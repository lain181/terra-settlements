"""Audit the planner's occupied masks and walking graph. No game runtime required."""
from pathlib import Path
from functools import lru_cache
import sys,json,re,struct,collections
ASSETS=Path('src/main/resources/assets/terra_settlements/blueprints')
def read(p):
    for line in p.read_text().splitlines():
        c=line.split()
        yield (*map(int,c[:8]),c[8],int(c[9]))
def rot(u,v,r):
    return ((u,v),(-v,u),(-u,-v),(v,-u))[r%4]
@lru_cache(None)
def model(name):
    name=re.sub('^v07_21_[a-z]+_','',name).removesuffix('_mirrored')
    return json.loads((ASSETS/(name+'.json')).read_text())
def project(name,x,z,r,u,v):
    a,b=rot(-u if name.endswith('_mirrored') else u,v,r)
    return x+a,z+b
def audit(p,original):
    rows=list(read(p))
    old={b[1:4] for b in read(original) if b[7]}
    cells={(b[1],b[3]):b[2] for b in rows if b[0]==12}
    fields={(b[1],b[3]) for b in rows if b[0]==30}
    assert not fields&cells.keys()
    start=min(cells,key=lambda v:abs(v[0])+abs(v[1]))
    seen={start};queue=[start]
    for x,z in queue:
        for q in [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]:
            if q in cells and q not in seen and abs(cells[q]-cells[x,z])<=1:
                seen.add(q);queue.append(q)
    assert len(seen)==len(cells),(p,'disconnected',len(cells)-len(seen))
    ground=list(struct.iter_unpack('>hh',(p.parent/(p.stem.split('_')[0]+'.bin')).read_bytes()))
    floors={};blocks={};issues=collections.Counter();homes=new=0;worst=0;cut=0
    for role,x,y,z,r,w,d,res,name,_ in rows:
        if role in (12,30,47):continue
        if name=='-':
            if res:issues['no-model']+=1
            continue
        m=model(name)
        fresh=bool(res and (x,y,z) not in old)
        if res:
            homes+=1;new+=fresh
            q=project(name,x,z,r,0,-1)
            if q not in seen or abs(cells[q]-y)>1:issues['new-door' if fresh else 'door']+=1
        for u,v in m['floor_mask']:
            q=project(name,x,z,r,u,v)
            if q in floors:issues['floor']+=1
            if q in cells and (v>=0 or cells[q]!=y):issues['road']+=1
            if q in fields:issues['field']+=1
            floors[q]=name
            if fresh:
                a,b=ground[150+q[0]+301*(150+q[1])]
                worst=max(worst,y-a);cut=max(cut,a-y)
                if a!=b:issues['wet']+=1
        for u,h,v,k in zip(*[iter(m['blocks'])]*4):
            if m['palette'][k]['Name'] in ['minecraft:air','minecraft:structure_void']:continue
            q=project(name,x,z,r,u,v)
            if q in cells and y+h-cells[q] in (1,2):issues['obstruction']+=1
            key=(*q,y+h)
            if key in blocks:issues['collision']+=1
            blocks[key]=name
    print(p.stem, homes,'homes,',new,'new,',len(cells),'connected road cells, max fill/cut',worst,cut,'issues',dict(issues),flush=True)
    return not issues and worst<=4 and cut<=1
if __name__=='__main__':
    ok=[]
    for f in sys.argv[2:]:
        p=Path(f);ok.append(audit(p,Path(sys.argv[1])/p.name))
    assert ok and all(ok)
