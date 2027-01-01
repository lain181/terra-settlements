"""Orthographic review of the generated block states with original preview materials.
Run with Blender 4.3 from the project root. No client textures or screenshots.
"""
from pathlib import Path
exec((Path(__file__).parents[1]/'wards/render22.py').read_text().split('def cube(')[0])
import os,hashlib
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]);out.mkdir(parents=True,exist_ok=True)
sc.cycles.samples=int(os.getenv('SHOTS','10'))
sc.cycles.max_bounces=3
sc.cycles.use_denoising=False
sc.render.film_transparent=True
sc.view_settings.exposure=.42
light.data.energy=3.45
light.data.color=(1,.86,.69)
light.data.angle=.11
light.rotation_euler=Vector((.56,1,-1.34)).to_track_quat('-Z','Y').to_euler()
bg.inputs[0].default_value=(.81,.86,1,1)
bg.inputs[1].default_value=1.05
size=int(os.getenv('WIDTH','1620'))
sc.render.resolution_x=size
colors.update(dict(emerald='437644',oak='ba905d',dark_oak='573725',spruce='885b39',mangrove='81392c',jungle='a8774e',warped='247775',
 brick='ac5544',red_terracotta='a24934',yellow_terracotta='d39743',white_terracotta='e7d2c4',dark_prismarine='335b54',
 calcite='e4e0df',stone_brick='94948e',polished_tuff='70746b',tuff='656963',mud_brick='966747',chiseled_quartz='eee6d4',
 waxed_oxidized_cut_copper='4f9885',stripped_oak='b48852',stripped_spruce='805c3f',stripped_jungle='be8d63',stripped_dark_oak='5e422c',
 smooth_quartz='f4ece2',polished_andesite='90928e',smooth_sandstone='eedcad',cut_sandstone='e1d39c',deepslate_brick='414249',
 deepslate_tile='35363e',polished_granite='a36657',red_sandstone='c06532',white='f3eee1',blue='334883',cyan='248588',red='a42e23',
 green='59672d',orange='d87836',light_gray='b1b1a7',black='232320',yellow='e9ab33',cobblestone='898780',andesite='898884',
 slate='424341',iron='373732',gold='dcac48',glaze='689099',shadow='3b3026',stem='608234',blossom='d67ca6'))
bark=dict(dark_oak='422d1e',spruce='483124',oak='6b4c32',jungle='624639',acacia='675043',mangrove='542b24')
def tone(n):
    if n=='bricks':return 'brick'
    if n.endswith(('_wool','_wall_banner','_bed','_carpet')):return n.split('_')[0]
    if n.endswith(('_log','_wood')) and n.split('_')[0]!='stripped':return bark.get(n.rsplit('_',1)[0],'655038')
    return next((k for k in sorted(colors,key=len,reverse=True) if n.startswith(k)),'875c3c')
