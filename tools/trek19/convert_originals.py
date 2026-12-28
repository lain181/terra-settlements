#!/usr/bin/env python3
"""Read only six pinned original assets from the user-approved Trek archive.
1. prepare ZIP out.json ; 2. native TrekRotate.java ; 3. finish ZIP rotated.json.
Never transfers external code, structure markers, author placed entities, inventories,
loot references or arbitrary block entity tags. All visible block cells are retained.
"""
import argparse,sys,gzip,json,zipfile,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from mca_reader import NBT
SRC='Trek (hotsuop, Hugger), MIT; actual B0.6.2.1 Minecraft 26.3 template. Credits: META-INF/licenses/Trek.txt'
ARCHIVE_SHA512='b26d81168e2d2dcee46bf7662a37515732e3c09be74a0dfcc87ea3c7e3690d56ae3221081019453e83ceb9599f9878d53b0956da72fbe61b798b75f304adfa16'
# raw hash, northward primary approach rotation (clockwise quarter-turn count), source road anchor,
# exact planned w/d, source door, source interior stand or None, use, climates, settlement contexts.
SPECS={
'snow_cottage':('d17219342a6eec6151d5c5027fb5b97302f69bf63679f1cca1ace861b95536c4',2,(4,0,12),(11,13),(5,2,8),(4,2,7),29,['SNOW'],['hamlet','village','edge']),
'spruce_cottage':('2e2d9e0f0fad61929b4a5fa795fde21c9074012bfc7a298a9e3c06977c971178',1,(-1,0,5),(11,13),(3,2,4),(5,2,4),29,['ALPINE','TAIGA','VALLEY'],['hamlet','village','edge']),
'explorer_cabin':('1e256db0cdbd132b667fa099b7c9fb11e0516ae7fa24b34468689de00d38fee4',2,(15,0,27),(31,28),(17,3,18),None,21,['ALPINE','TAIGA'],['hamlet','village','edge']),
'plains_cottage':('76202b6cea9839c243bbbbb5039e4e7100cd8df0590cd9ee7366b8620f8f67c5',0,(18,1,0),(37,44),(18,2,12),(18,2,14),29,['VALLEY','BIRCH'],['village','edge']),
'wooden_manor':('e79c6ff2da3137d9c3253eeac27283936a846baea2b5946d59649a461c6d4cdc',2,(14,0,46),(29,48),(14,1,36),None,3,['VALLEY','BIRCH','ALPINE'],['town','city']),
'church':('ef0d0665a06f8e0289abf5e5d04431fdcdd1ae62af38a599765e7f5f5a37f64a',3,(20,0,6),(13,21),(18,1,4),None,23,['ALPINE','VALLEY','TAIGA','HIGHLAND','BIRCH'],['village','town','city']),
}
AIR={'minecraft:air','minecraft:cave_air','minecraft:void_air','minecraft:structure_void'}
DISALLOWED={'minecraft:command_block','minecraft:chain_command_block','minecraft:repeating_command_block','minecraft:jigsaw','minecraft:structure_block','minecraft:spawner','minecraft:tnt','minecraft:end_portal','minecraft:nether_portal'}
GALLERY='https://schemkit.com/gallery/trek-'
def skin(name,props):
 return {'Name':name,**({'Properties':dict(sorted(props.items()))} if props else {})}
def key(d):return json.dumps(d,sort_keys=True,separators=(',',':'))
def reorient(x,y,z,anchor,k):
 x,y,z=x-anchor[0],y-anchor[1],z-anchor[2]
 for _ in range(k):x,z=-z,x
 return (x,y,z)
def raw(z,stem):
 spec=SPECS[stem];entry=f'data/trek/structure/overworld/{"rare" if stem=="wooden_manor" else "medium"}/{stem}.nbt'
 b=z.read(entry)
 if hashlib.sha256(b).hexdigest()!=spec[0]:raise ValueError('Source asset changed: '+stem)
 j=NBT(gzip.decompress(b)).root();out={};transitions=Counter()
 for node in j['blocks']:
  p=j['palette'][node['state']];name=p['Name'];props=dict(p.get('Properties',{}))
  if name=='minecraft:jigsaw':
   actual=node.get('nbt',{}).get('final_state');assert actual and '[' not in actual,(stem,actual)
   transitions[actual]+=1;name=actual;props={}
  if name in AIR:continue
  if name in DISALLOWED or not name.startswith('minecraft:'):raise ValueError((stem,name))
  pos=tuple(node['pos'])
  if pos in out:raise ValueError('Duplicate coordinate')
  out[pos]=skin(name,props)
 return j,out,transitions,entry
