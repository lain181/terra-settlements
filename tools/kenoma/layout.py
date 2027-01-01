# Measure word-wrap against the local game's bitmap glyphs without exporting them.
import json,sys,zipfile,io
from pathlib import Path
from PIL import Image
w={' ':4}
with zipfile.ZipFile(sys.argv[1]) as client:
 for p in json.loads(client.read('assets/minecraft/font/include/default.json'))['providers']:
  if p['type']!='bitmap':continue
  im=Image.open(io.BytesIO(client.read('assets/minecraft/textures/'+p['file'].split(':')[1]))).convert('RGBA').getchannel('A')
  h=im.height//len(p['chars']);d=im.width//len(p['chars'][0])
  for y,row in enumerate(p['chars']):
   for x,c in enumerate(row):
    r=im.crop((x*d,y*h,x*d+d,y*h+h)).getbbox()
    if r:w.setdefault(c,round(r[2]*p.get('height',8)/h)+1)
def rows(s):
 n=0
 for par in s.split('\n'):
  l=0;n+=1
  for word in par.split(' '):
   a=sum(w.get(c,9) for c in word)
   assert a<=114,(word,a)
   if l+a>114:n+=1;l=0
   l+=a+4
 return n
failures=[]
for lang in ('ru_ru','en_us'):
 table=json.loads((Path(__file__).parents[2]/'src/main/resources/assets/terra_settlements/lang'/(lang+'.json')).read_text())
 t={k.split('kenoma.')[1]:v for k,v in table.items() if k.startswith('terra_settlements.kenoma.')}
 t['destination']=t['tiers.2']+' · '+t['sites.3']+'\n\nX  -29999999\nY  319\nZ  -29999999\n\n'+t['notice.2']
 print(lang,len(t),sorted([(rows(v),k) for k,v in t.items()],reverse=True)[:9])
 for k,v in t.items():
  if rows(v)>14: failures.append((lang,k,rows(v)))
if failures: raise SystemExit(f"Book pages exceed 14 lines at 114 pixels: {failures}")
