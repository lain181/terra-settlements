"""Street-level evidence from final BPF vs its source. Requires lawful local
vanilla 26.3 assets and Terra's architecture_v16/vanilla.py, not a game capture."""
import pathlib,json,sys,os,multiprocessing,itertools,math
from PIL import Image,ImageDraw,ImageFont
HERE=pathlib.Path(__file__).resolve().parent;OUT=HERE/'review'
VIEWS={'windmill':{
 'street':((24,2.7,-27),(1,11.8,10),62),
 'shaft':((45,2.7,30),(2.2,12.4,11),60),
 'rear':((-19,3.1,41),(-.4,10.3,9.8),63),
 'yard':((-25,2.6,-14),(-2.2,7.2,10),67),
 'inside':((.55,5.6,8.2),(-2.4,5.3,10.9),102)},
 'quay_chart_hall':{
 'street':((-11,2.7,-24),(0,7.3,5.9),65),
 'shaft':((24,3.1,-13),(.15,7,5.4),65),
 'rear':((17,2.7,35),(-.3,7.1,6.6),60),
 'yard':((-22,2.6,23),(0,6.5,6.5),66),
 'inside':((1,2.5,3.5),(3.8,1.7,7),104)}}
def render(job):
 stem,key=job
 sys.path.insert(0,str(HERE.parents[1]/'integration/tools/architecture_v16'));from vanilla import render
 f=json.loads((HERE/('v17_map_'+stem+'.json')).read_text());pal=f['palette']; model={(u,h,v):(pal[i]['Name'].split(':')[-1],pal[i].get('Properties',{})) for u,h,v,i in zip(*[iter(f['blocks'])]*4)};eye,aim,fov=VIEWS[stem][key]
 if key!='inside':
  for u in range(-39,40):
   for v in range(-31,44):
    if (u,0,v) not in model:model[u,0,v]=('dirt_path',{}) if (-3<=v<=-2 or abs(u)<=1 and -3<=v<=2) else ('grass_block',{'snowy':'false'})
 im,_=render(model,eye,aim,W=730,H=535,fov=fov);im.save(OUT/(stem+'-'+key+'.jpg'),quality=92);print(stem,key,flush=True)
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 os.environ.setdefault('MC_CLIENT_JAR',str(HERE.parent/'client-26.3.jar'))
 with multiprocessing.get_context('spawn').Pool(4) as pool:pool.map(render,[(s,k) for s in VIEWS for k in VIEWS[s]])
 for s in VIEWS:
  page=Image.new('RGB',(800,910),(229,222,210));draw=ImageDraw.Draw(page)
  for i,key in enumerate(VIEWS[s]):
   im=Image.open(OUT/(s+'-'+key+'.jpg'));im.thumbnail((400,285));x=(i%2)*400;y=i//2*302;page.paste(im,(x,y));draw.text((x+8,y+284),key,fill='black')
  page.save(OUT/(s+'-five.jpg'),quality=91)
