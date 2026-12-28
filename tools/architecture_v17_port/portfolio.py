"""Photos of the real geometry: original neighbourhood, exported volume, player door."""
import os,sys,json,math,shutil
from pathlib import Path
from multiprocessing import get_context
from PIL import Image,ImageFont,ImageDraw
from houses import ROOT,ASSET,load,crop,normal,mc
from lostintown import CROPS,read
sys.path.insert(0,str(ROOT/'tools/architecture_v16'))
from vanilla import render
keys=['v17_mpc_sailmakers_row','v17_lost_guild_fletcher','v17_lost_lane_house']
out=ROOT/'build/port17'
def bbox(k,cell):
 xs,ys,zs=zip(*cell);x0,x1,y0,y1,z0,z1=min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)
 h=y1+1;w=x1-x0+1;d=z1-z0+1;return (x0+x1)/2,(z0+z1)/2,h,w,d
def actual(k):
 j=json.loads((ASSET/(k+'.json')).read_text());return {(x,y,z):(j['palette'][i]['Name'][10:],j['palette'][i].get('Properties',{})) for x,y,z,i in zip(*[iter(j['blocks'])]*4)}
def neighbourhood(k,mpc,lost):
 if k in CROPS:
  bx,base,q,*_=CROPS[k];x,y,z,X,Y,Z=bx;pal,b=read(lost);ray={}
  for j in range(max(y-3,0),min(Y+3,b.shape[0])):
   for l in range(max(z-6,0),min(Z+7,b.shape[1])):
    for i in range(max(x-6,0),min(X+7,b.shape[2])):
     m=pal[b[j,l,i]];ns,_,n=m['Name'].partition(':');props=dict(m.get('Properties',{}))
     if ns!='minecraft' or n in ('air','void_air','cave_air'):continue
     ray[i,j,l]=('short_grass' if n=='grass' else n,props)
  return normal(ray,*base,q)
 t=load(mpc);src={}
 for x in range(-386,-353):
  for z in range(-37,-3):
   for y in range(60,85):
    n,p=mc.block(t.name,x,y,z);n=n.partition(':')[2]
    if n in ('air','cave_air','void_air'):continue
    src[x,y,z]=(n,p)
 return normal(src)
def draw(t):
 k,kind,mpc,lost=t;a=actual(k);cx,cz,h,w,d=bbox(k,a);dist=max(17,h*1.68,w*.89+d*.25)
 if kind=='site':
  a=neighbourhood(k,mpc,lost);dist*=1.08;eye=(cx+dist*.60,1+h*.80,cz-dist*.91);aim=(cx,h*.40,cz);fov=62
 else:
  xs,ys,zs=zip(*a)
  for x in range(min(xs)-4,max(xs)+5):
   for z in range(min(zs)-7,max(zs)+4):a.setdefault((x,0,z),('gravel' if z<-1 else 'grass_block',{}))
  if kind=='profile':eye=(cx+dist*.59,max(2.4,h*.54),cz-dist*.94);aim=(cx,h*.46,cz);fov=63
  else:eye=(-4.4,2.62,-7.2);aim=(.1,2.6,.7);fov=73
 im,_=render(a,eye,aim,W=620,H=395,fov=fov);im.save(out/(k+'-portfolio-'+kind+'.jpg'),quality=92)
def page():
 w=1560;gap=10;sw=(w-gap*4)//3;sh=sw*395//620;pad=22;header=99;hh=header+3*(sh+57)+14
 page=Image.new('RGB',(w,hh),'#f6f1e9');p=ImageDraw.Draw(page)
 def f(s):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
 def bold(s):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
 p.text((18,10),'Terra Settlements   /   Три дома из двух авторских миров',font=bold(31),fill='#212921')
 p.text((18,66),'01   В исходной карте',font=bold(18),fill='#384338');p.text((sw+gap*2,66),'02   Вариант для мода',font=bold(18),fill='#384338');p.text((2*sw+gap*3,66),'03   У входа, с роста игрока',font=bold(18),fill='#384338')
 captions=['Дом парусных мастеров с рабочим причалом  ·  Medieval Port City','Дом лучника  ·  два стола, мастерская внизу, жилой этаж наверху  ·  LostInMC','Дом в переулке  ·  крыльцо, печь и маленькая комната  ·  LostInMC']
 for j,k in enumerate(keys):
  yy=header+j*(sh+57);p.text((18,yy),captions[j],font=f(19),fill='#212921');yy+=32
  for i,s in enumerate(('site','profile','door')):
   im=Image.open(out/(k+'-portfolio-'+s+'.jpg')).resize((sw,sh),Image.Resampling.LANCZOS);page.paste(im,(gap+i*(sw+gap),yy))
 page.save(out/'Terra-Settlements-v17-real-map-houses.jpg',quality=93)
if __name__=='__main__':
 out.mkdir(exist_ok=True,parents=True)
 with get_context('spawn').Pool(3) as pool:pool.map(draw,[(k,m,sys.argv[1],sys.argv[2]) for k in keys for m in ['site','profile','door']])
 page()
