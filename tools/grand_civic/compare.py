"""Reproduce the same-camera evidence. Uses actual r0 postProcess states for each source."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import views as v
from geometry import ROOT
out=ROOT/'docs/civic-ateliers';(out/'plates').mkdir(parents=True,exist_ok=True)
shots={'cathedral':((2,2.7,14),(-1,10.5,4),80,'west choir: organ, gallery & playing desk'),
       'court':((25.2,2.65,24.6),(12,2.5,26.8),80,'east records passage through the plinth'),
       'exchange':((2.3,2.65,18.3),(12.3,2.5,25),81,'rear assessment bay: working cloth looms'),
       'palace':((-18.2,10.65,22.4),(-20,11,30),77,'upper council office and rear reading room')}
f='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(f,27);small=ImageFont.truetype(f,19)
canvas=Image.new('RGB',(1416,4*490+54),'#202626');draw=ImageDraw.Draw(canvas);draw.text((10,7),'0.24.0: unchanged legacy ID',fill='#EBDED0',font=big);draw.text((717,7),'ATELIER: same camera, new ID',fill='#D4E5DC',font=big)
for row,(key,(eye,aim,fov,label)) in enumerate(shots.items()):
 for col,old in enumerate([True,False]):
  v.prefix='v07_24_' if old else 'v07_24_atelier_';v.native=ROOT/('build/civic-qa/native-024' if old else 'build/civic-qa/native')
  im=v.shoot(v.scene(key),eye,aim,fov,700,438);canvas.paste(im,(col*708,50+row*490))
 draw.text((10,50+row*490+444),key.upper()+' / '+label,fill='#D4E5DC',font=small)
canvas.save(out/'plates/matched-original-interiors.jpg',quality=89)
(out/'same-camera.json').write_text(json.dumps({k:dict(eye=x[0],target=x[1],fov=x[2]) for k,x in shots.items()},indent=2)+'\n')
