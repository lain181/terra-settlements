"""Reconstruct the three local models from the route selected by the planner."""
from pathlib import Path
exec((Path(__file__).parents[1]/'facades28/render.py').read_text().split('def make(scene):')[0])
colors.update({'gold':'d59c48','chiseled_stone':'a7a69d','chiseled_sandstone':'ead5a3','orange_stained':'dc8f36','green':'417337','red':'ae2821','blue':'285ea8','hay_block':'d1a342'})
def make(scene):
    random.seed(418)
    verts.clear();faces.clear();shade.clear();uv.clear()
    sc.render.resolution_y=int(size*.784)
    trail=Path(scene)
    names=[line.split()[0] for line in trail.read_text().splitlines()]
    assert len(names)==3
    for pos,name in enumerate(names):
        x=(pos-1)*8
        show(name,x,0,0)
        rng=random.Random(222+pos)
        for u in range(-3,4):
            for z in range(-2,7):
                if z in (-2,6) and abs(u)==3:continue
                if -2<=u<=2 and 0<=z<=5:continue
                c=rng.choice(['ab9e8a','b9b19e','a49989','b8a896','ad9988']) if z<=0 else '788855'
                cube(x+u,0,z,c,(.99,.99,.99),'stone' if z<=0 else 'grain')
    frame(0,2.4,8.05,26.8,.26,.27)
    scene=trail.stem
    mesh=bpy.data.meshes.new(scene);mesh.from_pydata(verts,[],faces);mesh.update()
    tex=mesh.uv_layers.new(name='Surface')
    tex.data.foreach_set('uv',uv)
    for k,m in mats.values():mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',shade)
    o=bpy.data.objects.new('Street',mesh);sc.collection.objects.link(o)
    sc.render.filepath=str((out/(scene+'.png')).resolve())
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(mesh)
for scene in args[1:]:make(scene)
