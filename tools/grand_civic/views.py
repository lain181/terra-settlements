"""Eight camera plates for each real native placed r0 block dump. No neural images.
Requires MC_CLIENT_JAR and g++; atlas UVs from the actual vanilla model pack.
No external texture is distributed. Entity blocks and animated materials use a
simplified first-frame/static fallback. Synthetic level apron only outside the blueprint.
"""
import ctypes as C,sys,os,json,subprocess,math
from pathlib import Path
from collections import defaultdict
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from geometry import ROOT,A
sys.path.insert(0,str(ROOT/'tools/architecture_v16'));import vanilla
baseline=os.environ.get('CIVIC_BASELINE')=='1';prefix='v07_24_' if baseline else 'v07_24_atelier_'
native=ROOT/('build/civic-qa/native-024' if baseline else 'build/civic-qa/native');out=ROOT/('build/civic-qa/views-024' if baseline else 'build/civic-qa/views');out.mkdir(parents=True,exist_ok=True)
lib=ROOT/'build/civic-qa/raster.so';src=Path(__file__).with_name('raster.cpp')
if not lib.exists() or src.stat().st_mtime>lib.stat().st_mtime:subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(src),'-o',str(lib)],check=True)
render=C.CDLL(str(lib)).civic_render;F=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');D=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');B=np.ctypeslib.ndpointer(np.uint8,flags='C_CONTIGUOUS');render.argtypes=[F,C.c_int,B,C.c_int,C.c_int,C.c_float,D,D,B];render.restype=None

def scene(id):
 dump=json.loads((native/(prefix+id+'.json')).read_text());j=json.loads((A/(prefix+id+'.json')).read_text());bds=(j['w'],j['d'],j['height']);cells={tuple(s[:3]):s[3] for s in dump['cells']};states=dump['states']
 # Pavement at the entrance + a thin garden outside the footprint only. Never fill owned courtyards.
 paved=len(states);states=states+[dict(name='andesite',p={}),dict(name='grass_block',p={'snowy':'false'})];w,d,h=bds
 for x in range(-w//2-6,w//2+7):
  for z in range(-12,d+5):
   cells.setdefault((x,-1,z),paved+1)
   if z<0 or abs(x)>w//2 or z>=d:cells.setdefault((x,0,z),paved if z in range(-7,1) else paved+1)
 groups=defaultdict(list);opaque=set();desc={};textures=[];registry={};quads=[]
 for pos,k in cells.items():groups[k].append(pos)
 for k,poss in groups.items():
  s=states[k];desc[k]=vanilla.faces_for(s['name'],tuple(sorted(s['p'].items())))
  if desc[k][1]:opaque.update(poss)
 xs=np.array(list(cells));lo=xs.min(0)-15;high=xs.max(0)+15;fgrid=np.zeros(high-lo+1,bool)
 if opaque:
  cc=np.array(list(opaque))-lo;fgrid[tuple(cc.T)]=True
 sun=np.array([-.62,.95,-.43]);sun/=np.linalg.norm(sun)
 for k,poss in groups.items():
  poss=np.array(poss);s=states[k]['name'];ff,_=desc[k]
  for vertices,normal,uv,tex,cull,tint,shade in ff:
   visible=poss if cull is None else poss[~fgrid[tuple((poss+np.array(cull)-lo).T)]]
   if not len(visible):continue
   if tex.shape[:2]!=(16,16):tex=np.asarray(Image.fromarray(tex).resize((16,16),Image.Resampling.NEAREST))
   if tint and ('leaf' in s or 'leaves' in s or 'grass' in s):tex=tex.copy();tex[:,:,:3]=(tex[:,:,:3]*[.56,.80,.40]).astype('uint8')
   sig=tex.tobytes();idx=registry.get(sig)
   if idx is None:idx=len(textures);textures.append(tex);registry[sig]=idx
   shade=.70+.30*max(0,np.dot(normal,sun)) if shade else 1.;ray=visible+vertices.mean(0)+normal*.03;shadow=np.zeros(len(ray),bool)
   for dist in [1.01,2.1,3.8,7.2,12.5]:shadow|=fgrid[tuple((np.floor(ray+sun*dist).astype(int)-lo).T)]
   lit=s in {'lantern','ochre_froglight','shroomlight','glowstone'} or s.endswith('candle');bright=np.ones(len(visible)) if lit else shade*(.86+.14*(~shadow))
   arr=np.empty((len(visible),23),np.float32);geo=np.broadcast_to(visible[:,None,:]+vertices[None,:,:],(len(visible),4,3));v=arr[:,:20].reshape(-1,4,5);v[:,:,:3]=geo;v[:,:,3:]=uv;arr[:,20]=idx;arr[:,21]=bright;arr[:,22]=int(np.any((tex[:,:,3]<240)&(tex[:,:,3]>2)));quads.append(arr)
 q=np.ascontiguousarray(np.concatenate(quads));tex=np.ascontiguousarray(np.stack(textures));return q,tex,bds

def shoot(scene,eye,aim,fov,w=760,h=522):
 q,tex,dimensions=scene;eye=np.array(eye,dtype=float);aim=np.array(aim,dtype=float);f=aim-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f);basis=np.ascontiguousarray(np.stack([r,-u,f],axis=1));img=np.empty((h,w,3),'uint8');render(q,len(q),tex,w,h,w*.5/math.tan(math.radians(fov/2)),eye,basis,img);return Image.fromarray(img)
