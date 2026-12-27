#!/usr/bin/env python3
"""Isolated real Minecraft witness for the two representative Terra Alpina sites.
User worlds/personal game files are not accessed. Exact old metadata is copied,
then generation ID is updated to 26 in disposable test worlds only."""
from pathlib import Path
import gzip,sys,struct,tarfile,shutil,subprocess,re,threading,queue,json,time,os
root=Path(__file__).resolve().parents[1]
version=json.loads((root/'src/main/resources/fabric.mod.json').read_text())['version']
mod_jar=root/f'build/libs/terra-settlements-{version}-mc26.3-fabric.jar'
deps=Path(os.environ['TERRA_DEPS']).resolve()
run=Path(sys.argv[1]).resolve(); port=int(sys.argv[2]); what=sys.argv[3]
x,z,d=(4248,6664,98) if what=='city' else (-2536,4328,66)
if len(sys.argv)>5:x,z=int(sys.argv[4]),int(sys.argv[5])
run.mkdir(parents=True,exist_ok=False)
with tarfile.open(deps/'urban-baseline-alpina-seed12345-gen22.tar.gz') as t:t.extractall(run,filter='data')
w=run/'smoke-world'
f=w/'data/minecraft/world_gen_settings.dat';b=gzip.decompress(f.read_bytes());mark=b'\x03\x00\x0ageneration'
assert b.count(mark)==1 and struct.unpack_from('>i',b,b.index(mark)+len(mark))[0]==22
b=b.replace(mark+struct.pack('>i',22),mark+struct.pack('>i',26));f.write_bytes(gzip.compress(b))
for f in w.rglob('chunk_tickets.dat'):f.unlink()
mods=run/'mods';mods.mkdir()
for p in (mod_jar,deps/'fabric-api.jar',deps/'terra-alpina-alpha15-v3.jar'):shutil.copyfile(p,mods/p.name)
(run/'eula.txt').write_text('eula=true\n')
(run/'server.properties').write_text(f'level-name=smoke-world\nserver-ip=127.0.0.1\nserver-port={port}\nonline-mode=false\nenable-query=false\nlevel-seed=12345\nlevel-type=terra_alpina\\:alpine\ngenerate-structures=true\nspawn-protection=0\nview-distance=3\nsimulation-distance=3\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
(run/'tmp').mkdir()
argv=[str(deps/'jdk25/bin/java'),'-Xmx2700m','-XX:ActiveProcessorCount=4','-Djava.io.tmpdir='+str(run/'tmp'),'-Dfabric.gameJarPath='+str(deps/'server.jar'),'-cp',str(deps/'fabric-loader.jar')+':'+str(deps/'fabric-libs/*'),'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui']
p=subprocess.Popen(argv,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=1,cwd=run)
reader=queue.Queue(); log=open(run/'smoke.log','w',buffering=1)
def output():
 for l in p.stdout:log.write(l);reader.put(l)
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
 # Exact centers known from independent current terrain planner and prior
 # native witnesses. Force these chunks immediately, avoiding a cold broad
 # /locate scan that can spend minutes exploring unrelated sites.
 if os.getenv('TERRA_USE_LOCATE')=='1':
  send(f'execute positioned {x} 120 {z} run locate structure terra_settlements:{what}')
  m=consume(240,r'nearest .*? is at \[(-?\d+), [^,]+, (-?\d+)\]')
  if not m:raise RuntimeError('Missing locate result')
  xx,zz=map(int,m.groups())
  if abs(xx-x)>16 or abs(zz-z)>16:x,z=xx+8,zz+8
 x0,z0=x-d,z-d;x1,z1=x+d,z+d
 send(f'forceload add {x0} {z0} {x1} {z1}')
 (run/'points.json').write_text(json.dumps([[what,x,z]]))
 consume(float(os.getenv('NATIVE_SETTLE_SECONDS','290')))
 send('save-all flush')
 if not consume(240,'Saved the game'):raise RuntimeError('save not confirmed')
 send('stop');p.wait(timeout=180);print('exit',p.returncode,flush=True)
 if p.returncode!=0:raise RuntimeError('unclean exit')
except BaseException:
 if p.poll() is None:
  try:send('stop');p.wait(timeout=60)
  except Exception:p.terminate()
 raise
finally:log.close()
