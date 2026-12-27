import gzip,zlib,struct,ctypes,ctypes.util,functools
from pathlib import Path
class NBT:
 def __init__(self,data):self.data=memoryview(data);self.i=0
 def take(self,n):
  assert 0<=n<=len(self.data)-self.i
  v=self.data[self.i:self.i+n];self.i+=n;return v
 def one(self,f):return struct.unpack('>'+f,self.take(struct.calcsize(f)))[0]
 def string(self):return self.take(self.one('H')).tobytes().decode('utf8','replace')
 def get(self,k):
  if k in range(1,7):return self.one({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[k])
  if k==7:return self.take(self.one('i'))
  if k==8:return self.string()
  if k==9:
   t,n=self.one('B'),self.one('i');assert 0<=n<1000000;return [self.get(t) for _ in range(n)]
  if k==10:
   d={}
   while (t:=self.one('B'))!=0:
    name=self.string();d[name]=self.get(t)
   return d
  if k in (11,12):
   n=self.one('i');f='i' if k==11 else 'Q';return struct.unpack('>'+str(n)+f,self.take(n*struct.calcsize(f)))
  raise ValueError(k)
 def root(self):
  assert self.one('B')==10;self.string();return self.get(10)
def lz4(data):
 p=0;out=bytearray();lib=ctypes.CDLL(ctypes.util.find_library('lz4') or 'liblz4.so.1')
 lib.LZ4_decompress_safe.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int];lib.LZ4_decompress_safe.restype=ctypes.c_int
 while p+21<=len(data):
  assert data[p:p+8]==b'LZ4Block'
  kind=data[p+8]&240;packed,size,_=struct.unpack_from('<III',data,p+9);p+=21
  if packed==size==0:break
  assert packed<33554432 and size<33554432 and p+packed<=len(data)
  encoded=data[p:p+packed]
  if kind==16:assert packed==size;out.extend(encoded)
  elif kind==32:
   decoded=ctypes.create_string_buffer(size);assert lib.LZ4_decompress_safe(encoded,decoded,packed,size)==size;out.extend(decoded.raw)
  else:raise ValueError(kind)
  p+=packed
 return out
@functools.lru_cache(maxsize=256)
def chunk(region,cx,cz):
 region=Path(region);f=region/f'r.{cx//32}.{cz//32}.mca'
 if not f.exists():return None
 with f.open('rb') as s:
  s.seek(((cz&31)*32+(cx&31))*4);loc=s.read(4)
  if len(loc)!=4 or not (off:=int.from_bytes(loc[:3],'big')):return None
  s.seek(off*4096);length,t=struct.unpack('>IB',s.read(5))
  if t&128:data=(region/f'c.{cx}.{cz}.mcc').read_bytes();t&=127
  else:assert 0<length<16777216;data=s.read(length-1)
 handler={1:gzip.decompress,2:zlib.decompress,3:lambda x:x,4:lz4}[t]
 d=NBT(handler(data)).root();return d.get('Level',d)
@functools.lru_cache(maxsize=8192)
def section(region,cx,cz,ys):
 n=chunk(region,cx,cz)
 if not n:return None
 ss=next((x for x in n.get('sections',n.get('Sections',[])) if x['Y']==ys),None)
 if not ss:return None
 bs=ss.get('block_states',ss);pal=bs.get('palette',bs.get('Palette'))
 if not pal:return None
 return pal,bs.get('data',bs.get('BlockStates'))
def block(region,x,y,z):
 raw=section(region,x//16,z//16,y//16)
 if not raw:return ('minecraft:air',{})
 pal,words=raw;idx=0
 if len(pal)>1 and words:
  bits=max(4,(len(pal)-1).bit_length());per=64//bits;i=(y%16)*256+(z%16)*16+x%16;idx=(words[i//per]>>((i%per)*bits))&((1<<bits)-1)
 p=pal[idx]
 return (p,{}) if isinstance(p,str) else (p.get('Name',p.get('id',p.get(''))),p.get('Properties',p.get('properties',{})))
def inspect(root,points):
 root=Path(root);reg=str(root/'dimensions/minecraft/overworld/region')
 w=NBT(gzip.decompress((root/'data/minecraft/world_gen_settings.dat').read_bytes())).root()['data']
 print('seed',w['seed'],'gen',w['dimensions']['minecraft:overworld']['generator']['biome_source']['generation'])
 for x,z in points:
  n=chunk(reg,x//16,z//16)
  if not n:print((x,z),'not saved');continue
  t=None
  for y in range(703,-65,-1):
   name,props=block(reg,x,y,z)
   if name not in {'minecraft:air','minecraft:cave_air','minecraft:void_air'} and not name.endswith(('_leaves','_log','_wood')):
    t=(y,name,props);break
  print(x,z,n.get('Status'),t)
 return reg
if __name__=='__main__':
 import sys,json
 inspect(sys.argv[1],json.loads(sys.argv[2]))
