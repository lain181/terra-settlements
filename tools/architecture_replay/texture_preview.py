#!/usr/bin/env python3
"""Independent QA rasterizer from placed block states and official Minecraft 26.3 assets.
No raw assets redistributed; output is an illustrative render, not an actual client capture.
Rotations, vanilla JSON models, UVs and translucency approximated; entity models and animated blocks fallback.
"""
import math, json, zipfile, sys, pathlib, hashlib, functools, argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFont
P=pathlib.Path(__file__).parent
import os
ZIP=zipfile.ZipFile(os.environ.get('MC_CLIENT_JAR',P/'client-26.3.jar'))
ROOT='assets/minecraft/'
items=set(ZIP.namelist())
import native_eye_preview as E
NORMAL={'down':(0,-1,0),'up':(0,1,0),'north':(0,0,-1),'south':(0,0,1),'west':(-1,0,0),'east':(1,0,0)}
# Corner order texture UL,UR,LR,LL as viewed from the outside.
VERT={'north':[(1,1,0),(0,1,0),(0,0,0),(1,0,0)],'south':[(0,1,1),(1,1,1),(1,0,1),(0,0,1)],'west':[(0,1,0),(0,1,1),(0,0,1),(0,0,0)],'east':[(1,1,1),(1,1,0),(1,0,0),(1,0,1)],'up':[(0,1,0),(1,1,0),(1,1,1),(0,1,1)],'down':[(0,0,1),(1,0,1),(1,0,0),(0,0,0)]}
TRANSP=('glass','leaves','water','ice','pane','fence','wall','door','trapdoor','grate')
@functools.lru_cache(None)
def read_json(p):
 return json.loads(ZIP.read(p)) if p in items else {}
def strip(s):return s.split(':')[-1]
@functools.lru_cache(None)
def model(name):
 j=read_json(ROOT+'models/'+strip(name)+'.json');par=j.get('parent','');out=dict(model(par)) if par and par!='builtin/entity' else {}
 out['textures']={**out.get('textures',{}),**j.get('textures',{})}
 if 'elements' in j:out['elements']=j['elements']
 return out
@functools.lru_cache(None)
def texture(path):
 path=ROOT+'textures/'+strip(path)+'.png'
 if path not in items:return None
 im=Image.open(ZIP.open(path)).convert('RGBA'); a=np.asarray(im)
 if a.shape[0]>a.shape[1]: a=a[:a.shape[1]]
 return a

def testcond(c,p):
 if 'OR' in c:return any(testcond(i,p) for i in c['OR'])
 if 'AND' in c:return all(testcond(i,p) for i in c['AND'])
 return all(str(p.get(k,'')) in str(v).split('|') for k,v in c.items())
def choose(v):return v[0] if isinstance(v,list) else v

def default_uv(side,l,h):
 x,y,z=l;X,Y,Z=h
 return {'north':(16-X,16-Y,16-x,16-y),'south':(x,16-Y,X,16-y),'west':(z,16-Y,Z,16-y),'east':(16-Z,16-Y,16-z,16-y),'up':(x,z,X,Z),'down':(x,16-Z,X,16-z)}[side]

def mat(axis,angle):
 a=math.radians(angle);c=math.cos(a);s=math.sin(a)
 return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[axis],float)

def resolve(m,t):
 for i in range(10):
  if isinstance(t,dict):t=t.get('sprite','')
  if not t.startswith('#'):return t
  t=m.get('textures',{}).get(t[1:],'')
 return t
