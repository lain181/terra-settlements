"""Two independent investigations. Source order is English | Russian."""
from pathlib import Path
import json,re,textwrap
HERE=Path(__file__).resolve().parent
RES=HERE.parents[1]/'src/main/resources'
LANG=RES/'assets/terra_settlements/lang'
LOOT=RES/'data/terra_settlements/loot_table/chests'
folders=('underseal','nightwatch','chronicles')
PREFIX='terra_settlements.tide.'
def read(name):return (HERE/(name+'.txt')).read_text(encoding='utf-8').strip()
def page(text):
    rows=[line.split('|') for line in text.splitlines()]
    assert all(len(r)==2 and all(r) for r in rows),text
    return tuple(r[0]+'\n\n'+'\n'.join(r[1:]) for r in zip(*rows,strict=True))
def parse(name):
    parts=read(name).split('\n# ')
    title=parts.pop(0)[2:].split('|')
    stages=[]
    assert [s.split('\n')[0] for s in parts]==['gate','shop','archive','rumor','rumor','original','hidden','deep','end']
    for part in parts:
        stages.append([page(p) for p in part.split('\n',1)[1].strip().split('\n\n')])
    return title,stages
stories=[parse('port'),parse('night')]
slips=read('margins').splitlines()
areas=[];marks=[]
for i in range(2):
    rows=slips[i*37:(i+1)*37]
    assert len(rows)==37 and rows[0][2:].split('|')==stories[i][0]
    places=[l.split('|') for l in rows[1::4]]
    if i:assert places==areas
    areas=places
    marks.append([page('\n'.join(rows[m:m+3])) for m in range(2,37,4)])
kinds=['white_wool lead iron_nugget wheat_seeds iron_axe clay_ball bread copper_ingot honeycomb'.split(),
       'paper paper bone iron_nugget stone_axe oak_planks wheat leather white_wool'.split()]
directions=['north','northeast','east','southeast','south','southwest','west','northwest']
russian=['север','северо-восток','восток','юго-восток','юг','юго-запад','запад','северо-запад']
loc=[{},{}]
def tr(k,pair):
    key=PREFIX+k
    for cat,s in zip(loc,pair,strict=True):
        assert s and cat.setdefault(key,s)==s,key
    return dict(translate=key,fallback=pair[0])
def slot(name,components):
    return {'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:'+name,
        'functions':[{'function':'minecraft:set_components','components':components}]}]}
def book(i,stage,pages):
    title=tr(f'{i}.title.{stage}',tuple(f'{v} · {stage+1}' for v in stories[i][0]))
    assert len(title['fallback'])<=32
    return slot('written_book',{'minecraft:custom_name':title,'minecraft:written_book_content':
        dict(title=title['fallback'],author='IX' if i==0 else 'II',generation=0,resolved=True,pages=pages)})
def pages(i,stage):
    return [tr(f'{i}.leaf.{stage}.{j}',p) for j,p in enumerate(stories[i][1][stage])]
def way(step,d,old):
    en=['Green tiles to the shop.','Blue tiles to the tower.'][step]
    ru=['Зелёные плитки ведут к лавке.','Синие плитки ведут к башне.'][step]
    a=('' if old else '\n\nNote the candle count on this barrel.')
    b=('' if old else '\n\nЗапомни число свечей на этой бочке.')
    return tr(f'way.{int(old)}.{step}.{d}',(f'Head {directions[d]}. {en} Barrel on the left.'+a,
        f'Иди на {russian[d]}. {ru} Бочка слева.'+b))
def table(folder,stem):
    n,*rest=map(int,stem[1:].split('_'))
    origin=n%9 if folder=='underseal' else n//4
    old=folder=='chronicles'
    pool=[]
    for i in range(2):
        if stem.startswith('c'):
            step,d=rest
            p=pages(i,step)
            if step<2:p.append(way(step,d,old))
            else:
                p.append(tr(f'{i}.margin.{origin}',marks[i][origin]))
                if old:
                    for part in range(3,9):p+=pages(i,part)
                else:
                    p.append(tr('stairs',('Upstairs, count barrels from the left.\n\nThe two candle counts mark statements. The third holds the original.',
                        'Наверху считай бочки слева.\n\nЧисла свечей отмечают два показания. В третьей лежит подлинник.')))
            pool.append(book(i,step,p))
            if step==2:
                evidence=tuple(t.split('\n')[0] for t in marks[i][origin])
                pool.append(slot(kinds[i][origin],{'minecraft:custom_name':tr(f'{i}.item.{origin}',evidence)}))
        else:
            v=rest[0]
            stage=[5,3,4,6][v]
            p=pages(i,stage)
            if v==0:
                p.append(tr('cache',('Read both statements. Then look behind the middle grate above the barrels.',
                   'Сверь оба показания. Ищи тайник за средней решёткой над бочками.')))
            if v==3:
                p.extend(pages(i,7));p.extend(pages(i,8))
            pool.append(book(i,stage,p))
    return {'type':'minecraft:chest','pools':pool}
def dump(f,o):
    f.write_text(json.dumps(o,separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf-8')
def build():
    for folder,count in zip(folders,(1512,756,612)):
        files=sorted((LOOT/folder).glob('*.json'))
        assert len(files)==count
        for f in files:dump(f,table(folder,f.stem))
    for code,cat in zip(['en_us','ru_ru'],loc):
        assert not any('%' in t for t in cat.values())
        if code=='en_us':assert not re.search('[А-Яа-яЁё]',str(cat))
        for t in cat.values():
            assert sum(max(1,len(textwrap.wrap(l,width=15))) for l in t.split('\n'))<=13,t
        dump(LANG/(code+'.json'),cat)
    print(len(loc[0]),'paired keys.',[sum(map(len,s)) for t,s in stories],'pages + 18 regional exhibits')
if __name__=='__main__':build()
