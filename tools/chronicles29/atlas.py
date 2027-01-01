"""Maps in local world coordinates and a field guide to the captured site.
Supply baseline and candidate directories, render directory, output folder.
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageColor
from scipy.ndimage import gaussian_filter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plains27'))
from check import model,project,read
before,current,art,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
paper='#f7f3e8';ink='#183932';muted='#4a6558';red='#b54027';green='#398046';blue='#375594';gold='#be8b4e'
F=Path('/usr/share/fonts/truetype/artifacts/manrope')
def font(s,b):
    f=F/('Manrope_700Bold.ttf' if b else 'Manrope_400Regular.ttf')
    return ImageFont.truetype(str(f) if f.exists() else ('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),s)
def text(x,y,t,size,c=ink,b=True,a='lt'):
    d.text((x,y),t,font=font(size,b),fill=c,anchor=a)
def line(y):
    d.line((72,y,2088,y),fill='#b5bdb1',width=2)
def terrain(file,base=None,detail=False):
    grid=np.fromfile(file.parent/(file.stem.split('_')[0]+'.bin'),dtype='>i2').reshape(301,301,2)
    h=grid[:,:,0].astype(float);water=grid[:,:,1]>h
    g=gaussian_filter(h,1.4);v,u=np.gradient(g)
    shade=(u*12+v*14-np.hypot(u,v)*7).clip(-42,30)
    ground=np.where((g>86)[:,:,None],[178,175,149],[188,205,163])+shade[:,:,None]
    ground+=np.minimum(14,(g-76))[:,:,None]*.6
    ground[(g%5<.4)&(np.hypot(u,v)>.18)]-=9
    ground[water]=[114,176,183]
    rows=list(read(file)); old={b[1:4] for b in read(base) if b[7]} if base else None
    def paint(i,j,c):ground[150+j,150+i]=ImageColor.getrgb(c)
    for role,i,h,j,r,w,depth,res,n,k in rows:
        if role in [12,30]:paint(i,j,'#fff9e6' if role==12 else '#d3ac63')
    homes=0
    for role,i,h,j,r,w,depth,res,n,k in rows:
        if role in (12,30,47) or n=='-':continue
        if res:homes+=1
        if 'lamp' in n or 'street_tree' in n:continue
        colour=('#547568' if detail else '#1e4a43')
        if old is not None and res and (i,h,j) not in old:colour='#be542c'
        if n.startswith('v29_story_'):colour=ink if detail else blue
        for a,b in model(n)['floor_mask']:
            px,pz=project(n,i,j,r,a,b)
            paint(px,pz,colour)
    return Image.fromarray(ground.clip(0,255).astype('uint8')),homes

im=Image.new('RGB',(2160,3770),paper);d=ImageDraw.Draw(im)
text(72,57,'TERRA  SETTLEMENTS     /     0.28   →   0.29',30,muted)
text(2088,57,'СРАВНЕНИЕ ПЛАНОВ     /     СЕВЕР ВВЕРХУ',28,muted,True,'rt')
text(70,126,'Как изменились три города',85)
for x,c,t in [(76,'#1e4a43','Застройка'),(388,'#be542c','Новый адрес дома'),(850,blue,'Места истории'),(1256,'#fff9e6','Улицы'),(1507,'#d3ac63','Поля'),(1746,'#72b0b7','Вода')]:
    d.rectangle((x,266,x+34,300),c,outline=muted)
    text(x+48,267,t,32)
for i,(stem,title) in enumerate([('native_12345_1','01     Рельеф Minecraft    /    Сид 12345    /    X 13 784    Z 21 784'),
                     ('flat_3_0','02     Столица на равнине    /    Тестовый рельеф    /    Сид 3'),
                     ('bay_5_0','03     Город у залива    /    Тестовый рельеф    /    Сид 5')]):
    y=355+i*1099;line(y)
    text(72,y+29,title,39)
    a=before/(stem+'.tsv')
    for j,f in enumerate((a,current/a.name)):
        picture,count=terrain(f,a if j else None)
        if not j:total=count
        x=72+j*1020
        text(x,y+105,'0.28' if not j else '0.29',35,muted)
        text(x+988,y+103,'Жилых домов    '+str(count)+(f'    (+{count-total})' if j else ''),36,red if j else ink,True,'rt')
        # Keep equal x/z pitch. Survey includes the full 265-block outer zone.
        crop=picture.crop((7,13,293,287)).resize((955,915),Image.Resampling.NEAREST)
        im.paste(crop,(x+18,y+165))
        d.rectangle((x+44,y+987,x+262,y+1058),fill=paper)
        text(x+153,y+999,'50 блоков',25,ink,True,'mt')
        d.rectangle((x+70,y+1040,x+236,y+1044),fill=ink)
line(3656)
text(72,3692,'Оранжевым выделены дома с новой точкой входа. Прирост учитывает и те адреса, которые исчезли.',31,muted,False)
im.save(out/'Terra-Settlements-0.29-Plans.png',optimize=True)

stem='native_12345_1';p=current/(stem+'.tsv')
im=Image.new('RGB',(2160,3000),paper);d=ImageDraw.Draw(im)
text(75,61,'TERRA  SETTLEMENTS     /     0.29',31,muted)
text(2085,61,'МАРШРУТ    /    СИД 12345',31,muted,True,'rt')
line(126)
text(68,166,'Старый Постоялый Двор',100)
pic=Image.open(art/(stem+'.png')).convert('RGBA')
pic=pic.resize((2016,round(pic.height*2016/pic.width)),Image.Resampling.LANCZOS)
im.paste(pic,(72,290),pic)
text(78,400,'«Под дверью третью ночь лежит',51)
text(78,472,'запечатанное письмо. Адрес мой,',51)
text(78,544,'почерк матери. Мать умерла ещё',51)
text(78,616,'до постройки этого дома».',51)
text(79,732,'ИЗ ЗАПИСИ ХОЗЯЙКИ ДВОРА',28,muted)
for i,(name,col) in enumerate([('Старые ворота',red),('Зерновая лавка',green),('Башня архива',blue)]):
    x=483+590*i
    text(x,1870,str(i+1)+'    '+name,43,col,True,'mt')
line(1965)
# Plot every actual flat inlay using the ordered x/z coordinate system of
# the captured 301-square tile. Three dots with numbers mark the thresholds.
image,_=terrain(p,detail=True)
left=-21;top=-10;span=101;scale=9;xx=74;yy=2013
image=image.crop((150+left,150+top,150+left+span,150+top+span))
im.paste(image.resize((span*scale,span*scale),Image.Resampling.NEAREST),(xx,yy))
def pt(x,z):return (xx+(x-left+.5)*scale,yy+(z-top+.5)*scale)
def dot(x,z,r,c):
    a,b=pt(x,z)
    d.ellipse((a-r,b-r,a+r,b+r),fill=c,outline=paper,width=3)
    return a,b
for line0 in p.with_suffix('.tiles').read_text().splitlines():
    x,z,t=map(int,line0.split())
    assert left<=x<left+span and top<=z<top+span
    dot(x,z,9,[red,green,blue][t-10])
a,b=dot(0,0,23,ink);text(a,b-2,'0',29,paper,True,'mm')
text(1051,2018,'Как пройти',61)
text(1053,2116,'С площади иди по красным плиткам.',37,ink,False)
text(1053,2173,'Записки лежат в бочках слева от входов.',37,ink,False)
text(1053,2270,'0    Площадь     /     X 13 784     Z 21 784',35)
names=['Красное знамя','Зелёный навес','Синий флаг']
for i,row in enumerate(p.with_suffix('.trail').read_text().splitlines()):
    name,x,y,z,r,table=row.split();x,y,z=map(int,(x,y,z))
    col=(red,green,blue)[i];a,b=dot(x,z,26,col)
    text(a,b-2,str(i+1),32,paper,True,'mm')
    text(1053,2353+i*144,str(i+1)+'    '+names[i],42,col)
    text(1121,2418+i*144,f'X {13784+x:,}      Y {y}      Z {21784+z:,}'.replace(',',' '),36,ink,False)
text(1052,2822,'Север вверху. Координаты входов взяты',33,muted,False)
text(1052,2871,'из тестового плана на сохранённом рельефе.',33,muted,False)
im.save(out/'Terra-Settlements-0.29-Walk.jpg',quality=95,subsampling=0)
