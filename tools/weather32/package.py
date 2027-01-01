"""Resource release over a verified base. All game classes must remain identical."""
from pathlib import Path
import zipfile,hashlib,sys,json
from noon import old,overlay,lines,NOTES
base=Path(sys.argv[1])
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(base)=='3e3730ad19eafed3eb971efe4a504faf98454e007d26a771a2053caefc3bc0cf'
out=Path('build/32/Terra-Settlements-0.32.0-Fabric-26.3.jar')
out.parent.mkdir(exist_ok=True,parents=True)
res=Path('src/main/resources').resolve()
prefix=old.DEST.relative_to(res).as_posix()+'/'
changes={prefix+name+'.json':obj for name,obj in overlay()}
assert len(changes)==216
meta='fabric.mod.json'
with zipfile.ZipFile(base) as src:
    with zipfile.ZipFile(out,'w') as new:
        for n in src.namelist():
            data=(res/n).read_bytes() if n in changes or n==meta else src.read(n)
            new.writestr(zipfile.ZipInfo(n),data,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==4587
        assert z.namelist()==src.namelist()
        assert {n for n in z.namelist() if src.read(n)!=z.read(n)}==set(changes)|{meta}
        assert json.loads(z.read(meta))==dict(json.loads(src.read(meta)),version='0.32.0')
        for f in res.rglob('*'):
            if f.is_file():assert z.read(f.relative_to(res).as_posix())==f.read_bytes(),f
        for n,obj in changes.items():
            dest=json.loads(z.read(n))
            assert dest==obj
            last=dest['pools'].pop()
            assert dest==json.loads(src.read(n))
            book=last['entries'][0]
            assert book['name']=='minecraft:written_book' and last['rolls']==1
            body=book['functions'][0]['components']['minecraft:written_book_content']
            pages=body['pages']
            k=n[len(prefix):-5]
            i=int(k[1:].split('_')[0])
            if k.startswith('c'):
                assert len(pages)==3 and pages[0].endswith(NOTES[i][1]) and pages[1].endswith(NOTES[i][2])
            elif k.endswith('_0'):
                assert len(pages)==4 and pages[0].startswith(old.CITIES[i%9]+' · ')
            else:assert len(pages)==5
print('216 append-only loot changes, all 0.31 classes identical')
print(len(lines),'new story lines, max',max(len(l.split()) for l in lines),'words')
print(digest(out),out)
