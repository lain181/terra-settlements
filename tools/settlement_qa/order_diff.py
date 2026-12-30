#!/usr/bin/env python3
'''Compare two *closed*, unmodified saves (e.g. opposite forceload quadrant order or copied save reopened), exact native palette/props, all FULL chunks of start. Ignores timestamps/light/entities for geometry; reports all block deltas separately from structure-owned voxel deltas.''' 
import argparse,sys,json,hashlib,collections,struct,functools,zipfile,numpy as np
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('left',type=Path);P.add_argument('right',type=Path);P.add_argument('--repo',type=Path,required=True);P.add_argument('--source',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--xz',nargs=2,type=int,required=True);P.add_argument('--type',default='city');a=P.parse_args();d=a.repo.resolve()/'tools';sys.path.insert(0,str(d/'architecture_replay'));import city_saved as S;from mca_reader import chunk,block
clim=json.load(open(d/'architecture_replay/vanilla-defaults.json'));pool={};states=[]
def canon(v):
 return bytes(v).hex() if isinstance(v,memoryview) else str(v) if not isinstance(v,(list,dict,tuple,str,int,bool,type(None),float)) else v
sid=lambda ss:hashlib.sha256(json.dumps(ss,default=canon,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sti(p):
 name=p if isinstance(p,str) else p.get('Name',p.get('id',p.get('')));s=() if isinstance(p,str) else p.get('Properties',p.get('properties',{}));m=name.split(':')[-1];t=','.join(k+'='+v for k,v in sorted((clim.get(m,{})|dict(s)).items()));key=name+('['+t+']' if t else '')
 if key not in pool:pool[key]=len(states);states.append(key)
 return pool[key]
AIR=sti('minecraft:air');arr=np.arange(4096,dtype=np.uint64)
def decode(o):
 if not o:return np.full(4096,AIR,dtype=np.uint32)
 bs=o.get('block_states',o);pk=bs.get('palette',bs.get('Palette'))
 if not pk:return np.full(4096,AIR,dtype=np.uint32)
 p=np.array([sti(k) for k in pk],dtype=np.uint32);words=bs.get('data',bs.get('BlockStates'));n=len(p);
 if n==1 or not words:return np.full(4096,p[0],dtype=np.uint32)
 bits=max(4,(n-1).bit_length());k=64//bits;w=np.asarray(words,dtype=np.uint64); ix=(w[arr//k]>>((arr%k)*bits)) & ((1<<bits)-1);return p[ix]
rs=[S.A.load(p,a.type,*a.xz) for p in (a.left,a.right)];info=[json.loads((r/'inputs.json').read_text()) for r in (a.left,a.right)];(ra,pa,roads,_),(rb,pb,roz,_)=rs;bounds=[(p['BB'][0]//16,p['BB'][2]//16,p['BB'][3]//16,p['BB'][5]//16) for p in pa+pb];u,v,U,V=min(x[0] for x in bounds),min(x[1] for x in bounds),max(x[2] for x in bounds),max(x[3] for x in bounds);neq=collections.Counter();det=[];full=0;miss=[];changes={};
for cx in range(u,U+1):
 for cz in range(v,V+1):
  A=chunk(ra,cx,cz);B=chunk(rb,cx,cz)
  if not A or not B or min(n.get('Status','MISSING') in ('minecraft:full','full') for n in (A,B))==0:miss.append((cx,cz));continue
  full+=1;rows=[{t['Y']:t for t in s.get('sections',{})} for s in (A,B)];
  for y in set(rows[0])|set(rows[1]):
   x=decode(rows[0].get(y));z=decode(rows[1].get(y));idc=np.flatnonzero(x!=z)
   for idx in idc:
    idx=int(idx);xyz=cx*16+idx%16,y*16+idx//256,cz*16+(idx>>4)%16;pair=(states[int(x[idx])],states[int(z[idx])]);neq[pair]+=1;changes[xyz]=pair
cache={};owned=set();
for p in pa:
 q=S.exact_clearances(ra,p,a.source,cache)
 if q:owned.update(q.keys())
road=set((x,y+h,z) for (x,z),y in roads.items() for h in range(3));struct=[(x,*changes[x]) for x in changes if x in owned];road_delta=[(x,*changes[x]) for x in changes if x in road];summary={'left_jar_sha':info[0]['sha256'],'right_jar_sha':info[1]['sha256'],'left_seed':info[0]['seed'],'right_seed':info[1]['seed'],'same_serialized_children':sid(pa)==sid(pb),'left_children_sha256':sid(pa),'right_children_sha256':sid(pb),'extent_full_pairs':full,'missing_or_partial_chunks':miss,'full_native_different_blocks':sum(neq.values()),'native_differences_by_state':[list(k)+[v] for k,v in neq.most_common(24)],'source_owned_positions_compared':len(owned),'source_owned_differences':len(struct),'source_owned_material_swaps':sum(i[1].split('[')[0]!=i[2].split('[')[0] for i in struct),'source_changes_by_full_state':[list(k)+[v] for k,v in collections.Counter((i[1],i[2]) for i in struct).most_common()],'source_owned_examples':struct[:15],'nominal_road_plus_two_clearance_cells':len(road),'road_differences':len(road_delta),'road_examples':road_delta[:15],'first_different_block_positions':list(changes.keys())[:15],'ignored':'time, light arrays, entities, ticks and block entity NBT are not part of this block-state comparison. Async schedules only controlled at requested ticket-quadrant level.'};a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if not isinstance(v,list)}))
