#!/usr/bin/env python3
"""Derive EXACT optional roof-face indices from our own v28 authoring code, not heuristic block substitutions.
Two temporary material editions are rendered in memory; no Minecraft architecture asset is rewritten.
Use --check to reproduce the mask in a checkout."""
import argparse,base64,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools/facades28'));from workshop import House
P=root/'src/main/resources/assets/terra_settlements/blueprints';dest=P.parent/'roof-faces-36.tsv'

def shape(b):return 'stair' if b.endswith('_stairs') else 'slab' if b.endswith('_slab') else 'full'

def run():
 rows=['# only our original v28 sloping residential roofs; base64 little-endian bitset of block-array indices'];total=0
 for f in sorted(P.glob('v28_*.json')):
  real=json.loads(f.read_bytes());base=json.loads(f.with_name(f.name.replace('v28_','v22_',1)).read_bytes());h=House(base)
  if h.dry:continue  # flat terraces, roofs in other sets and all civic work have their own treatment
  one=House(base);two=House(base);one.roof='brick';two.roof='dark_prismarine';one.build();two.build();assert one.V.keys()==two.V.keys()
  palette=real['palette'];blocks=real['blocks'];seen=set();mask=bytearray((len(blocks)//4+7)//8)
  for i in range(0,len(blocks),4):
   x,y,z,k=blocks[i:i+4];coord=(x,y,z);a,ap=one.V[coord];b,bp=two.V[coord]
   if a==b:continue
   assert y>=h.H-1 and ap==bp and shape(a)==shape(b)==shape(palette[k]['Name']), (f,coord,a,b)
   assert a in ('brick_stairs','brick_slab','bricks') and b in ('dark_prismarine_stairs','dark_prismarine_slab','dark_prismarine'),(f,coord,a,b)
   assert 'Properties' in palette[k] and dict(ap)==palette[k]['Properties'],(f,coord,palette[k],ap)
   ix=i//4;mask[ix//8]|=1<<(ix%8);seen.add(coord)
  if not seen:continue
  rows.append(f'{real["id"]}\t{h.roof}\t{base64.b64encode(bytes(mask).rstrip(bytes([0]))).decode()}');total+=len(seen)
 body='\n'.join(rows)+'\n'
 if '--check' in sys.argv:assert body==dest.read_text(), 'roof mask differs from immutable authored surfaces'
 else:dest.write_text(body)
 print(f'ROOF_FACE_MASK_OK {len(rows)-1} original residential pitched roofs, {total} exact mutable surface cells; no terrain, doors, roof shape, stonework or furniture changed')
if __name__=='__main__':run()
