"""Structural checks of all authored 28 houses. Conservative cell graph, no game runtime."""
from collections import Counter, defaultdict
from workshop import A, DIR, House, STATION, KITS, json
from pathlib import Path
import hashlib,sys
OFF=tuple(DIR.values())
def walk(v,a,d):
    # A stair is entered on its low half from the preceding cell and exited at
    # its upper face. Avoid counting a leap over a bed as a successful walk.
    def name(x,y,z):return v.get((x,y,z),('air',()))[0]
    def open_(b):return b=='air' or b.endswith(('_door','_carpet')) or b=='ladder'
    def stand(x,y,z):
        if not (-a<x<a and -1<=z<d-1):return False
        if not open_(name(x,y,z)) or not open_(name(x,y+1,z)):return False
        b=name(x,y-1,z)
        if b.endswith('_stairs'):return z in (2,3,4,5) and y==z or z in (2,3,4,5) and y==z+4
        return y in (1,5,9) and b.endswith(('_planks','_log','_bricks','stone','quartz')) or y in (1,5,9) and b=='cobblestone'
    q=[(0,1,0)];seen=set(q)
    for x,y,z in q:
        for u,w in OFF:
            for delta in (0,-1,1):
                p=x+u,y+delta,z+w
                if p in seen or not stand(*p):continue
                if delta and delta!=w:continue
                if delta==1 and (not name(p[0],y,p[2]).endswith('_stairs') or not open_(name(x,y+2,z))):continue
                if delta==-1 and (not name(x,y-1,z).endswith('_stairs') or not open_(name(p[0],y+1,p[2]))):continue
                seen.add(p);q.append(p)
    return seen

def inspect(m,old,known,issues):
    mid=m['id'];a=m['w']//2;d=m['d'];row='_row_' in mid
    def fail(reason,cell):issues[reason].append((mid,cell))
    assert m==House(old).build(),mid
    for attr in ('floor_mask','spawn','roles','w','d'):assert m[attr]==old[attr]
    v={}
    for x,y,z,k in zip(*[iter(m['blocks'])]*4):
        state=m['palette'][k];b=state['Name'][10:];props=state['Properties']
        assert b in known,(mid,b)
        assert abs(x)<=a+(0 if row else 1) and 0<=y<=m['height']<=50 and -3<=z<=d+1,(mid,x,y,z)
        assert (x,y,z) not in v
        v[x,y,z]=(b,props)
        if y<=2 and (abs(x)>a or z<0 or z>=d):fail('clearance',(x,y,z))
        if row and abs(x)==a and (b.endswith('_pane') or b=='glass'):fail('side glass',(x,y,z))
        for prop,value in props.items():
            if prop in ('north','east','south','west'):assert b.endswith(('_wall','_fence','_pane')) or b=='iron_bars'
            else:assert prop in ('attachment','facing','half','hinge','part','type','hanging','lit','candles','open','axis','persistent'),(b,prop)
    names=lambda pos:v.get(pos,('air',{}))[0]
    full=lambda b:b not in ('air','iron_bars','lantern','ladder','candle','iron_chain','brewing_stand','flower_pot','decorated_pot','anvil') and not b.startswith('potted_') and not b.endswith(('_slab','_stairs','_trapdoor','_door','_pane','_fence','_wall','_leaves','_bed','_carpet','_banner'))
    def top(pos):
        b,attrs=v.get(pos,('air',{}))
        return full(b) or (b.endswith('_slab') and attrs.get('type')=='top') or (b.endswith('_stairs') and attrs.get('half')=='top')
    def bottom(pos):
        b,attrs=v.get(pos,('air',{}))
        return full(b) or b in ('iron_chain',) or (b.endswith('_slab') and attrs.get('type')=='bottom') or (b.endswith('_stairs') and attrs.get('half')=='bottom')
    seen=walk(v,a,d)
    def reach(x,y,z):return any((x+u,y,z+w) in seen for u,w in OFF)
    if (0,1,1) not in seen:fail('spawn',m['spawn'])
    beds=jobs=storage=0
    for (x,y,z),(b,p) in v.items():
        below=x,y-1,z;above=x,y+1,z
        if b=='bell' and not full(names(above)):fail('bell',(x,y,z,names(above)))
        if b=='lantern':
            hung=p.get('hanging')=='true'
            if not (bottom(above) if hung else top(below)):fail('lamp',(x,y,z,names(above if hung else below)))
        elif b.endswith('_wall_banner') or b=='ladder':
            dx,dz=DIR[p['facing']];wall=names((x-dx,y,z-dz))
            if not full(wall):fail('mount',(x,y,z,b,wall))
        elif b.endswith('_door'):
            mate=above if p['half']=='lower' else below
            if names(mate)!=b or (p['half']=='lower' and not top(below)):fail('door',(x,y,z))
            if p['half']=='lower' and (x,y,z) not in seen and z>=-1:fail('access door',(x,y,z))
        elif b.endswith('_bed'):
            dx,dz=DIR[p['facing']];sign=1 if p['part']=='foot' else -1
            if not top(below) or names((x+dx*sign,y,z+dz*sign))!=b or names(above)!='air':fail('incomplete bed',(x,y,z))
            if p['part']=='head':
                beds+=1
                if not (reach(x,y,z) or reach(x-dx,y,z-dz)):fail('bed route',(x,y,z))
        elif b.startswith('potted_') or b in ('candle','flower_pot','decorated_pot','brewing_stand','anvil','cake','stonecutter') or b.endswith('_carpet'):
            if not top(below):fail('support',(x,y,z,b,names(below)))
        if b=='chest' and names(above)!='air':fail('chest lid',(x,y,z))
        if b==STATION[m['roles'][0]] and y==1 and reach(x,y,z):jobs+=1
        if b in ('barrel','chest') and y==1 and reach(x,y,z):storage+=1
    oldbeds=sum(old['palette'][idx]['Name'].endswith('_bed') for idx in old['blocks'][3::4])//2
    if beds!=oldbeds or not beds:fail('missing beds',(beds,oldbeds))
    if not jobs:fail('workstation',(1-a,1,2))
    if not storage:fail('no storage',m['id'])
    # Flood fill six touching faces to catch floating ornaments and stacks.
    q=[(0,0,0)];joined=set(q)
    for x,y,z in q:
        for pt in ((x+1,y,z),(x-1,y,z),(x,y,z-1),(x,y,z+1),(x,y-1,z),(x,y+1,z)):
            if pt in v and pt not in joined:joined.add(pt);q.append(pt)
    if len(joined)!=len(v):fail('detached',sorted(v.keys()-joined)[:4])
    return beds,len(v)

def main():
    files=json.loads((A/'index.json').read_text())
    assert len(files)==len(set(files))
    new=[f for f in files if f.startswith('v28_')]
    assert len(new)==282
    known={q['Name'][10:] for f in files if f not in new for q in json.loads((A/f).read_text())['palette']}
    issues=defaultdict(list);counts=Counter();beds=voxels=0
    for f in new:
        m=json.loads((A/f).read_text())
        old=json.loads((A/f.replace('v28_','v22_')).read_text())
        b,n=inspect(m,old,known,issues)
        beds+=b;voxels+=n;counts[House(old).region]+=1
    print(len(new),'models,',voxels,'blocks,',beds,'beds;',dict(counts))
    for k,data in issues.items():print(k,len(data),data[:3])
    if issues:raise SystemExit(1)
    print('All house audits passed.')
if __name__=='__main__':main()
