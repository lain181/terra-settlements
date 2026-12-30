"""Actual block-state projection; no generated or substituted concept art. Renders two eye-level viewpoints plus the actual interior and opposite elevations. No Mojang assets shipped."""
import os,sys,math,json,functools
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools/architecture_v16'));import vanilla
ASSETS=ROOT/'src/main/resources/assets/terra_settlements/blueprints'
W=410;H=300
def load(id):
 j=json.loads((ASSETS/(id+'.json')).read_text());d={(x,y,z):(j['palette'][k]['Name'].split(':')[-1],j['palette'][k].get('Properties',{})) for x,y,z,k in zip(*[iter(j['blocks'])]*4)};return j,d
EYES={'v25_port_loom_court':[((5.5,2.64,-8.5),(-1.6,3.8,6)),((-1.5,2.59,6.43),(-4.9,1.96,3.8)),((-2.0,5.62,6.48),(-4.65,4.52,8.48))],'v25_rombik_dyers_lodging':[((-6,2.65,-9),(-2,5.1,5)),((1.45,2.55,9.4),(4.5,1.87,11.2)),((2.45,7.62,9.35),(6.1,6.55,9.2))],
'v25_trek_tidewatch':[((6,2.64,-11),(-2.9,7.8,7)),((-.5,2.6,8.1),(-2.3,2.7,8.9)),((-.35,6.60,9.7),(1.6,5.68,8.57))]}
def render(id,view,out):
 j,d=load(id);p=np.array(list(d));lo=p.min(0);hi=p.max(0)+[1,1,1];target=(lo+hi)/2
 if view in ('street','lower room','upper room'):
  eye,aim=EYES[id][('street','lower room','upper room').index(view)];fov=76 if view=='street' else 88
 else:
  direction=np.array({'front':(.12,.19,-1.),'side':(-1,.22,-.08),'rear':(-.14,.24,1.),'other side':(1.,.22,.13),'roof':(.82,.81,-1.)}[view]);direction/=np.linalg.norm(direction);r=np.linalg.norm(hi-lo);aim=target;fov=45
  for rr in np.arange(.7,3,.04):
   eye=aim+direction*r*rr;F=-direction;right=np.cross(F,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,F);points=(p+.5)-eye;pro=points@F;vx=(points@right)/pro;vy=(points@up)/pro
   if pro.min()>.15 and np.max(np.abs(vx))<np.tan(np.radians(fov/2))*.89 and np.max(np.abs(vy))<np.tan(np.radians(fov/2))*H/W*.87:break
 if view not in ('lower room','upper room'):
  for x in range(int(lo[0])-2,int(hi[0])+2):
   for z in range(int(lo[2])-3,int(hi[2])+2):
    if (x,0,z) not in d:d[x,-1,z]=('grass_block',{'snowy':'false'})
 im,count=vanilla.render(d,eye,aim,W,H,fov);im.save(out/(id+'-'+view.replace(' ','-')+'.jpg'),quality=92);print(id,view,count,flush=True)
if __name__=='__main__':
 import argparse
 q=argparse.ArgumentParser();q.add_argument('id');q.add_argument('view');q.add_argument('--out',type=Path,default=ROOT/'build/heritage/plates');a=q.parse_args();a.out.mkdir(parents=True,exist_ok=True);render(a.id,a.view,a.out)
