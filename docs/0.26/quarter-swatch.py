#!/usr/bin/env python3
from pathlib import Path
import os,json,sys
from PIL import Image,ImageDraw,ImageFont
import argparse
p=argparse.ArgumentParser(description="Fixture from exact ordered blueprints, not a save or a client screenshot. No Minecraft assets embedded.")
p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--models',type=Path);p.add_argument('--client',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
p.add_argument('--order',nargs=4,default=['v26_chartmakers_gable','v26_bakers_passage','v26_cloth_factors_house','v26_printers_court'])
a=p.parse_args();repo=a.repo.resolve()
sys.path.insert(0,str(repo/'tools/architecture_replay'));os.environ['MC_CLIENT_JAR']=str(a.client.resolve())
import texture_preview as R
default=json.load(open(repo/'tools/architecture_replay/vanilla-defaults.json'))
models=a.order
cells={}
files=a.models or repo/'src/main/resources/assets/terra_settlements/blueprints'
widths=[]
for i,n in enumerate(models):
 d=json.load(open(files/f'{n}.json'));w=d['w'];x0=sum(widths)+(w-1)//2;widths.append(w)
 states=[(p['Name'].split(':')[-1],default.get(p['Name'].split(':')[-1],{}) | p.get('Properties',{})) for p in d['palette']]
 v=iter(d['blocks'])
 for x,y,z,p in zip(v,v,v,v):
  assert (x+x0,y,z) not in cells,(x+x0,y,z)
  cells[x+x0,y,z]=states[p]
 print(n,x0,w)
for x in range(-10,43):
 for z in range(-12,27):
  if (x,0,z) not in cells: cells[x,0,z]=('smooth_stone',{})
cams=[('Парадный ряд', (25,2.62,-22),(16,6.6,2)),('С улицы к пекарне', (15.8,2.62,-5.7),(12.4,2.8,5.4)),('Внутри проезда', (13.7,2.62,1.3),(13.7,2.9,10.8)),('Вдоль тылов от печатни',(36,2.62,21),(16,3.8,12)),('Правый торец', (39,2.62,8),(26,4.7,8)),('Левый торец', (-8,2.62,6),(8,4.8,6))]
W,H=560,350;out=a.out;out.mkdir(exist_ok=True,parents=True)
panel=Image.new('RGB',(W*2, (H+34)*3),'#f4f2e9');font=ImageFont.truetype('DejaVuSans.ttf',16)
for i,(title,eye,target) in enumerate(cams):
 im,faces=R.render(cells,eye,target,W=W,H=H,fov=78 if i!=0 else 76)
 im.save(out/f'{i}.jpg',quality=91)
 x=(i%2)*W;y=i//2*(H+34);panel.paste(im,(x,y));ImageDraw.Draw(panel).text((x+10,y+H+6),title,font=font,fill='#232923')
panel.save(out/'quarter-faces.jpg',quality=91)
