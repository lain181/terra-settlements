#!/usr/bin/env python3
"""Exercise the actual jar in a disposable official server, never in the player's save.
Flat witness intentionally isolates architectural differences, not natural grading.
"""
from pathlib import Path
import argparse, os, json, shutil, threading, queue, subprocess, re, time, hashlib
P=argparse.ArgumentParser()
P.add_argument('jar',type=Path);P.add_argument('run',type=Path)
P.add_argument('--deps',type=Path,required=True);P.add_argument('--port',type=int,default=25639)
P.add_argument('--terrain',choices=['flat','normal'],default='flat');P.add_argument('--only',choices=['city','village','both'],default='both');P.add_argument('--near',type=int,nargs=2,metavar=('X','Z'));
P.add_argument('--wait',type=int,default=12);P.add_argument('--seed',type=int,default=12345)
A=P.parse_args();d=A.deps.resolve();r=A.run.resolve();jar=A.jar.resolve()
r.mkdir(parents=True,exist_ok=False); mods=r/'mods';mods.mkdir();shutil.copy2(jar,mods/'terra-settlements.jar');shutil.copy2(d/'fabric-api.jar',mods);(r/'tmp').mkdir()
flat={'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:stone','height':140},{'block':'minecraft:dirt','height':3},{'block':'minecraft:grass_block','height':1}],'structure_overrides':'minecraft:villages','lakes':False,'features':False}
(r/'eula.txt').write_text('eula=true\n');(r/'server.properties').write_text(f'level-name=smoke-world\nserver-ip=127.0.0.1\nserver-port={A.port}\nonline-mode=false\nenable-query=false\nlevel-seed={A.seed}\nlevel-type=minecraft:{A.terrain}\ngenerator-settings={json.dumps(flat if A.terrain=="flat" else {},separators=(",",":"))}\ngenerate-structures=true\ngamemode=creative\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
argv=[str(d/'jdk25/bin/java'),'-Xmx1750m','-XX:ActiveProcessorCount=3','-Djava.io.tmpdir='+str(r/'tmp'),'-Dfabric.gameJarPath='+str(d/'server.jar'),'-cp',str(d/'fabric-loader.jar')+':'+str(d/'fabric-libs/*'),'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui']
(r/'inputs.json').write_text(json.dumps({'jar':jar.name,'sha256':hashlib.sha256(jar.read_bytes()).hexdigest(),'flat':flat if A.terrain=='flat' else None,'seed':A.seed}))
p=subprocess.Popen(argv,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=1,cwd=r)
Q=queue.Queue(); log=open(r/'smoke.log','w',buffering=1)
def stream():
 for l in p.stdout: log.write(l);Q.put(l)
 Q.put(None)
threading.Thread(target=stream,daemon=True).start()
def send(s): print('CMD',s,flush=True);p.stdin.write(s+'\n');p.stdin.flush()
def consume(seconds,until=None):
 t=time.monotonic()+seconds
 while time.monotonic()<t:
  try:l=Q.get(timeout=1)
  except queue.Empty:
   if p.poll() is not None:break
   continue
  if l is None:break
  print(l,end='',flush=True)
  if until and (m:=re.search(until,l)):return m
 return None
try:
 if not consume(210,r'Done \([0-9.]+s\)!'):raise RuntimeError('No Done marker')
 # Native locate, native generation. No /place or other edits after generation.
 pts=[]
 for what,ox,oz,rad in [('city',4248,6664,101),('village',0,0,66)]:
  if A.only not in ('both',what):continue
  if A.near:ox,oz=A.near
  send(f'execute positioned {ox} 80 {oz} run locate structure terra_settlements:{what}')
  m=consume(240,r'nearest .*? is at \[(-?\d+), [^,]+, (-?\d+)\]')
  if not m:raise RuntimeError('locate not confirmed: '+what)
  x,z=map(int,m.groups());pts.append([what,x,z]);(r/'points.json').write_text(json.dumps(pts))
  send(f'forceload add {x-rad} {z-rad} {x+rad} {z+rad}')
  if not consume(200,r'Marked .*? chunks|No chunks were marked|Marked chunk'):raise RuntimeError('forceload unconfirmed')
  # Require four elementary corner-chunk checks before reading any disk data.
  for xx,zz in ((x-rad,z-rad),(x+rad,z-rad),(x-rad,z+rad),(x+rad,z+rad)):
   ready=False
   for attempt in range(90):
    s=f'QA_READY_{xx}_{zz}_{attempt}'
    send(f'execute if loaded {xx} 80 {zz} run say {s}')
    if consume(2,re.escape(s)):ready=True;break
   if not ready:raise RuntimeError('corner not full')
  consume(A.wait);send('save-all flush')
  if not consume(120,'Saved the game'):raise RuntimeError('save unconfirmed')
  send('forceload remove all');consume(1)
 if A.terrain=='flat' and A.seed==12345 and pts and pts[0][1:] == [4240,6656]:
  # The seeded civic square is a genuine generated surface, no build edits.
  send('setworldspawn 4248 81 6664');consume(1)
  send('gamerule minecraft:respawn_radius 0');consume(1)
  send('time set noon');consume(1)
  send('save-all flush')
  if not consume(120,'Saved the game'):raise RuntimeError('final save unconfirmed')
 send('stop');p.wait(timeout=120);print('exit',p.returncode,flush=True)
 if p.returncode!=0:raise RuntimeError('nonzero exit')
finally:
 if p.poll() is None:
  try:send('stop');p.wait(timeout=30)
  except (OSError,subprocess.TimeoutExpired):p.terminate()
 log.close()
