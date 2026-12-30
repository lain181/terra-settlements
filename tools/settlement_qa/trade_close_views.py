#!/usr/bin/env python3
"""Three identical-camera before/after interior views of the nearest actual
weaver, smith and baker in the matched 13784/21784 seed-12345 worlds.
World blocks only; vanilla model+texture rasterizer. Not GPU screenshots."""
import argparse,json,os,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('control',type=Path);p.add_argument('candidate',type=Path);p.add_argument('receipt',type=Path);p.add_argument('client',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
os.environ['MC_CLIENT_JAR']=str(a.client.resolve())
from occupied_trades import pos
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'architecture_replay'))
from texture_preview import render
from mca_reader import block,chunk
from PIL import Image,ImageDraw,ImageFont
D=json.loads((Path(__file__).resolve().parents[1]/'architecture_replay/vanilla-defaults.json').read_text())
MODEL=json.loads(a.receipt.read_text());paper=(236,232,224);ink='#262921'
def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'):
        if Path(f).is_file():return ImageFont.truetype(f,size)
    return ImageFont.load_default()
ww,hh=435,256;sheet=Image.new('RGB',(ww*3+32,hh*2+166),paper);draw=ImageDraw.Draw(sheet)
draw.text((10,5),'РАБОЧИЕ КОМНАТЫ / СИД 12345',fill=ink,font=font(20))
draw.text((10,36),'Сверху: контроль без запасов. Снизу: те же камеры и сохранённые комнаты с запасами.',fill=ink,font=font(15))
RU={'weaver':('Ткач','ткацкий станок'),'smith':('Кузнец','плавильная печь и наковальня'),'baker':('Пекарь','коптильня и сено')}
cameras=[]
for ci,e in enumerate(MODEL['candidate']['examples']):
    trade=e['trade'];u,v={'weaver':(1,5),'smith':(2,5),'baker':(1,5)}[trade]
    draw.text((10+ci*(ww+5),60),RU[trade][0]+': '+RU[trade][1],fill=ink,font=font(15))
    for ri,(source,where) in enumerate([('control',a.control),('candidate',a.candidate)]):
        reg=where/'smoke-world/dimensions/minecraft/overworld/region'
        q=MODEL[source]['examples'][ci]
        assert q['id']==e['id'] and q['origin']==e['origin']
        X,Y,Z=q['origin'];pp=next(p for p in chunk(reg,13784//16,21784//16)['structures']['starts']['terra_settlements:city']['Children'] if p.get('BlueprintId')==q['id'] and (p['X'],p['Y'],p['Z'])==(X,Y,Z))
        for h in (1,2):assert block(reg,*pos(pp,u,h,v))[0] in ('minecraft:air','minecraft:cave_air')
        assert block(reg,*pos(pp,u,0,v))[0] not in ('minecraft:air','minecraft:cave_air','minecraft:water')
        xx,yy,zz=pos(pp,u,0,v);eye=(xx+.5,yy+2.62,zz+.5)
        wx,wy,wz=q['workplaces'][0]['xyz'];sx,sy,sz=e['stocks'][0]['xyz'];aim=((wx+sx)/2+.5,(wy+sy)/2+.63,(wz+sz)/2+.5)
        cells={}
        for lx in range(-pp['W']//2-2,pp['W']//2+3):
            for lz in range(-3,pp['D']+3):
                for h in range(-1,15):
                    address=pos(pp,lx,h,lz);ch=chunk(reg,address[0]//16,address[2]//16)
                    assert ch and ch.get('Status') in ('full','minecraft:full')
                    name,pr=block(reg,*address);name=name.rsplit(':',1)[-1]
                    if name in ('air','void_air','cave_air'):continue
                    cells[address]=name,D.get(name,{})|pr
        img,faces=render(cells,eye,aim,W=ww,H=hh,fov=85);sheet.paste(img,(10+ci*(ww+5),85+ri*(hh+6)))
        cameras.append({'role':trade,'source':source,'eye':eye,'aim':aim,'faces':faces,'width':ww,'height':hh,'fov':85})
    draw.text((10+ci*(ww+5),hh*2+97),' / '.join(str(n) for n in e['origin']),fill=ink,font=font(15))
draw.text((10,hh*2+132),'Реконструкция из нативных MCA и моделей Minecraft 26.3. Без мобов, клиентского света и шейдеров.',fill=ink,font=font(14))
a.out.parent.mkdir(parents=True,exist_ok=True);sheet.save(a.out,quality=89);a.out.with_suffix('.json').write_text(json.dumps(cameras,indent=2)+'\n')
