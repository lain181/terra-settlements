"""Reproducible 0.29 development overlay on the pinned 0.28 development build.
A game-linked build from the complete sources uses tools/build.sh and JDK 25.
"""
from pathlib import Path
import tempfile,hashlib,sys,subprocess,re,json,zipfile
import pavers
if not __debug__:raise SystemExit('validation requires Python assertions')
jar,out=map(Path,sys.argv[1:]);compiled=Path('build/plains27')
assert jar.resolve()!=out.resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=='d28d444294dd672bff22bb7edfd0d73c840ed5a4f1b27250e0d592cc4db3d983'
base='dev/terrasettlements/'
def javap(cp,owner,mode):
    return subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-cp',str(cp),mode,'-p','dev.terrasettlements.'+owner],text=True)
def refs(cp,owner):
    txt=javap(cp,owner,'-v')
    return {line.split('// ')[-1] for line in txt.splitlines() if re.search('= (Fieldref|Methodref|InterfaceMethodref)',line) and '// ' in line and ('dev/terrasettlements/' in line.split('// ')[-1] or 'net/minecraft/' in line.split('// ')[-1])}
def switch(cp):
    return re.sub(r'#\d+ +','',javap(cp,'SettlementPlan$3','-c'))
assert switch(jar)==switch(compiled)
planner='SettlementPlan$Planner'
new=refs(compiled,planner)-refs(jar,planner)
external={r for r in new if not r.startswith((base+'PlainGrowth',base+planner+'.',base+'Chronicle'))}
allowed={base+planner+'$Ledger.bld:()I',base+'SettlementHistory$Charter.ordinal:()I'}
assert external==allowed,external
assert 'extends java.lang.Enum' in javap(jar,'SettlementHistory$Charter','-p')
print('planner dependencies',external,flush=True)
ledger=javap(jar,planner+'$Ledger','-p')
assert 'int bld();' in ledger and 'int home;' in ledger
owners=[planner,'PlainGrowth','PlainGrowth$Run','Chronicle','Chronicle$Address','Chronicle$Visit']
entries={base+s+'.class':(compiled/(base+s+'.class')).read_bytes() for s in owners}
builder='SettlementPiece$Builder'
with tempfile.TemporaryDirectory() as d:
    host=Path(d)/'Builder.class'
    subprocess.run(['java','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED',
        'tools/chronicles29/BookOverlay.java',jar,host],check=True)
    entries[base+builder+'.class']=host.read_bytes()
entries[base+'TrailPaving.class']=pavers.build()
assets='assets/terra_settlements/blueprints/'
resources=Path('src/main/resources')
index=assets+'index.json'
books='data/terra_settlements/loot_table/chests/chronicles/'
entries['fabric.mod.json']=(resources/'fabric.mod.json').read_bytes()
assert json.loads(entries['fabric.mod.json'])['version']=='0.29.0'
with zipfile.ZipFile(jar) as old:
    assert not any(n.upper().endswith(('.SF','.RSA','.DSA')) for n in old.namelist())
    for resource in sorted(resources.rglob('*')):
        if not resource.is_file():continue
        rel=resource.relative_to(resources).as_posix()
        if rel=='fabric.mod.json':continue
        if rel==index or rel.startswith((assets+'v29_story_',books)):
            assert rel==index or rel not in old.namelist()
            entries[rel]=resource.read_bytes()
        else:assert resource.read_bytes()==old.read(rel),resource
    was=json.loads(old.read(index))
    now=json.loads(entries[index])
    assert now[:len(was)]==was and len(was)==1006 and len(now)==len(set(now))==1138
    assert {assets+f for f in now[len(was):]}=={n for n in entries if n.startswith(assets+'v29_story_')}
    assert len([n for n in entries if n.startswith(books)])==612
    with zipfile.ZipFile(out,'w') as new:
        for i in old.infolist():
            new.writestr(i,entries.get(i.filename,old.read(i)))
        for name,value in entries.items():
            if name not in old.namelist():
                new.writestr(zipfile.ZipInfo(name,(2026,12,31,0,0,0)),value,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(jar) as old,zipfile.ZipFile(out) as new:
    assert new.testzip() is None and len(new.namelist())==len(set(new.namelist()))
    assert set(new.namelist())==set(old.namelist())|set(entries)
    assert all(new.read(f)==v for f,v in entries.items())
    assert all(new.read(f)==old.read(f) for f in old.namelist() if f not in entries)
    assert not any(n.startswith('net/minecraft/') for n in new.namelist())
    print('Checked',len(new.namelist()),'entries.')
original=refs(jar,builder)
assert refs(out,'TrailPaving')<=original,refs(out,'TrailPaving')-original
extra=refs(out,builder)-original
assert extra=={base+'Chronicle.loot:(Ljava/lang/String;L'+base+'SettlementPiece;)Ljava/lang/String;',
               base+'TrailPaving.surface:(IIL'+base+'Palette;JII)Lnet/minecraft/world/level/block/state/BlockState;'},extra
print(hashlib.sha256(out.read_bytes()).hexdigest(),out.name)
