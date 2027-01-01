"""Terrain replay of a plain district. Simplified block geometry, no game textures."""
from pathlib import Path
exec((Path(__file__).parents[1]/'wards/render22.py').read_text().split('for theme in sys.argv')[0])
import math,sys
sc.cycles.samples=7;sc.render.film_transparent=False;sc.cycles.max_bounces=2
sc.render.resolution_x=2304;sc.render.resolution_y=1728
focus(0,0,6,333,-.31,1.05)
target=Vector((0,0,6))
cam.location=target+3*(cam.location-target)
sc.render.resolution_y=1880
cam.data.clip_end=600
colors.update({'water':'629baa','grass_block':'809951','lantern':'ffd678','moss_block':'729046','pumpkin':'d78031','melon':'709b44','calcite':'ecdcc1','tuff':'787573','yellow_wool':'ebad2f','blue_wool':'27528b','white_wool':'fff0da'})
def rotate(x,z,i):return ((x,z),(-z,x),(-x,-z),(z,-x))[i%4]
def mesh(name):
 if not verts:return
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 for k,m in mats.values():me.materials.append(m)
 me.polygons.foreach_set('material_index',shade)
 o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
 verts.clear();faces.clear();shade.clear()
import struct
file=Path(sys.argv[sys.argv.index('--')+1])
dem=list(struct.iter_unpack('>hh',(file.parent/(file.stem.split('_')[0]+'.bin')).read_bytes()))
zero=dem[150*301+150][0]
def ground(x,z):return dem[150+x+301*(150+z)]
D={};data={};j=0
cmap={'deepslate_tiles':'bricks','deepslate_bricks':'bricks','deepslate_tile_slab':'brick_slab','deepslate_brick_slab':'brick_slab','deepslate_tile_stairs':'brick_stairs','deepslate_brick_stairs':'brick_stairs','red_wool':'green_wool','white_terracotta':'calcite','stripped_spruce_log':'stripped_dark_oak_log'}
for k in ['planks','door','slab','fence','stairs','trapdoor']:cmap['spruce_'+k]='dark_oak_'+k
tiles={}
if file.with_suffix('.tiles').exists():
 for line in file.with_suffix('.tiles').read_text().splitlines():
  x,z,c=map(int,line.split());tiles[x,z]={10:'993a2a',11:'506023',12:'4b3b58'}[c]
for line in file.read_text().splitlines():
 parts=line.split();role,x,y,z,r,w,d=map(int,parts[:7]);name=parts[8];y-=zero
 if role in [12,30]:
  style=int(parts[9])
  if role==12:
   D[x,z]=(y,tiles.get((x,z),random.choice(['c6b69c','cebea5','cec4ac','b8ae9e'])))
  else:
   D[x,z]=(y,'588696' if style==8 else '876642')
   if style in (5,6,7):
    color={5:'eabf56',6:'8bb53f',7:'abc94f'}[style]
    cube(x,y+.9,z,color,(.94,.76,.94))
  continue
 if name=='-':continue
 local=name.startswith('v07_21_guild_')
 if local:name=name[len('v07_21_guild_'):]
 flip=-1 if name.endswith('_mirrored') else 1
 m=json.loads((A/(name.removesuffix('_mirrored')+'.json')).read_text())
 for u,v in m['floor_mask']:
  dx,dz=rotate(u*flip,v,r);D[x+dx,z+dz]=(y-1,'867c6d')
 for u,h,v,k in zip(*[iter(m['blocks'])]*4):
  state=m['palette'][k];n=state['Name'][10:]
  if n in ['air','structure_void']:continue
  if local:n=cmap.get(n,n)
  dx,dz=rotate(u*flip,v,r);s=dict(state.get('Properties') or {})
  directions=['north','east','south','west'];face=s.get('facing')
  if face in directions:s['facing']=directions[(directions.index(face)*flip+r)%4]
  data[x+dx,y+h,z+dz]=(n,s,r)
bottom=min(min(v) for v in dem)-zero-6
for x in range(-150,151):
 for z in range(-150,151):
  low,high=ground(x,z)
  terrain='629baa' if high>low else random.choice(['67864e','6e8d55','789556','759453','789057'])
  v,col=D.get((x,z),(high-zero,terrain))
  earth=min(v-1,-11)
  cube(x,(v+earth+1)*.5,z,col,(1,v-earth,1))
  if earth>bottom:cube(x,(earth+bottom)*.5,z,'887565',(1,earth-bottom+1,1))
 if x%50==0:mesh('valley')
mesh('ground')
def voxel(x,y,z,b,s,r):
 c=next((k for k in colors if k in b),'927964')
 if 'leaves' in b:c='4e813f'
 if b=='bricks':c=random.choice(['a75137','ac5339','b66040'])
 if b in ['stone_bricks','polished_andesite']:c=random.choice(['9a988e','928f86','99958c'])
 if b.endswith('_wall_banner'):return cube(x,y-.35,z,c,(.24,1.65,.84) if r%2 else (.84,1.65,.24))
 if 'stained_glass' in b:return cube(x,y,z,'668292' if 'yellow' not in b else 'edbd6e')
 if b.endswith(('_stairs','_slab','_wall','_fence')) or b=='lantern':return draw(x,y,z,b,s)
 if 'log' in b and 'stripped' not in b:c='473328'
 if b=='iron_chain':return cube(x,y,z,'484744',(.22,1,.22))
 if b.endswith('_carpet'):return cube(x,y-.43,z,c,(1,.1,1))
 cube(x,y,z,c)
for (x,y,z),(b,s,r) in data.items():
 if all((x+u,y+h,z+v) in data for u,h,v in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]):continue
 voxel(x,y,z,b,s,r)
 if len(faces)>85000:mesh('town')
mesh('town')
print('drawing installed pieces',len(data),flush=True)
sc.render.filepath=str(Path(sys.argv[sys.argv.index('--')+2]).resolve());bpy.ops.render.render(write_still=True)
