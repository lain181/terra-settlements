import nbtlib,io,zlib,sys,functools
world=sys.argv[1]
@functools.lru_cache(None)
def chunk(x,z):
 f=open(f'{world}/dimensions/minecraft/overworld/region/r.{x//32}.{z//32}.mca','rb')
 f.seek((x%32+32*(z%32))*4);o=int.from_bytes(f.read(3),'big')
 if not o:return {}
 f.seek(o*4096);n=int.from_bytes(f.read(4),'big');enc=f.read(1)
 return nbtlib.File.parse(io.BytesIO(zlib.decompress(f.read(n-1))))
def block(x,y,z):
 c=chunk(x//16,z//16)
 for s in c.get('sections',[]):
  if s['Y']!=y//16:continue
  a=s['block_states'];p=a['palette'];bits=max(4,(len(p)-1).bit_length());n=64//bits;i=x%16+16*(z%16+16*(y%16))
  idx=((int(a['data'][i//n])>>((i%n)*bits))&((1<<bits)-1)) if 'data' in a else 0
  return str(p[idx].get('id',p[idx].get('','unknown')) if isinstance(p[idx],dict) else p[idx]).split(':')[-1]
