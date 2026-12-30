#!/usr/bin/env python3
'''Read native serialized BlockLight (not sky, not a nighttime client screenshot). Count at head and foot directly above genuine connected saved road cells; name a min and quartiles.'''
from pathlib import Path
import sys,collections,functools,json,statistics
P=Path;run,repo,typ,x,z,out=sys.argv[1:];run=P(run);sys.path.insert(0,str(P(repo).resolve()/'tools/architecture_replay'));import city_saved as S;from mca_reader import chunk
r,ps,road,_=S.A.load(run,typ,int(x),int(z));walk={p:y for p,y in road.items()if S.walkable(r,p[0],y,p[1])};conn=S.flood_road(walk,(int(x),int(z)));missing=collections.Counter();
@functools.lru_cache(maxsize=4000)
def arr(cx,sy,cz):
 c=chunk(r,cx,cz);return (next((s for s in c['sections'] if s['Y']==sy),{}).get('BlockLight'), c.get('isLightOn',False),c['Status']) if c else (None,False,None)
def light(x,y,z):
 a,on,status=arr(x//16,y//16,z//16)
 if status!='minecraft:full' or not on: missing[str((status, bool(on)))]+=1;return None
 if a is None:return 0 # native omitted zero-initialized block-light section
 pos=((y&15)<<8)|((z&15)<<4)|(x&15);return (a[pos>>1]>>(4*(pos&1)))&15
outd={};
for h in (1,2):
 scores={p:light(p[0],road[p]+h,p[1]) for p in conn};keep=collections.Counter(v for v in scores.values()if v is not None);n=sum(keep.values());dark=[(p,road[p]+h)for p in sorted(scores) if scores[p]==0];sample=dark[len(dark)//2] if dark else None;outd[str(h)]=dict(counts=sorted(keep.items()),verified=n,dark=len(dark),fraction_light_at_least_1=round(sum(v for k,v in keep.items() if k>=1)/max(1,n),4),fraction_light_at_least_4=round(sum(v for k,v in keep.items()if k>=4)/max(1,n),4),median=statistics.median(keep.elements()) if n else None,dark_example_xyz=[sample[0][0],sample[1],sample[0][1]] if sample else None)
v=dict(sample=[int(x),int(z)],jar_sha256=json.loads((run/'inputs.json').read_text())['sha256'],connected_walkable_roads=len(conn),vertical_offsets=outd,uninitialized_or_partial=dict(missing),limits='Only native static block light on connected, walkable saved roads, with initialized FULL chunks. Does not represent sky/weather, GPU images, mob spawn rules, intervening lights or interior rooms.');P(out).write_text(json.dumps(v,indent=2));print(v)
