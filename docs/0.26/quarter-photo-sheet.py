#!/usr/bin/env python3
"""Contact sheet of exact saved-world views. No blocks, camera or textures are changed."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--flank',type=Path,required=True);p.add_argument('--crown',type=Path,required=True);p.add_argument('--control-flank',type=Path);p.add_argument('--adverse',type=Path);p.add_argument('--control-adverse',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--hash',required=True);p.add_argument('--seed',type=int,default=12345);a=p.parse_args()
def font(size,bold=False):
 for base in ['/usr/share/fonts/truetype/dejavu','/usr/share/fonts/TTF','/usr/share/fonts/truetype/liberation2']:
  for fa in ['DejaVuSans','LiberationSans']:
   for suff in (['-Bold'] if bold else ['','-Regular']):
    f=Path(base)/(fa+suff+'.ttf')
    if f.is_file():return ImageFont.truetype(str(f),size)
 return ImageFont.load_default()
rows=[(a.flank/'cloth-day-front.jpg','Суконщик и соседи','X 13711 / Z 21804   ·   вид с дороги'),(a.flank/'bakers-day-front.jpg','Пекарня: проход и выдача','X 13711 / Z 21770   ·   вид с дороги'),(a.crown/'crown-from-merchant-lane.jpg','Башня над торговыми домами','X 13703 / Z 21765   ·   розы отсюда не видно'),(a.flank/'chartmaker-blind-public.jpg','Торец картографа со стороны дороги','X 13788 / Z 21723   ·   не выставочный ракурс')]
if a.adverse and a.control_adverse and a.control_flank:
 rows[3]=(a.adverse/'printer-end.jpg','Нерешённый угол печатни','X 13748 / Z 21746   ·   виден край, не вся стена')
 rows.extend([(a.control_flank/'chartmaker-blind-public.jpg','Картограф у дороги  /  до','X 13788 / Z 21723   ·   SHA 147460292a37'),(a.flank/'chartmaker-blind-public.jpg','Картограф у дороги  /  после','Те же глаз и направление   ·   окно и калитка'),(a.control_adverse/'chartmaker-court-side.jpg','Другой картограф  /  до','X 13760 / Z 21762   ·   SHA 147460292a37'),(a.adverse/'chartmaker-court-side.jpg','Другой картограф  /  после','Те же глаз и направление   ·   вид в мастерскую')])
elif a.control_flank:rows.extend([(a.control_flank/'chartmaker-blind-public.jpg','Тот же торец до исправления','X 13788 / Z 21723   ·   SHA 147460292a37'),(a.flank/'chart-day-front.jpg','Картограф: другой участок','X 13768 / Z 21822   ·   вид с дороги')])
w,h=580,342;head,cap=93,62;W=2*w+48;H=(len(rows)//2)*(h+cap)+head+35
o=Image.new('RGB',(W,H),'#191d1b');d=ImageDraw.Draw(o);d.text((16,12),'Торговый квартал  /  Terra Settlements 0.26',font=font(30,True),fill='#f2ecdc');d.text((17,54),f'Сид {a.seed}  ·  нативное сохранение, не игровые скриншоты  ·  {a.hash[:14]}',font=font(19),fill='#bbccbc')
for i,(fp,title,sub) in enumerate(rows):
 im=Image.open(fp).convert('RGB');im.thumbnail((w,h),Image.Resampling.LANCZOS);x=16+i%2*(w+16);y=head+(i//2)*(h+cap);o.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2));d.text((x+4,y+h+4),title,font=font(21,True),fill='#f2ecdc');d.text((x+4,y+h+33),sub,font=font(16),fill='#bbccbc')
o.save(a.out,quality=91,optimize=True)
