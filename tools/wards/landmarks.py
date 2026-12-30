"""Architectural sheets of the actual lowland prototypes."""
from pathlib import Path
exec(Path(__file__).with_name('render22.py').read_text().split('for theme in sys.argv')[0])
colors={'polished_diorite':'e8e2d8','chiseled_quartz':'ebd6ad','red_stained':'aa4144','blue_stained':'245477','gold_block':'dba239','water':'588888','iron_chain':'473834',**colors}
sc.cycles.samples=6
for theme in sys.argv[sys.argv.index('--')+1:]:
 verts.clear();faces.clear();shade.clear()
 if theme=='village':
  for i,x in enumerate([-12,0,12]):show('v07_23_croft_'+str(i),x,0)
  focus(0,4,4.5,44,.35,.37)
  sc.render.resolution_x=1200;sc.render.resolution_y=560
  cube(0,-.62,3.2,'879560',(38,1.83,17))
 else:
  m=show('v07_23_'+theme,0,0)
  w,d,h=m['w'],m['d'],m['height']
  cube(0,-1.0,d/2-1.5,'978a76',(w+3,2.75,d+6))
  for u in range(-w//2,w//2+2):
   for v in range(-4,0):cube(u,.35,v,random.choice(['c6b69c','d7c9ac','c3bfae']),(.98,.21,.98))
  if theme=='cathedral':focus(0,15,19,61,.58,.32)
  elif theme=='palace':focus(0,10,20,57,.38,.35)
  else:focus(0,9,15,47,.39,.35)
  sc.render.resolution_x=1240;sc.render.resolution_y=1370 if theme=='cathedral' else 1280
 mesh=bpy.data.meshes.new('building');mesh.from_pydata(verts,[],faces);mesh.update()
 for k,m in mats.values():mesh.materials.append(m)
 mesh.polygons.foreach_set('material_index',shade)
 o=bpy.data.objects.new('street',mesh);sc.collection.objects.link(o)
 sc.render.filepath=str(Path('build/v23_'+theme+'.png').resolve());bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(mesh)
