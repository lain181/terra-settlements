"""Verify game resources in the output, independently of planner replay."""
import json,sys,hashlib,zipfile
from pathlib import Path
src=Path('src/main/resources')
bp='assets/terra_settlements/blueprints/'
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    ids=json.loads(z.read(bp+'index.json'))
    assert len(set(ids))==len(ids)==1006
    assert {bp+f for f in ids}=={n for n in z.namelist() if n.startswith(bp) and n.endswith('.json') and n not in (bp+'index.json',bp+'README-Chekmate90.json')}
    for f in src.rglob('*'):
        if f.is_file():assert z.read(f.relative_to(src).as_posix())==f.read_bytes(),f
    known=set();declared=set();used=set()
    for f in ids:
        m=json.loads(z.read(bp+f))
        assert m['id']+'.json'==f
        for b in m['palette']:
            name=b['Name']
            if f.startswith('v28_'):
                assert name in known
                used.update((name,p) for p in (b.get('Properties') or {}))
            else:
                known.add(name)
                declared.update((name,p) for p in (b.get('Properties') or {}))
    assert not used-declared,used-declared
    print(len(ids),'indexed models. All bundled resources match the source tree.')
    print('All new block names and property names occur on matching blocks in the previous catalogue.')
    if len(sys.argv)>2:
        path=Path(sys.argv[2])
        assert hashlib.sha256(path.read_bytes()).hexdigest()=='dcd929549d803d302364b7e8c23bee6e48d442604f84d77bf807bcc7c7b47ab0'
        with zipfile.ZipFile(path) as old:
            assert set(old.namelist())<=set(z.namelist())
            changes={n for n in old.namelist() if z.read(n)!=old.read(n)}
            assert changes=={bp+'index.json','fabric.mod.json','dev/terrasettlements/SettlementPlan$Planner.class'},changes
            assert set(z.namelist())-set(old.namelist())=={bp+f for f in ids if f.startswith('v28_')}
            print('0.27 to 0.28: all previous 724 models untouched. Only planner, catalogue index and manifest changed, plus 282 new files.')
