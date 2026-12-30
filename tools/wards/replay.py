"""Run the packaged planner and its package siblings under the isolated survey harness.
The game itself still requires Java 25. Only temporary harness copies of nested
records compiled with JDK 25 have their class version adjusted for our JDK 21 VM.
"""
import os,sys,zipfile,subprocess as sp,shutil
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
out=Path('build/replay')
if out.exists():shutil.rmtree(out)
with zipfile.ZipFile(sys.argv[1]) as z:
 for n in z.namelist():
  if not n.startswith(('dev/terrasettlements/SettlementPlan$','dev/terrasettlements/BlueprintCatalog')) or not n.endswith('.class'):continue
  raw=z.read(n)
  if n.endswith('/BlueprintCatalog.class'):
   assert raw==(Path('build/catalogue')/n).read_bytes()
  elif n.endswith('$Planner.class'):
   assert raw==(Path('build/wardtest')/n).read_bytes()
  elif int.from_bytes(raw[6:8],'big')>65:
   raw=raw[:6]+bytes([0,65])+raw[8:]
  f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
sp.run(['java','-Xverify:all','-Xmx2000m','-cp','build/replay:build/wardtest:build/catalogue:' + sys.argv[1],'dev.terrasettlements.CapitalSurvey' if '_' in sys.argv[2] else 'dev.terrasettlements.Survey',*sys.argv[2:]],check=True)