inside={'cathedral':((.5,2.68,13.3),(1.2,13,43)),'court':((.55,7.72,17.5),(1,10.5,33)),'palace':((1,2.7,11),(0,11.5,26)),'exchange':((2.4,2.65,14.4),(11,4.2,24.5)),'abbey':((.5,2.65,6.3),(0,5.1,21)),'assize':((.5,10.65,9.5),(.7,12,27)),'fondaco':((2.3,2.65,12.4),(12,5.7,21)),'signoria':((3.2,2.65,11.4),(-9,8.5,23))}
second={'cathedral':((2,2.7,14),(-1,10.5,4)),'court':((-2,2.65,25.5),(-15,2.5,30)),'palace':((-18.2,10.6,22),(-20,11,30)),'exchange':((2,2.6,27),(-14,3,25.5)),'abbey':((12,2.65,34),(17,4.5,49)),'assize':((0,2.6,7),(-8,4,23)),'fondaco':((-6.8,2.65,15.2),(-16,3.8,16)),'signoria':((.5,11.6,24),(-7,12,31))}
def plate(id):
 s=scene(id);_,_,(w,d,h)=s;z=d*.48;a=max(w,d,h*.64);he=h*.42;aim=np.array((0,he,z));diam=max(math.hypot(w*.5,d*.5)*2,h);dist=diam*1.63
 def elev(direction):
  v=np.array(direction,dtype=float);v/=np.linalg.norm(v);return (aim+v*dist,aim,49)
 shot=[('FRONT',elev((.24,.12,-1))),('REAR',elev((-.30,.15,1))),('WEST',elev((-1,.12,-.08))),('EAST',elev((1,.14,.12))),('ROOFLINE',elev((-.55,1.10,-.75))),('AT THE THRESHOLD',((4.3,2.62,-14.5),(.5,min(9.7,h*.20),3),78)),('FIRST INTERIOR',(*inside[id],81)),('SECOND INTERIOR',(*second[id],85))]
 canvas=Image.new('RGB',(4*522,2*394+64),'#202626');draw=ImageDraw.Draw(canvas)
 F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(F,25);small=ImageFont.truetype(F,16)
 for i,(name,sp) in enumerate(shot):
  img=shoot(s,*sp);img.save(out/(id+'-'+name.lower().replace(' ','-')+'.jpg'),quality=92);img.thumbnail((516,352));x=(i%4)*522;y=41+(i//4)*394;canvas.paste(img,(x,y));draw.text((x+7,y+355),name,fill='#deebe5',font=small)
 draw.text((8,4),f'{id.upper()}   /  {w} × {d}  /  top Y +{h}    •    native placed blockstates, vanilla-derived textures, not client captures',fill='white',font=big);canvas.save(out/(id+'-8.jpg'),quality=88);print(id,len(s[0]),flush=True)
if __name__=='__main__':
 for v in sys.argv[1:]:plate(v)
