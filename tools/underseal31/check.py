"""Cross-check old/new route coordinates, compass, issue, chamber and all printed resources."""
from pathlib import Path
import sys,zipfile,json,statistics,re
from press import CASES,ITEMS,SEALS,SERIES,KEY,CITIES,FINAL,books
old,new=map(Path,sys.argv[1:3])
def files(p):return {f.name for f in p.iterdir() if f.suffix in ('.bin','.trail','.tiles','.tsv')}
assert files(old)==files(new)
seen=set();count=0
for name in files(new):
    before=old/name;after=new/name
    if after.suffix!='.trail':
        assert before.read_bytes()==after.read_bytes(),name
        continue
    a=before.read_text().splitlines();b=after.read_text().splitlines()
    assert len(a)==len(b) and len(a) in (0,3)
    if not b:continue
    count+=1
    assert sorted(int(row.split()[0][-1]) for row in b)==[1,2,3]
    for part,(x,y) in enumerate(zip(a,b)):
        assert x.split()[:-1]==y.split()[:-1]
        idx,p,d=map(int,x.split('nightwatch/c')[1].split('_'))
        issue,q,f=map(int,y.split('underseal/c')[1].split('_'))
        assert p==q==part and d==f and idx//4==issue%9 and 0<=issue<72
        if not part:current=issue
        assert issue==current
        seen.add(issue)
assert count==27 and len(list(new.glob('*.trail')))==29
with zipfile.ZipFile(sys.argv[3]) as z:
    def get(key):
        o=json.loads(z.read('data/terra_settlements/loot_table/chests/underseal/'+key+'.json'))
        assert o['type']=='minecraft:chest'
        items=[p['entries'][0] for p in o['pools']]
        assert items[0]['name']=='minecraft:written_book'
        book=items[0]['functions'][0]['components']['minecraft:written_book_content']
        return book['pages'],[(i['name'][10:],i['functions'][0]['components']['minecraft:custom_name']) for i in items[1:]]
    for i,c in enumerate(CASES):
        for p in range(3):
            for d in range(1 if p==2 else 8):
                pages,loot=get(f'c{i}_{p}_{d}')
                assert pages[0]==c[p+1] and len(pages)==2
                if p<2:assert not loot and 'Иди '+books.BEARINGS[d]+'.' in pages[1]
                else:assert loot==[tuple(ITEMS[i])]
        for v in range(4):
            pages,loot=get(f'r{i}_{v}')
            assert pages[0]==c[4+v]
            if v==0:assert loot[0][0]=='amethyst_shard' and KEY[i%9] in pages[1]
            elif v==3:assert loot[0][0]=='echo_shard' and pages[1]==FINAL and SEALS[i//9][i%9] in pages[2]
            else:assert not loot and len(pages)==1
lines=[s for c in CASES for s in c[1:]]
print(count,'cities,',len(seen),'distinct cases,',len({i//9 for i in seen}),'series,',len(lines),'lines, median',statistics.median(len(s.split()) for s in lines),'max',max(len(s.split()) for s in lines),'words;',max(map(len,lines)),'characters')
