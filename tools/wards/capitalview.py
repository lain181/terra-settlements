"""Blender diorama of Survey's capital fixture. Voxel coordinates from the packaged plans."""
from pathlib import Path
exec(Path(__file__).with_name('render22.py').read_text().split('for theme in sys.argv')[0])
import math,sys
modern="--monuments" in sys.argv
sc.cycles.samples=5
sc.render.resolution_x=2200;sc.render.resolution_y=1800
light.rotation_euler=Vector((-.56,-1,-1.34)).to_track_quat('-Z','Y').to_euler()
cam.data.clip_end=600
colors.update({'water':'629baa','grass_block':'809951','lantern':'ffd678','moss_block':'729046','pumpkin':'d78031','melon':'709b44','calcite':'ecdcc1','tuff':'787573','yellow_wool':'ebad2f','blue_wool':'27528b','white_wool':'fff0da'})
colors={'chiseled_quartz':'ebd6ad','red_stained':'aa4144','light_blue_stained':'74a4ad','blue_stained':'245477','gold_block':'dba239',**colors}
if modern:
 colors={'sandstone':'d1b580','smooth_quartz':'f8f2dd','waxed_exposed':'b47545','polished_deepslate':'39404a','polished_diorite':'e8e2d8',**colors}
def rotate(x,z,i):return ((x,z),(-z,x),(-x,-z),(z,-x))[i%4]
def mesh(name):
 if not verts:return
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 for k,m in mats.values():me.materials.append(m)
 me.polygons.foreach_set('material_index',shade)
 o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
 verts.clear();faces.clear();shade.clear()
def ground(x,z):return math.floor(.016*z+math.sin(x/22.)*1.35)
D={};data={};j=0
cmap={'deepslate_tiles':'bricks','deepslate_bricks':'bricks','deepslate_tile_slab':'brick_slab','deepslate_brick_slab':'brick_slab','deepslate_tile_stairs':'brick_stairs','deepslate_brick_stairs':'brick_stairs','red_wool':'green_wool','white_terracotta':'calcite','stripped_spruce_log':'stripped_dark_oak_log'}
for k in ['planks','door','slab','fence','stairs','trapdoor']:cmap['spruce_'+k]='dark_oak_'+k
for line in Path('build/plain_0.tsv').read_text().splitlines():
 parts=line.split();role,x,y,z,r,w,d=map(int,parts[:7]);name=parts[-1];y-=80
 if role in [12,30]:
  path=random.choice(['c6b69c','cebea5','cec4ac','b8ae9e'])
  if role==12 and max(abs(x),abs(z))<=(32 if modern else 22):
   path='93897e' if r==1 else random.choice(['e1d3bb','dccdb9','e2d4bb'])
  D[x,z]=(y,path if role==12 else {5:random.choice(['caa24b','dab45b','e1ba61']),6:'829633',7:'839d43',8:'599695',9:'956d45'}[r])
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
edge=140 if modern else 129
for x in range(-edge,edge+1):
 for z in range(-edge,edge+1):
  if abs(x)**5+abs(z)**5>edge**5 and (x,z) not in D:continue
  v,col=D.get((x,z),(ground(x,z),random.choice(['819758','899e63','8ba166','90a367','8a9f60'])))
  cube(x,(v-7)*.5,z,col,(1,v+8,1))
 if x%50==0:mesh('valley')
mesh('ground')
def voxel(x,y,z,b,s,r):
 c=next((k for k in colors if k in b),'927964')
 if 'leaves' in b:c=random.choice(['578447','77994d','508047']) if 'flowering' not in b else 'bd8891'
 if b=='bricks':c=random.choice(['a75137','ac5339','b66040'])
 if b in ['stone_bricks','polished_andesite']:c=random.choice(['9a988e','928f86','99958c'])
 if b.endswith('_wall_banner'):return cube(x,y-.35,z,c,(.24,1.65,.84) if r%2 else (.84,1.65,.24))
 if 'stained_glass' in b:return cube(x,y,z,c)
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
def view(name,target,location,scale,w,h):
 cam.location=Vector(location)
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=scale
 sc.render.resolution_x=w;sc.render.resolution_y=h
 sc.render.filepath=str(Path('build/'+name+'.png').resolve())
 bpy.ops.render.render(write_still=True)
if modern:
 if '--entry' not in sys.argv:
  view('forum24',(-6,-6,14),(118,155,162),199,2200,1840)
  view('whole24',(0,0,5),(124,220,309),367,2530,2140)
 cam.data.type='PERSP'
 cam.data.lens=14
 sc.cycles.samples=8
 view('west24',(-21,-28,28),(31,15,4.5),1,1890,1210)
 cam.data.lens=15
 view('east24',(22,29,21),(-31,-15,4.5),1,1890,1210)
else:
 if '--entry' not in sys.argv:view('plaza23',(-6,-6,10),(110,154,142),143,2120,1600)
 if '--entry' not in sys.argv:view('capital23',(0,0,3),(124,220,286),332,2660,2180)
 cam.data.type='PERSP'
 cam.data.lens=14
 sc.cycles.samples=12
 view('entry23',(-18,-17,17),(21,9,3.4),1,1920,1180)
