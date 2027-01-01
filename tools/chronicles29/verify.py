"""Independent checks on source resources and dumped structure plans.
Run from the root of the project. Python 3.11+. No game or graphics required.
"""
from pathlib import Path
import math,sys,collections,json,re,struct
from books import TALES,DIR,BEARINGS,table
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plains27'))
from check import ASSETS as A,project,model,rot,read,audit
PREFIX='v29_story_'
def asset(m,known):
    name=m['id'];assert m['roles']==[7] and m['w']==5 and m['d']==6
    v={}
    for x,y,z,k in zip(*[iter(m['blocks'])]*4):
        assert (x,y,z) not in v and 0<=z<=5 and -2<=x<=2 and 0<=y<=m['height'],name
        q=m['palette'][k];block=q['Name'][10:]
        assert block in known,(name,block)
        v[x,y,z]=block
    assert {tuple(i) for i in m['floor_mask']}=={(x,z) for x,y,z in v if y==0}=={(x,z) for x in range(-2,3) for z in range(6)}
    assert [(x,y,z) for (x,y,z),b in v.items() if b in ('barrel','chest')]==[(-1,1,1)]
    assert all((0,y,z) not in v for y in (1,2) for z in range(3)),name
    assert ('red_wall_banner','green_wall_banner','blue_wall_banner')[int(name[len(PREFIX)])] in v.values()
    for (x,y,z),b in v.items():
        if b.endswith('_wall_banner'):assert (x,y,z+1) in v,name
        if b.startswith('potted_') or b.endswith('candle'):assert (x,y-1,z) in v,name
        if b in ('lantern','bell'):assert (x,y-1,z) in v or (x,y+1,z) in v,name
    todo=[(0,0,0)];seen=set(todo)
    for x,y,z in todo:
        for c in [(x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z+1),(x,y,z-1)]:
            if c in v and c not in seen:seen.add(c);todo.append(c)
    assert set(v)==seen,(name,'floating voxels',set(v)-seen)
    return len(v)
def resources():
    index=json.loads((A/'index.json').read_text())
    known={q['Name'][10:] for f in index if not f.startswith(PREFIX) for q in json.loads((A/f).read_text())['palette']}
    series=[model(n[:-5]) for n in index if n.startswith(PREFIX)]
    assert len(series)==132
    regions={m['id'].rsplit('_',1)[1] for m in series}
    assert len(regions)==6
    for reg in regions:
        assert collections.Counter(m['id'][len(PREFIX)] for m in series if m['id'].endswith('_'+reg))=={'0':9,'1':7,'2':6}
    voxels=sum(asset(m,known) for m in series)
    books=list(DIR.glob('*.json'));assert len(books)==612
    assert len({name for t in TALES for name in t[:2]})==36
    for edition in range(36):
        for part in range(3):
            for d in range(8 if part!=2 else 1):
                obj=json.loads((DIR/f'c{edition}_{part}_{d}.json').read_text())
                assert obj==table(edition,part,d)
                entry=obj['pools'][0]['entries'][0]
                assert entry['name']=='minecraft:written_book'
                content=entry['functions'][0]['components']['minecraft:written_book_content']
                assert content['pages'][0]==TALES[edition//2][5+part*2]
                if part!=2:assert 'Иди '+BEARINGS[d]+'.' in content['pages'][1]
                else:assert obj['pools'][1]['entries'][0]['name']=='minecraft:'+TALES[edition//2][2]
    print('132 models,',voxels,'voxels, 612 book tables, 18 stories, 36 names')
def route(p,required=True):
    rows=list(read(p))
    roads={(x,z):(y,style) for role,x,y,z,r,w,d,res,name,style in rows if role==12}
    slots={name:(x,y,z,r) for role,x,y,z,r,w,d,res,name,style in rows if name.startswith(PREFIX)}
    trail=[s.split() for s in p.with_suffix('.trail').read_text().splitlines()]
    tiles=[tuple(map(int,s.split())) for s in p.with_suffix('.tiles').read_text().splitlines()]
    if not trail:
        assert not slots and not tiles and not required,p
        return None
    assert len(trail)==len(slots)==3,p
    assert len({n.rsplit('_',1)[1] for n in slots})==1
    assert {t for x,z,t in tiles}=={10,11,12},p
    assert all(0<=roads[x,z][1]<=2 for x,z,t in tiles)
    assert len(tiles)==len({(x,z) for x,z,t in tiles})
    edition=None;doors=[]
    ground=list(struct.iter_unpack('>hh',(p.parent/(p.stem.split('_')[0]+'.bin')).read_bytes()))
    for part,(name,x,y,z,r,tbl) in enumerate(trail):
        x,y,z,r=map(int,(x,y,z,r))
        assert slots[name]==(x,y,z,r) and name.startswith(PREFIX+str(part)+'_')
        for u,v in model(name)['floor_mask']:
            a,b=project(name,x,z,r,u,v)
            f,s=ground[a+150+301*(b+150)]
            assert f==s and -1<=y-f<=4,(p,name,f,s,y)
        step=project(name,x,z,r,0,-1)
        assert step in roads and abs(roads[step][0]-y)<=1,(p,name,step)
        doors.append(step)
        ed,ch,arrow=map(int,re.fullmatch(r'chronicles/c(\d+)_(\d)_(\d)',tbl).groups())
        if part==0:edition=ed
        assert ch==part and ed==edition and (DIR/(tbl.split('/')[1]+'.json')).exists()
        if part==2:assert arrow==0
        else:
            dx=int(trail[part+1][1])-x;dz=int(trail[part+1][3])-z
            assert arrow==math.floor(math.atan2(dx,-dz)*4/math.pi+.5)%8,(p,name,dx,dz,arrow)
    origin='haven ferry lakeshore hillfort pass clearing grange wayside priory'.split()[edition//4]
    assert trail[0][0].startswith(PREFIX+'0_'+origin+'_')
    previous=min(roads,key=lambda pt:abs(pt[0])+abs(pt[1]))
    lengths=[]
    for j,end in enumerate(doors):
        queue=[previous];dist={previous:0}
        for a,b in queue:
            for loc in [(a-1,b),(a+1,b),(a,b+1),(a,b-1)]:
                if loc in roads and loc not in dist and roads[loc][1]!=4 and abs(roads[loc][0]-roads[a,b][0])<=1:
                    queue.append(loc);dist[loc]=dist[a,b]+1
        assert end in dist and all((x,z) in dist for x,z,t in tiles if t==10+j),p
        lengths.append(dist[end]);previous=end
    print(p.stem,TALES[edition//2][edition%2],len(tiles),'inlays, shortest road segments',lengths)
    return edition
if __name__=='__main__':
    resources()
    for folder in map(Path,sys.argv[1:]):
        for p in sorted(folder.glob('*.tsv')):
            route(p,not p.name.startswith('ordinary_'))
