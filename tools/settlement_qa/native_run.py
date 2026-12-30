#!/usr/bin/env python3
'''Run only exact native Fabric 26.3 on a NEW save; input anchors are untrusted hints, check actual Anvil. No /place, noise edits or player save.''' 
import argparse,collections,resource,subprocess,threading,queue,re,json,time,sys,os,shutil,hashlib,math
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('--deps',type=Path,required=True);P.add_argument('--src',type=Path,required=True);P.add_argument('--jar',type=Path,required=True);P.add_argument('--run',type=Path,required=True);P.add_argument('--seed',type=int,required=True);P.add_argument('--port',type=int,required=True);P.add_argument('--center',nargs=2,type=int,action='append',required=True);P.add_argument('--type',default='minecraft:normal');P.add_argument('--mode',choices=['any','capital','anchor'],default='capital');P.add_argument('--reverse',action='store_true');P.add_argument('--companion',type=Path,action='append',default=[]);P.add_argument('--qa-mod',type=Path);P.add_argument('--halo',type=int,default=0); P.add_argument('--startup-timeout',type=int,default=210);P.add_argument('--chunk-timeout',type=int,default=180);P.add_argument('--existing-copy',type=Path);a=P.parse_args();d=a.deps.resolve();r=a.run.resolve();jar=a.jar.resolve();sys.path.insert(0,str(a.src.resolve()/'tools'));from mca_reader import chunk
r.mkdir(parents=True,exist_ok=False);(r/'mods').mkdir();(r/'tmp').mkdir();shutil.copy2(jar,r/'mods/terra-settlements.jar');shutil.copy2(d/'fabric-api.jar',r/'mods');
for m in a.companion+([a.qa_mod] if a.qa_mod else []):shutil.copy2(m,r/'mods')
if a.existing_copy:shutil.copytree(a.existing_copy,r/'smoke-world')
sha=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest();info={'jar':jar.name,'sha256':sha(jar),'seed':a.seed,'type':a.type,'companion_jars':{m.name:sha(m) for m in a.companion},'qa_mod':sha(a.qa_mod) if a.qa_mod else None,'reverse':a.reverse,'prior_world_copy':a.existing_copy is not None};(r/'inputs.json').write_text(json.dumps(info,indent=2));(r/'eula.txt').write_text('eula=true\n');(r/'server.properties').write_text(f'level-name=smoke-world\nserver-ip=127.0.0.1\nserver-port={a.port}\nonline-mode=false\nenable-query=false\nlevel-seed={a.seed}\nlevel-type={a.type}\ngenerate-structures=true\ngamemode=creative\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\nmax-tick-time=-1\npause-when-empty-seconds=-1\n');
args=[str(d/'jdk25/bin/java'),'-Xms256m','-Xmx2500m','-XX:ActiveProcessorCount=4','-Djava.io.tmpdir='+str(r/'tmp'),'-Dfabric.gameJarPath='+str(d/'server.jar'),'-cp',str(d/'fabric-loader.jar')+':'+str(d/'fabric-libs/*'),'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui'];start=time.monotonic();p=subprocess.Popen(args,cwd=r,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);log=open(r/'probe.log','w',buffering=1);Q=queue.Queue();peak=0;elapsed=lambda:round(time.monotonic()-start,3);reg=str(r/'smoke-world/dimensions/minecraft/overworld/region');result={**info,'env':{'Processors':4,'JVM_max_heap_MiB':2500,'render':'headless','jvm':str(d/'jdk25'),'cpu':next((k.split(':')[-1].strip() for k in Path('/proc/cpuinfo').read_text().splitlines() if k.startswith('model name')),'unknown')},'samples':[]};
def stream():
 for l in p.stdout:log.write(l);Q.put(l)
 Q.put(None)
threading.Thread(target=stream,daemon=True).start()
def mem():
 global peak
 try: txt=Path(f'/proc/{p.pid}/status').read_text();peak=max(peak,int(re.search(r'VmHWM:\s*(\d+)',txt)[1]))
 except:pass
