"""Render exact authored blockstates using an explicitly supplied Minecraft 26.3 client JAR.
No Mojang asset is bundled; output is a software model render, not a native client screenshot.
python tools/architecture_v16/preview.py --client path/to/26.3.jar --out build/views [--jobs 2]
"""
from pathlib import Path
import argparse,json,os
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
from close import DESIGNS, ASSETS
TITLES={
 'weavers_jettied_close':('Ткацкий дом','Светлые окна у станков, сушильный двор за мастерской.'),
 'bakehouse_yard':('Городская пекарня','Хлеб через ставню на улицу; низкая кирпичная печь сбоку.'),
 'merchants_double_front':('Два купеческих дома','Разные хозяева и кровли. Между домами проход во двор.'),
 'cross_keys_innyard':('Постоялый двор','Трактир вокруг проезда и открытого двора, спальни над ним.'),
 'roadside_bakecroft':('Деревенский двор','Низкая жилая изба, пристроенная печь, огороженный огород.'),
 'quayside_cloth_hall':('Суконные ряды','Счётная палата, крытые торговые столы, красильный двор.'),
}
def draw(arg):
 key,out,side=arg
 from vanilla import render
 j=json.loads((ASSETS/('v07_16_'+key+'.json')).read_text())
 blocks={(x,y,z):(j['palette'][i]['Name'].split(':')[-1],j['palette'][i].get('Properties',{}))
         for x,y,z,i in zip(*[iter(j['blocks'])]*4) if y>=0}
 w,d,h=j['w'],j['d'],j['height']
 for x in range(-28,29):
  for z in range(-23,36):
   if -7<=z<=-1:
    mat=('gravel' if (x*13+z*3)%11 in (1,5) else 'dirt_path') if key=='roadside_bakecroft' else ('cobblestone' if z==-1 or (x*13+z*3)%11==2 else 'andesite')
    blocks.setdefault((x,0,z),(mat,{}))
   else:blocks.setdefault((x,0,z),('grass_block',{'snowy':'false'}))
 if side=='eye':
  eye=(w*.76,2.62,-max(12,w*.9));target=(0,min(6.1,h*.43),1.5);fov=77
 elif side=='rear':
  eye=(w*1.1,h*.78,d+max(16,w*1.3));target=(0,h*.48,d*.60);fov=70
 elif side=='court' and key=='cross_keys_innyard':
  eye=(8.8,3.5,6.5);target=(-2.7,5.5,6.5);fov=105
 else:
  eye=((1 if key in ('bakehouse_yard','quayside_cloth_hall','cross_keys_innyard') else -1)*w*.96,7.2,-max(17,w*1.3,h*1.48));target=(0,h*.5,d*.24);fov=67
 im,_=render(blocks,eye,target,W=840,H=575,fov=fov)
 im.save(out/(key+'-'+side+'.jpg'),quality=94)

def sheet(out,suffix,name):
 keys=list(TITLES);fg=(33,43,37);bg=(244,243,234);font='/usr/share/fonts/truetype/dejavu/'
 f=ImageFont.truetype(font+'DejaVuSans-Bold.ttf',32);sub=ImageFont.truetype(font+'DejaVuSans.ttf',18)
 label=ImageFont.truetype(font+'DejaVuSans-Bold.ttf',24)
 cw,ch=650,442;pitch=ch+64
 canvas=Image.new('RGB',(cw*2+60,pitch*3+104),bg);dr=ImageDraw.Draw(canvas)
 dr.text((20,9),'Улица и двор',fill=fg,font=f)
 dr.text((20,55),'Terra Settlements 0.16  /  '+{'eye':'Фасады с высоты игрока','overall':'Объёмы построек','rear':'Дворовые стороны'}[suffix]+'  /  Рендер блоков, не скриншот клиента',fill=fg,font=sub)
 for i,k in enumerate(keys):
  x=20+(i%2)*(cw+20);y=96+(i//2)*pitch
  src=Image.open(out/(k+'-'+suffix+'.jpg'));src=src.resize((cw,ch),Image.Resampling.LANCZOS)
  canvas.paste(src,(x,y));dr.text((x,y+ch+5),str(i+1).zfill(2)+'   '+TITLES[k][0],fill=fg,font=label)
 canvas.save(out/name,quality=93,optimize=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--client',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=2);p.add_argument('--sides',nargs='+',default=['eye','overall','rear']);p.add_argument('--names',nargs='+',choices=TITLES,default=list(TITLES));a=p.parse_args()
 os.environ['MC_CLIENT_JAR']=str(Path(a.client).resolve());a.out.mkdir(parents=True,exist_ok=True)
 with Pool(a.jobs) as pool:pool.map(draw,[(k,a.out,side) for k in a.names for side in a.sides])
 for side in a.sides:
  if all((a.out/(k+'-'+side+'.jpg')).exists() for k in TITLES):sheet(a.out,side,'architecture-16-'+side+'.jpg')
