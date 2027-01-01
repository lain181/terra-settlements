"""Audit the localised in-game text and fallbacks. Run after press.py; no network or game needed."""
import json
from pathlib import Path
import re
root=Path(__file__).resolve().parents[2]
assets=root/'src/main/resources/assets/terra_settlements'
def tsv(path):
    data={}
    for line in path.read_text().splitlines():
        key,*parts=line.split('\t'); assert key not in data and parts,(key,'bad table')
        data[key]=parts
    return data
books=tsv(assets/'kenoma.tsv')
legacy=tsv(assets/'kenoma-original-35.tsv')
meta={'notice':5,'tiers':4,'sites':4}
assert all(len(books[k])==n for k,n in meta.items()),'changing the index would break Java call sites'
shelves={a[0]:int(a[1]) for l in (assets/'kenoma-provenance-37.tsv').read_text().splitlines() if l and not l.startswith('#') for a in [l.split('\t')]}
from collections import Counter
assert set(books)-set(meta)==shelves.keys() and set(legacy)<=set(shelves) and len(legacy)==40
assert Counter(shelves.values())=={1:38,2:25,3:20,4:12,5:5}
assert tsv(assets/'kenoma-original-36.tsv').keys()==legacy.keys()

base='terra_settlements.kenoma.'
locs={lang:{k[len(base):]:v for k,v in json.loads((assets/f'lang/{lang}.json').read_text()).items() if k.startswith(base)} for lang in ['ru_ru','en_us']}
want={f'{k}.{i}' for k,vals in books.items() for i in range(len(vals))}
assert all(want==d.keys() for d in locs.values()),'keys missing in locale'
for k,vs in books.items():
    for i,raw in enumerate(vs):
        id=f'{k}.{i}';en=locs['en_us'][id];ru=locs['ru_ru'][id]
        assert raw.replace('|','\n')==en,(k,i,'mismatched dedicated-server fallback')
        for s in [ru,en]:
            assert s.strip() and len(s)<=240 and '%' not in s and not re.search(r'@\d+',s),(id,s)
        if i==0 and k not in meta:assert max(map(len,[ru,en]))<=32,(k,'book title')
    if k not in meta:assert 2<=len(vs)-1<=99,(k,'page count') # 1 slot reserved for assigned address
def words(lang):
    return sum(len(locs[lang][f'{id}.{i}'].split()) for id in shelves for i in range(1,len(books[id])))
def total(d): return sum(len(d[k])-1 for k in d if k not in meta)
print('BILINGUAL_OK',len(shelves),'books;',total(legacy),'->',total(books),'pages per language;',words('ru_ru'),'RU and',words('en_us'),'EN words;',len(want),'keys per locale.')
