#!/usr/bin/env python3
"""Eye-height perspective views from real standable positions in a saved world.
Not Minecraft screenshots: model shapes reconstructed from actual saved block states.
"""
import argparse,math,sys,collections,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from native_close_audit import load,world,rot,b as saved_block,passable,support,role
from mca_reader import chunk,block

from render_fixture import C,col,shape
C.update({'grass_block':(113,153,79),'stone':(119,121,118),'andesite':(141,145,145),'dirt':(128,91,60),'coarse_dirt':(143,106,77),'farmland':(112,78,49),'wheat':(186,159,61),'carrots':(100,148,60),'spruce_leaves':(65,105,63),'oak_leaves':(84,131,69),'birch_leaves':(109,151,82),'packed_mud':(157,122,87),'gravel':(137,133,126),'mossy_cobblestone':(122,130,103),'cobblestone':(155,146,131),'mossy_stone_bricks':(133,143,130),'dirt_path':(174,132,71),'oak_fence_gate':(180,147,98),'spruce_fence_gate':(146,105,66),'chain':(84,82,84),'iron_bars':(115,114,118),'spruce_wall_sign':(149,109,66),'red_sandstone':(184,115,72),'sandstone':(218,192,132),'beetroot':(100,145,56)})
AIR={'air','cave_air','void_air','short_grass','tall_grass','fern','large_fern','bush','dead_bush','leaf_litter','vine','dandelion','poppy','cornflower','oxeye_daisy','allium','azure_bluet','seagrass','tall_seagrass'}
C.update({'furnace':(105,105,106),'blast_furnace':(82,84,86),'smoker':(116,93,67),'smithing_table':(95,83,70),'crafting_table':(153,116,75),'fletching_table':(201,170,113),'stonecutter':(137,137,129),'loom':(169,139,92),'cartography_table':(133,95,58),'bookshelf':(124,92,55),'lectern':(175,133,81),'anvil':(70,72,76),'cauldron':(65,68,70),'decorated_pot':(155,99,69),'flower_pot':(154,98,68),'potted_fern':(87,137,70),'potted_dandelion':(200,167,59),'cake':(229,212,191),'spruce_fence':(146,105,66),'oak_fence':(180,147,98),'red_carpet':(173,57,45),'blue_carpet':(60,111,163),'white_carpet':(237,229,212),'purple_carpet':(131,72,151),'green_carpet':(76,125,58)})
FULL=((0,0,0,1,1,1),)
DIR={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def norm(a):
 d=math.sqrt(dot(a,a));return tuple(x/d for x in a)
def geom(name,p):
    p=dict(p);p.setdefault('facing','north')
    if name.endswith('_stairs'):
        # Non-straight stair corners are represented by partial quadrants.
        high=DIR[p['facing']];left=(high[1],-high[0])
        top=p.get('half')=='top';base_y=.5 if top else 0;upper=0 if top else .5
        rect=[(0,base_y,0,1,base_y+.5,1)];kind=p.get('shape','straight')
        for x in (0,.5):
            for z in (0,.5):
                vec=(x-.25,z-.25);ahead=dot(vec,high)>0;l=dot(vec,left)>0
                keep=ahead if kind=='straight' else ahead and l if kind=='outer_left' else ahead and not l if kind=='outer_right' else ahead or l if kind=='inner_left' else ahead or not l
                if keep:rect.append((x,upper,z,x+.5,upper+.5,z+.5))
        return tuple(rect)
    if name.endswith('_wall') and name!='wall':
        out=[]
        if p.get('up','true')=='true':out.append((.25,0,.25,.75,1.0,.75))
        for d,(x,z) in DIR.items():
            state=p.get(d,'none')
            if state not in ('low','tall'):continue
            y=.875 if state=='low' else 1.0
            out.append((.31 if x>=0 else 0,0,.31 if z>=0 else 0,.69 if x<=0 else 1,y,.69 if z<=0 else 1))
        return tuple(out) or ((.25,0,.25,.75,1,.75),)
    if name.endswith('_fence_gate'):
        if p.get('open')=='true':return ((.06,0,.35,.17,1,.65),(.83,0,.35,.94,1,.65))
        return ((0,.30,.40,1,.48,.60),(0,.70,.40,1,.89,.60)) if p['facing'] in ('north','south') else ((.4,.30,0,.6,.48,1),(.4,.70,0,.6,.89,1))
    if name=='chain':return ((.44,0,.44,.56,1,.56),)
    if name in ('anvil','chipped_anvil','damaged_anvil'):
        return ((.14,0,.19,.86,.27,.81),(.31,.27,.34,.69,.66,.66),(.06,.66,.24,.94,1,.76)) if p['facing'] in ('east','west') else ((.19,0,.14,.81,.27,.86),(.34,.27,.31,.66,.66,.69),(.24,.66,.06,.76,1,.94))
    if name.endswith('cauldron'):
        return ((0,0,0,1,.25,1),(0,.25,0,.13,1,1),(.87,.25,0,1,1,1),(.13,.25,0,.87,1,.13),(.13,.25,.87,.87,1,1))
    if name=='brewing_stand':return ((.14,0,.14,.86,.14,.86),(.44,.14,.44,.56,.95,.56),(.22,.15,.22,.38,.55,.38),(.62,.15,.62,.78,.55,.78))
    if name=='lectern':return ((.12,0,.12,.88,.18,.88),(.30,.18,.3,.7,.72,.7),(.07,.72,.1,.93,1,.9))
    if name=='flower_pot':return ((.32,0,.32,.68,.38,.68),)
    if name=='cake':return ((.07,0,.07,.93,.5,.93),)
    if name=='decorated_pot':return ((.18,0,.18,.82,.16,.82),(.10,.16,.10,.9,.82,.9),(.25,.82,.25,.75,.98,.75))
    if name in ('barrel','chest'):return ((.06,.02,.06,.94,.92,.94),)
    if name=='ladder':
        q=p['facing'];return ({'north':(.08,0,.87,.92,1,.95),'south':(.08,0,.05,.92,1,.13),'east':(.05,0,.08,.13,1,.92),'west':(.87,0,.08,.95,1,.92)}[q],)
    return shape(name,p)
def candidate_eye(reg,p,road):
    bx,by,bz=p['X'],p['Y'],p['Z'];a=p['W']/2;r=p['Rot']
    candidates=[]
    # Only feet with real solid support and head clearance. Prefer an actual
    # planned street; allow accessible compact apron/grass when no long street.
    for u in range(-19,20):
      for v in range(-34,-8):
        if abs(u)>16 or not 11<=math.hypot(u,v)<=35:continue
        x,_,z=world(p,u,0,v);c=chunk(reg,x//16,z//16)
        if not c or c.get('Status') not in ('full','minecraft:full'):continue
        y=road.get((x,z));is_road=y is not None
        if not is_road:
            y=None
            for yy in range(by+5,by-9,-1):
                name=saved_block(reg,(x,yy,z))[0]
                if name in {'grass_block','dirt','coarse_dirt','stone','andesite','cobblestone','mossy_cobblestone','stone_bricks','dirt_path','gravel','packed_mud','spruce_planks','sand','snow_block'} and all(passable(saved_block(reg,(x,yy+k,z))[0]) for k in (1,2)):
                    y=yy;break
        if y is None or not all(passable(saved_block(reg,(x,y+k,z))[0]) for k in (1,2)):continue
        if abs(y-by)>6:continue
        score=abs(v+22)*2+abs(abs(u)-5)*1.5+abs(y-by)*3+(0 if is_road else 9)
        candidates.append([score,(x+.5,y+2.62,z+.5),u,v,is_road])
    assert candidates,('no valid camera',role(p),bx,by,bz)
    candidates.sort(key=lambda t:t[0])
    # Cast sightlines toward four facade points at genuine player eye height.
    # This avoids rendering an intervening tree/wall as a "close-up."
    scored=[]
    for base,eye,u,v,is_road in candidates[:100]:
        count=0
        for du,h in ((0,2),(-a*.75,2),(a*.75,2),(-a*.55,4),(a*.55,4),(0,6),(-a*.55,6),(a*.55,6)):
            target=world(p,du,h,-.5)
            target=(target[0]+.5,target[1]+.5,target[2]+.5)
            dist=math.sqrt(dot(sub(target,eye),sub(target,eye)))
            occ=0
            for t in range(2,max(2,int(dist*2)-4),2):
                k=t/(dist*2)
                xyz=tuple(math.floor(e+k*(f-e)) for e,f in zip(eye,target))
                name=saved_block(reg,xyz)[0]
                if name not in AIR and not passable(name):occ+=1
            count+=occ
        scored.append((base+count*16,eye,is_road,count,u,v))
    _,eye,is_road,occ,u,v=min(scored,key=lambda t:t[0])
    aim=world(p,0,6.6 if role(p) in ('townhouse','inn','guildhall','chapel','merchant','weaver','apothecary') else 4.5,1)
    return eye,(aim[0]+.5,aim[1]+.5,aim[2]+.5),is_road,occ
font=lambda b,n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def render(reg,eye,aim,W=840,H=510,fov=75,far=37):
    forward=norm(sub(aim,eye));right=norm((-forward[2],0,forward[0]));up=norm((-forward[0]*forward[1],1-forward[1]**2,-forward[2]*forward[1]))
    im=Image.new('RGB',(W,H));D=ImageDraw.Draw(im)
    for y in range(H):
        f=y/H;D.line((0,y,W,y),fill=(round(153+67*f),round(192+37*f),round(216+16*f)))
    focal=W/2/math.tan(math.radians(fov/2));cx,cy=W/2,H*.49;cells={}
    centerX,centerZ=round(eye[0]+forward[0]*far*.43),round(eye[2]+forward[2]*far*.43);rad=math.ceil(far*.66)
    for x in range(centerX-rad,centerX+rad+1):
      for z in range(centerZ-rad,centerZ+rad+1):
        ray=(x+.5-eye[0],0,z+.5-eye[2]);depth=dot(ray,forward)
        if depth<-2 or depth>far or abs(dot(ray,right))>depth*.85+5:continue
        c=chunk(reg,x//16,z//16)
        if not c or c.get('Status') not in ('full','minecraft:full'):continue
        filled=0
        for y in range(round(eye[1])+32,round(eye[1])-17,-1):
            t,p=saved_block(reg,(x,y,z))
            if t in AIR:continue
            g=geom(t,p);cells[x,y,z]=(t,g)
            if g==FULL and t not in ('water','glass') and not t.endswith(('_leaves','_log')):filled+=1
            else:filled=0
            if filled==8:break
    def proj(x,y,z):
        a=(x-eye[0],y-eye[1],z-eye[2]);return dot(a,right),-dot(a,up),dot(a,forward)
    def clip(pts):
        res=[]
        for i,b in enumerate(pts):
            a=pts[i-1]
            if (a[2]>.45)!=(b[2]>.45):
                q=(.45-a[2])/(b[2]-a[2]);res.append((a[0]+q*(b[0]-a[0]),a[1]+q*(b[1]-a[1]),.45))
            if b[2]>.45:res.append(b)
        return res
    faces=((((0,0,0),(0,1,0),(0,1,1),(0,0,1)),(-1,0,0),.80),
           (((1,0,1),(1,1,1),(1,1,0),(1,0,0)),(1,0,0),.92),
           (((0,1,0),(1,1,0),(1,1,1),(0,1,1)),(0,1,0),1.08),
           (((0,0,1),(1,0,1),(1,0,0),(0,0,0)),(0,-1,0),.69),
           (((1,0,0),(1,1,0),(0,1,0),(0,0,0)),(0,0,-1),.88),
           (((0,0,1),(0,1,1),(1,1,1),(1,0,1)),(0,0,1),.85))
    polys=[]
    for (x,y,z),(t,boxes) in cells.items():
      for x0,y0,z0,x1,y1,z1 in boxes:
        lo=x+x0,y+y0,z+z0;hi=x+x1,y+y1,z+z1;center=tuple((a+b)/2 for a,b in zip(lo,hi))
        for face,normal,shade in faces:
            if dot(sub(eye,center),normal)<=.5*dot(sub(hi,lo),tuple(abs(n) for n in normal)):continue
            dx,dy,dz=normal;adj=cells.get((x+dx,y+dy,z+dz))
            if boxes==FULL and adj and adj[1]==FULL and adj[0] not in ('glass','water'):continue
            points=clip([proj(*[hi[i] if a else lo[i] for i,a in enumerate(e)]) for e in face])
            if len(points)<3:continue
            pts=[(round(cx+focal*a/d),round(cy+focal*b/d)) for a,b,d in points]
            if max(p[0] for p in pts)<0 or min(p[0] for p in pts)>W or max(p[1] for p in pts)<0 or min(p[1] for p in pts)>H:continue
            depth=sum(p[2] for p in points)/len(points)
            color=col(t,(x,y,z),shade);mist=max(0,min(.33,(depth-22)/(far*1.3)))
            color=tuple(round(q*(1-mist)+m*mist) for q,m in zip(color,(178,202,214)))
            polys.append((depth,pts,color,t,normal))
    for _,pts,color,t,normal in sorted(polys,key=lambda v:v[0],reverse=True):
        D.polygon(pts,fill=color)
        if len(pts)!=4 or normal[1]!=0:continue
        a,b,c,d=pts
        if abs(a[1]-b[1])+abs(a[0]-b[0])<11:continue
        shade=lambda x:tuple(max(0,v-x) for v in color)
        # Simple material seams: approximate block surface colors, actual
        # geometry unaffected. Avoid inventing decorative objects or texture art.
        levels=(.25,.5,.75) if t.endswith('_planks') else (.5,) if any(x in t for x in ('bricks','stone_bricks','deepslate_tiles')) else ()
        for f in levels:
            aa=tuple(round(x+(y-x)*f) for x,y in zip(a,b));bb=tuple(round(x+(y-x)*f) for x,y in zip(d,c))
            D.line((aa,bb),fill=shade(17),width=1)
    return im,len(cells)
N={'chapel':'Часовня','smithy':'Кузница','edge_cottage':'Коттедж','apothecary':'Аптека','townhouse':'Городской дом','merchant':'Торговый дом','inn':'Трактир','guildhall':'Гильдия','bakery':'Пекарня','carpenter':'Плотницкая','granary':'Зернохранилище','fishery':'Рыбацкий дом'}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('run',type=Path);a.add_argument('output',type=Path);a.add_argument('--type',default='village');a.add_argument('--x',type=int);a.add_argument('--z',type=int);a.add_argument('--version',default='0.3.1');a.add_argument('--meta',type=Path)
    opt=a.parse_args();reg,pieces,road,coords=load(opt.run,opt.type,opt.x,opt.z)
    ps=[p for p in pieces if p.get('Detail') or p.get('GradeVersion') and p['Role'] not in (4,7,8,11,12,30)]
    picks=[];details=[];seen=set()
    wanted=['chapel','smithy','edge_cottage','apothecary'] if opt.type=='village' else ['townhouse','inn','chapel','smithy']
    for name in wanted+['bakery','carpenter','edge_cottage','fishery','chapel','smithy']:
        options=[p for p in ps if role(p)==name and (p['X'],p['Z']) not in seen]
        if not options:continue
        cand=[]
        for p in options:
            try:eye,aim,rd,occ=candidate_eye(reg,p,road);cand.append((occ+(0 if rd else 2),p,eye,aim,rd,occ))
            except AssertionError:continue
        if not cand:continue
        _,p,eye,aim,rd,occ=min(cand,key=lambda t:t[0]);picks.append((p,eye,aim,rd,occ));seen.add((p['X'],p['Z']))
        if len(picks)>=4:break
    assert len(picks)>=3,'not enough viewable actual houses'
    W,H=1800,1270;sheet=Image.new('RGB',(W,H),(24,34,41));D=ImageDraw.Draw(sheet)
    D.text((36,22),f'TERRA SETTLEMENTS {opt.version}  /  Виды с высоты игрока',font=font(True,35),fill=(237,234,217))
    D.text((38,71),'Камеры стоят на сохранённых проходимых блоках; архитектура восстановлена по блокам Minecraft. Не скриншоты.',font=font(False,19),fill=(168,196,192))
    for i,(p,eye,aim,rd,occ) in enumerate(picks):
        pic,cells=render(reg,eye,aim,fov=88,far=47)
        x,y=36+(i%2)*874,115+(i//2)*572;w,h=852,552
        D.rounded_rectangle((x,y,x+w,y+h),13,fill=(44,60,67))
        pic=pic.resize((840,476));sheet.paste(pic,(x+6,y+6))
        D.text((x+13,y+488),f"{N.get(role(p),role(p))}   ·   {p['X']} {p['Y']} {p['Z']}",font=font(True,21),fill=(237,234,217))
        D.text((x+14,y+520),f"Камера {eye[0]:.1f} {eye[1]:.1f} {eye[2]:.1f} · {'улица' if rd else 'склон'} · {cells:,} сохранённых блоков",font=font(False,15),fill=(168,196,192))
        details.append(dict(role=role(p),building=[p['X'],p['Y'],p['Z']],eye=eye,aim=aim,road=rd,ray_occlusions=occ,blocks=cells))
    sheet.save(opt.output)
    if opt.meta:opt.meta.write_text(json.dumps(details,indent=2))
    print(json.dumps(details,indent=2))
if __name__=='__main__':main()
