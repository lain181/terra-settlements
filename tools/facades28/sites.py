"""Check placement equality and model collisions in the packaged planner replay."""
import hashlib
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plains27'))
from check import read,audit

if not __debug__:raise SystemExit('Validation requires Python assertions')
root,base=map(Path,sys.argv[1:3])
before={f:digest for digest,f in (s.split() for s in Path(__file__).with_name('baseline-027.sha256').read_text().splitlines())}
cases=sorted(f for f in before if f.endswith('.tsv'))
assert len(cases)==13 and len(list(root.glob('*.tsv')))==17
total=replaced=0
for name,expected in before.items():
    current=root/name
    normal=current.read_bytes()
    if name.endswith('.tsv'):
        normal=normal.replace(b'v28_',b'v22_')
    assert hashlib.sha256(normal).hexdigest()==expected,name
    if base.is_dir():assert (base/name).read_bytes()==normal,name
for name in cases:
    current=root/name
    # If only the patch is available, the checksums above still guarantee the
    # original ground, layout, uses and footprints, except for the ID prefix.
    assert audit(current,base/name if base.is_dir() else current),name
    n=sum(1 for b in read(current) if b[8].startswith(('v22_','v28_')))
    new=sum(1 for b in read(current) if b[8].startswith('v28_'))
    print('  refitted',new,'of',n)
    total+=n;replaced+=new
    if name.startswith('native'):
        assert sum(b[7] for b in read(current))==149
        assert sum(b[0]==12 for b in read(current))==6508
        assert n==new==126
assert total==replaced==1428
print('All 13 layouts match the 0.27 baseline,',replaced,'of',total,'street models refitted')
families=Counter()
for f in sorted(root.glob('*.tsv')):
    for b in read(f):
        if b[8].startswith('v28_'):families[b[8].replace('_row_','_').split('_')[1]]+=1
    if f.name not in cases:
        # Force all lots on these new sites through the new-house soil check.
        import os
        assert audit(f,Path(os.devnull)),f
print('Regional placements',dict(families))
assert set(families)=={'guild','pine','quay','crest','sun','lagoon'}
