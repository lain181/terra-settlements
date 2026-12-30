"""The monumental square. All dimensions refer to placed blocks, +z faces inward."""
from capital import (Guild,A,math,json,stone,chalk,cut,trim,cap,red,tile,wood,beam,
                     copper,gold,slate,light,ice,amber,blue,ruby,octagon)
cream='smooth_sandstone';ivory='smooth_quartz';ash='polished_andesite'
rib='diorite_wall';lead='deepslate_tile_stairs';verge='deepslate_tile_slab'
tilec='waxed_oxidized_cut_copper_stairs';gilt='gold_block';brass='waxed_exposed_chiseled_copper'
dark='polished_deepslate'
class Hall(Guild):
 ceiling=84
 front=-3
 def __init__(self,key,w,d,role):
  super().__init__(key,w,d,role)
  self.name='v07_24_'+key
  # Three open cells on axis belong to the street graph. The side terraces
  # are continuous with the plaza and support the projecting front masonry.
  for x in range(-w//2+1,w//2+1):
   if abs(x)<2:continue
   for z in (-3,-2,-1):self.put(x,0,z,cut if (x+z)%4 else ash)
   if abs(x)==w//2-1:
    self.post(x,-2,1,3,cut);self.put(x,4,-2,'lantern')
  for x in range(-w//2+1,w//2+1):
   for z in range(d):
    if abs(x)==w//2 or z in [0,d-1]:self.put(x,0,z,ash)
 def save(self):
  b=super().save()
  b.update(source='Original Terra Settlements 0.24',families=['CITY24'],contexts=['city24'])
  return b
 def post(self,x,z,lo,hi,b=chalk):
  for y in range(lo,hi+1):self.put(x,y,z,b)
 def pier(self,x,z,y,h,b=chalk):
  self.post(x,z,y,h,b)
  for v,t in [(y,ash),(y+1,cut),(y+2,trim),(h-1,cream),(h,trim)]:self.put(x,v,z,t)
 def finial(self,x,y,z,h=6):
  self.post(x,z,y,y+h-1,rib)
  for dy,k in [(0,cut),(1,trim),(h-2,copper),(h,'dark_oak_fence'),(h+1,gilt)]:self.put(x,y+dy,z,k)
 def needle(self,x,y,z,r,h):
  # Taper to octagons. Projecting ribs run from the broaches to the finial.
  p=self.put
  for i in range(h):
   a=round(r*(1-i/h)**1.25)
   for u in range(-a,a+1):
    for v in range(-a,a+1):
     if not octagon(u,v,a):continue
     b=slate
     if u*v==0:b=copper if i<h-4 else dark
     if i in [1,h//3,2*h//3]:b=dark if u*v else gold
     if i==0:b=cut
     p(x+u,y+i,z+v,b)
   if i<h-3 and i%4==0:
    for u,v in [(1,0),(-1,0),(0,-1),(0,1)]:
     p(x+u*(a+1),y+i,z+v*(a+1),'deepslate_tile_wall')
  self.post(x,z,y+h,y+h+1,'dark_oak_fence');p(x,y+h+2,z,gilt)
 def pointed(self,x,z,y,r,h,b=chalk,side=0,glass=False):
  # Hood moulds and deep openings, with an optional patterned glass screen.
  for u in range(-r,r+1):
   a=x+u if not side else x;v=z if not side else z+u
   for t in range(h+1):
    edge=h-abs(u)-max(0,abs(u)-1)//2
    if abs(u)==r or t>=edge:
     self.put(a,y+t,v,trim if t==edge and not u else b)
    elif not glass:self.hole(a,y+t,v)
    elif t in (0,1):self.put(a,y+t,v,cut)
    elif u==0 and r>=3:self.put(a,y+t,v,cream if t<h-4 else amber)
    else:
     color=[amber,ruby,blue,blue,ice,blue][(t+abs(u)*2)%6]
     self.put(a,y+t,v,color if t>2 else dark)
 def hood(self,x,z,y,r,side=False):
  for u in range(-r,r+1):
   a=x if side else x+u;v=z+u if side else z
   self.put(a,y-abs(u),v,trim if u==0 else cream)
   self.put(a,y+1-abs(u),v,cut)
  self.finial(x,y+2,z,4)
 def medallion(self,x,z,y,r,side=0):
  for u in range(-r,r+1):
   for v in range(-r,r+1):
    d=math.hypot(u,v)
    if d>r+.42:continue
    a=math.atan2(v,u)
    b=blue if math.cos(a*12)>0 else ruby
    if d<r*.63:b=ice if math.cos(a*8)>0 else blue
    if d<1.5 or r*.62-.45<d<r*.62+.3:b=amber
    if abs(d-r)<.6:b=trim
    elif d>=r-1.18 or abs(math.sin(a*6))*d<.65:b=cream
    if u==v==0:b=gilt
    self.put(x if side else x+u,y+v,z+u if side else z,b)
 def rail(self,x,y,z,along=True):
  self.put(x,y,z,'dark_oak_fence',**({'east':'true','west':'true'} if along else {'south':'true','north':'true'}))
 def lit(self,x,y,z):
  self.put(x,y,z,brass);self.put(x,y-1,z,'lantern',hanging='true')
 def bell(self,x,y,z):
  self.post(x,z,y-2,y,'iron_chain')
  self.post(x,z,y-5,y-3,gold)
  for i,j in [(-1,0),(0,-1),(1,0),(0,1)]:self.put(x+i,y-5,z+j,gilt)
  self.put(x,y-6,z,dark)
 def gable(self,x,z,lo,hi,b,width=0):
  for u in range(-width,width+1):
   self.post(x+u,z,lo,hi-abs(u),b)
   self.put(x+u,hi-abs(u)+1,z,cut)
 def dais(self,a,z,h):
  # Full-height landing and broad staircase facing the square.
  for x in range(-a,a+1):
   for v in range(z):
    top=min(h,v+1)
    self.post(x,v,1,top,cut)
    if v<h and abs(x)<a-1:self.stair(x,top,v,'south')
    if abs(x)>=a-1:self.put(x,top+1,v,cap,type='bottom')
def cathedral():
 m=Hall('cathedral',43,58,23);p=m.put
 # Long nave with ribbed vaults. Stepped, closed apse behind the chancel.
 for z in range(4,58):
  a=16 if z<50 else 16-(z-50)
  for x in range(-a,a+1):
   u=abs(x)
   if u==a or z in [4,57] or z>=51 and u==a-1:m.post(x,z,1,19,cut if z%6==0 else chalk)
   if u==8 or z in (4,57) and u<8:m.post(x,z,18,32,cream)
   if z in (4,57) and u<=8:m.post(x,z,1,41-u,chalk)
   if u<=9:
    y=42-u
    p(x,y-1,z,beam)
    if u:m.stair(x,y,z,'east' if x<0 else 'west',lead)
    else:p(x,y,z,copper)
   if u>=8:
    y=36-u
    m.post(x,z,y-1,y,slate)
    m.stair(x,y,z,'east' if x<0 else 'west',tilec)
   if u<=2 and z<=49:p(x,1,z,'red_carpet')
   if u in (3,7):p(x,0,z,dark)
   if 3<=u<=6 and z in (14,17,20,23,26,38,41,44):m.stair(x,1,z,'north','dark_oak_stairs')
 for s in (-1,1):
  for z in (11,17,23,29,35,41,47,52):
   m.pier(s*8,z,1,32)
   for k in (-1,1):m.pier(s*8,z+k,1,19,rib)
   for j in range(1,9):
    p(s*(8-j),31+j,z,cut);p(s*(8-j),32+j,z,chalk)
   if z==52:continue
   if z not in (29,35):
    m.pier(s*18,z,1,24)
    for j in range(9,19):
     m.post(s*j,z,40-j,41-j,cut)
     if j%2==0:p(s*j,42-j,z,cream)
    m.finial(s*18,25,z,7)
    m.pier(s*17,z,1,20,cut);m.pier(s*19,z,1,14)
   m.lit(s*7,13,z)
  for z in (14,20,26,32,38,44,49):
   m.pointed(s*8,z,22,2,10,chalk,1,True)
   if z not in (26,32,38,49):
    m.pointed(s*16,z,3,2,14,cream,1,True)
    m.hood(s*17,z,17,2,True)
  # Transept, rose and projecting pointed front.
  for z in range(25,40):
   v=abs(z-32)
   for u in range(9,21):
    if v==7 or u==20:m.post(s*u,z,1,32-v,chalk)
    m.post(s*u,z,32-v,33-v,slate)
    m.stair(s*u,34-v,z,'south' if z<32 else 'north',lead)
   if v<=6:
    for y in (3,15,26):p(s*21,y,z,cut)
  for z in (25,39):
   m.pier(21*s,z,1,29);m.finial(21*s,30,z,7)
  for z in (28,32,36):m.pointed(s*20,z,3,2,11,cream,1,True)
  m.medallion(20*s,32,21,6,1);m.hood(21*s,32,33,7,True)
  for z in (26,38):
   for y in range(1,13):p(16*s,y,z,cut)
  for z in range(26,39):
   for y in range(1,15):m.hole(s*16,y,z)
  for u in [-4,0,4]:m.pointed(u,57,7,2,16,cream,0,True)
 # The roof lantern stands on the crossing.
 m.needle(0,42,32,5,19)
 for z in (17,29,41):
  m.post(0,z,36,41,'iron_chain');m.chandelier(0,36,z)
 for x in range(-6,7):
  for z in range(50,56):p(x,1,z,ivory)
  p(x,2,54,wood)
  if x%3==0:p(x,3,54,'lantern')
 p(0,2,52,'lectern')
 # Central west portal and stone galleries. The rose sits in three reveals.
 for z in (1,2,3,4):
  m.gable(0,z,1,42,chalk,9)
  m.pointed(0,z,1,7-z//2,17-z//2,cream if z%2 else cut)
  m.medallion(0,z,27,8)
 for x in range(-9,10):
  for y in (18,36):p(x,0+y,0,cut);p(x,y-1,0,cap,type='top')
  if x%2==0:m.post(x,0,32 if abs(x)>6 else 35,38-abs(x)//3,rib)
 m.hood(0,0,18,7)
 for x in (-6,-3,0,3,6):
  m.post(x,0,37,41-abs(x)//2,rib)
 m.finial(0,42,1,7)
 for s in (-1,1):
  tx=14*s
  # Twin towers in three setbacks, with pierced belfries and corner spires.
  for z in range(1,14):
   for x in range(tx-6,tx+7):
    r=max(abs(x-tx),abs(z-7))
    if r==6:m.post(x,z,1,37,chalk)
    if r==5:m.post(x,z,37,51,cream)
    for y in (16,34,37,51):
     if r<=(6 if y<=37 else 5):p(x,y,z,cut)
  for z in [1,2,3,4]:
   m.pointed(tx,z,1,5-z//2,13-z//2,cream if z%2 else cut)
  for x in range(tx-2,tx+3):
   for y in range(1,7):m.hole(x,y,13)
  for dx in (-6,6):
   for z in (0,13):
    m.pier(tx+dx,z,1,40);m.needle(tx+dx,41,z,1,9)
  for dx in (-5,5):
   m.pier(tx+dx,-1,1,33)
   m.finial(tx+dx,34,-1,7)
  for y in [15,34,37,51]:
   r=5 if y==51 else 6
   for j in range(-r,r+1):
    for x,z in [(tx+j,6-r),(tx+j,8+r),(tx+s*(r+1),7+j)]:
     p(x,y,z,cut if j%2==0 else trim)
     p(x,y-1,z,cap,type='top')
  for y,h in [(17,15),(39,11)]:
   r=5 if y>=39 else 6
   for off in (-2,2):
    m.pointed(tx+off,7-r,y,2,h,cut,0,y==17)
    m.pointed(tx+s*r,7+off,y,2,h,cut,1,y==17)
    m.pointed(tx+off,7+r,y,2,h,cut,0,y==17)
    m.hood(tx+off,6-r,y+h,2)
    m.hood(tx+s*(r+1),7+off,y+h,2,True)
   for j in [-4,0,4]:
    m.post(tx+j,6-r,y,y+h-2,rib)
    m.post(tx+s*(r+1),7+j,y,y+h-2,rib)
  for z in (2,12):
   for dx in (-5,5):
    m.pier(tx+dx,z,36,50)
    m.needle(tx+dx,51,z,1,10)
  m.bell(tx,50,7)
  m.hood(tx,0,14,5)
  for dx in (-4,4):
   p(tx+dx,7,1,cut);m.lit(tx+dx,7,0)
  m.needle(tx,52,7,5,28)
  for z in (4,9):
   for v in (-1,0,1):m.pointed(tx+s*6,z+v,2,1,11,cream,1,True)
 return m.save()

def export(m):
 print(m['id'],m['w'],m['d'],m['height'],len(m['blocks'])//4)
 assert m['height']<=84 and m['w']<=55 and m['d']<=60
 f=m['id']+'.json';(A/f).write_text(json.dumps(m,separators=(',',':')))
 ids=json.loads((A/'index.json').read_text())
 if f not in ids:(A/'index.json').write_text(json.dumps(ids+[f],indent=2)+'\n')

def wing(m,a,z0,z1,levels,wall,void=0):
 # Four-sided courts with proper side returns. Pairs of stairs land on the gallery.
 p=m.put
 for x in range(-a,a+1):
  for z in range(z0,z1+1):
   dist=math.hypot(x,z-(z0+z1)//2)
   if x and abs(x)<a and z0<z<z1:
    p(x,0,z,wood if abs(x)>a-6 else trim if (x+z)%8==0 else cut)
   for lo,hi in zip(levels,levels[1:]):
    if z in (z0,z1) or abs(x)==a:
     m.post(x,z,lo+1,hi,wall)
     side=abs(x)==a;bay=z if side else x
     if int(bay)%4 in [1,2] and (not side or z>z0+2 and z<z1-1):
      m.post(x,z,lo+3,hi-2,blue if lo==0 else ice)
      p(x,hi-1,z,amber)
     p(x,hi,z,cut)
    elif dist>=void:p(x,hi,z,wood if hi<levels[-1] else cut)
   if void and void<=dist<void+1.2:
    for y in levels[1:-1]:p(x,y+1,z,rib)
   if abs(x)<=1 and z<z1-3:p(x,1,z,'green_carpet')
 for s in (-1,1):
  for z in range(z0,z1+1):
   if z%4==0:m.pier((a+1)*s,z,1,levels[-1])
   for hi in levels[1:]:
    p((a+1)*s,hi,z,trim if z%4==0 else cut)
    if z%4 in (1,2):m.stair((a+1)*s,hi-1,z,'west' if s>0 else 'east',top=True)
  for x in range(4,a,4):
   m.pier(s*x,z1+1,1,levels[-1])
   for hi in levels[1:]:
    for dx in [-1,1]:p(s*x+dx,hi,z1+1,cap,type='top')
  for i,(lo,hi) in enumerate(zip(levels,levels[1:-1])):
   x=s*(a-3-i*4)-(1 if s==1 else 0)
   m.flight(x,lo,z0+5+i*4,hi-lo)
  for z in range(z0+4,z1-2,6):
   for y in levels[1:]:m.lit(s*(a-1),y-1,z)
def tent(m,cx,z0,z1,a,h,t,roof=tile):
 p=m.put
 for x in range(-a,a+1):
  for z in range(z0,z1+1):
   k=min(a-abs(x),z-z0,z1-z)
   y=h+int(k*t)
   m.post(cx+x,z,max(h,y-math.ceil(t)),y-1,red)
   face=('west' if x>0 else 'east') if a-abs(x)==k else 'south' if z-z0==k else 'north'
   if k==0 or x==0:p(cx+x,y,z,copper)
   else:m.stair(cx+x,y,z,face,roof)
def palace():
 m=Hall('palace',53,36,32);p=m.put
 wing(m,25,5,34,[0,8,15,22],chalk,8)
 # A parliamentary rotunda with a continuous two-storey gallery and a
 # sixteen-ribbed carmine dome. The central void extends down to the dais.
 for s in (-1,1):
  for x in range(8,26):
   for z in range(5,35):
    k=min(x-8,25-x,z-5,34-z,6)
    p(x*s,23+k,z,red if k else slate)
    if k:p(x*s,22+k,z,wood)
    if z in (10,16,22,28) and x>19:
     for v in (-1,0,1):
      m.post(x*s,z+v,24,28-abs(v),chalk if v else ice)
      p(x*s,29-abs(v),z+v,copper)
  for x in [9,15,25]:
   for z in [4,34]:
    m.pier(s*x,z,1,25);m.finial(s*x,26,z,9)
  for z in (11,18,25,32):
   m.finial(s*26,23,z,6)
   m.pier(12*s,z,1,21)
  for cx,z in [(s*20,4),(s*20,29)]:
   for x in range(cx-5,cx+6):
    for v in range(max(1,z-2),min(34,z+6)+1):
     if abs(x-cx)==5 or v==z-2 or v==z+6:m.post(x,v,1 if z==4 else 23,27,chalk)
     if v==z-2 or v==z+6:
      for y in (8,15,22,27):p(x,y,v,trim)
     if abs(x-cx)<=4 and v<=5:
      for y in (8,15,22):p(x,y,v,cut)
   tent(m,cx,z-2,z+6,5,28,1.8)
   for dx in (-5,5):
    for v in (z-2,z+6):
     m.pier(cx+dx,v,22,29);m.needle(cx+dx,30,v,1,10)
   m.finial(cx,36,z+2,5)
  for u in (11,15,19,23):
   v=2 if u>15 else 5
   for y in (1,9,16,23):
    if y>22 and u<=15:continue
    m.pointed(s*u,v,y,2,7 if y<=22 else 4,cream,0,y!=1)
   if v==2:m.pointed(s*u,5,1,2,7,cut)
   for k in (-2,2):
    m.pier(s*(u+k),v-1,1,22)
    if u>15 and k==2:m.finial(s*(u+k),23,v-1,5)
   for y in (8,15,22):
    for k in range(-2,3):p(s*(u+k),y,v-1,trim if k==0 else cut)
   m.hood(s*u,v-1,21,2)
   m.lit(s*u,8,v-1)
  for x in range(3,11):
   for z in (10,13,16,24,27):
    if math.hypot(x,z-20)<11 and math.hypot(x,z-20)>4:
     m.stair(x*s,1,z,'east' if s<0 else 'west','dark_oak_stairs')
  for v in range(6,33,4):
   p(s*24,1,v,'bookshelf');p(s*24,2,v,'bookshelf')
 for x in range(-5,6):
  for z in (28,29,30,31):p(x,1,z,wood)
  p(x,2,30,beam)
  if x%4==0:p(x,3,30,'lectern')
 # Open the side pavilions onto each stair lobby.
 for s in (-1,1):
  for y in [0,8,15]:
   m.pointed(21*s,10,y+1,3,6,cream)
   m.pointed(15*s,7,y+1,2,6,cream,1)
 # Deep tri-arched loggia and stepped gables under the dome.
 for x in range(-10,11):
  for z in range(1,6):
   if z in [1,5]:m.post(x,z,1,24,chalk)
   for y in (9,18,24):p(x,y,z,cut)
   if abs(x)==10:m.post(x,z,1,24,cut)
  for y in (9,18,24):p(x,y,0,trim if x%3==0 else cut)
  p(x,10,0,rib)
 for cx in (-6,0,6):
  for z in (1,5):m.pointed(cx,z,1,3,8,cream)
  for z in (1,5):m.pointed(cx,z,10,3,8,cream,0,True)
  m.pointed(cx,1,19,3,5,cream,0,True)
  m.hood(cx,0,19,3)
  for dx in (-3,3):m.pier(cx+dx,0,1,25)
  m.lit(cx,8,0)
 for x in [-9,-3,3,9]:
  m.needle(x,25,1,1,13 if abs(x)>4 else 9)
  m.banner(x,17,-1,'green')
 for x in range(-9,10):
  for z in range(2,11):
   y=24+(9-abs(x))//2
   m.post(x,z,24,y-1,red);p(x,y,z,slate)
 for x in range(-10,11):
  for z in range(26,35):
   if math.hypot(x,z-19)>=8:m.post(x,z,22,24,slate)
 for x in range(-12,13):
  for v in range(-12,13):
   r=math.hypot(x,v);theta=math.atan2(x,v)
   z=19+v
   if 9.2<=r<10.35:
    m.post(x,z,22,36,cream)
    m.post(x,z,25,34,blue if abs(math.cos(8*theta))>.62 else chalk)
    if abs(math.sin(4*theta))<.25:m.pier(x,z,1,34)
   if 9<=r<=11.4:
    for y in [23,24,34,36]:p(x,y,z,cut if y!=36 else brass)
   if r>10.48:continue
   y=36+round(15*math.sqrt(max(0,1-(r/10.5)**2)))
   # An inner layer ties together the stepped rings above the gallery.
   low=36+round(15*math.sqrt(max(0,1-((r+1.1)/10.5)**2)))
   stripe=abs(math.sin(8*theta))*r<3.9
   m.post(x,z,max(36,low-1),y,red if not stripe else gold)
   if stripe:p(x,y+1,z,brass)
 for i in range(16):
  theta=i*math.pi/8;x=round(math.sin(theta)*11);z=19+round(math.cos(theta)*11)
  m.pier(x,z,24,36);m.finial(x,37,z,6 if i%2==0 else 4)
 m.needle(0,51,19,2,9)
 m.post(0,19,35,51,'iron_chain');m.chandelier(0,35,19)
 return m.save()

def court():
 m=Hall('court',43,36,31);p=m.put
 # A five-block stylobate, two ranks of eight columns, tall central courtroom.
 m.dais(16,15,5)
 for x in range(-20,21):
  for z in range(12,35):
   if z>=14 or abs(x)>15:m.post(x,z,1,4,stone);p(x,5,z,cut)
   if z>=14:
    if abs(x)==20 or z in (14,34):
     m.post(x,z,6,21,ivory)
     v=z if abs(x)==20 else x
     if v%4 in (1,2):
      m.post(x,z,8,13,blue);m.post(x,z,16,19,ice)
      p(x,14,z,amber)
    if abs(x)>=14:p(x,14,z,wood)
    p(x,21,z,ivory if (x+z)%5 else trim)
    if abs(x)<=2 and z<29:p(x,6,z,'red_carpet')
    k=min(20-abs(x),z-14,34-z,6)
    m.post(x,z,22,22+k//2,slate)
    if k%2==0:p(x,22+k//2,z,copper)
   if z==12 and abs(x)>15:m.post(x,z,6,22,ivory)
  if abs(x)%4==0:
   m.pier(x,35,6,21)
   if abs(x)>12:m.pier(x,13,6,21)
  for y in (5,15,21,22):p(x,y,35,cut)
 for s in (-1,1):
  for z in range(12,36):
   if z%4==0:m.pier(21*s,z,6,21,ivory)
   for y in [4,5,15,21,22]:p(s*21,y,z,cut if y!=15 else cap)
  for z in [16,22,28,33]:
   m.pier(s*14,z,6,21)
   m.lit(13*s,13,z)
  for z in range(16,34):
   m.rail(14*s,15,z,False)
  m.flight(-18 if s<0 else 17,5,18,9)
  for z in (18,21,24,27):
   for x in range(4,12):m.stair(s*x,6,z,'north','dark_oak_stairs')
  for x in range(4,12):
   p(x*s,6,30,wood);p(x*s,7,30,beam)
  # Bronze urns and torch stands on the stair cheeks.
  for z in (1,5):
   m.pier(s*15,z,min(z+2,6),min(z+2,6)+3,ivory)
   p(s*15,min(z+2,6)+4,z,brass);p(s*15,min(z+2,6)+5,z,'lantern')
 for z in [7,11]:
  for x in (-15,-11,-7,-3,3,7,11,15):
   for dx in [-1,0,1]:
    for v in [-1,0,1]:
     for y in (6,7,20,21):p(x+dx,y,z+v,trim if y in (7,20) else cut)
     if abs(dx)+abs(v)==1:
      for y in range(8,20):p(x+dx,y,z+v,rib)
   m.post(x,z,8,19,ivory)
   for y in [8,19]:
    for dx in [-1,1]:p(x+dx,y,z,cream);p(x,y,z+dx,cream)
 # Bronze acroteria, clerestory and dentils on the long returns.
 for s in (-1,1):
  for z in (14,32):
   m.pier(s*19,z,22,24,ivory)
   p(s*19,25,z,brass);p(s*19,26,z,'lantern')
  for z in range(14,35,2):p(21*s,20,z,trim)
 for x in range(-12,13):
  for z in range(20,29):
   k=min(12-abs(x),z-20,28-z)
   if k==0:
    m.post(x,z,26,28,cut if (x+z)%3==0 else ice)
   elif (x+z)%3!=0:
    m.post(x,z,21,25,ice)
   m.post(x,z,29,29+k//2,copper if k%2==0 else slate)
   if k==0:p(x,29,z,brass)
  if x%3==0:p(x,30,20,cap,type='bottom');p(x,30,28,cap,type='bottom')
 # Rectangular door surrounds, full-width cornices and recessed tympanum.
 for cx in (-9,0,9):
  r=2 if cx else 3
  for dx in range(-r,r+1):
   for y in range(6,16):
    if abs(dx)==r or y==15:p(cx+dx,y,14,trim if y==15 else cream)
    else:m.hole(cx+dx,y,14)
   p(cx+dx,16,13,cut)
 for x in range(-16,17):
  q=abs(x);high=33-q//2
  for z in range(5,15):
   for y in [22,23,24]:p(x,y,z,cut if y!=23 else ivory)
   if z>=6:
    if z in (6,14):m.post(x,z,25,high-1,cream)
    m.post(x,z,high-1,high,ivory if z==6 else slate)
    if q%2:p(x,high+1,z,cap,type='bottom')
   else:
    p(x,high,z,ivory);p(x,high-1,z,cut)
    if x%2==0:p(x,21,z,trim)
  p(x,24,4,cap,type='top')
  if x%2==0:p(x,23,4,trim)
  if 7<=q<=13:
   m.post(x,5,25,high-2,ivory if q%2 else cut)
 # Relief of the scales of justice.
 m.post(0,5,25,31,brass)
 for x in range(-5,6):p(x,29,5,gilt)
 for s in [-1,1]:
  for x in [3,5]:m.post(x*s,5,27,28,gold)
  for x in [3,4,5]:p(x*s,26,5,brass)
 for x in range(-8,9):
  for z in (30,31,32,33):p(x,6,z,wood)
  p(x,7,31,beam)
  if x%3==0:p(x,8,31,'lectern')
 for z in [19,26]:m.chandelier(0,21,z)
 return m.save()

def exchange():
 m=Hall('exchange',47,31,24);p=m.put
 wing(m,22,6,29,[0,8,18],red)
 # The cloth merchants' long, open arcade with a stepped gable at each end.
 for x in range(-22,23):
  for z in range(2,7):
   p(x,8,z,cut);p(x,18,z,wood)
   if z==2:m.post(x,z,1,18,red)
   if abs(x)==22:m.post(x,z,1,18,red)
   if abs(x)==22 and z in [3,4]:m.post(x,z,10,16,ice)
  for y in [8,18]:
   p(x,y,1,cut)
   p(x,y-1,1,cap,type='top')
  for z in range(1,31):
   k=min(z-1,30-z,12)
   y=19+k
   p(x,y-1,z,beam)
   if k>=12:p(x,y,z,copper)
   else:m.stair(x,y,z,'south' if z<15 else 'north',lead)
   if abs(x)==22:m.post(x,z,19,y-1,red)
 for s in (-1,1):
  for z in range(1,31):
   h=21+2*(min(z-1,30-z,12)//2)
   m.post(s*22,z,19,h,red)
   p(s*22,h+1,z,cream);p(s*23,h,z,cut)
   if z%4==0 and 4<=z<=26:m.pointed(s*22,z,20,2,min(h-21,7),cream,1,True)
  for x in (8,12,16,20):
   m.pointed(s*x,2,1,2,7,cream);m.pointed(s*x,6,1,2,7,cut)
   m.pointed(s*x,2,9,2,8,chalk,0,True)
   m.hood(s*x,1,16,2)
   for dx in [-2,2]:
    m.pier(s*(x+dx),1,1,18,cream)
    m.banner(s*(x+dx),14,0,'green' if x%8==0 else 'red')
   m.lit(s*x,7,1)
   for u in (-1,0,1):
    for z in (4,5,6):
     m.post(s*x+u,z,21,25-abs(u),red if u else ice)
     p(s*x+u,26-abs(u),z,copper)
    p(s*x+u,5,-1,'white_wool' if u==0 else 'green_wool' if x%8 else 'red_wool')
    for z in (0,1):p(s*x+u,6,z,wood)
    m.stair(s*x+u,5,0,'south',tile)
   # Merchant counters behind the open arcade.
   for z in [10,16,22]:
    if x>16:continue
    for dx in (-1,0,1):
     p(s*x+dx,1,z,'barrel',facing='up')
     p(s*x+dx,2,z,'green_wool' if (dx+x+z)%3 else 'white_wool')
  for z in [2,29]:
   m.pier(22*s,z,1,24);m.needle(22*s,25,z,1,10)
  for z in (10,17,24):
   m.pier(s*5,z,1,17,beam)
   m.lit(s*4,7,z)
  for z in range(11,27):
   p(s*12,9,z,'bookshelf')
   if z%5==0:p(12*s,10,z,'lantern')
 # Roofed loading bays and smaller high dormers on the service street.
 for cx in range(-18,19,6):
  for u in range(-2,3):
   for z in range(22,29):
    h=27-abs(u)
    m.post(cx+u,z,21,h-1,red if u else beam)
    if z==28 and abs(u)==1:m.post(cx+u,z,22,h-2,ice)
    p(cx+u,h,z,copper if not u else slate)
   p(cx+u,27-abs(u),29,cut)
   p(cx+u,21,29,trim)
  m.post(cx,29,25,27,beam)
  for z in (29,30,31):p(cx,25,z,beam,axis='z')
  m.lit(cx,24,31)
  for u in (-1,1):
   m.post(cx+u,29,22,24,ice)
   m.post(cx+2*u,29,22,25,cream)
 for cx in (-14,-7,0,7,14):
  for z in range(18,22):
   for u in [-1,0,1]:
    m.post(cx+u,z,28,31-abs(u),cut if u else ice)
    p(cx+u,32-abs(u),z,slate)
 for x in range(-22,23):
  p(x,31,15,brass if x%3==0 else slate)
  p(x,32,15,copper if x%6 else brass)
  for y in (8,18):
   p(x,y,30,cut if x%4 else trim)
 for x in range(-20,21,4):
  m.pointed(x,29,9,2,8,cream,0,True)
  m.pointed(x,29,1,2,7,cut,0,True)
 # Square belfry with open louvres, a clock, four corner turrets and weather vane.
 for x in range(-6,7):
  for z in range(0,13):
   d=max(abs(x),abs(z-6))
   if d==6:m.post(x,z,1,39,red if abs(x)<6 else cream)
   for y in (8,18,32,39):p(x,y,z,cut)
  for y in [9,19,31,39]:p(x,y,-1,trim if x%2==0 else cut)
 for z in [0,2,6,12]:m.pointed(0,z,1,4,7,cream)
 for x in [-5,5]:
  m.pier(x,-1,1,39)
  m.banner(x,17,-2,'green')
 for x in (-3,0,3):m.pointed(x,0,11,2,7,cream,0,True)
 for i in (-2,2):
  m.pointed(i,0,33,2,5,cream);m.pointed(i,12,33,2,5,cream)
  for s in (-1,1):m.pointed(s*6,6+i,33,2,5,cream,1)
 for x in range(-5,6):
  for v in range(-5,6):
   d=math.hypot(x,v)
   if d<5.4:
    b=dark if 4.6<d or x==0 and v>=0 or v==0 and 0<=x<=3 else brass if d>=3.85 else ivory
    p(x,25+v,-1,b)
    if 3<d<4.25 and (x*v==0 or abs(x)==abs(v)):p(x,25+v,-2,gilt)
 for x in [-5,5]:
  for z in (1,11):m.needle(x,40,z,1,9)
 m.bell(0,38,6);m.needle(0,40,6,5,16)
 m.flag(0,58,6)
 for z in (16,24):m.chandelier(0,18,z)
 return m.save()

def generate():
 ids=json.loads((A/'index.json').read_text())
 known={s['Name'] for f in ids if not f.startswith('v07_24_') for s in json.loads((A/f).read_text())['palette']}
 for build in [cathedral,palace,court,exchange]:
  m=build()
  assert all(s['Name'] in known for s in m['palette']),[s for s in m['palette'] if s['Name'] not in known]
  export(m)
if __name__=='__main__':generate()
