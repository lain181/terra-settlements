"""Install new story resources over the pinned build. Verify the reader's actual path."""
import hashlib,sys,zipfile,json,re
from pathlib import Path
from press import RES,LANG,LOOT,folders,table,PREFIX
base=Path(sys.argv[1])
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(base)=='d75346cc4b065101f94204d89ddb3b81671a624856395cdcf1da89ef200117b1'
out=Path('build/34/Terra-Settlements-0.34.0-Fabric-26.3.jar')
out.parent.mkdir(exist_ok=True,parents=True)
files={p.relative_to(RES).as_posix():p for folder in folders for p in (LOOT/folder).glob('*.json')}
assert len(files)==2880
meta='fabric.mod.json'
langs=[(LANG/(v+'.json')).relative_to(RES).as_posix() for v in ('en_us','ru_ru')]
with zipfile.ZipFile(base) as src:
    with zipfile.ZipFile(out,'w') as dst:
        for name in src.namelist():
            data=(RES/name).read_bytes() if name in files or name==meta or name in langs else src.read(name)
            dst.writestr(zipfile.ZipInfo(name),data,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==4589
        assert {n for n in src.namelist() if src.read(n)!=z.read(n)}==set(files)|{meta,*langs}
        assert json.loads(z.read(meta))==dict(json.loads(src.read(meta)),version='0.34.0')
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
        for n,path in files.items():
            raw=z.read(n).decode()
            assert not re.search('[а-яА-ЯЁё]',raw)
            x=json.loads(raw)
            assert x==table(path.parent.name,path.stem)
            assert len(x['pools'])==(4 if '_2_0.' in n else 2)
            titles=[]
            for p in x['pools']:
                e=p['entries'][0]
                a=e['functions'][0]['components']
                verify(a['minecraft:custom_name'])
                if e['name']=='minecraft:written_book':
                    book=a['minecraft:written_book_content'];books+=1
                    assert book['resolved'] and book['title']==a['minecraft:custom_name']['fallback']
                    assert 1<=len(book['pages'])<50
                    titles.append(book['title'].split(' · ')[0])
                    for c in book['pages']:verify(c);pages+=1
            assert titles==['The Ninth Port','The Night Shift']
        assert seen==set(en)
        for word in ('Wade Mercer','Tess Reed','Channel 13','phone','broadcast','Тесс Рид','Уэйд Мерсер','телефон','Канал 13'):
            assert all(word not in text for cat in (en,ru) for text in cat.values())
        print(books,'book entries,',pages,'page references,',len(en),'keys per locale, 2880 tables verified.')
        print('All game classes and structure assets match 0.33.0')
print(digest(out),out)
