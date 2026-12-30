"""Create the Fabric 26.3 overlay. Compare JVM references against the known 0.23 planner."""
from pathlib import Path
import hashlib,subprocess as sp,sys,zipfile,re,json,os
root=Path(__file__).resolve().parents[2];os.chdir(root)
base,out=map(Path,sys.argv[1:])
assert hashlib.sha256(base.read_bytes()).hexdigest()=='d2ca79a31a857582f0c3c23b2c6e182995f98a64e2ab62ae36c40ee67a8d2c5f'
prefix='dev/terrasettlements/SettlementPlan$Planner'
compiled=Path('build/wardtest')
assets=Path('src/main/resources/assets/terra_settlements/blueprints')
def refs(cp,prefix=prefix):
 t=sp.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-v','-p','-classpath',str(cp),prefix.replace('/','.')],text=True)
 return set(r.split('// ')[-1] for r in t.splitlines() if re.search('= (Fieldref|Methodref|InterfaceMethodref)',r) and '// ' in r and ('dev/terrasettlements/' in r.split('// ')[-1] or 'net/minecraft/' in r.split('// ')[-1] or 'com/google/gson/' in r.split('// ')[-1]) and prefix+'.' not in r.split('// ')[-1])
diff=refs(compiled)-refs(base)
pal=sp.check_output(["java","-m","jdk.jdeps/com.sun.tools.javap.Main","-p","-classpath",str(base),"dev.terrasettlements.Palette"],text=True)
diff-={"dev/terrasettlements/Palette."+name+":Ldev/terrasettlements/Palette;" for name in re.findall(r"Palette ([A-Z]+);",pal)}
print('Extra reference signatures:',diff);assert not diff
catalogue='dev/terrasettlements/BlueprintCatalog'
cc=Path('build/catalogue')
added=refs(cc,catalogue)-refs(base,catalogue)
print('Catalogue access additions:',added)
# Extra accesses may use package members already declared on Blueprint.
verified=refs(compiled,catalogue)
assert not (added-verified)
assert not any(('net/minecraft/' in m or 'com/google/' in m) for m in added)
sp.run(['java','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','tools/wards/overlay/MethodOverlay.java',base],check=True)
over=Path('build/overlay24')
for name in ['SettlementPiece','SettlementPiece$Builder','BlueprintCatalog$Blueprint']:
 code='dev/terrasettlements/'+name
 new=refs(over,code)-refs(base,code)
 print('Reference check',name,new)
 assert not new,new
with zipfile.ZipFile(base) as z:
 patch={prefix+'.class':(compiled/(prefix+'.class')).read_bytes()}
 patch[catalogue+'.class']=(cc/(catalogue+'.class')).read_bytes()
 for name in ['SettlementPiece','SettlementPiece$Builder','BlueprintCatalog$Blueprint']:
  code='dev/terrasettlements/'+name+'.class'
  patch[code]=(over/code).read_bytes()
  assert patch[code][:8]==z.read(code)[:8]
 for f in [assets/'index.json',*assets.glob('v07_24_*.json'),Path('src/main/resources/fabric.mod.json')]:
  patch[f.relative_to('src/main/resources').as_posix()]=f.read_bytes()
 assert len(patch)==11
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as dst:
  for n in z.namelist():
   if n not in patch:dst.writestr(n,z.read(n))
  for n,b in patch.items():dst.writestr(n,b)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 assert json.loads(z.read('fabric.mod.json'))['version']=='0.24.0'
 for n in json.loads(z.read('assets/terra_settlements/blueprints/index.json')):assert 'assets/terra_settlements/blueprints/'+n in z.namelist()
