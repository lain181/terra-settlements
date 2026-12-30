#!/usr/bin/env python3
'''Measure an actual continuous body of water against each heritage footprint; no claim it is a sea without a saved biome tag. Crates/weather/foliage do not create water. For sea-level sites only; dyer's one-block tank is intentionally ignored.'''
import sys,json,collections,math;from pathlib import Path
run,repo,X,Z,out=sys.argv[1:];sys.path.insert(0,str(Path(repo).resolve()/'tools/architecture_replay'));import native_close_audit as A;from mca_reader import chunk,block
reg,ps,_,_=A.load(Path(run),'market_town',int(X),int(Z));ms=json.loads((Path(run)/'evidence.json').read_text());bounds=ms['samples'][0]['full_bounds'];u,v,U,V=bounds;wet=set();
for cx in range(u,U+1):
 for cz in range(v,V+1):
  n=chunk(reg,cx,cz);assert n['Status']=='minecraft:full'
  for x in range(cx*16,cx*16+16):
   for z in range(cz*16,cz*16+16):
    n,_=block(reg,x,62,z)
    if n=='minecraft:water':wet.add((x,z))
allwet=wet.copy();comps=[]
while wet:
 start=wet.pop();C={start};todo=[start]
 while todo:
  x,z=todo.pop()
  for p in [(x-1,z),(x+1,z),(x,z-1),(x,z+1)]:
   if p in wet:wet.remove(p);C.add(p);todo.append(p)
 if len(C)>=128:comps.append(C)
report={'jar':ms['sha256'],'water_body_counts_at_y62_measured_inside_witness':[len(c) for c in sorted(comps,key=len,reverse=True)],'plots':[]}
for p in ps:
 if not p.get('BlueprintId','').startswith('v25_'):continue
 a=p['W']//2;parcel=set((b[0],b[2]) for i in range(-a,a+1) for j in range(p['D']) for b in [A.world(p,i,0,j)]);edge={k for k in parcel if any(t not in parcel for t in ((k[0]+1,k[1]),(k[0]-1,k[1]),(k[0],k[1]+1),(k[0],k[1]-1)))};dist,wx,wz,house=min([(min((k[0]-b[0])**2+(k[1]-b[1])**2 for k in edge),*b,b) for c in comps for b in c],default=(math.inf,0,0,(0,0))); nearest=min(edge,key=lambda k:(math.dist(k,(wx,wz)),k));report['plots'].append(dict(id=p['BlueprintId'],at=[p['X'],p['Y'],p['Z']],parcel_water_columns_at62=len(parcel&allwet),nearest_nonsingle_water_at62=[wx,wz],point_on_parcel_perimeter=nearest,distance_xz=round(math.sqrt(dist),2)))
report['scope']='Cosmetic one-block troughs differ from a naturally contiguous area: full saved region extent only; sea level Y62. Area may extend far outside. No claim that body is an ocean rather than lake/river.';Path(out).write_text(json.dumps(report,indent=2));print(report)
