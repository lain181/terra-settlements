#!/usr/bin/env python3
"""Build original shallow two-storey lodgings for narrow interior closes. Not asset conversions."""
import sys,json,base64
from pathlib import Path
rt=Path(__file__).resolve().parents[2];D=rt/'src/main/resources/assets/terra_settlements';B=D/'blueprints';sys.path.insert(0,str(rt/'tools/facades28'));from workshop import KITS,DIR,ROOF_BLOCK
def model(reg,j,extra=0):
 k=KITS[reg];w=[5,5,7,5,7,7,9,5][j];d=[5,6,5,5,6,5,6,5][j]+extra;a=w//2;Y=7+(j in (2,6));id=f'v38_deep_close_{reg}_{j}' if extra else f'v37_close_{reg}_{j}'
 brick=reg in ('quay','sun'); base=k.foot;win='light_gray_stained_glass_pane' if reg in ('quay','pine') else 'glass_pane'; plaster=k.plaster.split()[j%len(k.plaster.split())]
 roof=k.roofs.split()[(j//2)%len(k.roofs.split())];wood=k.joinery;V={};roofpoints=set()
 def put(x,y,z,block,**pr):V[x,y,z]=(block,tuple(sorted(pr.items())))
 for z in range(d):
  for x in range(-a,a+1):
   put(x,0,z,base if z in (0,d-1) or abs(x)==a else wood+'_planks')
   put(x,4,z,wood+'_planks')
   for y in range(1,Y+1):
    if abs(x)!=a and z not in (0,d-1): continue
    block=plaster
    if y==4 or abs(x)==a and z in (0,d-1):block=k.dress if brick else 'stripped_'+k.wood+'_log'
    put(x,y,z,block)
 # Streets can touch the *blind* party gables; occupants still have light at both ends.
 for z in (0,d-1):
  for x in [-a+1,a-1]:
   for y in (2,5,6):
    if z==0 and y==2 and j%3==0 and x<0:continue
    put(x,y,z,win)
 for y,half in ((1,'lower'),(2,'upper')):put(0,y,0,wood+'_door',facing='north',hinge='right' if j&1 else 'left',half=half)
 # Compact hall, one accessible workbench, a true cupboard. Upper bed loft reached by
 # a supported ladder: all eight floor plans are checked as walking graphs below.
 station=['cartography_table','crafting_table','loom','bookshelf','crafting_table','bookshelf','smoker','loom'][j]
 role=[14,18,26,13,18,13,17,26][j]
 put(-a+1,1,1,station,**({'facing':'east'} if station in ('loom','smoker') else {}));put(-a+1,1,2,'barrel',facing='east')
 for y in range(1,6):put(a-1,y,d-2,'ladder',facing='west')
 for z,part in ((1,'foot'),(2,'head')):put(-a+1,5,z,('blue' if j%2==0 else 'white')+'_bed',facing='south',part=part)
 if w>=7:put(-a+1,1,d-2,'chest',facing='east')
 if j in (1,3,6):put(0,3,0,k.dress if brick else wood+'_planks')
 for z in range(-1,d):
  for x in range(-a,a+1):
   if reg=='sun':
    y=Y+1;put(x,y,z,'smooth_sandstone');continue
   cross=j in (1,4,7) # some ridges follow the street, some face it
   delta=(min(z+1,d-1-z) if cross else a-abs(x));h=Y+1+delta;peak=(delta==(d//2 if cross else a))
   for q in range(Y+1,h):
    if (z in (0,d-1) or abs(x)==a) and z>=0:put(x,q,z,plaster if j%2==0 else wood+'_planks')
   if peak:put(x,h,z,roof+'_slab',type='bottom')
   else:put(x,h,z,roof+'_stairs',facing=('south' if z<(d-1)/2 else 'north') if cross else ('east' if x<0 else 'west'),half='bottom')
   roofpoints.add((x,h,z))
 if j in (0,3,4,6):
  x=a-1;z=d-2;h=max(y for u,y,v in V if u==x and v==z)
  for y in range(h,h+3):put(x,y,z,'bricks' if brick else 'stone_bricks');roofpoints.discard((x,y,z))
  put(x,h+3,z,'brick_wall' if brick else 'stone_brick_wall')
 # One upper drip-cornice contrasting with low market shop fronts. No random planter spam.
 if j in (1,2,6):
  for x in range(-a+1,a):put(x,4,-1,wood+'_slab',type='top')
 # Real front and rear glazing; populate vanilla face links horizontally.
 for (x,y,z),(b,p) in list(V.items()):
  if not b.endswith('glass_pane'):continue
  links={}
  for n,(dx,dz) in DIR.items():
   t=V.get((x+dx,y,z+dz)); 
   if t and not(t[0].endswith(('ladder','_bed','_door'))):links[n]='true'
  put(x,y,z,b,**links)
 blocks=[];palette={};bits=bytearray((len(V)+7)//8)
 for i,(p,v) in enumerate(sorted(V.items(),key=lambda e:(e[0][1],e[0][2],e[0][0]))):
  blocks+=list(p)+[palette.setdefault(v,len(palette))]
  if p in roofpoints and reg!='sun':bits[i//8]|=1<<(i%8)
 m=dict(id=id,source='Terra Settlements / original deep burgage 38' if extra else 'Terra Settlements / original court houses 37',w=w,d=d,height=max(y for x,y,z in V),roles=[role,13] if role!=13 else [13],families=['COURT37'],contexts=['court37'],spawn=[0,1,1],floor_mask=[[x,z] for z in range(d) for x in range(-a,a+1)],palette=[dict(Name='minecraft:'+b,Properties=dict(p)) for b,p in palette],blocks=blocks)
 # Passability, real beds and workstation, not an unexplorable solid facade.
 def b(x,y,z):return V.get((x,y,z),('air',()))[0]
 open0=lambda t:t in ('ladder','air') or t.endswith('_door')
 def valid(x,y,z):
  return -a<x<a and 0<=z<d-1 and 1<=y<=5 and open0(b(x,y,z)) and open0(b(x,y+1,z)) and (b(x,y,z)=='ladder' or not open0(b(x,y-1,z)) or b(x,y-1,z)=='ladder')
 seen={(0,1,0)};l=list(seen)
 for x,y,z in l:
  for dx,dy,dz in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,1,0),(0,-1,0)):
   q=x+dx,y+dy,z+dz
   if q in seen or dy and b(x,y,z)!='ladder' or not valid(*q):continue
   seen.add(q);l.append(q)
 for x,y,z in [(-a+1,5,1),(-a+1,1,1),(-a+1,1,2)]:
  assert any((x+dx,y,z+dz) in seen for dx,dz in DIR.values()),(id,'unreachable interior',x,y,z)
 for x in (-a,a):
  assert all(not b(x,y,z).endswith(('glass_pane','_door')) for z in range(d) for y in range(1,Y+1))
 assert (0,1,1) in seen and (a-1,5,d-2) in seen
 return m,(id,roof,base64.b64encode(bytes(bits).rstrip(b'\0')).decode())
if __name__=='__main__':
 rows=[];files=[];check='--check' in sys.argv
 def export(p,t):
  if check:assert p.read_text()==t,p
  else:p.write_text(t)
 for reg in KITS:
  for j in range(8):
   m,line=model(reg,j);name=m['id']+'.json';files.append(name)
   export(B/name,json.dumps(m,separators=(',',':'))+'\n')
   if line[2]:rows.append('\t'.join(line))
 idx=B/'index.json';entries=json.loads(idx.read_text());old=[x for x in entries if not x.startswith(('v37_close_','v38_deep_close_'))];extra=[x for x in entries if x.startswith('v38_deep_close_')];export(idx,json.dumps(old+sorted(files)+extra,indent=2)+'\n')
 export(D/'roof-faces-37.tsv','# Exact authored court-house roof indices only; no chimney or window trim.\n'+'\n'.join(sorted(rows))+'\n')
 print(f'MEWS37 PASS {len(files)} regional variants of eight house plans, {len(rows)} exact pitched masks; 48 reachable ladders, beds and storage')
