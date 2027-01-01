"""Build a reproducible source archive, with no worlds, compiled files, machine paths or dependencies."""
import argparse, pathlib, stat, zipfile
parser=argparse.ArgumentParser();parser.add_argument('destination',type=pathlib.Path);o=parser.parse_args().destination
base=pathlib.Path(__file__).resolve().parents[2]
files=[base/'README.md',base/'BLUEPRINTS.md']
for root in ('src','tools','docs'):
 files.extend(p for p in (base/root).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.class','.pyc','.jar'))
with zipfile.ZipFile(o,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
 for f in sorted(files):
  arc=f.relative_to(base).as_posix()
  if arc.endswith(('.png','.tsv.gz','.jpg')) and f.stat().st_size>256: ct=zipfile.ZIP_STORED
  else: ct=zipfile.ZIP_DEFLATED
  info=zipfile.ZipInfo(arc,(2027,1,1,0,0,0));info.external_attr=((0o100755 if f.suffix=='.sh' else 0o100644)<<16)
  z.writestr(info,f.read_bytes(),compress_type=ct,compresslevel=8)
with zipfile.ZipFile(o) as z:
 assert not z.testzip();print(f'Source archive: {len(z.namelist())} files, {o.stat().st_size} bytes')
