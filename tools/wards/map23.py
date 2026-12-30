"""Print plan from the placed street cells and the actual building floor masks."""
from inspect22 import load,world,blueprint
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle,Circle
from matplotlib.colors import to_rgb
paper='#f7f5ef';ink='#163b38';teal='#226f67';terracotta='#bb603e';brown='#805236'
green='#44805c';gold='#d6b369';road='#fffaf0';muted='#4d645d'
f=plt.figure(figsize=(14,18),dpi=166,facecolor=paper)
def font(size,bold=True):
 return FontProperties(fname='/usr/share/fonts/truetype/artifacts/manrope/Manrope_'+('700Bold' if bold else '400Regular')+'.ttf',size=size)
def label(x,y,msg,size,bold=True,col=ink):
 f.text(x,1-y,msg,fontproperties=font(size,bold),color=col,va='top')
label(.039,.024,'TERRA  SETTLEMENTS     /     0.23.0',14,True,teal)
label(.037,.05,'От площади до полей',39)
label(.04,.104,'План столицы с 155 жилыми домами. Светлые линии показывают улицы и подходы к дверям.',14.6,False,muted)
ax=f.add_axes([.04,.15,.92,.92*14/18])
ax.axis('off')
rows=load('build/plain_0.tsv')
img=np.empty((259,259,3));img[:]=to_rgb('#ced9b9')
for role,x,y,z,r,w,d,res,bp in rows:
 if role==12:
  color=road
  if max(abs(x),abs(z))<=22:color='#e4d1ae' if r==1 else '#fff8e1'
 elif role==30:color={5:gold,6:'#bbbe62',7:'#a6b763',8:'#6da19b',9:'#c2a86c'}[r]
 else:continue
 img[z+129,x+129]=to_rgb(color)
ax.imshow(img,interpolation='nearest',extent=[-129.5,129.5,129.5,-129.5])
legend={23:(1,'Собор'),32:(2,'Дворец правительства'),31:(3,'Суд'),24:(4,'Торговая гильдия'),7:(5,'Крытый рынок'),33:(6,'Парк')}
for role,x,y,z,r,w,d,res,bp in rows:
 if bp=='-' or role==35:continue
 if role==39 and 'stall' not in bp:
  ax.add_patch(Circle(world(x,z,r,0,2),2.25,fc=green,ec='#357349',lw=.35));continue
 if role==34:
  ax.add_patch(Circle((0,0),4.8,fc='#72a6ae',ec=teal,lw=1.4));ax.add_patch(Circle((0,0),1.5,fc=paper));continue
 model,side=blueprint(bp)
 pts=np.array([world(x,z,r,u*side,v) for u,v in model['floor_mask']])
 a,b=pts.min(axis=0)-.5;c,d=pts.max(axis=0)+.5
 col=green if role==33 else teal if role in legend else brown if '_croft_' in bp else '#d89547' if role==39 else terracotta
 ax.add_patch(Rectangle((a+.29,b+.32),c-a-.58,d-b-.64,fc=col,edgecolor='#402e2255',lw=.45))
 if role in legend:
  ax.text((a+c)/2,(b+d)/2,str(legend[role][0]),ha='center',va='center',color='white',fontproperties=font(18))
 if role in legend or res:
  u,v=world(x,z,r,0,0)
  ax.add_patch(Circle((u,v),.82,fc=road))
ax.plot([-120,-95],[121,121],c=ink,lw=2.6)
ax.text(-107.5,118,'25 блоков',ha='center',va='bottom',fontproperties=font(10),color=ink)
ax.annotate('',xy=(118,-123),xytext=(118,-113),arrowprops=dict(arrowstyle='-|>',color=ink,lw=2))
ax.text(118,-112,'С',ha='center',va='top',color=ink,fontproperties=font(10))
for j,(i,name) in enumerate(legend.values()):
 x=[.041,.382,.736][j%3];y=.868+.032*(j//3)
 label(x,y,str(i),15,True,teal);label(x+.026,y,name,15)
for x,color,name in [(.041,terracotta,'Городские дома'),(.333,brown,'Дома на окраине'),(.635,gold,'Поля'),(.799,green,'Зелень')]:
 f.add_artist(Rectangle((x,.042),.016,.0124,transform=f.transFigure,fc=color))
 label(x+.025,.942,name,13.4,False,muted)
label(.04,.973,'Тестовый рельеф   ·   Белые точки на фасадах обозначают входы. Габариты зданий показаны по основанию.',11,False,muted)
f.savefig('../Terra-Settlements-0.23-Plan.png',facecolor=paper)
