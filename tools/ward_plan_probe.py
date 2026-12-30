#!/usr/bin/env python3
"""Compare model-side dry non-road ward roofs. Not a saved-world assertion."""
import collections,gzip,json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw
wet=set()
with gzip.open(sys.argv[1],'rt') as f:
 next(f)
 for line in f:
  x,z,g,t=map(int,line.split())
  if t>g:wet.add((x,z))
def hull(nodes):
 q=sorted(set(nodes))
 def side(q):
  H=[]
  for n in q:
   while len(H)>1 and ((H[-1][0]-H[-2][0])*(n[1]-H[-2][1])-(H[-1][1]-H[-2][1])*(n[0]-H[-2][0]))<=0:H.pop()
   H.append(n)
  return H
 return side(q)[:-1]+side(list(reversed(q)))[:-1]
for file in sys.argv[2:]:
 corners=[];roads=set();fields=set();roof=set();anchors=[];homes=[]
 for line in Path(file).read_text().splitlines():
  a=line.split()
  if a[0]=='form':form=a[1]
  elif a[0]=='anchor':anchors.append(tuple(map(int,a[1:])))
  elif a[0]=='plot':
   x,z,w,d,r,role=map(int,a[1:7]);ident=a[8];homes.append((x,z,ident)) if a[7]=='true' else None
   for u in (-w//2+1,w//2):
    for v in (0,d-1):
     xx,zz=((u,v),(-v,u),(-u,-v),(v,-u))[r];corners.append((x+xx,z+zz))
  else:{'road':roads,'roof':roof,'field':fields}[a[0]].add(tuple(map(int,a[1:])))
 if not corners:print(file,form,'NO BUILDINGS');continue
 H=hull(corners);x0=min(x for x,z in H);x1=max(x for x,z in H);z0=min(z for x,z in H);z1=max(z for x,z in H)
 im=Image.new('1',(x1-x0+1,z1-z0+1));ImageDraw.Draw(im).polygon([(x-x0,z-z0)for x,z in H],fill=1)
 dry={(x,z)for x in range(x0,x1+1)for z in range(z0,z1+1)if im.getpixel((x-x0,z-z0))}-wet-roads
 buckets=[set()for _ in range(4)]
 for p in dry:
  i=min([0,3,2,1],key=lambda k:abs(p[0]-anchors[k][0])+abs(p[1]-anchors[k][1])+(7 if k==3 else 0))
  buckets[i].add(p)
 metrics=[]
 for i,p in enumerate(buckets):
  b=p&roof;a={q for q in p if math.dist(q,anchors[i])<=32}
  metrics.append((round(100*len(b)/max(1,len(p)),2),round(100*len(a&roof)/max(1,len(a)),2),len(b),len(p),len(p&fields)))
 ids=collections.Counter(o[2] for o in homes)
 print(file,form,'homes',len(homes),'ids',len(ids),'largest exact copy',max(ids.values(),default=0),'OLD EXCHANGE YARD CROFT (whole %, R32%, roof, dry, fields)',metrics)
