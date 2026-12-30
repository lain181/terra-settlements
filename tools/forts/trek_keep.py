"""One attributed Trek landmark. No input commands, inventories, entity data, or functions run or copied.
The 26.3 native DataFixer and rotation table from tools/trek19/TrekRotate.java supply block states."""
from pathlib import Path
import collections,json,hashlib,zipfile,sys,gzip
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT/'tools'))
from mca_reader import NBT
SHA='45889a056fb370d612e202e6b9e1d678159486576b8cb54713e6f983ee874a83'
ARC='b26d81168e2d2dcee46bf7662a37515732e3c09be74a0dfcc87ea3c7e3690d56ae3221081019453e83ceb9599f9878d53b0956da72fbe61b798b75f304adfa16'
ENTRY='data/trek/structure/overworld/rare/villager_fortress.nbt'
# Survival-safe adaptation by permission, not an unaltered paste.
SAFE={'tnt':'packed_mud','lava':'waxed_weathered_copper','infested_cobblestone':'cobblestone','infested_chiseled_stone_bricks':'chiseled_stone_bricks'}
def key(st):return json.dumps(st,sort_keys=True,separators=(',',':'))
def run():
 stage,source,table=sys.argv[1:];source=Path(source);table=Path(table)
 with open(source,'rb') as f:assert hashlib.file_digest(f,'sha512').hexdigest()==ARC
 with zipfile.ZipFile(source) as z:blob=z.read(ENTRY)
 assert hashlib.sha256(blob).hexdigest()==SHA
 d=NBT(gzip.decompress(blob)).root();assert d['DataVersion']==3337
 changes=collections.Counter();states={};voxes={};pal=d['palette']
 for obj in d['blocks']:
  item=pal[obj['state']];name=item['Name'].split(':')[1];st=dict(item.get('Properties',{}))
  if name=='jigsaw':
   val=obj['nbt']['final_state'];assert val.startswith('minecraft:') and '[' not in val
   name=val.split(':')[1];st={};changes['jigsaw → '+name]+=1
  if name in ('air','structure_void'):continue
  if name in SAFE:changes[name+' → '+SAFE[name]]+=1;name=SAFE[name];st={}
  # Small city-specific adaptation. Connect the road to the courtyard's
  # pre-existing processional route rather than leave an abrupt asphalt-to-lawn
  # seam. Existing stone, architecture, thresholds and non-grasswork stay put.
  X,Y,Z=obj['pos'];u,v=15-Z,X
  shoulders={0:-1,1:1,2:1,3:-1,5:1,8:-1,9:1,10:1}
  if Y==0 and v<=11 and (u==0 or u==shoulders.get(v)) and name in ('grass_block','dirt','dirt_path'):
   target='andesite' if v in (0,4,7) else 'gravel' if u==0 else 'coarse_dirt'
   changes['threshold: '+name+' → '+target]+=1;name=target;st={}
  # Four wall heralds/room markers have no text/pattern NBT, by design.
  if 'command' in name or name in ('jigsaw','structure_block','spawner'):raise ValueError(name)
  row={'Name':'minecraft:'+name}
  if st:row['Properties']=st
  kk=key(row);states[kk]=row;x,y,z=obj['pos'];voxes[15-z,y,x]=kk
 if stage=='prepare':table.write_text(json.dumps(states,sort_keys=True));return
 assert stage=='finish'
 R=json.loads(table.read_text());palette={};data=[];floor=[]
 for (x,y,z),k in sorted(voxes.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):
  st=R[k][1];j=key(st);data.extend([x,y,z,palette.setdefault(j,len(palette))])
  if y==0 and st['Name']!='minecraft:water':floor.append([x,z])
 id='v25_trek_charter_keep';out={'id':id,'source':'Trek B0.6.2.1 / hotsuop (MIT); original villager_fortress, survival-safe adapt. See META-INF/licenses/Trek.txt.','roles':[40],'families':['ALPINE','VALLEY','COAST','ATLANTIC','HIGHLAND','TAIGA','BIRCH','DARKWOOD','SNOW'],'contexts':['fort_landmark'],'w':31,'d':25,'height':40,'floor_mask':floor,'palette':[json.loads(k) for k in palette],'blocks':data}
 asset=ROOT/'src/main/resources/assets/terra_settlements/blueprints'/(id+'.json');asset.write_text(json.dumps(out,separators=(',',':'))+'\n')
 report={'source':'https://modrinth.com/datapack/trek/version/LvAOPa1r','licensed_individual_attribution':'https://schemkit.com/gallery/trek-villager-fortress','sha512':ARC,'entry':ENTRY,'source_sha256':SHA,'source_size_xyz':d['size'],'bbox_occupied_xyz':[25,41,30],'origin_xyz':[0,0,15],'rotation':'CW90: local = (15−sourceZ,sourceY,sourceX)','floor_mask_column_count':len(floor),'occupied':len(data)//4,'changes':dict(changes),'discarded_all_entity_and_block_entity_payloads':True,'output_sha256':hashlib.sha256(asset.read_bytes()).hexdigest()}
 (HERE/'trek-keep-manifest.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(report)
if __name__=='__main__':run()