def material(c,pattern):
    co=colors.get(c,c)
    key=co,pattern
    if key in mats:return mats[key][0]
    col=tuple((int(co[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
    mat=bpy.data.materials.new(str(c)+pattern);mat.use_nodes=True
    nd=mat.node_tree.nodes
    node=nd.get('Principled BSDF')
    node.inputs['Base Color'].default_value=col
    node.inputs['Roughness'].default_value=.82
    if pattern=='lamp':
        node.inputs['Emission Color'].default_value=col
        node.inputs['Emission Strength'].default_value=4.8
    elif pattern=='pane':
        node.inputs['Roughness'].default_value=.28
        # Glazing tints light twice, at each face of the thin pane.
        tint=nd.new('ShaderNodeBsdfTransparent')
        tint.inputs[0].default_value=(.76,.86,.89,1)
        sky=nd.new('ShaderNodeEmission')
        sky.inputs[0].default_value=(.012,.025,.031,1)
        add=nd.new('ShaderNodeAddShader')
        for q,child in enumerate((tint,sky)):mat.node_tree.links.new(child.outputs[0],add.inputs[q])
        mat.node_tree.links.new(add.outputs[0],nd.get('Material Output').inputs[0])
    elif pattern:
        # Tiny procedural swatches for the 3D mockup. No vanilla texture pack.
        pix=[];rng=random.Random(co+pattern)
        img=bpy.data.images.new(co+pattern,16,16,float_buffer=True)
        for t in range(16):
            for u in range(16):
                q=1+rng.uniform(-.135,.135)
                if pattern=='brick':
                    if t%5==0 or (u+((t//5)%2)*4)%8==0:q=1.47
                    elif t%5==1:q*=.72
                elif pattern=='stone':
                    if (t==0 or u==0 or (t==8 and u<10) or (u==9 and t<8)):q=.58
                    elif t==1 or u==1:q=1.14
                elif pattern in ('beam','bark'):
                    v=t if pattern=='beam' else u
                    q*=.85+((v*17)%13)*.025
                    if v%4==0:q*=.68
                elif pattern=='tile':
                    if t%4==0:q*=.52
                    elif t%4==3:q*=1.24
                    if (u+4*(t//4%2))%8==0:q*=.73
                elif pattern=='rings':
                    s=max(abs(t-7.5),abs(u-7.5))
                    q*=.62 if s in (2.5,5.5,7.5) else 1.15
                elif pattern=='boards':
                    if t%4==0:q*=.60
                    if (u+5*(t//4))%16==0:q*=.82
                pix.extend([*(min(1,ch*q) for ch in col[:3]),1])
        img.pixels.foreach_set(pix)
        img.update()
        tx=nd.new('ShaderNodeTexImage');tx.image=img;tx.interpolation='Closest'
        mat.node_tree.links.new(tx.outputs[0],node.inputs['Base Color'])
    idx=len(mats);mats[key]=idx,mat
    return idx
uv=[]
def cube(x,y,z,c,size=(1,1,1),pat=''):
    k=len(verts);w,h,d=[q*.49994 for q in size]
    verts.extend((x+u*w,z+v*d,y+l*h) for l in (-1,1) for v in (-1,1) for u in (-1,1))
    fs=((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5))
    faces.extend(tuple(k+i for i in f) for f in fs)
    shade.extend([material(c,pat)]*6)
    for j,f in enumerate(fs):
        for i in f:
            vx,vz,vy=verts[k+i]
            uv.extend((vz if j>3 else vx, vz if j<2 else vy))
def shape(n):
    if n.endswith(('_log','_wood')):return 'bark'
    if n.endswith('_planks'):return 'boards'
    if n.startswith(('deepslate','dark_prismarine','waxed_oxidized')):return 'tile'
    if n.startswith('brick'):return 'brick'
    if n.startswith(('cobblestone','stone_brick','mud_brick','tuff_brick')):return 'stone'
    return 'grain'
D={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0),'up':(0,0),'down':(0,0)}
def draw(x,y,z,n,p):
    c=tone(n);d=p.get('facing','north');dx,dz=D[d]
    pat=shape(n)
    if n.endswith('_stairs'):
        s=1 if p.get('half')=='top' else -1
        cube(x,y+s*.25,z,c,(1,.5,1),pat)
        cube(x+dx*.25,y-s*.25,z+dz*.25,c,(1-abs(dx)*.5,.5,1-abs(dz)*.5),pat)
    elif n.endswith('_slab'):cube(x,y+(.25 if p.get('type')=='top' else -.25),z,c,(1,.5,1),pat)
    elif n.endswith(('_wood','_log')):
        axis=p.get('axis','y')
        cube(x,y,z,c,pat='bark' if axis=='y' else 'beam')
        if n.endswith('_log'):
            sx,sy,sz=int(axis=='x'),int(axis=='y'),int(axis=='z')
            for s in (-.5002,.5002):
                cube(x+s*sx,y+s*sy,z+s*sz,'aa7c51' if 'dark' not in n else '7b5230',(1-.999*sx,1-.999*sy,1-.999*sz),'rings')
    elif n.endswith('_wall_banner'):
        cube(x,y-.46,z+.435,c,(.93,1.86,.055),'grain')
        cube(x,y+.43,z+.39,'oak',(.98,.09,.11))
    elif n.endswith(('_wall','_fence')):
        fence=n.endswith('_fence');w=.255 if fence else .49
        cube(x,y,z,c,(w,1,w),pat)
        for direction,(a,b) in D.items():
            if p.get(direction) not in ('low','tall','true'):continue
            for v in ((.33,-.07) if fence else (-.11,)):
                cube(x+a*.27,y+v,z+b*.27,c,(.47 if a else .14 if fence else .36,.18 if fence else .78,.47 if b else .14 if fence else .36),pat)
    elif n.endswith('_trapdoor') or n.endswith('_door'):
        trap=n.endswith('_trapdoor')
        if trap and p.get('open')!='true':
            cube(x,y-.4,z,c,(1,.20,1),'boards');return
        def piece(u,h,depth,tone_,width,height,thickness):
            cube(x-u*dz-dx*depth,y+h,z+u*dx-dz*depth,tone_,(width if dz else thickness,height,width if dx else thickness),'bark')
        piece(0,0,.412,c,.99,1,.17)
        if 'oak_trapdoor' in n and 'dark' not in n or 'jungle' in n:
            for v in (-.2,.2):piece(0,v,.317,'shadow',.67,.24,.055)
        if 'spruce' in n or 'warped' in n:
            for v in (-.31,.31):piece(0,v,.317,'iron',.95,.072,.036)
        else:
            for v in (-.41,.41):piece(v,0,.307,'shadow',.064,1,.04)
            for v in (-.42,.42):piece(0,v,.307,'shadow',.92,.052,.04)
        if not trap and p.get('half')=='lower':piece(.29,.26,.26,'gold',.13,.14,.12)
    elif 'glass' in n or n=='iron_bars':
        pane=n.endswith('_pane')
        for side in ('x','z'):
            if pane and (not (p.get('west') or p.get('east')) if side=='x' else not (p.get('south') or p.get('north'))):continue
            if side=='z' and not pane:continue
            X=side=='x';t=.115 if pane else .98
            if n!='iron_bars':cube(x,y,z,'glaze',(1 if X else t,.985,t if X else 1),'pane')
            for u in ((-.36,0,.36) if n=='iron_bars' else (-.48,.48)):
                cube(x+u*X,y,z+u*(not X),'iron' if n=='iron_bars' else 'b1d1cb',(.048 if X else t,1,t if X else .048))
            cube(x,y-.47,z,'a7bebb',(1 if X else t,.041,t if X else 1))
    elif n.endswith('leaves'):
        for i in range(54):
            a,b,l=(random.uniform(-.395,.395) for _ in range(3))
            cc=random.choice(['40652d','628342','7d9e36','517b3e','aecc58','588231'])
            if 'flowering' in n and i%7==0:cc='c65fac'
            cube(x+a,y+b,z+l,cc,(.22,.21,.23),'grain')
    elif n.startswith('potted_') or n=='flower_pot':
        cube(x,y-.30,z,'9b4b37',(.39,.4,.39),'grain')
        cube(x,y-.142,z,'ac5c40',(.44,.082,.44),'grain')
        if n!='flower_pot':
            for j in range(5):
                u,v=random.uniform(-.19,.19),random.uniform(-.15,.15)
                height=random.uniform(.25,.55)
                cube(x+u,y-.11+height*.5,z+v,'6f9334',(.09,height,.12))
                t=next((k for k in ('fern','sapling','cactus','bamboo','tulip','orchid','cornflower','oxeye','poppy') if k in n),'')
                q={'poppy':'e43d21','tulip':'fa99a8','orchid':'38b7d4','cornflower':'617fe7','oxeye':'f3edc5','':'e59fd9'}.get(t,'83a83f')
                cube(x+u,y+height-.09,z+v,q,(.16,.145,.16))
    elif n=='bell':
        cube(x,y+.34,z,'oak',(.75,.24,.34),'beam')
        cube(x,y-.05,z,'gold',(.51,.55,.49),'grain')
        cube(x,y-.34,z,'gold',(.68,.135,.63))
    elif n=='lantern':
        h=y+(.09 if p.get('hanging')=='true' else -.13)
        cube(x,h,z,'ffb02c',(.341,.437,.341),'lamp')
        for k in (-.236,.236):cube(x,h+k,z,'iron',(.387,.085,.387))
        cube(x,h+.332,z,'iron',(.161,.16,.154))
    elif n=='iron_chain':cube(x,y,z,'iron',(.16,1,.16))
    elif n=='cake':
        cube(x,y-.27,z,'d79349',(.87,.41,.87))
        cube(x,y-.04,z,'ffeccf',(.87,.14,.87))
        for u in (-.26,0,.26):cube(x+u,y+.05,z,'b43321',(.085,.062,.1))
    elif n=='stonecutter':
        cube(x,y-.26,z,'stone',(.96,.48,.96),'stone')
        cube(x,y+.10,z,'iron',(.61,.39,.09))
    elif n=='candle':
        for j in range(int(p.get('candles',1))):
            a=.21*(j-1);h=.42-(j%2)*.12
            cube(x+a,y-.48+h/2,z,'fff0bf',(.13,h,.15))
            if p.get('lit')=='true':cube(x+a,y-.435+h,z,'ffb13a',(.07,.14,.08),'lamp')
    elif n in ('anvil','brewing_stand','decorated_pot'):
        if n=='anvil':
            cube(x,y+.29,z,'iron',(.71,.41,.92));cube(x,y-.14,z,'iron',(.35,.68,.39))
        elif n=='decorated_pot':cube(x,y-.083,z,'ab5838',(.84,.84,.84),'grain');cube(x,y+.39,z,'a75932',(.46,.22,.46),'grain')
        else:cube(x,y-.18,z,'gold',(.2,.62,.2))
    elif n.endswith('_carpet'):cube(x,y-.46,z,c,(1,.08,1))
    elif n.endswith('_bed'):
        cube(x,y-.12,z,c,(1,.34,1),'grain')
        cube(x,y-.32,z,'oak',(1,.10,1),'boards')
        for side in (-.406,.406):
            cube(x+side,y-.422,z+(.4 if p.get('part')=='head' else -.4),'spruce',(.14,.155,.14))
        if p.get('part')=='head':cube(x,y+.045,z+.26,'f9f3de',(.98,.06,.47))
    elif n=='bookshelf':
        cube(x,y,z,'oak',pat='boards')
        for h in (-.22,.22):
            for i in range(6):cube(x-.39+.153*i,y+h,z-.5,random.choice(['red','green','blue','gold']),(.13,.33,.06))
    elif n in ('smoker','furnace','blast_furnace'):
        cube(x,y,z,'65625c',pat='stone')
        cube(x+.498,y,z,'262523',(.045,.46,.74))
        for a in (-.38,.38):cube(x+.493,y+a,z,'6d5241' if n=='smoker' else '989182',(.07,.16,.96))
    elif n=='crafting_table':
        cube(x,y,z,'a36732',pat='boards')
        for s in (-.44,.44):cube(x+.5,y,z+s,'shadow',(.04,.97,.11))
        for s in (-.36,-.12,.12,.36):
            cube(x+s,y+.504,z,'shadow',(.03,.022,.78))
            cube(x,y+.504,z+s,'shadow',(.78,.022,.03))
    elif n=='chest':
        cube(x,y-.05,z,'b97731',(.88,.9,.88),'boards')
        cube(x,y+.13,z,'shadow',(.89,.065,.89))
        cube(x+.46,y+.12,z,'cabab0',(.07,.24,.14))
    elif n=='cauldron':
        cube(x,y-.11,z,'iron',(.97,.78,.97),'stone')
        for d in (-.42,.42):
            cube(x+d,y+.39,z,'iron',(.15,.23,1))
            cube(x,y+.39,z+d,'iron',(1,.23,.15))
    elif n=='brewing_stand':
        cube(x,y-.42,z,'stone',(.77,.15,.77),'grain')
        cube(x,y-.04,z,'gold',(.105,.85,.105))
        for d in (-.29,.29):cube(x+d,y-.11,z,'iron',(.08,.47,.085))
        cube(x,y+.1,z,'iron',(.7,.08,.08))
    elif n=='barrel':
        cube(x,y,z,'barrel',pat='bark')
        for s in (-.28,.28):cube(x,y+s,z,'iron',(1.003,.094,1.003))
    else:cube(x,y,z,c,pat=pat)
def show(name,x,y,z):
    m=json.loads((A/(name+'.json')).read_text())
    for u,h,v,idx in zip(*[iter(m['blocks'])]*4):
        q=m['palette'][idx];draw(u+x,h+y,v+z,q['Name'][10:],q.get('Properties') or {})
    return m
def frame(x,z,h,span,yaw=.34,elev=.225):
    cam.data.type='ORTHO'
    cam.data.ortho_scale=span
    cam.location=(x+85*yaw,z-85,h+85*elev)
    cam.rotation_euler=(Vector((x,z,h))-cam.location).to_track_quat('-Z','Y').to_euler()
def pavement(total,front=-5,back=12):
    cube(0,-.52,(front+back)*.5,'927d69',(total,1.08,back-front+1),'stone')
    rng=random.Random(44)
    for x in range(-total//2,total//2):
        for z in range(front,back+1):
            c=rng.choice(['ab9e8a','b9b19e','a49989','b8a896','ad9988']) if z<=0 else '788855'
            cube(x+.5,.25,z,c,(.988,.48,.988),'stone' if z<=0 else 'grain')
def native(version,detail=False):
    import struct
    directory=Path(os.environ['TEST_28']) if version=='28' else Path(os.environ['TEST_27'])
    tile=directory/'native_12345_1.tsv'
    ground=list(struct.iter_unpack('>hh',(directory/'native.bin').read_bytes()))
    D={};rng=random.Random(21);houses=[]
    for line in tile.read_text().splitlines():
        p=line.split();role,x,y,z,r,w,d,res=map(int,p[:8]);name=p[8]
        if role==12:D[x,z]=(y,'pave')
        if res and r==0 and -45<=x<=-16 and -73<=z<=-70:
            houses.append((name,x,y,z))
    assert len(houses)==6
    for name,x,y,z in houses:
        m=show(name,x+30,y-65,z+72)
        for u,v in m['floor_mask']:D[x+u,z+v]=(y-1,'foundation')
    for x in range(-49,-11):
        for z in range(-79,-60):
            y,kind=D.get((x,z),(ground[150+x+301*(150+z)][0],'grass'))
            h=y-65
            cube(x+30,(h-2)*.5,z+72,'857363' if kind!='foundation' else '87817b',(1,h+1,1),'stone')
            c=rng.choice(['ab9b88','b9ad98','b1a289','af9a83']) if kind=='pave' else '928879' if kind=='foundation' else rng.choice(['7a8e4a','77874b','84974b'])
            cube(x+30,h,z+72,c,(.986,.999,.986),'grain')
    if detail:
        frame(-5,0,6.6,22,.20,.09)
    else:frame(-.5,2.4,8.35,44,.245,.242)
def make(scene):
    random.seed(418)
    verts.clear();faces.clear();shade.clear();uv.clear()
    sc.render.resolution_y=int(size*.59)
    if scene.startswith(('native','close')):
        native(scene[-2:],scene.startswith('close'))
        if scene.startswith('close'):sc.render.resolution_y=int(size*.70)
    elif scene.startswith(('cut','exterior')):
        # A section through a single house. The cut removes the front and
        # east wall, roof and outer edge of the floor, without adding furniture.
        region=scene.split('_')[1]
        num=int(scene.split('_')[2])
        name='v28_'+region+'_%02d'%num
        m=json.loads((A/(name+'.json')).read_text());a=m['w']//2
        sc.render.resolution_y=int(size*.98)
        if scene.startswith('cut'):
            for u,h,v,idx in zip(*[iter(m['blocks'])]*4):
                if (h>0 and (v<1 or u>=a or h>7)) or v<0 or v>=m['d'] or abs(u)>a:continue
                q=m['palette'][idx]
                if h==7 and (q.get('Properties') or {}).get('hanging')=='true':continue
                draw(u,h,v,q['Name'][10:],q.get('Properties') or {})
            frame(0,4,3.55,14.2,.71,.60)
        else:
            show(name,0,0,0)
            pavement(m['w']+3,-3,m['d']+1)
            frame(0,3,m['height']*.47,20.8,.61,.29)
    elif scene.startswith(('pair','single')):
        region=scene.split('_')[1]
        num=int(scene.split('_')[2])
        version=scene[-2:]
        m=show('v'+version+'_'+region+'_%02d'%num,0,0,0)
        pavement(m['w']+6,-4,m['d']+1)
        sc.render.resolution_y=int(size*1.12)
        frame(0,2.7,m['height']*.46,max(m['w']+12,21),.61,.27)
    else:
        theme=scene[:-2];version=scene[-2:]
        ids={'quay':[9,2,16,7,24],'guild':[1,2,20,24,18],'crest':[13,9,17,2,7],
             'pine':[16,9,1,18,26],'sun':[26,18,24,0,5],'lagoon':[9,13,16,27,1]}[theme]
        names=['v'+version+'_row_'+theme+'_%02d'%i for i in ids]
        widths=[json.loads((A/(name+'.json')).read_text())['w'] for name in names]
        total=sum(widths);x0=-total//2
        for j,(n,w) in enumerate(zip(names,widths)):
            show(n,x0+w//2,0,j%2)
            x0+=w
        pavement(total+3)
        frame(-1,2,7.8,43,.27,.25)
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
