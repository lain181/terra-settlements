"""Section of the actual listening room. Render from a survey trail."""
from pathlib import Path
exec((Path(__file__).parents[1]/'facades28/render.py').read_text().split('def make(scene):')[0])
sc.render.film_transparent=False
sc.cycles.samples=int(os.getenv('SHOTS','24'));sc.cycles.use_denoising=False
sc.render.resolution_y=int(size*.76)
sc.view_settings.exposure=.05
light.data.energy=.42;light.data.color=(.15,.42,.71)
bg.inputs[0].default_value=(.022,.052,.084,1);bg.inputs[1].default_value=.38
def point(x,y,z,power,color,r):
    data=bpy.data.lights.new('signal','POINT')
    data.energy=power;data.color=color;data.shadow_soft_size=r
    obj=bpy.data.objects.new('source',data);sc.collection.objects.link(obj)
    obj.location=(x,z,y)
def make(scene):
    name=Path(args[1]).read_text().splitlines()[2].split()[0]
    m=json.loads((A/(name+'.json')).read_text())
    for x,y,z,k in zip(*[iter(m['blocks'])]*4):
        if y<4 or z<2 or y>9:continue
        q=m['palette'][k];b=q['Name'][10:];p=q.get('Properties') or {}
        if b=='sculk_sensor':
            cube(x,y-.25,z,'0a2531',(1,.50,1),'grain')
            for i,j in [(-1,-1),(1,-1),(-1,1),(1,1)]:
                for t in range(4):
                    cube(x+i*(.29+.045*t),y+t*.119,z+j*.31,['164450','14606a','1b929b','4ecdb4'][t],(.11,.14,.12),'lamp' if t==3 else 'grain')
        elif b=='note_block':
            cube(x,y,z,'593127',pat='grain')
            cube(x,y,z-.503,'190f12',(.87,.86,.02))
            for a in range(-3,4):
                for j in range(-3,4):
                    cube(x+a*.113,y+j*.113,z-.525,'844939' if (a+j)%2 else '4e2a21',(.102,.102,.03),'grain')
        elif b=='ladder':
            for j in range(4):cube(x-.39,y-.375+j*.25,z,'oak',(.085,.075,.82),'bark')
            for j in (-1,1):cube(x-.42,y,z+j*.38,'oak',(.12,1,.09),'bark')
        elif b=='barrel':
            cube(x,y,z,'503a25',pat='boards')
            for u in (-.43,.43):cube(x+u,y,z-.51,'iron',(.105,1,.032))
            cube(x,y,z-.509,'815130',(.76,.87,.03),'boards')
            cube(x,y+.27,z-.535,'iron',(.19,.11,.04))
        else:draw(x,y,z,b,p)
    point(0,7.63,2.1,183,(1,.47,.12),.42)
    point(1.05,6.45,2.22,57,(.02,.76,1),.29)
    point(-1.22,4.52,2.17,89,(.12,.51,.73),.3)
    point(-1,6.2,.25,44,(1,.21,.08),.5)
    cam.data.type='PERSP';cam.data.lens=25
    cam.location=(-.38,-.88,6.38)
    cam.rotation_euler=(Vector((.12,3.8,6.13))-cam.location).to_track_quat('-Z','Y').to_euler()
    mesh=bpy.data.meshes.new(scene);mesh.from_pydata(verts,[],faces);mesh.update()
    tex=mesh.uv_layers.new(name='Surface')
    tex.data.foreach_set('uv',uv)
    for k,m in mats.values():mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',shade)
    o=bpy.data.objects.new('Street',mesh);sc.collection.objects.link(o)
    sc.render.filepath=str((out/(scene+'.png')).resolve())
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(mesh)
make('receiver')
