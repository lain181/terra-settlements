#!/usr/bin/env python3
import sys,json,collections,gzip,csv,zipfile,argparse
from pathlib import Path
arg=argparse.ArgumentParser(description='Original-cut/fill comparison on every individually authored occupied site, including civic floor masks and nominal road elevations.')
arg.add_argument('run',type=Path);arg.add_argument('--repo',type=Path,required=True);arg.add_argument('--xz',nargs=2,type=int,required=True);arg.add_argument('--terrain',type=Path,required=True);arg.add_argument('--out',type=Path,required=True);a=arg.parse_args()
src=a.repo.resolve();sys.path.insert(0,str(src/'tools/architecture_replay'));import city_saved as S
w=a.run;out=a.out;reg,ps,roads,_=S.A.load(w,'city',*a.xz);z=zipfile.ZipFile(w/'mods/terra-settlements.jar');ground={};wet=set()
for v in csv.DictReader(gzip.open(a.terrain,'rt'),delimiter='\t'):
 p=(int(v['x']),int(v['z']));ground[p]=int(v['ground']);
 if int(v['top'])>ground[p]:wet.add(p)
stats={};examples=[];whole=[];unsampled=[]
for p in ps:
 if p['Role'] in S.OMIT:continue
 id=p.get('BlueprintId')
 if not id:continue
 key='assets/terra_settlements/blueprints/'+id.removesuffix('_mirrored')+'.json'
 if key not in z.NameToInfo:unsampled.append(id);continue
 spec=json.loads(z.read(key));sign=-1 if id.endswith('_mirrored') else 1;y=p['Y'];pt={(x,zz) for u,lv in spec['floor_mask']for x,_,zz in [S.A.world(p,u*sign,0,lv)]}
 if pt-ground.keys():raise ValueError((id,len(pt-ground.keys())))
 fill=max([0]+[y-ground[k] for k in pt]);cut=max([0]+[ground[k]-y for k in pt]);n=len(pt&wet);g='resident' if p.get('Resident')==1 else 'nonresident';row=(p['X'],y,p['Z'],id)
 a=stats.setdefault(g,{'count':0,'max_fill':0,'max_cut':0,'houses_over_preexisting_water':0});a['count']+=1;a['max_fill']=max(a['max_fill'],fill);a['max_cut']=max(a['max_cut'],cut);a['houses_over_preexisting_water']+=n>0
 if fill>=4 or cut>=2 or n:examples.append({'xyz_id':row,'max_fill':fill,'max_cut':cut,'wet_floor_columns':n})
 whole.append(len(pt))
rr=collections.Counter();rwet=0;unknown=0
for k,y in roads.items():
 if k not in ground:unknown+=1;continue
 if k in wet:rwet+=1;continue
 rr[y-ground[k]]+=1
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'jar_sha256':json.loads((w/'inputs.json').read_text())['sha256'],'aliases_or_recipes_without_independent_source_mask':list(sorted(set(unsampled))),'original_ground_under_exact_native_authored_floors':stats,'largest_sites':examples,'native_road_surface_minus_original_floor_on_dry_land':dict(sorted(rr.items())),'serialized_road_cells_above_original_water':rwet,'unmeasured_road_columns':unknown,'limits':'Nonresident authored floor masks include outlying forecourts/plinths; procedural gardens/parks/recipe lots without authored masks are not scored. A road crossing water is not automatically an artificial fill.'},indent=2)+'\n');print(stats)
