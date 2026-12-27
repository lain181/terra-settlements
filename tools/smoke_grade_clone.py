#!/usr/bin/env python3
"""Run exact candidate on an isolated copy of a clean Alpha11 seed12345 world.
Known native placement; no /place or modifications to the original world."""
import argparse,pathlib,re,subprocess,threading,queue,time,json,shutil,hashlib
p=argparse.ArgumentParser();p.add_argument('jar',type=pathlib.Path);p.add_argument('run',type=pathlib.Path);p.add_argument('source',type=pathlib.Path);p.add_argument('--alpina-jar',type=pathlib.Path,required=True);p.add_argument('--port',type=int,default=25594);p.add_argument('--x',type=int,default=1592);p.add_argument('--z',type=int,default=3480);p.add_argument('--role',default='city');p.add_argument('--wait',type=int,default=85);p.add_argument('--radius',type=int,default=100);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[2];deps=root/'alpina7-deps';run=a.run.resolve();source=a.source.resolve()
def digest(path):
 return {str(f.relative_to(path)):hashlib.sha256(f.read_bytes()).hexdigest() for f in path.rglob('*') if f.is_file() and f.name!='session.lock'}
before=digest(source)
run.mkdir(exist_ok=False,parents=True);mods=run/'mods';mods.mkdir()
shutil.copy2(a.jar.resolve(),mods);shutil.copy2(deps/'fabric-api.jar',mods);shutil.copy2(a.alpina_jar.resolve(),mods)
shutil.copytree(source,run/'smoke-world',ignore=shutil.ignore_patterns('session.lock'))
(run/'points.json').write_text(json.dumps([[a.role,a.x,a.z]]))
(run/'eula.txt').write_text('eula=true\n');(run/'server.properties').write_text(f'level-name=smoke-world\nserver-ip=127.0.0.1\nserver-port={a.port}\nonline-mode=false\nenable-query=false\nlevel-seed=12345\nlevel-type=terra_alpina\\:alpine\ngenerate-structures=true\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\nmax-tick-time=-1\npause-when-empty-seconds=-1\n');(run/'tmp').mkdir()
argv=[str(deps/'jdk25/bin/java'),'-Xmx2304m','-XX:ActiveProcessorCount=4','-Djava.io.tmpdir='+str(run/'tmp'),'-Dfabric.gameJarPath='+str(deps/'server.jar'),'-cp',str(deps/'fabric-loader.jar')+':'+str(deps/'fabric-libs/*'),'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui']
proc=subprocess.Popen(argv,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=1,cwd=run)
reader=queue.Queue(); log=open(run/'smoke.log','w',buffering=1)
def output():
 for l in proc.stdout: log.write(l); reader.put(l)
 reader.put(None)
threading.Thread(target=output,daemon=True).start()
def send(s):print('CMD',s,flush=True);proc.stdin.write(s+'\n');proc.stdin.flush()
def consume(seconds,until=None):
 t=time.monotonic()+seconds
 while time.monotonic()<t:
  try:l=reader.get(timeout=1)
  except queue.Empty:
   if proc.poll() is not None:break
   continue
  if l is None:break
  print(l,end='',flush=True)
  if until and (m:=re.search(until,l)):return m
 return None
try:
 if not consume(240,r'Done \([0-9.]+s\)!'):raise RuntimeError('No Done marker')
 x,z=a.x,a.z;d=a.radius
 send(f'forceload add {x-d} {z-d} {x+d} {z+d}')
 if not consume(480,r'Marked .*? chunks|No chunks were marked|Marked chunk'):raise RuntimeError('forceload unconfirmed')
 consume(a.wait)
 send('save-all flush')
 if not consume(240,'Saved the game'):raise RuntimeError('save not confirmed')
 send(f'execute positioned {x} 100 {z} run locate structure terra_settlements:{a.role}')
 loc=consume(240,r'nearest .*? is at \[(-?\d+), [^,]+, (-?\d+)\]')
 if not loc:raise RuntimeError('locate not confirmed')
 px,pz=map(int,loc.groups());print('LOCATED',px,pz,flush=True)
 if abs(px-x)>16 or abs(pz-z)>16:raise RuntimeError('locating different city, not native target')
 send('forceload remove all');consume(4)
 send('stop');proc.wait(timeout=120);print('exit',proc.returncode,flush=True)
 if proc.returncode!=0:raise RuntimeError('unclean exit')
except BaseException:
 if proc.poll() is None:
  try:send('stop');proc.wait(timeout=45)
  except Exception:proc.terminate()
 raise
finally:
 log.close();unchanged=before==digest(source);print('source_unchanged',unchanged,flush=True);assert unchanged
