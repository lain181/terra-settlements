"""Render the selected real blockstates (not an in-game screenshot). MC_CLIENT_JAR is required."""
import sys,json,math,os
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];R=Path(os.environ.get('FANTASY_PREVIEW_DIR',ROOT/'build/fantasy-town-views'));R.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(ROOT/'tools/architecture_v16'));import vanilla
def get(id):
 j=json.loads((ROOT/'src/main/resources/assets/terra_settlements/blueprints'/('v17_'+id+'.json')).read_text());d={}
 for x,y,z,i in zip(*[iter(j['blocks'])]*4):
  s=j['palette'][i];d[x,y,z]=(s['Name'].split(':')[-1],s.get('Properties',{}))
 return j,d
def single(id,camera):
 j,d=get(id);model_positions=list(d);xs=[p[0] for p in d];zs=[p[2] for p in d];ws=max(xs)-min(xs)+1;ds=max(zs)-min(zs)+1;X=(min(xs)+max(xs)+1)/2;Z=(min(zs)+max(zs)+1)/2;H=j['height'];sz=max(ws,ds,H*.78)
 # A small area of level ground illustrates required access, never a custom background or front projection.
 for x in range(min(xs)-2,max(xs)+3):
  for z in range(min(zs)-4,max(zs)+3):
   
   if (x,0,z) in d:continue
   d.setdefault((x,0,z),('andesite' if abs(x)<=1 and z<3 else 'grass_block',{}))
 # Wide elevations keep full roof at realistic eye heights. Separate eye view emphasizes details.
 if camera=='three':eye=(X-sz*1.14,H*.82,min(zs)-sz*1.35);aim=(X,H*.39,Z);fov=56
 if camera=='entry':eye=(.8,2.4,-12 if id!='fantasy_bell_chapel' else -14);aim=(0,4,Z*.35);fov=74
 if camera=='rear':eye=(X+sz*1.03,H*.62,max(zs)+sz*1.25);aim=(X,H*.35,Z);fov=61
 if camera=='inside':
  if id=='fantasy_posting_inn':eye=(0.7,2.7,5.5);aim=(3.1,2.0,10.6)
  elif id=='fantasy_forge_court':eye=(-3.0,2.6,3.8);aim=(-6,2,11)
  elif id=='fantasy_cloth_exchange':eye=(3.1,2.45,5.9);aim=(-2,2.1,2.8)
  elif id=='fantasy_bell_chapel':eye=(0.5,2.6,4.0);aim=(0.8,4,19.5)
  else:eye=(1.2,2.5,3.8);aim=(1,3.5,15)
  fov=83
 if camera=='entry' and id=='fantasy_forge_court':eye=(0.5,2.4,-12.5);aim=(0,3.8,7);fov=75
 if camera=='entry' and id=='fantasy_cloth_exchange':eye=(-2.0,2.45,-13);aim=(0,3.0,2.5);fov=79
 if camera in ('rear','three'):
  import numpy as np
  a=np.array(aim,float);e=np.array(eye,float);coords=np.array(model_positions,float)+.5
  for _ in range(3):
   direction=a-e;direction/=np.linalg.norm(direction);right=np.cross(direction,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,direction);zz=(coords-e)@direction
   x=((coords-e)@right)/zz;y=((coords-e)@up)/zz;mx=(max(x)+min(x))/2;my=(max(y)+min(y))/2
   a+=right*mx*np.linalg.norm(a-e)+up*my*np.linalg.norm(a-e)
  dx=(max(x)-min(x));dy=(max(y)-min(y));fov=max(28,math.degrees(2*math.atan(max(dx*.62,dy*.62*590/395))));aim=a
 im,_=vanilla.render(d,eye,aim,590,395,fov);im.save(R/(id+'-'+camera+'.jpg'),quality=92)
if __name__=='__main__':single(sys.argv[1],sys.argv[2])