def save_report():result['wall_seconds']=elapsed();result['max_rss_KiB']=peak;(r/'evidence.json').write_text(json.dumps(result,indent=2));
def cmd(s):p.stdin.write(s+'\n');p.stdin.flush()
def wait(regex,timeout):
 until=time.monotonic()+timeout
 while time.monotonic()<until:
  mem()
  try:l=Q.get(timeout=1)
  except queue.Empty:
   if p.poll() is not None:break
   continue
  if l is None:break
  m=re.search(regex,l)
  if m:return m
 return None
def flush():cmd('save-all flush');assert wait(r'Saved the game',max(200,a.chunk_timeout)),'flush';chunk.cache_clear()
def tickets(x,z,xx,zz):cmd(f'forceload add {x} {z} {xx} {zz}');assert wait(r'Marked .*?chunk|No chunks were marked|already force loaded',max(300,a.chunk_timeout)),'ticket'
def full(x,z):
 for i in range((a.chunk_timeout+1)//2):
  k=f'QA_READY_{i}_{x}_{z}';cmd(f'execute if loaded {x} 80 {z} run say {k}');
  if wait(re.escape(k),2):return
 raise TimeoutError((x,z))
def free():cmd('forceload remove all');wait('Unmarked|Removed|No chunks were marked|No force loaded',7)
def disk():return sum(x.stat().st_size for x in (r/'smoke-world').rglob('*') if x.is_file())
try:
 assert wait(r'Done \([\d.]+s\)!',a.startup_timeout),'startup';result['startup_seconds']=elapsed();total_before=disk();points=[]
 for (x,z) in a.center:
  site={'x':x,'z':z,'begin':elapsed()};result['samples'].append(site);tickets(x,z,x,z);full(x,z);flush();n=chunk(reg,x//16,z//16) or {};ss=n.get('structures',{}).get('starts',{});valid=[(k,v) for k,v in ss.items() if k.startswith('terra_settlements:') and v.get('id')!='INVALID'];site['anchor_status']=n.get('Status');site['start_read_s']=elapsed();site['structures']=[k for k,_ in valid];
  if valid:
   typ,b=valid[0];ps=b.get('Children',[]);ids=[v.get('BlueprintId','') for v in ps];bb=[v['BB'] for v in ps];site.update(type=typ,homes=sum(v.get('Resident')==1 for v in ps),pieces=len(ps),landmarks=dict(collections.Counter(v for v in ids if v.startswith('v07_24_'))),piece_bounds=[min(q[i] for q in bb) if i<3 else max(q[i] for q in bb) for i in range(6)])
   if a.mode!='anchor' and (a.mode=='any' or site['landmarks']):
    xx,_,zz,X,_,Z=site['piece_bounds']; bound=(xx//16-a.halo,zz//16-a.halo,X//16+a.halo,Z//16+a.halo);u,v,U,V=bound; qs=[(i,j,min(U,i+7),min(V,j+7)) for j in range(v,V+1,8) for i in range(u,U+1,8)];
    if a.reverse:qs.reverse()
    for i,j,I,J in qs:
     tickets(16*i,16*j,16*I,16*J);
     for l,m in ((i,j),(i,J),(I,j),(I,J)):full(16*l+8,16*m+8)
    flush();status=collections.Counter();be=0
    for i in range(u,U+1):
     for j in range(v,V+1):
      o=(chunk(reg,i,j) or {});status[o.get('Status','MISSING')]+=1;be+=len(o.get('block_entities',[]));
    site.update(full_bounds=bound,chunk_counts=dict(status),block_entities=be,cover_seconds=elapsed()-site['start_read_s']);points.append([typ.split(':')[-1],x,z]);
    cmd(f'execute positioned {x} 80 {z} run locate structure {typ}');m=wait(r'nearest .*? is at \[(-?\d+), [^,]+, (-?\d+)\]',90);site['located']=list(map(int,m.groups())) if m else None
  site['end']=elapsed();print('NATIVE_RESULT',json.dumps(site),flush=True);save_report();free()
 (r/'points.json').write_text(json.dumps(points));cmd('stop');p.wait(timeout=210);result['exitcode']=p.returncode;result['world_bytes']=disk();result['initial_saved_bytes']=total_before;save_report();assert p.returncode==0
finally:
 if p.poll() is None:
  try:cmd('stop');p.wait(timeout=80)
  except Exception:p.terminate()
 save_report();log.close()
