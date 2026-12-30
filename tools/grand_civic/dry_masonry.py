#!/usr/bin/env python3
"""Generate/check a new cathedral ID, leaving the serialized historical asset intact.
Minecraft 26.3: MiscOverworldFeatures.SPRING_WATER (requires below, 4 valid / 1 air)
and SpringFeature.place. Check the whole coordinate set, not just one test seed.
Only the supplied, fully assembled geometry is known; surrounding world/features may differ.
"""
from pathlib import Path
import argparse,collections,hashlib,json

D=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints'
OLD='v07_24_atelier_cathedral'
NEW=OLD+'_dry'
HOSTS=set('stone granite diorite andesite deepslate tuff calcite dirt snow_block powder_snow packed_ice'.split())
AIR={'air','cave_air','void_air','structure_void'}
KNOWN_HIT=(-7,20,4)  # seed 12345, raw source at (13798,85,21722), normal city 13784/21784
def vox(j):
    return {(x,y,z):j['palette'][k]['Name'].split(':')[-1] for x,y,z,k in zip(*[iter(j['blocks'])]*4)}
def allowed(pts):
    # The required upper rock gives a finite superset of every possible target, including air.
    for (x,Y,z),upper in pts.items():
        if upper not in HOSTS:continue
        y=Y-1
        if pts.get((x,y-1,z)) not in HOSTS or pts.get((x,y,z),'air') not in HOSTS|AIR:continue
        around=[pts.get((x+dx,y+dy,z+dz),'air') for dx,dy,dz in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,-1,0))]
        if sum(m in HOSTS for m in around)==4 and sum(m in AIR for m in around)==1:yield x,y,z
def orient(pos,rot,mirror):
    x,y,z=pos
    if mirror:x=-x
    x,z=((x,z),(-z,x),(-x,-z),(z,-x))[rot]; return x,y,z
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    base=json.loads((D/(OLD+'.json')).read_bytes());pts=vox(base);change=set(allowed(pts))
    assert len(pts)==27551 and len(change)==262 and KNOWN_HIT in change and all(pts[p]=='calcite' for p in change)
    clone=json.loads(json.dumps(base));clone['id']=NEW;clone['source']='Original Terra Settlements: civic ateliers, spring-resistant masonry edition, 0.26'
    replacement=next(i for i,d in enumerate(clone['palette']) if d['Name']=='minecraft:smooth_quartz' and not d.get('Properties'))
    for i in range(0,len(clone['blocks']),4):
        if tuple(clone['blocks'][i:i+3]) in change:clone['blocks'][i+3]=replacement
    dry=vox(clone)
    assert set(pts)==set(dry) and {p for p in pts if pts[p]!=dry[p]}==change
    for mirror in (False,True):
        for r in range(4):
            shifted=lambda data:{orient(k,r,mirror):v for k,v in data.items()}
            assert set(allowed(shifted(pts)))=={orient(k,r,mirror) for k in change}
            assert not set(allowed(shifted(dry)))
    index=D/'index.json';items=json.loads(index.read_bytes());target=D/(NEW+'.json')
    raw=(json.dumps(clone,separators=(',',':'),ensure_ascii=False)+'\n').encode()
    if args.check:
        assert target.read_bytes()==raw and items.count(target.name)==1
    else:
        target.write_bytes(raw)
        if target.name not in items:items.append(target.name);index.write_text(json.dumps(items,indent=2)+'\n')
    print(f'{len(pts)} unchanged block positions; {len(change)} eligible calcite hosts -> smooth quartz; '
          f'{sum(b=="calcite" for b in dry.values())} original calcite remain, 0 eligible internal pockets across 8 transforms')
if __name__=='__main__':main()
