"""Rebuild/verify the gameplay provenance from authoring metadata. Use --write to regenerate."""
import argparse,json
from pathlib import Path
r=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
old=r/'tools/kenoma37/fixed.tsv'
entries={}
for l in old.read_text().splitlines():
 if l and not l.startswith('#'):
  k,g,s=l.split('\t');assert k not in entries;entries[k]=(int(g),s)
new=json.loads((r/'docs/0.37/kenoma-new-manuscripts.json').read_text())
for d in new:
 k=d['id'];assert k not in entries;entries[k]=(int(d['tier']),'|'.join(d['sites']))
want='# id\tgrade\teligible semantic sites; see tools/kenoma37/README.md\n'+''.join(f'{k}\t{g}\t{s}\n' for k,(g,s) in sorted(entries.items()))
p=r/'src/main/resources/assets/terra_settlements/kenoma-provenance-37.tsv'
if args.write:p.write_text(want)
assert p.read_text()==want;print(f'CATALOG_OK {len(entries)} documented identities')
