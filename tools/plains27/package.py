"""Build the development overlay on the exact upstream Fabric JAR. Requires JDK 21.
For a full game-linked build use tools/build.sh with the 26.3 dependencies and JDK 25.
"""
from pathlib import Path
import sys,zipfile,hashlib,subprocess,re,json
if not __debug__:raise SystemExit("validation requires Python assertions")
jar,out=map(Path,sys.argv[1:]);compiled=Path("build/plains27")
assert jar.resolve()!=out.resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=="5285744e5e7bcdd284a2fa12c8f66c591fb6e3e1ae459d1704f2024d05185fed"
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
external=[r for r in new if not r.startswith((base+'PlainGrowth',base+planner+'.'))]
allowed={base+planner+'$Ledger.home:()I',base+planner+'$Ledger.road:()I',base+planner+'$Ledger.lane:()I',base+'SettlementPlan$SiteTerrain.openPlain:(III)Z'}
bp=base+'BlueprintCatalog$Blueprint'
allowed.update({bp+'.spawn:[I',bp+'.floor:Ljava/util/Set;'})
assert set(external)<=allowed,external
members=javap(jar,'BlueprintCatalog$Blueprint','-s')
for field,desc in [('spawn','[I'),('floor','Ljava/util/Set;')]:
    assert re.search(r' '+field+r';\s+descriptor: '+re.escape(desc),members),field
for owner,methods in [('SettlementPlan$Planner$Ledger',['int home();','int road();','int lane();']),('SettlementPlan$SiteTerrain',['boolean openPlain(int, int, int);'])]:
    api=javap(jar,owner,'-p')
    assert all(m in api for m in methods),api
entries={base+s+'.class':(compiled/(base+s+'.class')).read_bytes() for s in [planner,'PlainGrowth','PlainGrowth$Run']}
entries['fabric.mod.json']=Path('src/main/resources/fabric.mod.json').read_bytes()
version=json.loads(entries['fabric.mod.json'])['version']
assert version in ('0.27.0','0.28.0')
assets='assets/terra_settlements/blueprints/'
resources=Path('src/main/resources')
index=assets+'index.json'
with zipfile.ZipFile(jar) as old:
    assert not any(n.upper().endswith(('.SF','.RSA','.DSA')) for n in old.namelist())
    for resource in Path('src/main/resources').rglob('*'):
        if not resource.is_file():continue
        rel=resource.relative_to(resources).as_posix()
        if rel=='fabric.mod.json':continue
        if version=='0.28.0' and (rel==index or rel.startswith(assets+'v28_')):
            assert rel==index or rel not in old.namelist()
            entries[rel]=resource.read_bytes()
        else:assert resource.read_bytes()==old.read(rel),resource
    if version=='0.28.0':
        was=json.loads(old.read(index))
        now=json.loads(entries[index])
        assert now[:len(was)]==was and len(was)==724 and len(now)==len(set(now))==1006
        assert {assets+f for f in now[len(was):]}=={n for n in entries if n.startswith(assets+'v28_')}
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
    print('Checked',len(new.namelist()),'entries. Changes:',[n for n in entries if not n.startswith(assets)],'and',sum(n.startswith(assets+'v28_') for n in entries),'new models')
print(hashlib.sha256(out.read_bytes()).hexdigest(),out.name)
