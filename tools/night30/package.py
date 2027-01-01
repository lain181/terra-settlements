"""Reproducible overlay from the pinned 0.29.0 build. No game adapters are shipped."""
from pathlib import Path
import tempfile,hashlib,sys,subprocess,zipfile,json
if not __debug__:raise SystemExit('validation requires Python assertions')
jar,out=map(Path,sys.argv[1:])
assert jar.resolve()!=out.resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=='ee0be201713c929127f01cc131050510bcfa20c219d81e51a963c685fe103cf8'
res=Path('src/main/resources')
base='dev/terrasettlements/'
builder=base+'SettlementPiece$Builder.class'
assets='assets/terra_settlements/blueprints/'
index=assets+'index.json'
loot='data/terra_settlements/loot_table/chests/nightwatch/'
klass=base+'Chronicle.class'
entries={klass:(Path('build/plains27')/klass).read_bytes()}
with tempfile.TemporaryDirectory() as d:
    host=Path(d)/'Builder.class'
    subprocess.run(['java','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED',
        'tools/night30/ReceiverOverlay.java',jar,host],check=True)
    entries[builder]=host.read_bytes()
with zipfile.ZipFile(jar) as old:
    was=json.loads(old.read(index))
    now=json.loads((res/index).read_text())
    assert now[:len(was)]==was and len(was)==1138 and len(now)==len(set(now))==1534
    for f in sorted(res.rglob('*')):
        if not f.is_file():continue
        rel=f.relative_to(res).as_posix()
        if rel in (index,'fabric.mod.json') or rel.startswith(loot) or (rel.startswith(assets+'v29_story_') and '_n30' in rel):
            assert rel in (index,'fabric.mod.json') or rel not in old.namelist()
            entries[rel]=f.read_bytes()
        else:assert f.read_bytes()==old.read(rel),rel
    assert {assets+f for f in now[len(was):]}=={n for n in entries if n.startswith(assets) and n!=index}
    assert sum(n.startswith(loot) for n in entries)==756
    assert json.loads(entries['fabric.mod.json'])['version']=='0.30.0'
    with zipfile.ZipFile(out,'w') as new:
        for i in old.infolist():new.writestr(i,entries.get(i.filename,old.read(i)))
        for n,b in entries.items():
            if n not in old.namelist():new.writestr(zipfile.ZipInfo(n,(2026,12,31,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(jar) as old,zipfile.ZipFile(out) as new:
    assert new.testzip() is None and len(new.namelist())==len(set(new.namelist()))==3075
    assert set(new.namelist())==set(old.namelist())|set(entries)
    assert all(new.read(n)==v for n,v in entries.items())
    assert all(new.read(n)==old.read(n) for n in old.namelist() if n not in entries)
    assert not any(n.startswith('net/minecraft/') for n in new.namelist())
def javap(owner):
    return subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-cp',str(out),'-c','-p','dev.terrasettlements.'+owner],text=True)
txt=javap('SettlementPiece$Builder')
for call in ('Chronicle.stocked:(ZLdev/terrasettlements/SettlementPiece;III)Z','Chronicle.loot:(Ljava/lang/String;Ldev/terrasettlements/SettlementPiece;III)Ljava/lang/String;'):
    assert txt.count(call)==1
    assert [l.split()[-1] for l in txt.split(call)[0].splitlines()[-4:-1]]==['5','6','7']
print('3075 archive entries and both receiver calls verified.')
print(hashlib.sha256(out.read_bytes()).hexdigest(),out.name)
