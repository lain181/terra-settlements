"""Audit exact clue/receiver geometry, loot, and replay identity."""
from pathlib import Path
import sys,json,re,zipfile,collections
from press import DEST,CASES,record,reel
from rooms import A
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plains27'))
from check import audit,read,project
def cells(n):
    m=json.loads((A/(n+'.json')).read_text())
    return {(x,y,z):m['palette'][k] for x,y,z,k in zip(*[iter(m['blocks'])]*4)}
def verify(jar,plans,old):
    idx=json.loads((A/'index.json').read_text())
    with zipfile.ZipFile(jar) as arc:
        for name in idx[1138:]:
            m=json.loads(arc.read('assets/terra_settlements/blueprints/'+name));n=m['id'];v=cells(n)
            assert m['roles']==[7] and len(v)==len(m['blocks'])//4
            def check(pos,block,**states):
                state=v[pos]
                assert state['Name']=='minecraft:'+block and states.items()<=state['Properties'].items(),(name,pos,state)
            def clear(x,y,z):
                assert (x,y,z) not in v and (x,y+1,z) not in v,(n,x,y,z)
            check((-1,1,1),'barrel',facing='east')
            for z in range(3):clear(0,1,z)
            crates={k for k,q in v.items() if q['Name']=='minecraft:barrel'}
            if n.startswith('v29_story_2_'):
                assert crates=={(-1,1,1),(-1,5,4),(0,5,4),(1,5,4),(0,7,5)}
                for h in range(1,6):
                    check((-1,h,2),'ladder',facing='east')
                    check((-2,h,2),'stripped_spruce_log')
                assert (-1,6,2) not in v
                clear(0,5,2);clear(0,5,3)
                for x in range(-1,2):
                    check((x,5,4),'barrel',facing='north')
                    check((x,7,4),'spruce_trapdoor',open='true',facing='north')
                    clear(x,5,3)
                check((0,7,5),'barrel',facing='north')
                check((1,6,2),'sculk_sensor')
            else:
                assert crates=={(-1,1,1)}
                check((-1,2,1),'candle',candles=n[-1],lit='true')
        for e in range(36):
            for part in range(3):
                for d in range(8 if part!=2 else 1):
                    assert json.loads((DEST/f'c{e}_{part}_{d}.json').read_text())==record(e,part,d)
            for i in range(4):assert json.loads((DEST/f'r{e}_{i}.json').read_text())==reel(e,i)
    origins=set();answers=collections.Counter();cities=0
    cases=set()
    for file in ('main','extra'):cases.update(Path(f'tools/chronicles29/{file}-cases.txt').read_text().split())
    assert {p.stem for p in plans.glob('*.tsv')}==cases
    for p in sorted(plans.glob('*.tsv')):
        ref=old/p.name
        assert re.sub(r'_n30[123]','',p.read_text())==ref.read_text(),p
        assert p.with_suffix('.tiles').read_bytes()==ref.with_suffix('.tiles').read_bytes()
        assert audit(p,ref)
        trail=[t.split() for t in p.with_suffix('.trail').read_text().splitlines()]
        if not trail:assert p.name.startswith('ordinary_');continue
        assert len(trail)==3
        a,b,c=(int(line[0][-1]) for line in trail)
        assert sorted((a,b,c))==[1,2,3]
        origins.add(trail[0][0].split('_')[3]);answers[c]+=1;cities+=1
        editions=set()
        roads={(x,z):y for role,x,y,z,*_ in read(p) if role==12}
        for step,(n,x,y,z,r,table) in enumerate(trail):
            assert (DEST/(table.split('/')[1]+'.json')).exists()
            assert n.startswith(f'v29_story_{step}_')
            editions.add(table.split('_')[0])
            assert abs(roads[project(n,int(x),int(z),int(r),0,-1)]-int(y))<=1
        assert len(editions)==1
    assert len(origins)==9 and len(answers)==3 and cities==27
    print(cities,'cities, 2 small settlements, 9 origins, human channel distribution',dict(answers))
    print('396 assets, 756 loot tables, all street and entrance coordinates match 0.29')
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
