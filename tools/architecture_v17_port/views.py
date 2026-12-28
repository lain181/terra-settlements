"""Render actual Minecraft models incl source/context and 0.17 candidate from the same camera."""
import os,sys,json
from pathlib import Path
from multiprocessing import get_context
from PIL import Image,ImageDraw,ImageFont
from houses import ROOT,ASSET,load,crop,normal
sys.path.insert(0,str(ROOT/'tools'/'architecture_v16'))
from vanilla import render
def one(task):
 key,side,source,name=task
 if source:
  if key.startswith('v17_lost_'):
   from lostintown import CROPS,cells
   _,origin,rot,*_=CROPS[key];d=normal(cells(name,key),*origin,rot)
  else:
   cache=load(name);d=normal(crop(cache.name)); # actual cropped states incl doorway, rotated
 else:
  j=json.loads((ASSET/(key+'.json')).read_text());d={(x,y,z):(j['palette'][i]['Name'][10:],j['palette'][i].get('Properties',{})) for x,y,z,i in zip(*[iter(j['blocks'])]*4)}
 xs=[x for x,y,z in d];zs=[z for x,y,z in d];ys=[y for x,y,z in d];xmin,xmax,zmin,zmax=min(xs),max(xs),min(zs),max(zs);w=xmax-xmin+1;D=zmax-zmin+1;h=max(ys)+1;cx=(xmin+xmax)/2;cz=(zmin+zmax)/2
 for x in range(xmin-5,xmax+6):
  for z in range(zmin-10,zmax+7):
   d.setdefault((x,-1,z),('gravel' if z<-1 else 'grass_block',{}))
 if side=='eye':eye=(cx-w*.25,2.7,zmin-max(11,w*.82));aim=(cx,h*.40,cz-2);fov=67
 if side=='angle':eye=(cx+w*.82,h*.62,zmin-max(9,w*.77));aim=(cx,h*.44,cz);fov=54
 if side=='rear':eye=(cx-w*.65,h*.5,zmax+max(8,w*.67));aim=(cx,h*.43,cz);fov=64
 if side=='door':eye=(-4.4,2.7,-8.2);aim=(.2,3.8,1.3);fov=80
 im,_=render(d,eye,aim,W=720,H=520,fov=fov);im.save(ROOT/f"build/port17/{key}-{'source' if source else 'mod'}-{side}.jpg",quality=94)
if __name__=='__main__':
 key=sys.argv[1];m=sys.argv[2];sides=sys.argv[3:] or ['eye','angle','rear','door']
 with get_context("spawn").Pool(2) as p:p.map(one,[(key,s,f,m) for f in (True,False) for s in sides])
