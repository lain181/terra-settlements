# Blender 4, simplified voxel models, no game textures.
import bpy,math,mathutils,json,sys,random
from pathlib import Path
from mathutils import Vector
A=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=False;sc.cycles.max_bounces=3
sc.world=bpy.data.worlds.new('sky');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.69,.81,1,1);bg.inputs[1].default_value=.8
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN',location=(-20,-30,40));light=bpy.context.object;light.rotation_euler=Vector((.54,1,-1.15)).to_track_quat('-Z','Y').to_euler();light.data.energy=4.2;light.data.angle=.12;light.data.color=(1,.85,.68)
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=40
sc.render.resolution_x=1320;sc.render.resolution_y=830;sc.render.resolution_percentage=100;sc.render.film_transparent=True
cam.location=(17,-37,18);cam.rotation_euler=(Vector((0,3.8,7.5))-cam.location).to_track_quat('-Z','Y').to_euler()
colors={'dark_prismarine':'316467','dark_oak':'483022','mangrove':'8c4130','acacia':'a65e39','jungle':'aa744e','spruce':'76472b','oak':'b88a58','white_terracotta':'eedcc4','light_gray_terracotta':'ac8574','yellow_terracotta':'dea247','orange_terracotta':'c9623c','red_sandstone':'be5928','sandstone':'e6ca8d','granite':'af7764','calcite':'ebe5dc','stone_brick':'898787','stone':'8c8984','cobblestone':'787472','smooth_quartz':'f5edd7','diorite':'d1cec0','brick':'ae5340','deepslate_tile':'30313d','deepslate':'484854','red_wool':'a42721','blue_wool':'294696','green_wool':'4d7623','orange_wool':'e47c27','yellow_wool':'e9aa20','cyan_wool':'147888','white_wool':'f1e7ce','glass':'284454','barrel':'986235','lantern':'ffb13e','potted':'a95138','leaf':'497135'}
colors={'deepslate_brick':'353847','waxed_oxidized':'48887b','waxed_copper':'da824f','yellow_stained':'e5ad52','light_blue_stained':'74a4ad','andesite':'8c8b87','iron_bars':'5a5249','hay_block':'d3a542','bookshelf':'94643f',**colors}
verts=[];faces=[];shade=[];mats={}
random.seed(12)
def cube(x,y,z,c,size=(1,1,1)):
 k=len(verts);a,b,d=[q*.499 for q in size]
 verts.extend((x+u*a,z+v*d,y+w*b) for w in [-1,1] for v in [-1,1] for u in [-1,1])
 faces.extend(tuple(k+i for i in f) for f in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)))
 co=colors.get(c,c)
 if co not in mats:
  mat=bpy.data.materials.new(co);mat.use_nodes=True;node=mat.node_tree.nodes.get('Principled BSDF')
  col=tuple((int(co[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
  node.inputs['Base Color'].default_value=col
  if c=='lantern':node.inputs['Emission Color'].default_value=col;node.inputs['Emission Strength'].default_value=3
  mats[co]=(len(mats),mat)
 shade.extend([mats[co][0]]*6)
def draw(x,y,z,n,s):
 c=next((k for k in colors if k in n),'95775b')
 dx,dz={'up':(0,0),'east':(1,0),'west':(-1,0),'south':(0,1),'north':(0,-1)}[s.get('facing','north')]
 if 'log' in n and not 'stripped' in n:c={'oak':'644027','dark_oak':'342319','spruce':'463126','acacia':'675242','mangrove':'552e23'}.get(c,c)
 if n.endswith('leaves'):
  cube(x,y,z,'4e7134')
  for j in range(18):cube(x+random.uniform(-.44,.44),y+random.uniform(-.39,.4),z-.491,random.choice(['9cad45','78934d','c9598d' if n.startswith('flowering') else '376132']),(.17,.16,.14))
 elif n.endswith('wall_banner'):
  cube(x,y-.46,z+.37,colors[n.split('_')[0]+'_wool'],(.88,1.82,.08));cube(x,y+.42,z+.35,'oak',(1,.1,.12))
 elif n.endswith('stairs'):
  sign=1 if s.get('half')=='top' else -1
  cube(x,y+.25*sign,z,c,(1,.5,1));cube(x+.25*dx,y-.25*sign,z+.25*dz,c,(1-abs(dx)*.5,.5,1-abs(dz)*.5))
 elif n.endswith('slab'):cube(x,y+(.25 if s.get('type')=='top' else -.25),z,c,(1,.5,1))
 elif n.endswith('fence') or n.endswith('wall'):
  q=.27 if n.endswith('fence') else .55;cube(x,y,z,c,(q,1,q))
  if s.get('west') or s.get('north'):
   for h in (.31,-.07):cube(x,y+h,z,c,(1 if s.get('west') else .21,.18,1 if s.get('north') else .21))
 elif n.endswith('door'):
  cube(x,y,z+.38,c,(1,1,.2))
  if 'trapdoor' not in n:
   for u in [-.4,.4]:cube(x+u,y,z+.25,'dark_oak',(.09,1,.1))
   cube(x,y+.35,z+.26,'dark_oak',(1,.08,.1))
 elif c=='glass':
  cube(x,y,z,c,(.94,.99,.94))
  for w in [-.45,0,.45]:cube(x+w,y,z-.48,'57463a',(.05,1,.05))
  cube(x,y,z-.48,'57463a',(1,.06,.06))
 elif c=='lantern':
  cube(x,y+.1,z,c,(.44,.51,.44));cube(x,y+.4,z,'deepslate',(.39,.2,.39))
 elif c=='potted':
  cube(x,y-.3,z,c,(.42,.4,.42));cube(x,y+.04,z,'leaf',(.53,.47,.54));cube(x+.09,y+.3,z,'f9b759',(.23,.2,.22))
 elif n=='iron_bars':
  for u in [-.36,0,.36]:cube(x+u,y,z,c,(.1,1,.12))
 elif n in ('bricks','stone_bricks'):
  cube(x,y,z,'907966' if n=='bricks' else '625f5c')
  for h in [-.25,.25]:
   for u in [-.25,.25]:cube(x+u,y+h,z-.503,random.choice(['b05e46','a9553e','aa593d'] if n=='bricks' else ['99978f','87857f']),(.482,.476,.02))
 else:cube(x,y,z,c)
def focus(x,z,h,span,yaw=.43,elev=.35):
 cam.data.ortho_scale=span
 cam.location=(x+85*yaw,z-85,h+85*elev)
 cam.rotation_euler=(Vector((x,z,h))-cam.location).to_track_quat('-Z','Y').to_euler()
def show(name,x0,z0):
 m=json.loads((A/(name+'.json')).read_text())
 for x,y,z,k in zip(*[iter(m['blocks'])]*4):
  state=m['palette'][k];draw(x0+x,y,z0+z,state['Name'][10:],state['Properties'])
 return m
for theme in sys.argv[sys.argv.index('--')+1:]:
 verts.clear();faces.clear();shade.clear()
 if theme in ('spire','watch','palace'):
  model=show('v07_22_'+theme,0,0)
  focus(0,model['d']/2,22 if theme!='watch' else 18,62 if theme!='watch' else 55,.49,.395)
  sc.render.resolution_x=1350;sc.render.resolution_y=1420
  cube(0,-.86,model['d']/2-2,'756c61',(model['w']+3,2.35,model['d']+6))
  for x in range(-model['w']//2,model['w']//2+1):
   for z in range(-4,0):cube(x,.36,z,random.choice(['969085','a59d92','aba092']),(.98,.23,.98))
 elif theme=='gate':
  focus(0,6,9,55,.33,.33)
  show('v07_22_gate',0,0);show('v07_22_drum_3',13,0)
  show('v07_22_walk_0',-13,0)
  cube(0,-.58,3.6,'766b61',(41,1.8,21))
 else:
  names={'quay':[9,2,16,7,24],'guild':[1,2,20,24,18],'crest':[13,9,17,2,7]}[theme]
  models=['v22_row_'+theme+'_%02d'%i for i in names]
  total=sum(json.loads((A/(name+'.json')).read_text())['w'] for name in models)
  x0=-(total//2)
  for j,name in enumerate(models):
   w=json.loads((A/(name+'.json')).read_text())['w']
   show(name,x0+w//2,j%2)
   x0+=w
  focus(0,3,7.5,41,.31,.235)
  cube(0,-.58,3.6,'766b61',(total+3,1.8,18))
  for u in range(-total//2,total//2+1):
   for v in range(-5,0):cube(u,.39,v,random.choice(['a59c8c','bab2a4','968c7f']),(.987,.2,.986))

 mesh=bpy.data.meshes.new('lots');mesh.from_pydata(verts,[],faces);mesh.update()
 for k,m in mats.values():mesh.materials.append(m)
 mesh.polygons.foreach_set('material_index',shade)
 o=bpy.data.objects.new('street',mesh);sc.collection.objects.link(o)
 sc.render.filepath=str(Path('build/v22_'+theme+'.png').resolve());bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(mesh)
