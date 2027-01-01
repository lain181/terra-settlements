"""Read final loot from the jar using all existing story identifiers, including older cities."""
import itertools,zipfile,sys,json
from press import stories,marks,PREFIX
jar=zipfile.ZipFile(sys.argv[1])
prefix='data/terra_settlements/loot_table/chests/'
def load(key):
    table=json.loads(jar.read(prefix+key+'.json'))
    return [p['entries'][0]['functions'][0]['components'] for p in table['pools']]
def read(fields):
    return [it['minecraft:written_book_content']['pages'] for it in fields if 'minecraft:written_book_content' in it]
def ledger(story,parts):
    return [PREFIX+f'{story}.leaf.{part}.{j}' for part in parts for j in range(len(stories[story][1][part]))]
def assert_part(pages,i,parts):
    assert [v['translate'] for v in pages if '.leaf.' in v['translate']]==ledger(i,parts)
checks=0
for folder,total in [('chronicles',36),('nightwatch',36),('underseal',72)]:
    for e in range(total):
        place=e%9 if folder=='underseal' else e//4
        for step in range(3):
            for d in range(8 if step<2 else 1):
                fields=load(f'{folder}/c{e}_{step}_{d}')
                for i,book in enumerate(read(fields)):
                    assert_part(book,i,range(2,9) if step==2 and folder=='chronicles' else [step])
                    if step<2:assert book[-1]['translate'].endswith(f'.{step}.{d}')
                    else:
                        assert book[len(stories[i][1][step])]['translate'].endswith(f'.margin.{place}')
                        assert fields[2*i+1]['minecraft:custom_name']['fallback']==marks[i][place][0].split('\n')[0]
        if folder=='chronicles':continue
        rolls=[read(load(f'{folder}/r{e}_{v}')) for v in range(4)]
        for a,b,c in itertools.permutations([1,2,3]):
            live=next(k for k in (1,2,3) if k not in (a,b))
            for i in [0,1]:
                barrels=[rolls[(k-c)%3][i] for k in (1,2,3)]
                assert_part(barrels[live-1],i,[5])
                assert {barrels[q-1][0]['translate'] for q in (a,b)}==set(ledger(i,[3,4]))
                assert_part(rolls[3][i],i,[6,7,8])
                checks+=1
print(checks,'witness permutations checked, both complete stories in every route')
