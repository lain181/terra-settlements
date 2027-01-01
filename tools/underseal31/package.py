"""Reproducible delta over the 0.30 release. Run after compiling the planner."""
import zipfile,hashlib,sys,json
from pathlib import Path
from press import DEST
base=Path(sys.argv[1])
assert hashlib.sha256(base.read_bytes()).hexdigest()=='a5ae5723ed33db45c9ec662c121d7ca00aa44f5ad9e3b35700af27be24d6b233'
out=Path('build/31/Terra-Settlements-0.31.0-Fabric-26.3.jar')
out.parent.mkdir(exist_ok=True,parents=True)
res=Path('src/main/resources').resolve()
cls='dev/terrasettlements/Chronicle.class'
patch={cls:Path('build/plains27')/cls,'fabric.mod.json':res/'fabric.mod.json'}
added={f.relative_to(res).as_posix():f for f in sorted(DEST.glob('*.json'))}
with zipfile.ZipFile(base) as old:
    assert len(added)==1512 and not added.keys()&set(old.namelist()) and patch.keys()<=set(old.namelist())
    with zipfile.ZipFile(out,'w') as new:
        for name,path in list((n,patch.get(n)) for n in old.namelist())+list(added.items()):
            new.writestr(zipfile.ZipInfo(name),path.read_bytes() if path else old.read(name),zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as new:
        assert new.testzip() is None and len(set(new.namelist()))==len(new.namelist())==len(old.namelist())+1512
        assert all(old.read(n)==new.read(n) for n in old.namelist() if n not in patch)
        assert all(new.read(n)==p.read_bytes() for n,p in patch.items())
        for f in res.rglob('*'):
            if f.is_file():assert new.read(f.relative_to(res).as_posix())==f.read_bytes(),f
        assert json.loads(new.read('fabric.mod.json'))['version']=='0.31.0'
        print(len(new.namelist()),'entries checked',hashlib.sha256(out.read_bytes()).hexdigest())
