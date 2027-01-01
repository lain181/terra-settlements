"""Draw two comparative terrain/footprint surveys. No invented plots."""
from check import *
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageColor
from scipy.ndimage import gaussian_filter
F=Path('/usr/share/fonts/truetype/artifacts/manrope')
def font(s,b):
    f=F/('Manrope_700Bold.ttf' if b else 'Manrope_400Regular.ttf')
    name=str(f) if f.exists() else ('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')
    return ImageFont.truetype(name,s)
bg='#f6f3eb';ink='#162f2b';muted='#465f58';fresh='#b64823';prev='#264944';gold='#ccae67';blue='#77bac4';stone='#fff8e0'
im=Image.new('RGB',(1914,2442),bg);d=ImageDraw.Draw(im)
def text(x,y,t,size,color=ink,b=True,a='lt'):d.text((x,y),t,font=font(size,b),fill=color,anchor=a)
text(60,47,'TERRA SETTLEMENTS     /     0.26   →   0.27',26,muted)
text(60,106,'Как город растёт вдоль равнины',64)
for i,(c,n) in enumerate([(prev,'Постройки'),(fresh,'Новые дома'),(stone,'Дороги'),(gold,'Поля'),(blue,'Вода')]):
    x=[64,334,640,861,1045][i];d.rectangle((x,209,x+28,237),c,outline=muted)
    text(x+43,210,n,27,muted)
text(1854,211,'Одинаковый масштаб в каждом ряду',25,muted,False,'rt')
def panel(file,x,y,base,tag):
    name=file.stem
    grid=np.fromfile(file.parent/(name.split('_')[0]+'.bin'),dtype='>i2').reshape(301,301,2)
    h=grid[:,:,0].astype(float);water=grid[:,:,1]>h
    g=gaussian_filter(h,1.4);v,u=np.gradient(g)
    shade=(u*12+v*14-np.hypot(u,v)*7).clip(-42,30)
    ground=np.where((g>86)[:,:,None],[178,175,149],[188,205,163])+shade[:,:,None]
    ground+=np.minimum(14,(g-76))[:,:,None]*.6
    ground[(g%5<.4)&(np.hypot(u,v)>.18)]-=9
    ground[water]=ImageColor.getrgb(blue)
    rows=list(read(file)); old={b[1:4] for b in read(base) if b[7]}
    def paint(i,j,c):ground[150+j,150+i]=ImageColor.getrgb(c)
    homes=0;added=0
    for role,i,h,j,r,w,depth,res,n,k in rows:
        if role in [12,30]:paint(i,j,stone if role==12 else gold)
    for role,i,h,j,r,w,depth,res,n,k in rows:
        if role in (12,30,47) or n=='-':continue
        new=res and (i,h,j) not in old
        if res:homes+=1;added+=new
        if 'lamp' in n or 'street_tree' in n:continue
        for a,b in model(n)['floor_mask']:
            px,pz=project(n,i,j,r,a,b)
            paint(px,pz,fresh if new else prev)
    t=Image.fromarray(ground.clip(0,255).astype('uint8')[3:-3,3:-3]).resize((882,882),Image.Resampling.NEAREST)
    im.paste(t,(x,y+65))
    text(x,y+5,tag,31)
    text(x+880,y+4,str(homes)+' жилых домов'+('   /   +'+str(added) if added else ''),30,fresh if added else muted,True,'rt')
    d.rectangle((x+22,y+872,x+203,y+927),bg)
    text(x+112,y+879,'50 блоков',21,ink,True,'mt')
    d.rectangle((x+37,y+912,x+186,y+916),ink)
for row,(n,desc) in enumerate([('native_12345_1','01    Рельеф Minecraft   ·   Сид 12345   ·   X 13 784   Z 21 784'),('valley_5_0','02    Узкая долина   ·   Тестовый рельеф   ·   Сид 5')]):
    y=289+row*1041
    text(60,y,desc,31,muted)
    b=Path(sys.argv[1])/(n+'.tsv')
    panel(b,60,y+57,b,'0.26')
    panel(Path(sys.argv[2])/(n+'.tsv'),972,y+57,b,'0.27')
text(60,2404,'Планы генератора. Для верхнего ряда взяты высоты из мира 26.3. Нижний ряд показывает испытание на заданном склоне.',22,muted,False,'ls')
im.save(sys.argv[3])
