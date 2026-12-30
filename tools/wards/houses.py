"""Original buildings in local lot coordinates. Front faces north. Floor is y=0."""
from pathlib import Path
import json,math,collections
A=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints'
# wall, frame, trim, roofs, accent textiles
styles={
'quay':('bricks granite white_terracotta light_gray_terracotta','dark_oak','smooth_quartz','deepslate_tile brick deepslate_brick','blue cyan red'),
'crest':('spruce_planks stripped_spruce_log white_terracotta','spruce','oak_planks','dark_oak spruce deepslate_tile','red green yellow'),
'guild':('calcite white_terracotta yellow_terracotta','dark_oak','stripped_oak_log','brick dark_oak brick','red green blue'),
'pine':('stripped_spruce_log spruce_planks stripped_oak_log','dark_oak','stone_bricks','dark_prismarine deepslate_tile spruce','green cyan orange'),
'sun':('smooth_sandstone cut_sandstone white_terracotta','acacia','red_sandstone','sandstone red_sandstone sandstone','cyan orange red'),
'lagoon':('white_terracotta yellow_terracotta orange_terracotta','mangrove','stripped_jungle_log','brick dark_prismarine jungle','orange blue yellow')}
lots=[(5,8,2,13),(7,9,2,17),(7,8,3,14),(9,11,3,15),(9,10,2,16),(7,10,2,26),(9,9,2,27),(7,8,2,18),(9,12,2,19),(7,9,3,13),(11,12,3,14),(7,10,2,20),(5,9,2,29),(7,8,2,29),(9,10,2,13),(11,11,2,15)]
lots += [(5,8,3,14),(5,8,2,17),(5,8,3,26),(5,8,2,18),(5,8,2,27),(5,8,2,29),(5,8,3,13),(5,8,2,13),(7,8,3,15),(7,8,2,16),(7,8,2,14),(7,8,2,20)]
jobs={13:'bookshelf',14:'cartography_table',15:'smoker',16:'blast_furnace',17:'smoker',18:'crafting_table',19:'furnace',20:'barrel',26:'loom',27:'brewing_stand',29:'composter'}
def house(region,i):
 w,d,N,role=lots[i];a=w//2; H=N*4;sun=region=='sun';port=region=='quay';alps=region=='crest'
 walls,wood,trim,roofs,colors=styles[region]
 wall=walls.split()[(i*5+i//4)%len(walls.split())];roof=roofs.split()[(i+i//3)%3];flag=colors.split()[i%3]
 beam=wood+'_log';panel=wood+'_planks';post=wood+'_fence';slab=wood+'_slab'
 stone='cut_sandstone' if sun else 'stone_bricks' if port or i%3 else 'cobblestone'
 eave=roof+'_stairs'; ridge=roof+'_slab';roofblock={'brick':'bricks','deepslate_tile':'deepslate_tiles','deepslate_brick':'deepslate_bricks','spruce':'spruce_planks','jungle':'jungle_planks','dark_oak':'dark_oak_planks'}.get(roof,roof)
 V={}
 def put(x,y,z,b,**props):V[x,y,z]=(b,tuple(sorted(props.items())))
 def rail(x,y,z,axis='x'):
  put(x,y,z,post,**({'west':'true','east':'true'} if axis=='x' else {'north':'true','south':'true'}))
 def lamp(x,y,z):put(x,y,z,'lantern',hanging='true')
 def flower(x,y,z):put(x,y,z,'potted_'+('cactus' if sun else ['poppy','fern','cornflower','dandelion'][i%4]))
 def stair(x,y,z,mat,face,top=False):put(x,y,z,mat,facing=face,half='top' if top else 'bottom')
 cols=range(-a,a+1);out=1 if not sun and (alps or i%4 in (1,2)) else 0
 def win(x,y,z):
  put(x,y,z,'glass');put(x,y+1,z,'glass')
 # Ground, wraparound wall frames, upper floor overhang, side and rear windows.
 for j in range(N):
  y=4*j;front=-out if j else 0
  for x in cols:
   for z in range(front,d):
    put(x,y,z,stone if j==0 and (abs(x)==a or z in [0,d-1]) else 'oak_planks')
    if abs(x)!=a and z not in (front,d-1):continue
    for l in range(1,4):
     corner=abs(x)==a and z in (front,d-1)
     stud=corner or (abs(x)==a and z%4==0) or (abs(x)<a and z in (front,d-1) and x==0 and not port)
     b=beam if stud else (stone if j==0 and not port else wall)
     if sun:b=trim if corner else wall
     put(x,y+l,z,b)
    if j:put(x,y,z,trim if sun or port else beam,**({} if sun or port else {'axis':'x' if z in (front,d-1) else 'z'}))
   if abs(x)<a and abs(x)%3==1:win(x,y+1,d-1)
  for side in [-1,1]:
   for z in range(2,d-1,4):
    win(side*a,y+1,z)
    put(side*(a+1),y+3,z,slab,type='top')
   center=side*max(1,a//2)
   for q in range(1 if w<9 else 2):
    x=center+side*q
    if abs(x)>=a:continue
    win(x,y+1,front)
    if j==0:put(x,1,0,stone)
    put(x,y+3,front-1,slab,type='top')
    put(x,y,front-1,slab,type='top') if j else None
   if a>=3 and j:
    put(side*a,y+1,front-1,wood+'_trapdoor',facing='north',open='true')
    put(side*a,y+2,front-1,wood+'_trapdoor',facing='north',open='true')
   if j and a>=3 and (i+j)%3==1:flower(center,y+1,front-1)
  # Furnished floor, clear central access and staircase landings.
  if j==0:
   put(-a+1,1,2,jobs[role]);put(-a+1,1,3,'barrel',facing='up')
   if a>2:put(-a+1,1,4,'crafting_table');put(-a+1,1,5,'chest',facing='east')
   if role==16:put(-a+2,1,4,'anvil')
   if role==17:put(-a+1,1,5,'hay_block')
  else:
   # Leave a continuous aisle between opposing flights in slim row houses.
   bx,bz=(-1,5) if a==2 and N==3 and j==1 else (0,2)
   for z,part in [(bz,'foot'),(bz+1,'head')]:put(bx,y+1,z,flag+'_bed',part=part,facing='south')
   if a>=3:
    if not (a==3 and j==1 and N==3 and role==15):put(1,y+1,3,'bookshelf');put(1,y+2,3,'lantern')
    if role==15:
     for z,part in [(2,'foot'),(3,'head')]:put(-1,y+1,z,'white_bed',part=part,facing='south')
  if a>=3:
   put(0,y+1,d-2,'crafting_table');stair(1,y+1,d-2,wood+'_stairs','east')
   put(-1,y+1,d-2,'barrel',facing='up')
  lamp(0,y+3,4)
 for j in range(1,N):
  x=(a-1)*(1 if j==1 else -1)
  for z in range(2,6):
   y=4*(j-1)+z-1
   for yy in range(y+1,y+4):V.pop((x,yy,z),None)
   stair(x,y,z,wood+'_stairs','south')
 # Threshold, deep brackets and trader's awning.
 for l,k in [(1,'lower'),(2,'upper')]:put(0,l,0,wood+'_door',half=k,facing='north',hinge='left')
 put(0,3,0,beam,axis='x')
 for x in (-a,a):
  stair(x,3,-1,wood+'_stairs','south',True)
 for x in (-1,0,1):put(x,3,-1,slab,type='top')
 if a>=3:
  for x in (-2,2):put(x,3,-1,beam,axis='z')
  lamp(2,2,-1)
 if role not in (13,29) and a>=3:
  for x in range(-a,0):
   put(x,3,-1,flag+'_wool' if x%2 else 'white_wool')
   put(x,3,-2,slab)
  put(-a,1,-1,'barrel',facing='up');flower(-a,2,-1)
 if a==2:
  put(-1,3,-1,flag+'_wool');put(1,3,-1,flag+'_wool')
  lamp(-1,2,-1)
  if i in (16,17,19,22,23):
   put(1,1,-1,'barrel',facing='up');flower(1,2,-1)
 if alps or region=='lagoon' or i in [3,8,14,18,23]:
  y=4;z=-out-1
  for x in cols:
   put(x,y,z,panel);put(x,y,z-1,slab,type="top");rail(x,y+1,z-1);V.pop((x,y+1,z),None)
  for x in [-a,a]:
   stair(x,y-1,z,wood+'_stairs','south',True)
   for l in [1,2,3]:put(x,y+l,z,post)
  for l,k in [(1,'lower'),(2,'upper')]:put(0,y+l,-out,wood+'_door',half=k,facing='north',hinge='left')
  for x in (-a,a):
   rail(x,y+1,z,'z')
   for l in [2,3]:put(x,y+l,z,post)
  # Projecting canopy tied back to the rim joist, with supported planter troughs.
  for x in cols:
   put(x,y+4,z,beam,axis='x')
   put(x,y+4,z-1,slab)
  if a>=3:
   flower(a-1,y+1,z)
   if not sun:
    for x in range(-a+1,-a+min(a,4)):
     put(x,y+1,z-1,'flowering_azalea_leaves' if x%2 else 'azalea_leaves',persistent='true')
 elif i in [0,2,5,9,10,16,20,22,26]:
  # Projecting enclosed bay with cornice and corbels.
  mid=-1 if a>=3 and i%2==0 else 0
  for x in range(mid-1,mid+2):
   put(x,4,-out-1,beam,axis='x');put(x,7,-out-1,trim)
   win(x,5,-out-1)
   put(x,7,-out-2,slab)
  for x in [mid-1,mid+1]:
   put(x,5,-out-1,beam);put(x,6,-out-1,beam)
   stair(x,3,-out-1,wood+'_stairs','south',True)
  if mid==0 and a==2:put(0,4,-out-2,slab,type='top');flower(0,5,-out-2)
 if i in [3,6,10,14,15,24,25]:
  for x in range(1,a+1):
   put(x,3,-1,flag+'_wool' if x%2 else 'white_wool')
   put(x,3,-2,slab)
  if a>=3:put(a,1,-1,'barrel',facing='up');put(a,2,-1,'lantern')
 # Windowsill foliage, trade colours and carved framing, clear of the entry.
 if not sun and a>=3 and not (alps or region=='lagoon' or i in [3,8,14,18,23]):
  for x in (a-1,a-2) if a>3 else (a-1,):
   put(x,4,-out-1,slab,type='top')
   put(x,5,-out-1,'flowering_azalea_leaves' if x==a-1 else 'azalea_leaves',persistent='true')
 if port and a>2:
  for x in [-a,a]:
   for y in range(1,H):
    if y%4 and (y+i)%3==0:put(x,y,-out if y>4 else 0,trim)
 if role not in (13,29) and i%3!=0:
  # A bracket and hanging shop sign at the outer jamb.
  put(-a,4,-2,beam,axis='z')
  put(-a,4,-1,beam,axis='z')
  if not (alps or region=='lagoon' or i in [3,8,14,18,23]):
   put(-a,4,-3,slab,type='bottom')
   put(-a,3,-2,flag+'_wool')
   put(-a,3,-3,flag+'_wall_banner',facing='north')
 if a==2 and i%2==1 and not (alps or region=='lagoon' or i==23):
  put(0,7,-out-1,beam,axis='z')
  put(0,6,-out-1,'lantern',hanging='true')
 # Attic ceiling
 for x in cols:
  for z in range(-out,d):put(x,H,z,beam if z in (-out,d-1) else panel,axis='x') if z in (-out,d-1) else put(x,H,z,panel)
 if sun:
  for x in cols:
   for z in range(d):
    if abs(x)==a or z in (0,d-1):put(x,H+1,z,'sandstone_wall' if (x+z+i)%3 else 'cut_sandstone')
  for x in [-a,a]:
   for z in (0,d-1):put(x,H+2,z,trim);put(x,H+3,z,'red_sandstone_slab')
  for x in [-a+1,a-1]:
   for z in [1,4]:
    for y in range(1,4):put(x,H+y,z,post)
  for x in range(1-a,a):
   for z in range(1,5):put(x,H+4,z,flag+'_wool' if (x+i)%3==0 else 'white_wool')
  for x in cols:
   if abs(x)!=a:put(x,H,-1,'red_sandstone_slab',type='top')
  # Roof access via ladder on the rear wall
  for y in range(H-3,H+1):put(0,y,d-2,'ladder',facing='north')
  put(0,H,d-1,wall)
 else:
  across=i in [4,7,13,17,21,24,26] and not port
  span=d//2 if across else a
  for u in range(-span-1,span+2):
   rise=span+1-abs(u); y=H+rise
   if alps and i%3!=1: y=H+rise//2
   for v in (range(-a-1,a+2) if across else range(-out-1,d+1)):
    x,z=(v,u+d//2) if across else (u,v)
    if z>d+1:continue
    if abs(v)==a and across or not across and z in (-out,d-1):
     for yy in range(H+1,y+1):put(x,yy,z,beam if u==0 or yy==H+3 and not port else wall)
     if u==0 and y>H+2:win(x,H+1,z)
    if alps and i%3!=1:put(x,y,z,ridge,type='top' if rise%2 else 'bottom')
    elif u==0:put(x,y,z,ridge)
    else:stair(x,y,z,eave,('south' if u<0 else 'north') if across else ('east' if u<0 else 'west'))
    if not alps and u and rise>0 and (across and abs(v)==a+1 or not across and z==-out-1):stair(x,y-1,z,wood+'_stairs',('north' if u<0 else 'south') if across else ('west' if u<0 else 'east'),True)
  if port:
   for x in cols:
    top=H+1+((a-abs(x)+1)//2)*2 if i%2 else H+1+(a-abs(x))
    for y in range(H,top+1):put(x,y,-out-1,wall if y<top else trim)
    put(x,top+1,-out-1,'polished_diorite_slab')
   win(0,H+1,-out-1);put(0,H+3,-out-2,beam,axis='z')
   if a>2:lamp(0,H+2,-out-2)
  if across:
   for z in [-1,0,1]:
    for x in range(-1,2):
     for y in range(H,H+3-abs(x)):put(x,y,z,'glass' if x==0 and y==H+1 else wall)
     put(x,H+3-abs(x),z,roofblock)
  x=(-1 if i%2 else 1)*max(1,a-1);z=d-3
  top=H+(span+1-abs(z-d//2 if across else x))//(2 if alps and i%3!=1 else 1)+2
  for y in range(H,top):put(x,y,z,'bricks' if not alps else 'cobblestone')
  put(x,top,z,'brick_wall' if not alps else 'cobblestone_wall')
  put(x,top+1,z,'stone_brick_slab')
 # The stair stringers and the walk to the landing need two blocks of clear air.
 for j in range(1,N):
  x=(a-1)*(1 if j==1 else -1)
  for z in (1,6):
   for dy in (1,2):V.pop((x,4*(j-1 if z==1 else j)+dy,z),None)
 name=f'v21_{region}_{i:02}'
 pal={};blocks=[]
 for (x,y,z),s in sorted(V.items(),key=lambda e:e[0][1]):
  assert -a-2<=x<=a+2 and -3<=z<=d+1 and 0<=y<=50
  blocks.extend([x,y,z,pal.setdefault(s,len(pal))])
 return dict(id=name,source='Terra Settlements / original street series 21',roles=list(dict.fromkeys([role,13,29])),families=['WARD21'],contexts=['ward21'],w=w,d=d,height=max(y for x,y,z in V),spawn=[0,1,1],floor_mask=[[x,z] for x in cols for z in range(d)],palette=[dict(Name='minecraft:'+b,Properties=dict(p)) for b,p in pal],blocks=blocks)
if __name__=='__main__':
 files=[f for f in json.loads((A/'index.json').read_text()) if not f.startswith('v21_')]
 known={b['Name'] for f in files for b in json.loads((A/f).read_text())['palette']};names=set()
 for theme in styles:
  for i in range(len(lots)):
   m=house(theme,i);f=m['id']+'.json';files.append(f);names.update(p['Name'] for p in m['palette']);(A/f).write_text(json.dumps(m,separators=(',',':')))
 print('new block names',names-known)
 (A/'index.json').write_text(json.dumps(files,indent=2)+'\n')
