#!/usr/bin/env python3
"""Check naturally occurring regional settlements in a new disposable Fabric 26.3
world. Candidate coords are untrusted hints, no /place or terrain modification.
Starts and the count and names of regional assets are read from flushed Anvil.
After validating their actual architecture, load the best witness(es) in full.
"""
from pathlib import Path
import argparse,collections,shutil,hashlib,subprocess,threading,queue,re,json,time,sys,os
from mca_reader import chunk
P=argparse.ArgumentParser()
P.add_argument('jar',type=Path);P.add_argument('run',type=Path);P.add_argument('candidates',type=Path)
P.add_argument('--deps',type=Path,required=True);P.add_argument('--seed',type=int,default=12345);P.add_argument('--port',type=int,default=22778);P.add_argument('--samples',type=int,default=4);P.add_argument('--per-region',type=int,default=1);P.add_argument('--preflight-only',action='store_true');P.add_argument('--only',default='all')
P.add_argument('--from-world',type=Path,help='Existing world COPIED to a NEW directory for compatibility test only. No writes in original.')
P.add_argument('--type',default='minecraft:normal');P.add_argument('--also',type=Path,nargs='*',default=[]);P.add_argument('--existing-candidate-world',action='store_true',help='Only reopen the exact same candidate sandbox and identical JAR previously written by this tool (never a player save)')
a=P.parse_args();d=a.deps.resolve();r=a.run.resolve();jar=a.jar.resolve();hid=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
info={'jar':jar.name,'sha256':hid(jar),'seed':a.seed,'type':a.type,'companion_jars':{m.name:hid(m) for m in a.also}}
if not a.existing_candidate_world:
 r.mkdir(parents=True,exist_ok=False);(r/'mods').mkdir();(r/'tmp').mkdir()
 shutil.copy2(jar,r/'mods/terra-settlements.jar');shutil.copy2(d/'fabric-api.jar',r/'mods')
 for m in a.also:shutil.copy2(m,r/'mods')
 if a.from_world:shutil.copytree(a.from_world,r/'smoke-world')
 (r/'inputs.json').write_text(json.dumps(info,indent=2));(r/'eula.txt').write_text('eula=true\n')
 (r/'server.properties').write_text(f'level-name=smoke-world\nserver-ip=127.0.0.1\nserver-port={a.port}\nonline-mode=false\nenable-query=false\nlevel-seed={a.seed}\nlevel-type={a.type}\ngenerate-structures=true\ngamemode=creative\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
else:
 assert json.loads((r/'inputs.json').read_text())==info and hid(r/'mods/terra-settlements.jar')==info['sha256']
candidates=json.loads(a.candidates.read_text()); bands=collections.defaultdict(list)
for c in candidates:
 if a.only!='all' and c['style']!=a.only:continue
 if len(bands[c['style']])<a.samples:bands[c['style']].append(c)
cs=[x for q in bands.values() for x in q];assert cs
argv=[str(d/'jdk25/bin/java'),'-Xmx2100m','-XX:ActiveProcessorCount=4','-Djava.io.tmpdir='+str(r/'tmp'),'-Dfabric.gameJarPath='+str(d/'server.jar'),'-cp',str(d/'fabric-loader.jar')+':'+str(d/'fabric-libs/*'),'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui']
p=subprocess.Popen(argv,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=1,cwd=r)
Q=queue.Queue();log=open(r/('probe.log' if not a.existing_candidate_world else 'expand.log'),'w',buffering=1)
def stream():
 for l in p.stdout:log.write(l);Q.put(l)
 Q.put(None)
threading.Thread(target=stream,daemon=True).start()
def send(s):p.stdin.write(s+'\n');p.stdin.flush()
def wait(pattern,secs):
 end=time.monotonic()+secs
 while time.monotonic()<end:
  try:l=Q.get(timeout=1)
  except queue.Empty:
   if p.poll() is not None:break
   continue
  if l is None:break
  if m:=re.search(pattern,l):return m
 return None
def flush():
 send('save-all flush');assert wait('Saved the game',180),'disk save'
def full(x,z):
 for j in range(120):
  key=f'REGIONAL_READY_{x}_{z}_{j}';send(f'execute if loaded {x} 80 {z} run say {key}')
  if wait(re.escape(key),2.0):return
 raise RuntimeError(f'not full at {x},{z}')
def tickets(x,z,radius=0):
 send(f'forceload add {x-radius} {z-radius} {x+radius} {z+radius}')
 assert wait('Marked .*?chunk|No chunks were marked|already force loaded',60),'ticket refused'
def unticket():
 send('forceload remove all');wait('Removed|Unmarked|force loaded chunks|were marked',3)
def readstart(x,z,what):
 reg=str(r/'smoke-world/dimensions/minecraft/overworld/region');chunk.cache_clear()
 n=chunk(reg,x//16,z//16) or {};ss=n.get('structures',{}).get('starts',{})
 return [(k.split(':')[-1],s.get('Children',[])) for k,s in ss.items() if k.startswith('terra_settlements:') and s.get('id')!='INVALID']
pub={3:'city',2:'market_town',1:'village',0:'hamlet'}
try:
 assert wait(r'Done \([\d.]+s\)!',210),'server start'
 for c in cs:tickets(c['x'],c['z'])
 for c in cs:full(c['x'],c['z'])
 flush();unticket()
 reports=[]
 for c in cs:
  for typ,ps in readstart(c['x'],c['z'],pub.get(c['tier'])):
   kind=c['style'].lower();pf='v19_trek_';pool=[p for p in ps if p.get('BlueprintId','').startswith('v19_trek_')];local=[p for p in pool if kind=='alpine' and p.get('BlueprintId','').startswith(pf)]
   homes=[p for p in ps if p.get('Resident')==1];res=[p for p in local if p.get('Resident')==1]
   ctr=dict(collections.Counter(p['BlueprintId'] for p in local));wrong=dict(collections.Counter(p['BlueprintId'] for p in pool if p not in local))
   sq=next((p for p in ps if p.get('Role')==11),None)
   report={**c,'actual_type':typ,'home_total':len(homes),'local_homes':len(res),'regional_lots':len(local),'distinct':len(ctr),'local_ids':ctr,'wrong_family':wrong,'center':[sq['X'],sq['Y']+1,sq['Z']] if sq else None}
   reports.append(report);print(json.dumps(report),flush=True)
 (r/'candidates-saved.json').write_text(json.dumps(reports,indent=2))
 if not a.preflight_only:
  points=[];wins=[]
  for style in bands:
   opts=[x for x in reports if x['style']==style and x['center'] and (a.from_world or x['local_homes']>=1 and not x['wrong_family'])]
   opts.sort(key=lambda c:(c['distinct'],-(c['actual_type']=='hamlet'),min(12,c['regional_lots']),c['local_homes']/max(1,c['home_total'])),reverse=True)
   for c in opts[:a.per_region]:
    what=c['actual_type'];x,_,z=c['center'];rad=104 if what=='city' else 91 if what=='market_town' else 73
    print('EXPAND',style,what,x,z,rad,flush=True);tickets(x,z,rad)
    for dx,dz in [(0,0),(-rad,-rad),(-rad,rad),(rad,-rad),(rad,rad)]:full(x+dx,z+dz)
    flush();unticket();points.append([what,x,z]);wins.append(c);c['fully_loaded_radius']=rad
    # Native structure /locate is additional confirmation, it must resolve to this same chunk.
    send(f'execute positioned {x} 80 {z} run locate structure terra_settlements:{what}')
    m=wait(r'nearest .*? is at \[(-?\d+), [^,]+, (-?\d+)\]',90)
    c['located_anchor']=list(map(int,m.groups())) if m else None
    dview=r/('witness-'+style.lower()+'-'+str(x)+'-'+str(z));dview.mkdir(exist_ok=True)
    if not (dview/'smoke-world').exists():(dview/'smoke-world').symlink_to('../smoke-world',target_is_directory=True)
    (dview/'points.json').write_text(json.dumps([[what,x,z]]));(dview/'inputs.json').write_text(json.dumps(info))
    (r/'witnesses.json').write_text(json.dumps(wins,indent=2));(r/'points.json').write_text(json.dumps(points))
  if wins:
   c=wins[0];x,y,z=c['center'];send(f'setworldspawn {x} {y} {z}');send('gamerule minecraft:respawn_radius 0');send('time set noon');flush()
 send('stop');p.wait(timeout=120);assert p.returncode==0
finally:
 if p.poll() is None:
  try:send('stop');p.wait(timeout=60)
  except (OSError,subprocess.TimeoutExpired):p.terminate()
 log.close()
