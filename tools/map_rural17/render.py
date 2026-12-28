"""Render exact final block-state payload; comparison sheets with unedited author-map
context are reproducible using source_views; these are block renders, not in-game captures.
MC_CLIENT_JAR points to a locally owned official 26.3 client for its vanilla materials."""
import json,sys,os,pathlib,multiprocessing,itertools
from PIL import Image,ImageDraw,ImageFont
ROOT=pathlib.Path(__file__).resolve().parents[2]; ASSET=ROOT/'src/main/resources/assets/terra_settlements/blueprints';OUT=ROOT/'build/rural17-review';sys.path.insert(0,str(ROOT/'tools/architecture_v16'))
VIEWS=('street','angle','side','rear','inside')
def process(job):
 from vanilla import render
 file,side=job;data=json.loads(file.read_text());a=data['blocks'];pal=data['palette']; model={(u,h,v):(pal[i]['Name'].split(':')[-1],pal[i].get('Properties',{})) for u,h,v,i in zip(*[iter(a)]*4)}
 croft='croft' in file.stem
 if 'gallery' in file.stem:
  pose={'street':((2,2.7,-13),(0.5,4,3.8),68),'angle':((-16,3.8,-10),(.1,3.6,6),65),'side':((18,3.2,5),(1,3.8,6),69),'rear':((-12,4.4,23),(1,3.5,7),68),'inside':((.12,2.6,.68),(.3,1.8,4.5),100)}
 elif croft:
  pose={'street':((.75,2.7,-10.8),(.2,2.8,1),66),'angle':((11,3.8,-11),(0,3.3,3.3),63),'side':((13,2.7,5),(0,3.05,3.7),67),'rear':((-11,3.4,18),(0,3.2,4.7),63),'inside':((-.28,2.50,.95),(-.38,1.9,4.8),104)}
 else:
  pose={'street':((4.5,2.7,-16),(-.3,3.85,3.7),67),'angle':((17,6.6,-14),(-.5,3.6,4.4),64),'side':((-16,3.5,-8),(-1.5,3.3,4),67),'rear':((-13,4.2,24.5),(-1.2,3.15,6),68),'inside':((-.6,2.63,2.15),(-2.2,1.98,5.1),108)}
 eye,aim,fov=pose[side]
 if side=='inside':
  # render from inside the room, not a cutaway (except open the primary door)
  for pos,val in list(model.items()):
   if val[0].endswith('_door') and pos[2]==0:model[pos]=(val[0],{**val[1],'open':'true'})
 else:
  for u in range(-20,21):
   for v in range(-17,27):
    if (u,0,v) not in model:model[u,0,v]=('dirt_path' if ((v<-1 and -2<=u<=1) or v in [-7,-6,-5]) else 'grass_block',{'snowy':'false'} if v>=-1 or not(-2<=u<=1 or v in [-7,-6,-5]) else {})
 img,_=render(model,eye,aim,W=720,H=500,fov=fov);img.save(OUT/(file.stem+'-'+side+'.jpg'),quality=92)
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True);files=sorted(ASSET.glob(os.getenv('RURAL_FILES','v17_rural_*.json')))
 with multiprocessing.Pool(4) as pool:pool.map(process,[(f,s) for f in files for s in VIEWS])
 for f in files:
  sheet=Image.new('RGB',(1080,1100),(231,227,217));d=ImageDraw.Draw(sheet)
  for i,s in enumerate(VIEWS):
   img=Image.open(OUT/(f.stem+'-'+s+'.jpg'));img.thumbnail((540,350));x=i%2*540;y=i//2*366;sheet.paste(img,(x,y));d.text((x+10,y+350),s,fill='black')
  sheet.save(OUT/(f.stem+'-sheet.jpg'),quality=89)
