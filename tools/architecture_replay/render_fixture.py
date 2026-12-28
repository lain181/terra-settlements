#!/usr/bin/env python3
"""Block-faithful shape preview of the generator's own fixture placements, not a game screenshot."""
import csv,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent
C={'cobblestone':(133,128,118),'stone_bricks':(159,153,140),'cobbled_deepslate':(79,78,82),'deepslate_tiles':(72,73,78),'deepslate_bricks':(83,83,86),'polished_andesite':(152,150,146),'polished_deepslate':(79,80,83),'mossy_stone_bricks':(120,132,108),'mossy_cobblestone':(118,130,105),'andesite':(147,146,139),'stone':(142,140,132),'tuff':(123,128,117),'tuff_bricks':(125,130,120),'mud_bricks':(138,106,82),'calcite':(238,232,218),'chiseled_stone_bricks':(153,154,146),'bricks':(175,97,62),'red_nether_bricks':(122,57,51),'snow':(241,245,249),'snow_block':(241,245,249),'moss_block':(99,135,62),'moss_carpet':(99,135,62),'spruce_planks':(146,105,66),'spruce_log':(98,73,46),'oak_planks':(180,147,98),'oak_log':(117,84,54),'dark_oak_planks':(90,65,41),'dark_oak_log':(79,55,34),'stripped_spruce_log':(153,112,68),'stripped_dark_oak_log':(100,77,50),'birch_planks':(214,191,148),'stripped_birch_log':(203,175,122),'white_terracotta':(231,213,193),'light_gray_terracotta':(187,179,174),'light_blue_terracotta':(157,171,172),'brown_terracotta':(145,102,77),'red_terracotta':(173,92,67),'yellow_terracotta':(220,172,90),'orange_terracotta':(201,119,63),'white_wool':(237,229,212),'red_wool':(173,57,45),'blue_wool':(60,111,163),'purple_wool':(131,72,151),'green_wool':(76,125,58),'yellow_wool':(229,190,69),'glass_pane':(116,188,199),'blue_stained_glass_pane':(79,124,186),'yellow_stained_glass_pane':(223,176,73),'lantern':(243,175,70),'water':(75,135,181),'bell':(213,168,60),'barrel':(157,109,66),'chest':(177,130,73),'hay_block':(204,171,72),'flower_pot':(148,95,66),'potted_poppy':(177,68,64),'potted_spruce_sapling':(74,113,61)}
SKIP={'air','cave_air','void_air'}
def col(n,pos,shade):
    k=n
    if n.endswith(('_stairs','_slab','_door','_trapdoor','_fence','_wall','_wall_sign')):
        k=n.rsplit('_',1)[0].replace('_wall','')
        if k in ('spruce','dark_oak','birch','oak','mangrove','cherry','acacia','jungle'):k+='_planks'
        if k in ('stone_brick','deepslate_tile','deepslate_brick','mud_brick','brick','tuff_brick','red_nether_brick'):k+='s'
    base=C.get(k,C.get(n,(159,143,118)))
    v=((pos[0]*8191)^(pos[1]*1711)^(pos[2]*6551))%13-6
    return tuple(max(0,min(255,round((q+v)*shade))) for q in base)
def shape(n,p):
    whole=(0,0,0,1,1,1)
    if n.endswith('_stairs'):
        top=p.get('half')=='top';d=.5 if top else 0;e=0 if top else .5;q=p.get('facing','north')
        return (0,d,0,1,d+.5,1), {'north':(0,e,0,1,e+.5,.5),'south':(0,e,.5,1,e+.5,1),'east':(.5,e,0,1,e+.5,1),'west':(0,e,0,.5,e+.5,1)}[q]
    if n.endswith('_slab'):
        return ((0,.5,0,1,1,1),) if p.get('type')=='top' else ((0,0,0,1,.5,1),) if p.get('type')!='double' else (whole,)
    if n=='snow':return ((0,0,0,1,int(p.get('layers','1'))/8,1),)
    if n.endswith('_pane') or n.endswith('_fence') or n=='iron_bars':
        pane=not n.endswith('_fence');j,t=(.44,.56) if pane else (.38,.62)
        out=[(j,0,j,t,1,t)]
        for y1,y2 in ([(0,1)] if pane else [(.3,.48),(.71,.89)]):
            for d,rect in {'north':(j,y1,0,t,y2,j),'south':(j,y1,t,t,y2,1),'west':(0,y1,j,j,y2,t),'east':(t,y1,j,1,y2,t)}.items():
                if p.get(d)=='true':out.append(rect)
        return tuple(out)
    if n.endswith(('_door','_trapdoor','_wall_sign')):
        wall=n.endswith('_wall_sign');d=.1 if not wall else .06; y,h=(.32,.82) if wall else (0,1)
        if n.endswith('_trapdoor') and p.get('open')!='true':return ((0,.9 if p.get('half')=='top' else 0,0,1,1 if p.get('half')=='top' else .1,1),)
        return ({'north':(0,y,1-d,1,h,1),'south':(0,y,0,1,h,d),'west':(1-d,y,0,1,h,1),'east':(0,y,0,d,h,1)}[p.get('facing','north')],)
    if n.endswith('_wall'):return ((.23,0,.23,.77,1,.77),)
    if n=='lantern':return ((.3,.04,.3,.7,.56,.7),(.43,.56,.43,.57,.69,.57))
    if n.startswith('potted_'):return ((.28,0,.28,.72,.48,.72),(.33,.48,.33,.67,.91,.67))
    if n.endswith('_bed'):return ((.04,0,.04,.96,.58,.96),)
    if n.endswith('_carpet'):return ((0,0,0,1,.065,1),)
    if n=='bell':return ((.25,.25,.25,.75,.9,.75),)
    if n=='water':return ((0,0,0,1,.92,1),)
    return (whole,)
