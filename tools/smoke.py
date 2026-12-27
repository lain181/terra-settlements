#!/usr/bin/env python3
"""Isolated localhost reset-free smoke rig. Pass a new directory per run."""
import json,re,sys,time,threading,queue,subprocess,pathlib,shutil,os
root=pathlib.Path(__file__).resolve().parents[1]
version=json.loads((root/'src/main/resources/fabric.mod.json').read_text())['version']
mod_jar=root/f'build/libs/terra-settlements-{version}-mc26.3-fabric.jar'
deps=pathlib.Path(os.getenv('TERRA_DEPS',str(root.parent/'alpina7-deps'))).resolve()
run=pathlib.Path(sys.argv[1]).resolve(); port=int(sys.argv[2])
alpina=len(sys.argv)>3 and sys.argv[3].startswith('alpina')
clone=os.getenv('TERRA_CLONE_WORLD')
run.mkdir(exist_ok=False,parents=True);mods=run/'mods';mods.mkdir()
shutil.copy2(mod_jar,mods)
shutil.copy2(deps/'fabric-api.jar',mods)
if alpina:
 shutil.copy2(deps/os.getenv('TERRA_ALPINA_JAR','terra-alpina-natural-world-alpha11-mc26.3-fabric.jar'),mods)
if clone:
 # Caller must point at an already stopped, disposable smoke world.
 shutil.copytree(clone,run/'smoke-world',ignore=shutil.ignore_patterns('session.lock'))
(run/'eula.txt').write_text('eula=true\n')
(run/'server.properties').write_text(f'level-name=smoke-world\nserver-ip=127.0.0.1\nserver-port={port}\nonline-mode=false\nenable-query=false\nlevel-seed=12345\nlevel-type='+('terra_alpina\\:alpine' if alpina else 'minecraft\\:normal')+'\ngenerate-structures=true\nspawn-protection=0\nview-distance=3\nsimulation-distance=3\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
(run/'tmp').mkdir()
argv=[str(deps/'jdk25/bin/java'),'-Xmx2304m','-XX:ActiveProcessorCount=4','-Djava.io.tmpdir='+str(run/'tmp'),'-Dfabric.gameJarPath='+str(deps/'server.jar'),'-cp',str(deps/'fabric-loader.jar')+':'+str(deps/'fabric-libs/*'),'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui']
p=subprocess.Popen(argv,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=1,cwd=run)
reader=queue.Queue(); log=open(run/'smoke.log','w',buffering=1)
def output():
 for l in p.stdout:
  log.write(l); reader.put(l)
 reader.put(None)
threading.Thread(target=output,daemon=True).start()
def send(s):
 print('CMD',s,flush=True);p.stdin.write(s+'\n');p.stdin.flush()
def consume(seconds,until=None):
 t=time.monotonic()+seconds
 while time.monotonic()<t:
  try:l=reader.get(timeout=1)
  except queue.Empty:
   if p.poll() is not None:break
   continue
  if l is None:break
  print(l,end='',flush=True)
  if until and (m:=re.search(until,l)):return m
 return None
try:
 if not consume(720,r'Done \([0-9.]+s\)!'):raise RuntimeError('No Done marker')
 points=[]
 # Concrete seed coordinates, picked from actual nearest accepted custom starts.
 for name in ('village','market_town') if not alpina else ('village',):
  where=os.getenv('TERRA_LOCATE_ORIGIN','0 110 0' if not alpina else '1420 120 -330')
  send(f'execute positioned {where} run locate structure terra_settlements:{name}')
  m=consume(240,r'nearest .*? is at \[(-?\d+), [^,]+, (-?\d+)\]')
  if not m:raise RuntimeError('No locate result')
  x,z=map(int,m.groups());points.append([name,x,z])
  d=68 if name=='market_town' else 47
  send(f'forceload add {x-d} {z-d} {x+d} {z+d}')
 (run/'points.json').write_text(json.dumps(points))
 consume(50 if clone else (95 if alpina else 33))
 send('save-all flush')
 if not consume(180,'Saved the game'):raise RuntimeError('save not confirmed')
 send('stop');p.wait(timeout=120);print('exit',p.returncode,flush=True)
 if p.returncode!=0:raise RuntimeError('unclean exit')
except BaseException:
 if p.poll() is None:
  try:send('stop');p.wait(timeout=30)
  except Exception:p.terminate()
 raise
finally:log.close()
