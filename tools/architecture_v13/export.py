"""Write Sponge v2 gzip/NBT files, then round-trip through the independent region reader."""
import gzip
import json
from pathlib import Path
import struct
import sys

from streets import ASSETS, FILES, read, scene, city
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mca_reader import NBT

DATA_VERSION=5023  # Version.Id from a Minecraft Java 26.3 level.dat


def pack(fmt,*values):
    return struct.pack('>'+fmt,*values)


def string(s):
    data=s.encode()
    return pack('H',len(data))+data


def tag(kind,key,value):
    return bytes([kind])+string(key)+value


def integer(key,value):
    return tag(3,key,pack('i',value))


def varint(n):
    v=bytearray()
    while n>127:
        v.append(128+(n&127))
        n>>=7
    v.append(n)
    return bytes(v)


def state(data):
    k,props=data
    assert k!='structure_void'
    parts=','.join(f'{key}={value}' for key,value in sorted(props.items()))
    return 'minecraft:'+k+('['+parts+']' if parts else '')


def verify(path,model):
    reader=NBT(gzip.decompress(path.read_bytes()))
    root=reader.root()
    assert reader.i==len(reader.data)
    assert root['Version']==2 and root['DataVersion']==DATA_VERSION
    width,height,length=[root[k] for k in ('Width','Height','Length')]
    palette={v:k for k,v in root['Palette'].items()}
    assert len(palette)==root['PaletteMax']
    data=root['BlockData']
    i=j=n=0
    ox,oy,oz=root['Offset']
    while i<len(data):
        code=shift=0
        while True:
            byte=data[i]
            i+=1
            code|=(byte&127)<<shift
            if byte<128:
                break
            shift+=7
        if code:
            y,t=divmod(j,width*length)
            z,x=divmod(t,width)
            assert palette[code]==state(model[x+ox,y+oy,z+oz])
            n+=1
        j+=1
    assert j==width*height*length and n==len(model),(path,n,len(model))
    return width,height,length


def save(path,source):
    model={p:q for p,q in source.items() if q[0] not in ('air','structure_void')}
    low=tuple(map(min,zip(*model)))
    width,height,length=[b-a+1 for a,b in zip(low,map(max,zip(*model)))]
    ox,oy,oz=low
    table={'minecraft:air':0}
    buffer=bytearray()
    previous=-1
    for (x,y,z),q in sorted(model.items(),key=lambda item:(item[0][1],item[0][2],item[0][0])):
        pos=(y-oy)*length*width+(z-oz)*width+x-ox
        buffer+=bytes(pos-previous-1)
        buffer+=varint(table.setdefault(state(q),len(table)))
        previous=pos
    buffer+=bytes(width*height*length-previous-1)
    meta=tag(8,'Name',string(path.stem))
    for axis,value in zip('XYZ',low):
        meta+=integer('WEOffset'+axis,value)
    body=integer('Version',2)+integer('DataVersion',DATA_VERSION)+tag(10,'Metadata',meta+b'\0')
    for key,n in zip(('Width','Height','Length'),(width,height,length)):
        body+=tag(2,key,pack('h',n))
    body+=tag(11,'Offset',pack('iiii',3,*low))
    body+=integer('PaletteMax',len(table))
    body+=tag(10,'Palette',b''.join(integer(k,v) for k,v in table.items())+b'\0')
    body+=tag(7,'BlockData',pack('i',len(buffer))+buffer)
    for name in ('BlockEntities','Entities'):
        body+=tag(9,name,pack('Bi',10,0))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(tag(10,'Schematic',body+b'\0'),mtime=0))
    dims=verify(path,model)
    print(path.name,*dims,len(model))
    return dict(file=path.name,size=dims,offset=low,blocks=len(model))


def export(folder):
    manifest=[]
    for i,name in enumerate(FILES):
        m=json.loads((ASSETS/name).read_text())
        record=save(folder/'catalogue'/name.replace('.json','.schem'),read(i))
        record.update(source=m['source'],roles=m['roles'])
        manifest.append(record)
    for key in ('canal','guild','port','alps'):
        manifest.append(save(folder/'streets'/(key+'.schem'),scene(key)))
    manifest.append(save(folder/'streets'/'fort-105-6.schem',city()))
    (folder/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    for src,dst in [('SCHEMATICS.txt','README.txt'),('references.md','references.md')]:
        (folder/dst).write_bytes(Path(__file__).with_name(src).read_bytes())
    notice='LICENSE-Chekmate90-MIT.txt'
    (folder/notice).write_bytes((ASSETS/notice).read_bytes())


if __name__=='__main__':
    export(Path(sys.argv[1]))
