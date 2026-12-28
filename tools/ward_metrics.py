#!/usr/bin/env python3
"""Compare actual MorphologyAudit JSON, not imagined streets. No third-party dependencies."""
import argparse, collections, json, math, pathlib, statistics

def measure(plan):
    cx,_,cz=plan['center']; span=209; size=span*span
    def cell(x,z): return (z-cz+span//2)*span+x-cx+span//2
    solid=bytearray(size);floor=bytearray(size)
    for x,y,z,material in plan['roads']: solid[cell(x,z)]=1
    buildings=plan['buildings']
    for b in buildings:
        for x,z in b['cells']: floor[cell(x,z)]=1
    # Four-neighbour flood fill of the complement of the physical road raster.
    # Ignore the exterior component, small pinholes and unoccupied enclosures.
    enclosed=[];outer=[]
    for k in range(size):
        if solid[k]:continue
        q=collections.deque([k]);solid[k]=1;touch=False;cells=plots=0
        while q:
            v=q.popleft();x,z=v%span,v//span;cells+=1;plots+=floor[v];
            touch|=x==0 or z==0 or x==span-1 or z==span-1
            for n in (v-1 if x else -1,v+1 if x<span-1 else -1,v-span if z else -1,v+span if z<span-1 else -1):
                if n>=0 and not solid[n]:solid[n]=1;q.append(n)
        if not touch and cells>=45 and plots:enclosed.append(cells)
    residents=[b for b in buildings if b['resident']];dist=lambda b:math.hypot(b['x']-cx,b['z']-cz)
    strip=sum(b['role'] in (13,14,15,16,17,18,19,26,27) and dist(b)<=60 for b in buildings)
    return {'inhabited_enclosures':len(enclosed),'r32_residential_doors':sum(dist(b)<=32 for b in residents),
        'r60_houses_and_workshops':strip,'aligned_fraction':plan['alignedFraction'],'lots':len(buildings),
        'core_cover':plan['ringCoverage'][0],'middle_cover':plan['ringCoverage'][1],'edge_cover':plan['ringCoverage'][2],
        'kit_lots':sum(b['blueprint'].startswith('v07_16_') for b in buildings)}

def main():
    p=argparse.ArgumentParser();p.add_argument('directories',nargs='+',type=pathlib.Path);args=p.parse_args()
    groups=[{f.name:json.loads(f.read_text()) for f in path.glob('*-t3-*.json')} for path in args.directories]
    shared=sorted(set.intersection(*(set(g) for g in groups)))
    if not shared:raise SystemExit('No paired tier-3 JSON samples')
    for path,g in zip(args.directories,groups):
        rows=[measure(g[name]) for name in shared];avg={k:round(statistics.mean(r[k] for r in rows),3) for k in rows[0]}
        print(path.name,len(shared),json.dumps(avg))
if __name__=='__main__':main()
