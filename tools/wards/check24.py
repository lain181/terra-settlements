"""Match the packaged methods with their source-built counterparts and verify assets."""
from pathlib import Path
import subprocess,sys,zipfile,json,re,hashlib
before,after=sys.argv[1:]
def code(cp,owner,name):
 out=subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-p','-c','-classpath',cp,'dev.terrasettlements.'+owner],text=True)
 methods=[b for b in out.split('\n\n') if ' '+name+'(' in b.split('\n')[0]]
 assert len(methods)==1,(owner,name,len(methods))
 lines=re.findall(r'^\s*(\d+):\s+(\S+)(.*)$',methods[0],flags=re.M)
 assert lines
 address={k:str(i) for i,(k,_,_) in enumerate(lines)}
 result=[]
 for _,op,rest in lines:
  op=op.replace('ldc_w','ldc');rest=rest.strip()
  if '//' in rest:rest=rest.split('//')[-1].strip()
  if op.startswith(('if','goto')):rest=address[rest]
  if op=='invokedynamic':rest=re.sub(r'#\d+:',':',rest)
  result.append((op,rest))
 return result
with zipfile.ZipFile(before) as base,zipfile.ZipFile(after) as jar:
 assert jar.testzip() is None and len(set(jar.namelist()))==len(jar.namelist())
 assets='assets/terra_settlements/blueprints/'
 names=json.loads(jar.read(assets+'index.json'))
 assert len(names)==len(set(names))
 for f in names:
  path=assets+f
  assert jar.read(path)==(Path('src/main/resources')/path).read_bytes(),path
  if path in base.namelist():assert base.read(path)==jar.read(path)
  else:assert f.startswith('v07_24_')
 for f in base.namelist():
  if f.endswith('/BlueprintCatalog.class'):
   assert jar.read(f)==(Path('build/catalogue')/f).read_bytes()
   def disassembly(j):
    return subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-c','-p','-classpath',j,'dev.terrasettlements.BlueprintCatalog'])
   assert disassembly(before)==disassembly(after)
   continue
  if f.endswith('.class') and not f.endswith(('SettlementPlan$Planner.class','SettlementPiece.class','SettlementPiece$Builder.class','BlueprintCatalog$Blueprint.class')):
   assert base.read(f)==jar.read(f),f
 print(len(names),'catalogue entries, legacy resources match')
for owner,method in [('BlueprintCatalog$Blueprint','validate'),('SettlementPiece','makeBuilding')]:
 a=code('build/wardtest',owner,method);b=code(after,owner,method)
 assert a==b,(owner,len(a),len(b),[(x,y) for x,y in zip(a,b) if x!=y][:3])
 print(method,len(a),'instructions match')
a,b=[code(f,'SettlementPiece$Builder','blueprintUrban') for f in (before,after)]
assert len(a)==len(b)
assert [(x,y) for x,y in zip(a,b) if x!=y]==[(('bipush','50'),('bipush','84'))]
print('Clearance 84, all other placement instructions match.')
print(hashlib.sha256(Path(after).read_bytes()).hexdigest())