@functools.lru_cache(None)
def faces_for(name,props):
 p=dict(props);bs=read_json(ROOT+'blockstates/'+name+'.json');opts=[]
 for k,v in bs.get('variants',{}).items():
  kv=dict(i.split('=') for i in k.split(',') if '=' in i)
  if testcond(kv,p):opts.append(choose(v));break
 for o in bs.get('multipart',[]):
  if testcond(o.get('when',{}),p):opts.append(choose(o['apply']))
 if not opts and bs.get('variants'): opts=[choose(next(iter(bs['variants'].values())))]
 fs=[];opaque=True;whole=False
 for opt in opts:
  m=model(opt['model']); rx=mat('x',-opt.get('x',0));ry=mat('y',-opt.get('y',0));R=ry@rx
  els=m.get('elements',[])
  whole=whole or (len(els)==1 and els[0].get('from')==[0,0,0] and els[0].get('to')==[16,16,16])
  for el in els:
   lo=np.array(el['from'],float);hi=np.array(el['to'],float); rot=el.get('rotation');Q=mat(rot['axis'],rot['angle']) if rot else np.eye(3);O=np.array(rot['origin']) if rot else np.zeros(3);shade=el.get('shade',True)
   for side,f in el.get('faces',{}).items():
    vert=lo+np.array(VERT[side])*(hi-lo)
    if rot:
     vert=(vert-O)@Q.T+O
     if rot.get('rescale'):
      ax='xyz'.index(rot['axis']);sf=1/max(.01,math.cos(math.radians(rot['angle'])));sc=np.array([sf]*3);sc[ax]=1;vert=(vert-O)*sc+O
    vert=(vert-8)@R.T/16+.5;N=np.array(NORMAL[side])@Q.T@R.T
    uv=f.get('uv',default_uv(side,lo,hi));u,v,U,V=uv;txt=np.array([(u,v),(U,v),(U,V),(u,V)],float)
    txt=np.roll(txt,-(f.get('rotation',0)//90),axis=0)/16
    tex=texture(resolve(m,f['texture']))
    if tex is None:continue
    alpha=tex[:,:,3];opaque=opaque and np.all(alpha==255)
    cull=tuple(np.rint(np.array(NORMAL[f['cullface']])@R.T).astype(int)) if 'cullface' in f else None
    tint=f.get('tintindex',-1)>=0
    fs.append((vert,N,txt,tex,cull,tint,shade))
 if fs:return tuple(fs),bool(whole and opaque and not any(s in name for s in TRANSP))
 # Entity and unsupported models: source block geometry via previous audit and actual matching texture when possible.
 tex=None
 for n in (name,name.replace('_bed','_wool'),name.replace('_wall_sign','_planks'),name.replace('_sign','_planks'),'spruce_planks' if 'chest' in name else 'stone'):
  tex=texture('block/'+n)
  if tex is not None:break
 if tex is None:return (),False
 for box in E.geom(name,p):
  lo=np.array(box[:3]);hi=np.array(box[3:]);
  for s in VERT:fs.append((lo+np.array(VERT[s])*(hi-lo),np.array(NORMAL[s],float),np.array([(0,0),(1,0),(1,1),(0,1)],float),tex,None,False,True))
 return tuple(fs),False

def clipping(verts,near=.2):
 out=[]
 for i,b in enumerate(verts):
  a=verts[i-1]
  if (a[2]>=near)!=(b[2]>=near):out.append(a+(b-a)*((near-a[2])/(b[2]-a[2])))
  if b[2]>=near:out.append(b)
 return out

def raster(im,Z,verts,tex,focal,cx,cy,shade,tint,alpha_blend):
 H,W=Z.shape
 for i in range(1,len(verts)-1):
  tri=np.array([verts[0],verts[i],verts[i+1]])
  zs=tri[:,2];p=tri[:,:2]/zs[:,None]*focal+np.array([cx,cy]);
  x0=max(0,int(np.floor(p[:,0].min())));x1=min(W-1,int(np.ceil(p[:,0].max())));y0=max(0,int(np.floor(p[:,1].min())));y1=min(H-1,int(np.ceil(p[:,1].max())))
  if x0>=x1 or y0>=y1:continue
  aa,bb,cc=p;den=(bb[1]-cc[1])*(aa[0]-cc[0])+(cc[0]-bb[0])*(aa[1]-cc[1])
  if abs(den)<1e-8:continue
  yy,xx=np.ogrid[y0+.5:y1+1.5,x0+.5:x1+1.5]
  a=((bb[1]-cc[1])*(xx-cc[0])+(cc[0]-bb[0])*(yy-cc[1]))/den
  b=((cc[1]-aa[1])*(xx-cc[0])+(aa[0]-cc[0])*(yy-cc[1]))/den;c=1-a-b
  q=a/zs[0]+b/zs[1]+c/zs[2];valid=(a>=-1e-6)&(b>=-1e-6)&(c>=-1e-6)&(q>0)
  if not valid.any():continue
  zz=1/np.maximum(q,.0001);zold=Z[y0:y1+1,x0:x1+1];ok=valid&(zz<zold-1e-5)
  if not ok.any():continue
  u=(a*tri[0,3]/zs[0]+b*tri[1,3]/zs[1]+c*tri[2,3]/zs[2])*zz
  v=(a*tri[0,4]/zs[0]+b*tri[1,4]/zs[1]+c*tri[2,4]/zs[2])*zz
  th,tw=tex.shape[:2];clr=tex[np.clip((v*th).astype(int),0,th-1),np.clip((u*tw).astype(int),0,tw-1)].astype(float)
  ok=ok&(clr[:,:,3]>20)
  if not ok.any():continue
  rgb=clr[:,:,:3]*shade
  if tint is not None:rgb=rgb*np.asarray(tint)
  mist=np.clip((zz-28)/130,0,.25)[...,None];rgb=rgb*(1-mist)+np.array([178,202,214])*mist
  dst=im[y0:y1+1,x0:x1+1];rgb=np.clip(rgb,0,255)
  if alpha_blend:
   a_=clr[:,:,3:4]/255;rgb=rgb*a_+dst*(1-a_)
  dst[ok]=rgb[ok].astype(np.uint8)
  if not alpha_blend:zold[ok]=zz[ok]

def render(cells,eye,aim,W=1200,H=780,fov=83):
 eye=np.array(eye,float);forward=np.array(aim)-eye;forward/=np.linalg.norm(forward);right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,forward)
 # View basis, +x right; Minecraft z points south and looking from north yields x west in screen coordinates. 
 basis=np.stack([right,-up,forward],axis=1);focal=W/2/math.tan(math.radians(fov/2));cx,cy=W/2,H*.49
 im=np.zeros((H,W,3),np.uint8);Z=np.full((H,W),np.inf,np.float32);f=np.linspace(0,1,H)[:,None,None];im[:]=np.array([131,179,213])*(1-f)+np.array([204,224,234])*f
 data={p:(n,faces_for(n,tuple(sorted(pr.items())))) for p,(n,pr) in cells.items() if n not in ('air','cave_air','void_air')};blends=[];count=0
 sun=np.array([-.45,.85,-.37]);sun/=np.linalg.norm(sun)
 for pos,(name,(faces,opaque)) in data.items():
  p=np.array(pos,float)
  if np.dot(p+.5-eye,forward)<-1:continue
  for v,N,uv,tex,cull,tinted,shade_ in faces:
   if np.dot(eye-(v.mean(0)+p),N)<-.000001:continue
   if cull:
    adj=tuple(np.array(pos)+cull)
    if adj in data and data[adj][1][1]:continue
   cam=(v+p-eye)@basis;pts=clipping(np.column_stack([cam,uv]));
   if len(pts)<3:continue
   mul=.71+.32*max(0,np.dot(N,sun)) if shade_ else 1
   # Vanilla tint table approximated for grass/leaves; no custom block art.
   tint=(.47,.74,.31) if tinted and ('leaf' in name or 'leaves' in name or 'grass' in name or 'fern' in name) else None
   blend=bool(np.any((tex[:,:,3]>20)&(tex[:,:,3]<250))) and ('glass' in name or 'water' in name or 'ice' in name)
   if blend:blends.append((cam[:,2].mean(),pts,tex,mul,tint));continue
   raster(im,Z,pts,tex,focal,cx,cy,mul,tint,False);count+=1
 for _,pts,tex,mul,tint in sorted(blends,key=lambda e:e[0],reverse=True):raster(im,Z,pts,tex,focal,cx,cy,mul,tint,True)
 return Image.fromarray(im), count

def load_json(f):
 j=json.loads(f.read_text());p=j['palette'];raw=j['blocks'];cells={(x,y,z):(strip(p[k]['Name']),p[k].get('Properties',{})) for x,y,z,k in zip(*[iter(raw)]*4)}
 # Actual blueprint geometry only, neutral representative grass court - this is not a native generated terrain scene.
 for x in range(-23,24):
  for z in range(-22,max(j['d']+15,28)):
   cells.setdefault((x,-1,z),('grass_block',{'snowy':'false'}))
 return j,cells

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('paths',nargs='+',type=pathlib.Path);a.add_argument('--prefix',default='textured');opt=a.parse_args()
 for f in opt.paths:
  j,c=load_json(f);n=f.stem;w,d,h=j['w'],j['d'],j['height'];
  views=[('street',(w*.36,2.62,-10),(0,min(4,h*.3),2),82),('overall',(w*.94,min(7.5,h*.45),-max(14,h*1.08)),(0,h*.46,d*.38),78)]
  for lab,eye,aim,fov in views:
   pic,count=render(c,eye,aim,fov=fov);pic.save(P/(opt.prefix+'-'+n+'-'+lab+'.jpg'),quality=94);print(n,lab,count,flush=True)
if __name__=='__main__':main()