def render(cells,scale):
    polys=[]
    # Raised three-quarter front view. Real placed block states supply every box.
    def proj(x,y,z):return ((x+z)*.88*scale,(x-z)*.40*scale-y*scale)
    full=((0,0,0,1,1,1),)
    data={pos:(n,shape(n,p)) for pos,(n,p) in cells.items() if n not in SKIP}
    for (x,y,z),(n,boxes) in data.items():
        for xa,ya,za,xb,yb,zb in boxes:
            lo=x+xa,y+ya,z+za;hi=x+xb,y+yb,z+zb
            cx,cy,cz=((a+b)/2 for a,b in zip(lo,hi))
            sides=(((1,0,0),(1,0,0),(1,1,0),(1,1,1),(1,0,1),.76),
                   ((0,0,-1),(0,0,0),(0,1,0),(1,1,0),(1,0,0),.91),
                   ((0,1,0),(0,1,0),(1,1,0),(1,1,1),(0,1,1),1.08))
            for normal,*face,shade in sides:
                dx,dy,dz=normal; adj=data.get((x+dx,y+dy,z+dz))
                if boxes==full and adj and adj[1]==full:continue
                points=[proj(*[hi[i] if a else lo[i] for i,a in enumerate(e)]) for e in face]
                depth=cx-cz+cy*.74+((dx-dz)*.1+dy*.085)
                polys.append((depth,points,col(n,(x,y,z),shade)))
    xs=[x for _,p,_ in polys for x,y in p];ys=[y for _,p,_ in polys for x,y in p]
    x0,y0=min(xs),min(ys)
    im=Image.new('RGBA',(math.ceil(max(xs)-x0)+14,math.ceil(max(ys)-y0)+14),(0,0,0,0))
    D=ImageDraw.Draw(im)
    for _,points,c in sorted(polys,key=lambda v:v[0]):
        D.polygon([(round(x-x0+7),round(y-y0+7)) for x,y in points],fill=c)
    return im

def open_model(key,scale):
    data={}
    with (P/'fixtures'/f'{key}.csv').open() as f:
        for x,y,z,name,props in csv.reader(f):
            data[int(x),int(y),int(z)]=name,dict(v.split('=',1) for v in props.split(';') if '=' in v)
    return render(data,scale)

if __name__=='__main__':
    W,H=1800,1770
    im=Image.new('RGB',(W,H),(24,34,41));D=ImageDraw.Draw(im)
    font=lambda b,n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
    D.text((42,24),'TERRA SETTLEMENTS  /  Новая архитектура',font=font(True,41),fill=(238,236,218))
    D.text((44,83),'Действительные блоки Java-генератора, тестовое размещение · не скриншоты игры',font=font(False,22),fill=(170,199,194))
    def panel(key,name,x,y,w,h,scale,note=''):
        D.rounded_rectangle((x,y,x+w,y+h),15,fill=(44,60,67))
        a=open_model(key,scale);a.thumbnail((w-32,h-92))
        im.paste(a,(x+(w-a.width)//2,y+12+(h-92-a.height)//2),a)
        D.text((x+16,y+h-73),name,font=font(True,23),fill=(238,236,218))
        text=(P/'fixtures'/f'{key}.txt').read_text().replace('blocks','бл.')
        D.text((x+16,y+h-35),text+'  '+note,font=font(False,18),fill=(164,198,194))
    panel('old','0.2.0 · Старый городской дом',40,133,842,565,14)
    panel('new','0.3.0 · Новый городской дом',900,133,860,565,14)
    for i,(key,name) in enumerate([('merchant','Торговый дом'),('inn','Трактир'),('fishery','Рыбацкий дом'),('snow','Зимний коттедж'),('chapel','Каменная часовня'),('smithy','Кузница')]):
        panel(key,name,40+(i%3)*578,714+(i//3)*505,557,485,13)
    D.text((42,1740),'Сравнение моделей одной строительной системы, в одинаковом базовом масштабе верхнего ряда.',font=font(False,17),fill=(164,198,194))
    im.save(P/'Terra-Settlements-v030-fixture-atlas.png')
