"""Blender diorama of Survey's valley fixture. Voxel coordinates from the packaged plans."""
from pathlib import Path
exec(Path(__file__).with_name('render22.py').read_text().split('for theme in sys.argv')[0])
import math,sys
sc.cycles.samples=6
sc.render.resolution_x=2200;sc.render.resolution_y=1800
focus(0,0,4,235,-.53,1.33)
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
def ground(x,z):return math.floor(.023*z+math.sin(x/22.)*1.6)
D={};data={};j=0
cmap={'deepslate_tiles':'bricks','deepslate_bricks':'bricks','deepslate_tile_slab':'brick_slab','deepslate_brick_slab':'brick_slab','deepslate_tile_stairs':'brick_stairs','deepslate_brick_stairs':'brick_stairs','red_wool':'green_wool','white_terracotta':'calcite','stripped_spruce_log':'stripped_dark_oak_log'}
for k in ['planks','door','slab','fence','stairs','trapdoor']:cmap['spruce_'+k]='dark_oak_'+k
for line in Path('build/VALLEY12345.tsv').read_text().splitlines():
 parts=line.split();role,x,y,z,r,w,d=map(int,parts[:7]);name=parts[-1];y-=80
 if role in [12,30]:
  D[x,z]=(y,random.choice(['c6b69c','cebea5','cec4ac','b8ae9e']) if role==12 else 'd4b159')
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
for x in range(-107,108):
 for z in range(-107,108):
  if x*x+z*z>105**2 and (x,z) not in D:continue
  v,col=D.get((x,z),(ground(x,z),random.choice(['819758','899e63','8ba166','90a367','8a9f60'])))
  cube(x,(v-7)*.5,z,col,(1,v+8,1))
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
sc.render.filepath=str(Path('build/valley22.png').resolve());bpy.ops.render.render(write_still=True)