def main():
 ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['prepare','finish']);ap.add_argument('zip',type=Path);ap.add_argument('native',type=Path)
 ap.add_argument('--assets',type=Path,default=ROOT/'src/main/resources/assets/terra_settlements/blueprints');ap.add_argument('--report',type=Path,default=HERE/'originals-manifest.json')
 args=ap.parse_args();assert hashlib.sha512(args.zip.read_bytes()).hexdigest()==ARCHIVE_SHA512,'Unverified archive'
 with zipfile.ZipFile(args.zip) as z:
  models={s:raw(z,s) for s in SPECS}
 if args.stage=='prepare':
  d={key(p):p for j,blocks,t,e in models.values() for p in blocks.values()};args.native.write_text(json.dumps({k:d[k] for k in sorted(d)},indent=1)+'\n');return
 native=json.loads(args.native.read_text()); report={'source_project':'https://modrinth.com/datapack/trek','version':'https://modrinth.com/datapack/trek/version/LvAOPa1r','archive_sha512':ARCHIVE_SHA512,'data_version_in':3337,'source_nbt_block_entity_data_copied':False,'game_entities_copied':False,'templates':{}}
 args.assets.mkdir(exist_ok=True,parents=True)
 for s,(j,input_raw,jigs,entry) in models.items():
  digest,k,o,(w,d),door,stand,role,families,contexts=SPECS[s];ident='v19_trek_'+s
  def tr(p):return reorient(*p,o,k)
  pal=[];imap={};blocks=[];placed={};updated=Counter();floor=set()
  for p,old in sorted(input_raw.items(),key=lambda item:(tr(item[0])[1],tr(item[0])[2],tr(item[0])[0])):
   pos=tr(p);q=native[key(old)][k];ks=key(q)
   updated[(old['Name'],q['Name'])]+=1
   if ks not in imap:imap[ks]=len(pal);pal.append(q)
   assert pos not in placed;placed[pos]=q
   x,y,v=pos;assert abs(x)<=w//2+2 and -3<=y<=50 and -3<=v<=d+1,(s,pos)
   blocks+=list(pos)+[imap[ks]]
   if y==0 and q['Name'] not in ('minecraft:water','minecraft:seagrass','minecraft:tall_seagrass'):floor.add((x,v))
  # Even where native grading handles outside roads, no artificial platform is built in authored yards.
  # Mask only coordinates with an original solid footprint, no bounding rectangle over the garden.
  if s=='plains_cottage':floor={p for p in floor if placed[p[0],0,p[1]]['Name'] not in {'minecraft:kelp','minecraft:short_grass','minecraft:tall_grass','minecraft:lilac','minecraft:peony','minecraft:dandelion','minecraft:fern','minecraft:sugar_cane','minecraft:poppy'}}
  dd=tr(door);assert placed[dd]['Name'].endswith('_door') and placed[dd].get('Properties',{}).get('half')=='lower'
  locspawn=tr(stand) if stand else None
  if locspawn:
   x,y,v=locspawn;assert (x,y,v) not in placed and (x,y+1,v) not in placed and (x,y-1,v) in placed,(s,locspawn)
  height=max(p[1] for p in placed)+1
  desc={'id':ident,'source':SRC,'roles':[role],'families':families,'contexts':contexts,'w':w,'d':d,'height':height,'spawn':list(locspawn) if locspawn else None,'floor_mask':[list(p) for p in sorted(floor)],'palette':pal,'blocks':blocks}
  target=args.assets/(ident+'.json');target.write_text(json.dumps(desc,separators=(',',':'))+'\n')
  sha=hashlib.sha256(target.read_bytes()).hexdigest()
  ents=[e.get('nbt',{}).get('id') for e in j.get('entities',[])]
  input_final=sum(jigs.values())-jigs['minecraft:air']
  report['templates'][ident]={'source_entry':entry,'source_nbt_sha256':digest,'source_size_xyz':j['size'],'output_sha256':sha,'source_anchor_for_local_000':o,'output_of_source_000':tr((0,0,0)),'quarter_turns_clockwise':k,'width_depth_height':[w,d,height],'source_primary_door':door,'local_primary_door':dd,'local_spawn':locspawn,'role_id':role,'beds':sum(1 for q in placed.values() if q['Name'].endswith('_bed') and q.get('Properties',{}).get('part')=='head'),'authored_visible_cells_excluding_markers':len(input_raw)-input_final,'jigsaws_resolved_to_source_state':dict(jigs),'output_occupied_cells':len(placed),'discarded_placed_entities':ents,'skipped_arbitrary_block_entity_tags':dict(Counter(block['nbt'].get('id','?') for block in j['blocks'] if block.get('nbt'))),'native_renamed_ids':{a+' -> '+b:v for (a,b),v in updated.items() if a!=b}}
  print(ident,w,d,height,len(placed),sha)
 args.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
