#!/usr/bin/env python3
'''Map actual native WORLD_SURFACE top blocks, vanilla textures, mild slope shading; not a client screenshot, no inferred building footprints.'''
import sys,math,json,os,functools,collections
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
run,repo,src,xx,zz,out=sys.argv[1:];xx=int(xx);zz=int(zz);run=Path(run);os.environ['MC_CLIENT_JAR']=str(Path(src).resolve());tools=Path(repo).resolve()/'tools';sys.path.insert(0,str(tools/'architecture_replay'));import texture_preview as R;from mca_reader import chunk,block
q=next(t for t in json.load(open(run/'evidence.json'))['samples']if t['x']==xx and t['z']==zz);u,v,U,V=q['full_bounds'];x0,z0=u*16,v*16;w,h=(U-u+1)*16,(V-v+1)*16;r=str(run/'smoke-world/dimensions/minecraft/overworld/region');pic=np.zeros((h,w,3));heights=np.zeros((h,w));fallback=collections.Counter(); defaults=json.load(open(tools/'architecture_replay/vanilla-defaults.json'))
@functools.lru_cache(maxsize=4096)
def tile(n,pp):
 if n in {'water','bubble_column'}:return (63,114,170)
 props=tuple(sorted((defaults.get(n,{})|dict(pp)).items()));fs,_=R.faces_for(n,props);col=[]
 for _,N,_,tx,_,t,_ in fs:
  if N[1]<.3:continue
  pixels=tx[tx[...,3]>96,:3];
  if len(pixels):
   c=pixels.mean(0);
   if t or n.endswith('_leaves') or n in {'grass_block','short_grass','tall_grass','fern'}:c*=np.array([.50,.72,.36])
   col.append(c)
 if col:return np.mean(col,axis=0)
 fallback[n]+=1;return (191,175,145) if n!='air' else (208,218,221)
for cz in range(v,V+1):
 for cx in range(u,U+1):
  c=chunk(r,cx,cz); assert c['Status']=='minecraft:full';a=c['Heightmaps']['WORLD_SURFACE'];bs=next(b for b in range(5,18) if math.ceil(256/(64//b))==len(a));per=64//bs
  for l in range(256):
   x,z=16*cx+(l&15),16*cz+(l>>4);y=c['yPos']*16+((a[l//per]>>((l%per)*bs))&((1<<bs)-1))-1;n,p=block(r,x,y,z); assert n not in {'minecraft:air','minecraft:cave_air'},(x,y,z,n);pic[z-z0,x-x0]=tile(n.split(':')[-1],tuple(sorted(p.items())));heights[z-z0,x-x0]=y
slope=(np.roll(heights,1,1)-heights)*.042+(np.roll(heights,1,0)-heights)*.067;slope[:,0]=0;slope[0]=0;rgb=np.clip(pic*(1+np.clip(slope,-.37,.32)[...,None]),0,255).astype('uint8');im=Image.fromarray(rgb);im=im.resize((w*3,h*3),Image.Resampling.NEAREST);dest=Image.new('RGB',(im.width+32,im.height+94),'#f5f1e7');dest.paste(im,(16,41));draw=ImageDraw.Draw(dest);ff='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';f=ImageFont.truetype(ff,15);fb=ImageFont.truetype(ff.replace('.ttf','-Bold.ttf'),18);draw.text((16,8),f'Карта верхних блоков · сид 12345 · X {xx}, Z {zz}',font=fb,fill='#283933');draw.text((16,im.height+48),'Север сверху • оттенок показывает местный перепад высоты',font=f,fill='#3a423c');draw.line((16,im.height+78,16+96,im.height+78),fill='#273830',width=3);draw.text((118,im.height+67),'32 блока',font=f,fill='#3a423c');dest.save(out);print(dict(full_chunks=(U-u+1)*(V-v+1),top_cells=w*h,yrange=[int(heights.min()),int(heights.max())],material_color_fallback=dict(fallback)))
