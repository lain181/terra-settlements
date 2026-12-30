#!/usr/bin/env python3
"""Unsynthesised game-save walking views at a real gate/donjon; explicit full-block
footing + 0.6 x 1.8 static vanilla collision check. OFFLINE, not a game screenshot."""
import argparse,sys,os,math,json,gzip,collections,functools
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('save',type=Path);p.add_argument('views',type=Path);p.add_argument('out',type=Path);p.add_argument('--client',required=True);p.add_argument('--shapes',required=True);args=p.parse_args()
root=Path(__file__).resolve().parents[2];os.environ['MC_CLIENT_JAR']=str(Path(args.client).resolve());sys.path.insert(0,str(root/'tools/architecture_replay'));import city_saved as S,texture_preview as V,native_eye_preview as E;from mca_reader import chunk,block
reg=str(args.save/'smoke-world/dimensions/minecraft/overworld/region');A=json.loads((root/'tools/architecture_replay/vanilla-defaults.json').read_text());shapes=json.load(gzip.open(args.shapes))
@functools.lru_cache(maxsize=16384)
def box(b,pr):
 props=shapes['defaults'][b]|dict(pr);return shapes['shapes'][shapes['states'][b][','.join(k+'='+v for k,v in sorted(props.items()))]]
def walkable(x,z,h):
 standing=False
 for y in range(math.floor(h)-2,math.ceil(h+1.8)):
  name,pr=block(reg,x,y,z)
  for a,b,c,d,e,f in box(name.split(':')[-1],tuple(sorted(pr.items()))):
   standing|=abs(e+y-h)<.001 and a<=.5<=d and c<=.5<=f
   if a<.8 and d>.2 and c<.8 and f>.2 and b+y<h+1.799 and e+y>h+.001:return False
 return standing
def visible(eye,aim,far,fov,height):
 dx,_,dz=E.norm(E.sub(aim,eye));d=math.hypot(dx,dz);dx,dz=dx/d,dz/d;rx,rz=-dz,dx;t=math.tan(math.radians(fov/2));cells={};touched=collections.Counter()
 points=[(eye[0],eye[2])]+[(eye[0]+far*(dx+a*t*rx),eye[2]+far*(dz+a*t*rz)) for a in (-1,1)]
 for x in range(math.floor(min(v[0] for v in points))-1,math.ceil(max(v[0] for v in points))+2):
  for z in range(math.floor(min(v[1] for v in points))-1,math.ceil(max(v[1] for v in points))+2):
   u,w=x+.5-eye[0],z+.5-eye[2];dd=u*dx+w*dz
   if dd < -1 or dd>far+1 or abs(u*rx+w*rz)>max(0,dd)*t+1.8:continue
   status=(chunk(reg,x//16,z//16) or {}).get('Status','MISSING');touched[status]+=1
   if status not in ('minecraft:full','full'):continue
   solid=0
   for y in range(math.ceil(eye[1]+height),math.floor(eye[1]-17),-1):
    b,pr=block(reg,x,y,z);name=b.split(':')[-1]
    if name in ('air','void_air','cave_air'):continue
    cells[x,y,z]=name,A.get(name,{})|pr
    solid=1+solid if E.geom(name,pr)==E.FULL and name not in ('water','glass') and not name.endswith(('_leaves','_log')) else 0
    if solid>=5 and y<eye[1]-3:break
 return cells,touched
r=[];args.out.mkdir(parents=True,exist_ok=True)
for s in json.loads(args.views.read_text()):
 x,h,z=s['feet'];aim=s['target'];candidates=sorted(((d*d+w*w+6*(Y-h)**2,x+d,Y,z+w) for d in range(-2,3) for w in range(-2,3) for Y in [h,h+.5,h-.5,h+1,h-1]),key=lambda k:(k[0],k[1],k[3]));q=next(((X,Y,Z) for _,X,Y,Z in candidates if walkable(X,Z,Y)),None)
 if not q:print('no footing',s['name']);continue
 if s.get('strict') and list(q)!=s['feet']:raise ValueError((s,q))
 eye=(q[0]+.5,q[1]+1.62,q[2]+.5);far=s.get('far',43);fov=s.get('fov',77);cells,status=visible(eye,aim,far,fov,s.get('height',42));im,n=V.render(cells,eye,aim,W=s.get('w',760),H=s.get('h',494),fov=fov);im.save(args.out/(s['name']+'.jpg'),quality=92);rec=dict(name=s['name'],feet=q,eye=eye,target=aim,far=far,fov=fov,chunk_columns=dict(status),faces=n);r.append(rec);print(rec,flush=True)
(args.out/'camera-audit.json').write_text(json.dumps(r,indent=2))
