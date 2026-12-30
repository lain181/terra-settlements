"""Render both fronts in a fixed orthographic projection at 13 pixels per block."""
from pathlib import Path
exec(Path(__file__).with_name('render22.py').read_text().split('for theme in sys.argv')[0])
colors={'sandstone':'d1b580','smooth_quartz':'f8f2dd','waxed_exposed':'b47545','polished_deepslate':'39404a','polished_diorite':'e8e2d8','chiseled_quartz':'ebd6ad','red_stained':'aa4144','blue_stained':'245477','gold_block':'dba239','water':'588888','iron_chain':'473834',**colors}
sc.cycles.samples=6
for theme in sys.argv[sys.argv.index('--')+1:]:
 for number in (23,24):
  verts.clear();faces.clear();shade.clear()
  m=show(f'v07_{number}_{theme}',0,0)
  w,d,h=m['w'],m['d'],m['height']
  cube(0,-1.0,d/2-1.5,'978a76',(w+3,2.75,d+6))
  for u in range(-w//2,w//2+2):
   for v in range(-4,0):
    if v==-4 or number==23 or abs(u)<=1:cube(u,.35,v,random.choice(['c6b69c','d7c9ac','c3bfae']),(.98,.21,.98))
  scale=max(h+23,int((w+d*.45)+8))
  focus(0,d*.36,h*.435,scale,.46,.31)
  sc.render.resolution_x=13*scale;sc.render.resolution_y=13*scale
  mesh=bpy.data.meshes.new('building');mesh.from_pydata(verts,[],faces);mesh.update()
  for k,m in mats.values():mesh.materials.append(m)
  mesh.polygons.foreach_set('material_index',shade)
  o=bpy.data.objects.new('street',mesh);sc.collection.objects.link(o)
  sc.render.filepath=str(Path(f'build/front{number}_{theme}.png').resolve())
  bpy.ops.render.render(write_still=True)
  bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(mesh)
