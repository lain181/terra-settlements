#!/usr/bin/env python3
'''Perspective from real saved blocks + official 26.3 models/textures, no model files added to the world. Eye anchors snap only to a saved walkable main road; report actual offset/heading. No true client lighting, weather, mobs or postprocessing.''' 
import argparse,sys,math,json,os,collections,time
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('run',type=Path);P.add_argument('--repo',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--views',type=Path,required=True);P.add_argument('--xz',nargs=2,type=int,required=True);P.add_argument('--type',default='city');P.add_argument('--w',type=int,default=760);P.add_argument('--client',required=True);o=P.parse_args();os.environ['MC_CLIENT_JAR']=str(Path(o.client).resolve());tools=o.repo.resolve()/'tools';sys.path.insert(0,str(tools/'architecture_replay'));import city_saved as S,native_textured as T,texture_preview as V,native_eye_preview as E;from mca_reader import chunk,block
reg,ps,roads,_=S.A.load(o.run,o.type,*o.xz);walk={p:y for p,y in roads.items() if S.walkable(reg,p[0],y,p[1])};cx,cz=o.xz;conn=S.flood_road(walk,(cx,cz));defaults=json.loads((tools/'architecture_replay/vanilla-defaults.json').read_text());o.out.mkdir(parents=True,exist_ok=True);records=[]
def collect(eye,aim,far,fov,height):
 fx,fy,fz=E.norm(E.sub(aim,eye));h=math.hypot(fx,fz);fx,fz=fx/h,fz/h;right=(-fz,fx);eps=math.tan(math.radians(fov/2));cells={};touched=collections.Counter();ymin=math.floor(eye[1])-18;ymax=math.floor(eye[1])+height
 # An envelope covering the full horizontal wedge, not a cropped facade box.
 corners=[(eye[0]+fx*far+sx*right[0]*far*eps,eye[2]+fz*far+sx*right[1]*far*eps) for sx in (-1,1)]+[(eye[0],eye[2])];x0,x1=math.floor(min(p[0] for p in corners))-2,math.ceil(max(p[0] for p in corners))+2;z0,z1=math.floor(min(p[1] for p in corners))-2,math.ceil(max(p[1] for p in corners))+2
 for xx in range(x0,x1+1):
  for zz in range(z0,z1+1):
   ox,oz=xx+.5-eye[0],zz+.5-eye[2];dd=ox*fx+oz*fz;pp=ox*right[0]+oz*right[1]
   if dd < -1 or dd>far+1 or abs(pp)>max(0,dd)*eps+2:continue
   n=chunk(reg,xx//16,zz//16);stat=(n or {}).get('Status','MISSING');touched[stat]+=1
   if stat not in ('minecraft:full','full'):continue
   full=0
   for y in range(ymax,ymin-1,-1):
    n,pr=block(reg,xx,y,zz);n=n.split(':')[-1]
    if n in {'air','cave_air','void_air'}:continue
    cells[xx,y,zz]=n,defaults.get(n,{})|pr
    if E.geom(n,pr)==E.FULL and n not in ('water','glass') and not n.endswith(('_leaves','_log')):full+=1
    else:full=0
    if full>=5 and y<=eye[1]-3:break
 return cells,touched
for spec in json.loads(o.views.read_text()):
 t=time.time();tag=spec['name'];where=spec['eyeXZ'];q=min(conn,key=lambda q:((q[0]-where[0])**2+(q[1]-where[1])**2,q));eye=tuple(spec['fixedEye']) if 'fixedEye' in spec else (q[0]+.5,walk[q]+2.62,q[1]+.5);aim=tuple(spec['target']);far=spec.get('far',50);fov=spec.get('fov',83);cells,touched=collect(eye,aim,far,fov,spec.get('height',42));im,faces=V.render(cells,eye,aim,W=o.w,H=round(o.w*.65),fov=fov);im.save(o.out/f'{tag}.jpg',quality=92);rec=dict(name=tag,requested_eye=where,eye=eye,target=aim,chunk_column_status=dict(touched),far=far,fov=fov,visible_input_cells=len(cells),drawn_faces=faces,elapsed=round(time.time()-t,2))
 if 'fixedEye' in spec:
  feet=(math.floor(eye[0]),math.floor(eye[1]-1.62+1e-6),math.floor(eye[2]));rec.update(fixed_world_pose=True,nearest_connected_road=[q[0],walk[q],q[1]],fixed_feet_head=[S.name(reg,feet[0],feet[1]+k,feet[2]) for k in (0,1)])
 records.append(rec);print(rec,flush=True);(o.out/'camera-audit.json').write_text(json.dumps(records,indent=2));
