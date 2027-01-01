"""Preserve non-story assets and all game classes. Validate every book reference."""
import sys,hashlib,zipfile,json,re
from pathlib import Path
from print33 import RES,LANG,LOOT,folders
base=Path(sys.argv[1])
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(base)=='9c4b3a4cc81d5cf274024ec6113f738493b13f39b6b297362f8e10d24780c812'
out=Path('build/33/Terra-Settlements-0.33.0-Fabric-26.3.jar')
out.parent.mkdir(exist_ok=True,parents=True)
files={p.relative_to(RES).as_posix():p for folder in folders for p in (LOOT/folder).glob('*.json')}
assert len(files)==2880
meta='fabric.mod.json'
langs=[(LANG/(v+'.json')).relative_to(RES).as_posix() for v in ('en_us','ru_ru')]
with zipfile.ZipFile(base) as src:
    with zipfile.ZipFile(out,'w') as dst:
        for name in src.namelist()+langs:
            data=(RES/name).read_bytes() if name in files or name==meta or name in langs else src.read(name)
            dst.writestr(zipfile.ZipInfo(name),data,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==4589
        assert {n for n in src.namelist() if src.read(n)!=z.read(n)}==set(files)|{meta}
        assert json.loads(z.read(meta))==dict(json.loads(src.read(meta)),version='0.33.0')
        for f in RES.rglob('*'):
            if f.is_file():assert z.read(f.relative_to(RES).as_posix())==f.read_bytes(),f
        en,ru=[json.loads(z.read(n)) for n in langs]
        assert en.keys()==ru.keys()
        seen=set();books=0;pages=0
        def verify(c):
            assert set(c)=={'translate','fallback'}
            k=c['translate'];seen.add(k)
            assert en[k]==c['fallback'] and ru[k]
            assert not re.search('[а-яА-ЯЁё]',en[k])
        for n in files:
            raw=z.read(n).decode()
            assert not re.search('[а-яА-ЯЁё]',raw)
            x=json.loads(raw);y=json.loads(src.read(n))
            for p,q in zip(x['pools'],y['pools'],strict=True):
                a=p['entries'][0]['functions'][0].pop('components')
                b=q['entries'][0]['functions'][0].pop('components')
                assert a.keys()<=set(['minecraft:custom_name','minecraft:written_book_content'])
                assert a.keys()>=b.keys()
                verify(a['minecraft:custom_name'])
                if 'minecraft:written_book_content' in b:
                    book=a['minecraft:written_book_content'];books+=1
                    assert book['resolved'] and book['title']==a['minecraft:custom_name']['fallback']
                    for c in book['pages']:verify(c);pages+=1
            assert x==y,n
        assert seen==set(en)
        print(books,'books,',pages,'pages,',len(en),'keys per locale, 2880 tables verified.')
        print('All game classes and item IDs match 0.32.0')
print(digest(out),out)
