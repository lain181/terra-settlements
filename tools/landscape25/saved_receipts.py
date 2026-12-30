#!/usr/bin/env python3
'''Inspect only generated 26.3 FULL chunk data. Pictures are reconstructions, not client captures. Existing worlds are only read.'''
import argparse,sys,os,json,math,collections,functools
from pathlib import Path
here=Path(__file__).resolve().parents[2];tools=here/'tools';sys.path.insert(0,str(tools));from mca_reader import chunk,block
P=argparse.ArgumentParser();P.add_argument('run',type=Path);P.add_argument('--out',type=Path,required=True);P.add_argument('--client',type=Path);P.add_argument('--all-firs',action='store_true');P.add_argument('--anchor',nargs=3,action='append',required=True,metavar=('TYPE','X','Z'));a=P.parse_args();a.out.mkdir(parents=True,exist_ok=True);reg=str(a.run.resolve()/'smoke-world/dimensions/minecraft/overworld/region');names='kitchen physic orchard fir trellis wind_break meadow'.split();views={};allreport=[]
@functools.lru_cache(maxsize=131072)
def get(x,y,z):return block(reg,x,y,z)[0].split(':')[-1]
soft={'air','cave_air','void_air','snow','short_grass','tall_grass','fern','oxeye_daisy','lily_of_the_valley','cornflower','dandelion','poppy','short_dry_grass','leaf_litter','carrots','potatoes'}
def green(n):return n.endswith(('_leaves','_fence')) or n in {'oxeye_daisy','fern','lily_of_the_valley','cornflower','poppy','white_tulip','pink_tulip','blue_orchid','dead_bush','lantern','farmland','carrots','potatoes','oak_slab','composter','dirt_path'}
def camera(p,road,ps):
 cx,y,cz=p['X'],p['Y'],p['Z'];tree=p['Cells'][3] in (2,3);q=min((q for q in ps if q.get('Resident') or q['Role'] in (23,24,27,32,33)),key=lambda q:math.hypot(q['X']-cx,q['Z']-cz),default=None);target=(cx+.5,y+(4 if tree else 1.1),cz+.5)
 candidates=[]
 for x in range(cx-12,cx+13):
  for z in range(cz-12,cz+13):
   dist=math.hypot(x-cx,z-cz)
   if not (6<=dist<=12) or (chunk(reg,x//16,z//16) or {}).get('Status') not in ('full','minecraft:full'):continue
   for gy in range(y+2,y-4,-1):
    n=get(x,gy,z)
    if n not in {'grass_block','dirt','coarse_dirt','snow_block','dirt_path','gravel','cobblestone','stone','podzol','moss_block','packed_mud','stone_bricks','rooted_dirt'} or any(get(x,i,z) not in soft for i in [gy+1,gy+2,gy+3]):continue
    eye=(x+.5,gy+2.62,z+.5);hidden=0
    for k in range(1,16):
     t=k/19;xx,yy,zz=[math.floor(q+(v-q)*t) for q,v in zip(eye,target)];n2=get(xx,yy,zz)
     if n2 not in soft:hidden+=1+.5*(not n2.endswith(('_leaves','_fence')))
    align=0 if q is None else (((cx-x)*(q['X']-cx)+(cz-z)*(q['Z']-cz))/(dist*(1+math.hypot(q['X']-cx,q['Z']-cz))))
    candidates.append((hidden*9+abs(dist-(8.5 if tree else 7.5))-.6*align-1.6*((x,z) in road)+abs(gy-y)*.5,eye,target));break
 if not candidates:return None
 _,eye,target=min(candidates);return eye,target
for typ,sx,sz in a.anchor:
 x,z=int(sx),int(sz);n=chunk(reg,x//16,z//16);ps=n['structures']['starts']['terra_settlements:'+typ]['Children'];plots=[p for p in ps if p['Role']==47];rows=[];collisions=0;road=set();used=set();lots=[]
 for p in ps:
  if p['Role']==47:continue
  if p.get('Cells'):
   for xx,_,zz,_ in zip(*[iter(p['Cells'])]*4):
    used.add((xx,zz));
    if p['Role']==12:road.add((xx,zz))
  else:lots.append(p['BB'])
 for p in plots:
  cells=p['Cells'];kind=names[cells[3]];cx,cy,cz=p['X'],p['Y'],p['Z'];counts=collections.Counter();sig=collections.Counter();unsupported=0
  for xx,yy,zz,_ in zip(*[iter(cells)]*4):
   if (chunk(reg,xx//16,zz//16) or {}).get('Status') not in ('full','minecraft:full'):raise ValueError(('ungenerated',xx,zz))
   if any((xx+dx,zz+dz) in used for dx in [-1,0,1] for dz in [-1,0,1]) or any(b[0]-1<=xx<=b[3]+1 and b[2]-1<=zz<=b[5]+1 for b in lots):collisions+=1
   for h in range(9):
    n=get(xx,yy+h,zz);counts[n]+=1
    if green(n):sig[n]+=1
    if n in {'carrots','potatoes'} and get(xx,yy+h-1,zz)!='farmland':unsupported+=1
  lights=[]
  if kind=='physic':
   def light(xx,yy,zz):
    ch=chunk(reg,xx//16,zz//16);sc=next((v for v in ch.get('sections',[]) if v['Y']==yy//16),{}) if ch else {};raw=sc.get('BlockLight');i=((yy&15)<<8)|((zz&15)<<4)|(xx&15);return None if raw is None else (raw[i//2]>>(4*(i&1)))&15
   for xx,yy,zz,_ in zip(*[iter(cells)]*4):
    if get(xx,yy+2,zz)=='lantern': lights.append({'at':[xx,yy+2,zz],'lamp_block_light':light(xx,yy+2,zz),'one_step':[light(xx+dx,yy+2,zz+dz) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))],'three_steps':[light(xx+3*dx,yy+2,zz+3*dz) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))]})
  trunk=(get(cx,cy+1,cz),get(cx,cy+2,cz));confirmed=({'fir':trunk==('spruce_fence',)*2,'orchard':trunk==('oak_fence',)*2,'kitchen':sig['farmland']>=2 and sig['oak_slab']>0,'physic':sig['lantern']>0 or sum(sig[n] for n in ('lily_of_the_valley','cornflower','white_tulip','oxeye_daisy','dead_bush'))>=2,'trellis':sig['azalea_leaves']>=3,'wind_break':sum(v for n,v in sig.items() if n.endswith('_leaves'))>=3,'meadow':sum(v for n,v in sig.items() if n in ('fern','oxeye_daisy','lily_of_the_valley','cornflower','dead_bush','spruce_leaves'))>=2}[kind]); row={'at':[cx,cy,cz],'kind':kind,'reserved_columns':len(cells)//4,'signature_present':confirmed,'unsupported_crops':unsupported,'saved_block_light':lights,'grass_in_declared_columns':sum(counts[n] for n in ('short_grass','tall_grass','short_dry_grass')),'crop_and_woody_blocks':dict(sig)};rows.append(row)
  label=f'fir_{cx}_{cz}' if kind=='fir' and a.all_firs else kind
  if a.client and confirmed and kind in ('fir','orchard','kitchen','physic','trellis') and (typ,label) not in views:
   shot=camera(p,road,ps)
   if shot:views[typ,label]=shot
 allreport.append(dict(site=[typ,x,z],plots=rows,planned=len(plots),signatures=sum(v['signature_present'] for v in rows),conflicting_reserved_columns=collisions,unsupported_crops=sum(v['unsupported_crops'] for v in rows)));print(typ,len(plots),'marked parcels;',allreport[-1]['signatures'],'visible signatures;',collisions,'conflicts')
(a.out/'saved-gardens.json').write_text(json.dumps({'jar_sha256':json.loads((a.run/'inputs.json').read_text())['sha256'],'method':'Receipts from native FULL chunks. Signatures are proxies, particularly meadow foliage; not client screenshots nor proof of AI routing. Clearance evaluated against all saved lots incl. fixtures + exact road/field cells and their one-block apron.','sites':allreport},indent=2));
if not a.client:sys.exit(0)
os.environ['MC_CLIENT_JAR']=str(a.client.resolve());sys.path.insert(0,str(tools/'architecture_replay'));import texture_preview as V,native_eye_preview as E
from PIL import Image,ImageDraw
labels=[];cams=[];defaults=json.loads((tools/'architecture_replay/vanilla-defaults.json').read_text());
for (typ,kind),(eye,aim) in views.items():
 dx,_,dz=E.norm(E.sub(aim,eye));h=math.hypot(dx,dz);dx/=h;dz/=h;far=24 if typ=='city' else 30;fov=76;s=math.tan(math.radians(fov/2));cells={};statuses=collections.Counter();
 corners=[(eye[0]+dx*far-dz*far*s*k,eye[2]+dz*far+dx*far*s*k) for k in (-1,1)]+[(eye[0],eye[2])];
 for x in range(math.floor(min(X for X,Z in corners))-1,math.ceil(max(X for X,Z in corners))+2):
  for z in range(math.floor(min(Z for X,Z in corners))-1,math.ceil(max(Z for X,Z in corners))+2):
   ox,oz=x+.5-eye[0],z+.5-eye[2];d=ox*dx+oz*dz;side=-ox*dz+oz*dx
   if d<-.5 or d>far or abs(side)>max(0,d)*s+1:continue
   status=(chunk(reg,x//16,z//16) or {}).get('Status');statuses[status]+=1
   if status not in ('full','minecraft:full'):continue
   for y in range(math.floor(eye[1])+23,math.floor(eye[1])-9,-1):
    n,pr=block(reg,x,y,z);n=n.split(':')[-1];
    if n not in {'air','cave_air','void_air'}:cells[x,y,z]=n,defaults.get(n,{})|pr
 im,faces=V.render(cells,eye,aim,W=540,H=330,fov=fov);tag=f'{typ}-{kind}';im.save(a.out/(tag+'.jpg'),quality=90);labels.append((tag,im));cams.append(dict(name=tag,eye=eye,target=aim,generated_column_status=dict(statuses),faces=faces,fov=fov,far=far));print(tag,eye,faces,flush=True)
(a.out/'cameras.json').write_text(json.dumps(cams,indent=2));
if labels:
 out=Image.new('RGB',(1080,356*((len(labels)+1)//2)),(28,36,39));draw=ImageDraw.Draw(out)
 for i,(tag,im) in enumerate(labels):u=i%2*540;v=i//2*356;out.paste(im,(u,v));draw.text((u+10,v+334),tag.replace('-',' / ')+'  |  saved 26.3 voxels, eye 1.62',fill='white')
 out.save(a.out/'garden-review.jpg',quality=90)
