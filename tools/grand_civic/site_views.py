"""Interior/site views from actual 26.3 FULL Anvil chunks. No filling terrain or composing blueprints.
Inputs: new saved world, region coordinates/FOV. The camera must stand on a recorded solid block
and have clear eye/head space; no automatic deletion/teleport through walls to improve a frame.
Use independent collision report for whether a visitor can enter the building."""
import sys,json,math,os,collections,time
from pathlib import Path
from geometry import ROOT
tool=ROOT/'tools';sys.path[:0]=[str(tool/'architecture_replay'),str(tool)]
import texture_preview as R, native_eye_preview as E
from mca_reader import chunk,block
from PIL import Image,ImageDraw,ImageFont
run,spec,output=map(Path,sys.argv[1:]);region=str(run.resolve()/'smoke-world/dimensions/minecraft/overworld/region');dest=output;dest.mkdir(parents=True,exist_ok=True)
defaults=json.loads((tool/'architecture_replay/vanilla-defaults.json').read_text())
def state(x,y,z):
 n,p=block(region,x,y,z);n=n.split(':')[-1];return n,defaults.get(n,{})|p
air={'air','cave_air','void_air'}
def clear(x,y,z):
 n,p=state(x,y,z); return n in air or n in {'light','wall_torch','torch'}
def stand(x,z,fl):
 for s in [0,-1,1,-2,2,-3,3]:
  y=fl+s;n,p=state(x,y,z)
  if n not in air and E.geom(n,p)==E.FULL and all(clear(x,y+j,z) for j in (1,2)):return y,n
def camera(x,z,level):
 for man in range(5):
  for dx in range(-man,man+1):
   for dz in range(-man,man+1):
    if abs(dx)+abs(dz)!=man:continue
    q=stand(x+dx,z+dz,level)
    if q is not None:return (x+dx+.5,q[0]+2.62,z+dz+.5),q[1]
 raise RuntimeError(f'unwalkable exact camera area {(x,level,z)}')
paths=json.loads(spec.read_text());evidence=[]
for sh in paths:
 req=sh['stand'];eye,ground=camera(*req);aim=sh['target'];far,fov,height=sh['far'],sh['fov'],sh['height']
 fx,fy,fz=E.norm(E.sub(aim,eye));h=math.hypot(fx,fz);fx,fz=fx/h,fz/h;r=(-fz,fx);v=math.tan(math.radians(fov/2));ymin=math.floor(eye[1])-4;ymax=math.floor(eye[1])+height;cs=[(eye[0]+fx*far+a*r[0]*far*v,eye[2]+fz*far+a*r[1]*far*v) for a in (-1,1)]+[(eye[0],eye[2])];cells={};touched=collections.Counter()
 for x in range(math.floor(min(p[0] for p in cs))-1,math.ceil(max(p[0] for p in cs))+2):
  for z in range(math.floor(min(p[1] for p in cs))-1,math.ceil(max(p[1] for p in cs))+2):
   xx,zz=x+.5-eye[0],z+.5-eye[2];dd=xx*fx+zz*fz;pp=xx*r[0]+zz*r[1]
   if dd < -1 or dd>far+1 or abs(pp)>max(0,dd)*v+2:continue
   st=(chunk(region,x//16,z//16) or {}).get('Status','MISSING');touched[st]+=1
   if st not in ('minecraft:full','full'):raise ValueError((x,z,st))
   for y in range(ymin,ymax+1):
    n,p=state(x,y,z)
    if n not in air and n!='light':cells[x,y,z]=n,p
 im,faces=R.render(cells,eye,aim,W=810,H=526,fov=fov);im.save(dest/(sh['name']+'.jpg'),quality=92)
 evidence.append(dict(name=sh['name'],requested_stand_xzy=req,eye=eye,support=ground,target=aim,fov=fov,far=far,height=height,sampled_columns=touched,solid_cells=len(cells),drawn_faces=faces));print(evidence[-1],flush=True);(dest/'sited-camera-audit.json').write_text(json.dumps(evidence,indent=2)+'\n')
