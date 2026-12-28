#!/usr/bin/env python3
"""Eye-height QA images of actual saved chunks, textured from official vanilla block assets.
Not client screenshots. No world edits."""
import argparse,sys,pathlib,math,json,collections
from PIL import Image,ImageDraw,ImageFont
from texture_preview import render,P
import native_eye_preview as E
import native_close_audit as A
from mca_reader import chunk,block
AIR={'minecraft:air','minecraft:cave_air','minecraft:void_air'}

def candidate(reg,p,road,near=12):
 bx,by,bz=p['X'],p['Y'],p['Z'];a=p['W']/2;d=p['D'];r=p['Rot'];choices=[]
 for u in range(-max(13,math.ceil(a)+4),max(13,math.ceil(a)+4)+1):
  for v in range(-24,-5):
   dist=math.hypot(u,v)
   if not 7<=dist<=25:continue
   x,_,z=A.world(p,u,0,v);co=chunk(reg,x//16,z//16)
   if not co or co.get('Status') not in ('full','minecraft:full'):continue
   y=road.get((x,z));rd=y is not None
   if y is None:
    for yy in range(by+3,by-8,-1):
     n,s=A.b(reg,(x,yy,z))
     if n in {'grass_block','dirt','coarse_dirt','stone','andesite','cobblestone','mossy_cobblestone','stone_bricks','dirt_path','gravel','packed_mud','spruce_planks','sand','snow_block'} and all(A.passable(A.b(reg,(x,yy+k,z))[0]) for k in (1,2)):y=yy;break
   if y is None or abs(y-by)>6 or not all(A.passable(A.b(reg,(x,y+k,z))[0]) for k in (1,2)):continue
   eye=(x+.5,y+2.62,z+.5);score=abs(dist-near)*1.6+abs(abs(u)-min(a,6))*.8+abs(y-by)*3+(0 if rd else 3)
   choices.append((score,eye,rd,u,v))
 choices.sort();best=[]
 for score,eye,rd,u,v in choices[:150]:
  occ=0
  # Several low and mid-level rays to target facade, choose unobscured camera.
  for du,h in ((0,1.8),(-a*.55,2),(a*.55,2),(-a*.6,4),(a*.6,4),(0,5)):
   x,y,z=A.world(p,du,h,-.5);target=(x+.5,y+.5,z+.5);dist=math.dist(eye,target)
   for k in range(2,max(2,int(dist*2)-4),2):
    xyz=tuple(math.floor(e+k*(f-e)/(dist*2)) for e,f in zip(eye,target));n,_=A.b(reg,xyz)
    if n not in E.AIR and not A.passable(n):occ+=1
  best.append((score+occ*12,eye,rd,occ,u,v))
 if not best: return None
 _,eye,rd,occ,u,v=min(best);aim=A.world(p,0,min(5,(p['BB'][4]-by)*.36),1);aim=tuple(float(i)+.5 for i in aim)
 return eye,aim,rd,occ

def collect(reg,eye,aim,far=36):
 fx,fy,fz=E.norm(E.sub(aim,eye));right=E.norm((-fz,0,fx));cx,cz=round(eye[0]+fx*far*.38),round(eye[2]+fz*far*.38);r=math.ceil(far*.66);cells={}
 for x in range(cx-r,cx+r+1):
  for z in range(cz-r,cz+r+1):
   ray=(x+.5-eye[0],0,z+.5-eye[2]);depth=E.dot(ray,(fx,fy,fz))
   if depth<-2 or depth>far or abs(E.dot(ray,right))>depth*1.1+5:continue
   c=chunk(reg,x//16,z//16)
   if not c or c.get('Status') not in ('full','minecraft:full'):continue
   fill=0
   for y in range(round(eye[1])+32,round(eye[1])-17,-1):
    n,pr=block(reg,x,y,z)
    if n in AIR:continue
    n=n.split(':')[-1];cells[x,y,z]=(n,pr)
    if E.geom(n,pr)==E.FULL and n not in ('water','glass') and not n.endswith(('_leaves','_log')):fill+=1
    else:fill=0
    if fill>=6 and y<=eye[1]-7:break
 return cells

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('run',type=pathlib.Path);a.add_argument('--x',type=int,default=1592);a.add_argument('--z',type=int,default=3480);a.add_argument('--type',default='city');a.add_argument('--out',default='native-v050');a.add_argument('--ids',nargs='*');opt=a.parse_args();reg,pieces,road,xyz=A.load(opt.run,opt.type,opt.x,opt.z)
 ps=[p for p in pieces if p.get('BlueprintId')];groups=collections.defaultdict(list)
 for p in ps:groups[p['BlueprintId']].append(p)
 print('blueprints', {k:len(v) for k,v in groups.items()},flush=True)
 picks=[]
 for name,options in sorted(groups.items(),key=lambda v:(v[0].startswith('mint'),v[0])):
  if opt.ids and name not in opt.ids:continue
  if name.startswith('mint') and not opt.ids:continue
  cand=[]
  for p in options:
   x=candidate(reg,p,road)
   if x:cand.append((x[3],not x[2],p,x))
  if cand:
   _,_,p,x=min(cand,key=lambda q:q[:2]);picks.append((name,p,x))
 # Include one nonoriginal building if available; key layouts must be audited first.
 if len(picks)<4 and not opt.ids:
  for name,options in groups.items():
   if not name.startswith('mint'):continue
   p=options[0];x=candidate(reg,p,road)
   if x:picks.append((name,p,x))
   if len(picks)>=4:break
 report=[]
 for name,p,(eye,aim,rd,occ) in picks:
  cells=collect(reg,eye,aim);pic,n=render(cells,eye,aim,W=1200,H=780,fov=89)
  path=P/(opt.out+'-'+name+'.jpg');pic.save(path,quality=94)
  report.append(dict(id=name,role=A.role(p),building=[p['X'],p['Y'],p['Z']],eye=eye,aim=aim,road=rd,ray_occlusions=occ,saved_blocks=len(cells),rendered_faces=n,path=str(path)))
  print(report[-1],flush=True)
 (P/(opt.out+'.json')).write_text(json.dumps(report,indent=2));print('DONE',flush=True)
if __name__=='__main__':main()
