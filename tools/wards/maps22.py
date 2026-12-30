"""Four reproducible site plans made directly from Survey.java TSV coordinates."""
from inspect22 import load,world,Counter,blueprint
from pathlib import Path
import numpy as np, matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle,Circle
from scipy.ndimage import distance_transform_edt
f=plt.figure(figsize=(15.5,21.5),dpi=164,facecolor='#f7f5ef')
ink='#173c3a';green='#207466';muted='#47625e';paper='#f7f5ef'
clay='#ce784e';teal='#267974';dark='#304b62';road='#fffaf0';park='#71a374';wheat='#d0b16b';umber='#95715a'
def font(size,strong=True):
 return FontProperties(fname='/usr/share/fonts/truetype/artifacts/manrope/Manrope_'+('700Bold' if strong else '400Regular')+'.ttf',size=size)
def label(x,y,msg,size,strong=True,color=ink,**kw):
 f.text(x,1-y,msg,fontproperties=font(size,strong),color=color,va='top',**kw)
label(.04,.023,'TERRA  SETTLEMENTS      /      0.22.0                                        ГРАДОСТРОИТЕЛЬСТВО     ·     02',14,color=green)
label(.038,.048,'Городские стены и кварталы',40)
label(.04,.093,'Слева версия 0.21, справа 0.22. В каждой паре одинаковые условия и сид планировщика.',16,False,muted)
def draw(path,x0,y0,name,sub,coast=False,alpine=False):
 rows=load('build/'+path+'.tsv')
 ids=Counter(r[8] for r in rows if r[7]);total=sum(ids.values());n=len(ids);peak=max(ids.values())
 height=170 if coast else 222
 width=222
 h=.447*15.5/21.5*height/width
 label(x0,y0,name,21)
 label(x0,y0+.023,sub+'   /   домов  '+str(total)+'   ·   шаблонов  '+str(n)+'   ·   макс. копий  '+str(peak),13.7,False,muted)
 ax=f.add_axes([x0,1-y0-.046-h,.447,h])
 left=-111;top=-110 if coast else -111
 z,x=np.mgrid[top:top+height,left:left+width]
 elevation=(.085 if alpine else .023)*z+1.6*np.sin(x/22)
 bg=np.zeros((height,width,3))+to_rgb('#d7dfc6')
 bg+=np.tanh(elevation/6)[:,:,None]*np.array([.069,.033,.016])
 if coast:
  water=z>=33+np.trunc(4*np.sin(x/26))
  layer=distance_transform_edt(water)
  bg[water]=to_rgb('#92c4cb')
  bg[water&(layer<7)]=to_rgb('#a6d4d1')
  bg[water&(layer<2)]=to_rgb('#c1dfd5')
  bg[(~water)&(distance_transform_edt(~water)<=2)]=to_rgb('#e7daba')
  elevation[water]=np.nan
 rd=np.zeros((height,width),bool)
 for t,i,y,j,r,w,d,res,bp in rows:
  if t==12:rd[j-top,i-left]=True
  if t==30:bg[j-top,i-left]=to_rgb({8:'#70aeb8',9:'#a39057',7:'#bf9c57'}.get(r,wheat))
 bg[(distance_transform_edt(~rd)<1.3)&(~rd)]*=.93
 bg[rd]=to_rgb(road)
 for t,i,y,j,r,w,d,res,bp in rows:
  if t in [36,37,38] and bp!='-':
   m,sign=blueprint(bp)
   for u,v in m['floor_mask']:
    a,b=world(i,j,r,u*sign,v)
    bg[b-top,a-left]=to_rgb('#6b797f' if t==36 else '#394f62')
  if t==39 and 'stall' in bp:
   for u in range(-2,3):
    for v in range(5):
     a,b=world(i,j,r,u,v)
     bg[b-top,a-left]=to_rgb('#b43950' if u%2==0 else '#fff9de')
 ax.imshow(bg,interpolation='nearest',extent=(left-.5,left+width-.5,top+height-.5,top-.5))
 ax.contour(x,z,np.where(rd,np.nan,elevation),levels=np.arange(-12,12,1),linewidths=.56,colors='#66856c',alpha=.31)
 for t,i,y,j,r,w,d,res,bp in rows:
  if t in (12,30,35,11,36,37,38) or t==39 and "stall" in bp:continue
  if t==39:
   ax.add_patch(Circle((i,j),1.8,facecolor='#55885c',edgecolor=paper,lw=.45))
   continue
  a,b=world(i,j,r,0,(d-1)/2)
  if r%2:w,d=d,w
  color=clay if t in [13,29] else teal if res else park if t==33 else umber if t in [5,8,10,21,22,28] else '#76828a' if t in [36,37,38] else dark
  ax.add_patch(Rectangle((a-w/2+.45,b-d/2+.62),w,d,fc='#233d39',ec='none',alpha=.19))
  ax.add_patch(Rectangle((a-w/2,b-d/2),w,d,fc=color,ec='#f9f1df',lw=.55))
  if res:
   px,pz=world(i,j,r,0,0)
   ax.add_patch(Circle((px,pz),.71,color='#fff4c9',lw=0))
  symbol={24:'Р',23:'Х',7:'Т',40:'З',34:'Ф'}.get(t)
  if symbol:ax.text(a,b,symbol,color=road,ha='center',va='center',fontproperties=font(10.4))
 ax.set_ylim(top+height-.5,top-.5);ax.set_xlim(left-.5,left+width-.5);ax.axis('off')
 ax.plot([left+7,left+27],[top+height-7]*2,color=ink,lw=2,solid_capstyle='butt')
 ax.text(left+7,top+height-10,'20 блоков',fontproperties=font(9.5),color=ink)
draw('v21/VALLEY12345',.04,.119,'Крепость  ·  прежняя стена','0.21  ·  12345')
draw('VALLEY12345',.513,.119,'Крепость  ·  новый контур','0.22  ·  12345')
draw('v21/VALLEY654',.04,.507,'Долина  ·  до расширения','0.21  ·  654')
draw('VALLEY654',.513,.507,'Долина  ·  торговые ряды','0.22  ·  654')
for x,c,s in zip([.04,.155,.394,.574,.735,.84],[clay,teal,dark,umber,park,road],['Жильё','Лавки и мастерские','Общие здания','Хозпостройки','Парки','Улицы']):
 f.patches.append(Rectangle((x,.093),.016,.0124,fc=c,ec='#c5c8bb',lw=.55,transform=f.transFigure))
 label(x+.022,.893,s,13.6)
label(.04,.924,'Р   Ратуша          Х   Храм          Т   Рынок          З   Замок          Ф   Фонтан          •   Вход в жилой дом',14,True,green)
label(.04,.954,'На схемах показаны размеры зданий без свесов крыш. Полосатые метки обозначают уличные прилавки.',13.5,False,muted)
f.savefig('../Terra-Settlements-0.22-Cities.png')
