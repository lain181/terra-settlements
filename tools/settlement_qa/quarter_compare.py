#!/usr/bin/env python3
"""Counterfactual QA on two *naturally generated* saves: compare raised roofs on the OLD
land cells from release A, not on land selected after seeing release B. Read-only. Use the
unmodified 0.25 ward_density.py for the headline metric, not this supplementary audit."""
from __future__ import annotations
import argparse,collections,contextlib,gzip,io,json,math,runpy,sys,tempfile,zipfile
from pathlib import Path
P=argparse.ArgumentParser(description=__doc__)
P.add_argument('old',type=Path);P.add_argument('new',type=Path)
P.add_argument('--repo',type=Path,required=True);P.add_argument('--terrain',type=Path,required=True)
P.add_argument('--old-wards',type=Path,required=True);P.add_argument('--new-wards',type=Path,required=True)
P.add_argument('--xz',nargs=2,type=int,required=True);P.add_argument('--axis',type=int,choices=(0,1),required=True)
P.add_argument('--out',type=Path,required=True);P.add_argument('--map',type=Path,help='Optional same-scale, literal fixed-mask control diagram');o=P.parse_args()
qa=Path(__file__).parent.resolve()
def read(run,wards,temp):
 oldarg=sys.argv;sys.argv=[str(qa/'ward_density.py'),str(run),'--repo',str(o.repo),'--xz',*map(str,o.xz),'--wards',str(wards),'--base-terrain',str(o.terrain),'--out',str(temp)]
 try:
  with contextlib.redirect_stdout(io.StringIO()):s=runpy.run_path(str(qa/'ward_density.py'),run_name='__main__')
 finally:sys.argv=oldarg
 axis=o.axis;an=s['anchors'][axis];hd=s['heads'][axis]
 active=['OLD','CROFT','YARD','EXCHANGE'][:4 if hd['stage']>=3 else 3 if hd['stage']==2 else 2]
 def ward(p):return min(active,key=lambda k:abs(an[k][0]-p[0])+abs(an[k][1]-p[1])+(7 if k=='CROFT' else 0))
 subset={p for p in s['dry'] if ward(p)=='OLD'}
 official=s['report']['historical_ward_projections'][axis]['occupancy']['OLD']
 assert (len(subset),len(subset&s['roof']))==(official['whole_land'],official['whole_covered'])
 return s,subset,ward

def ratio(a,b):return round(100*a/b,2) if b else None
def membership(land,r0,r1):
 a=land&r0;b=land&r1
 return dict(fixed_land=len(land),before_roof=len(a),after_roof=len(b),before_pct=ratio(len(a),len(land)),after_pct=ratio(len(b),len(land)),retained=len(a&b),lost=len(a-b),gained=len(b-a))
N4=((1,0),(-1,0),(0,1),(0,-1))
def massdetail(s,ward):
 S=s['S'];reg=s['r'];ground=s['ground'];src=s['z'];d=collections.Counter();fill=collections.Counter();cut=collections.Counter();vis=collections.Counter();window=collections.Counter();matches=collections.Counter()
 identifiers={};walls=collections.defaultdict(list);wallset=collections.defaultdict(set)
 NATURAL={'stone','andesite','diorite','granite','tuff','deepslate','dirt','coarse_dirt','rooted_dirt','grass_block','gravel','sand','red_sand','clay','mud','moss_block','podzol','mycelium','snow_block','calcite','dripstone_block'}
 def air(n):return n in S.AIR or n in {'water','short_grass','tall_grass','fern','snow','vine'} or n.endswith(('_flower','_sapling','_leaves'))
 def mass(n):return n not in S.AIR and not S.A.passable(n) and not air(n) and not n.endswith(('_bed','_carpet','_sign','_wall','_chain','_flower','_fence','_gate','_trapdoor','_slab','_stairs','_pane','_glass','_button','_lantern','_door')) and n not in {'glass','barrel','chest','torch','furnace','bookshelf','ladder','rail','iron_bars','flower_pot'}
 for p in s['ps']:
  if not p.get('Resident') or not (ident:=p.get('BlueprintId')):continue
  spec=json.loads(src.read('assets/terra_settlements/blueprints/'+ident.removesuffix('_mirrored')+'.json'))
  y=p['Y'];flip=-1 if ident.endswith('_mirrored') else 1;index=(p['X'],p['Z']);identifiers[index]=(ident,p['Rot'],ward(index))
  def footprint(cols):return {(x,z) for u,v in cols for x,_,z in [S.A.world(p,u*flip,0,v)]}
  mask=footprint(spec['floor_mask'])
  d['homes']+=1
  if not mask or any(pt not in ground for pt in mask):d['unmeasured_sites']+=1;continue
  maxfill=max(0,max(y-ground[q] for q in mask));maxcut=max(0,max(ground[q]-y for q in mask));fill[maxfill]+=1;cut[maxcut]+=1
  d['mask_columns_over_natural_water']+=len(mask&s['wet']);d['homes_with_floor_over_natural_water']+=bool(mask&s['wet'])
  most=0;bad=set()
  for x,z in mask:
   edges=[(x+dx,z+dz) for dx,dz in N4 if (x+dx,z+dz) not in mask]
   if not edges:continue
   for nx,nz in edges:
    # Detect a continuously exposed vertical stack touching outside air at the floor edge.
    # This never tests a whole rectangular hull or counts unsupported ambient terrain as a foundation.
    if (nx,nz) not in ground:continue
    stack=0;local_max=0
    for yy in range(max(y-10,min(ground[x,z],ground[nx,nz])+1),y+1):
     if mass(S.name(reg,x,yy,z)) and air(S.name(reg,nx,yy,nz)):stack+=1;local_max=max(stack,local_max)
     else:stack=0
    most=max(most,local_max)
  # Only glazing at the OUTERMOST edge of an authored floor mask counts, not internal panes.
  for u,h,v,pi in zip(*[iter(spec['blocks'])]*4):
   if not 1<=h<=6:continue
   block=spec['palette'][pi]['Name'].split(':')[-1]
   if block!='glass' and not block.endswith(('_glass','_glass_pane')) and block!='glass_pane':continue
   x,yy,z=S.A.world(p,u*flip,h,v)
   if (x,z) not in mask:continue
   for dx,dz in N4:
    q=x+dx,z+dz
    if q in mask or ground.get(q,-999)<yy:continue
    if S.name(reg,x,yy,z)==block and S.name(reg,q[0],yy,q[1]) in NATURAL:bad.add((x,yy,z))
  vis[most]+=1;window[len(bad)]+=1
  if bad:d['candidate_windows_touching_outside_soil']+=len(bad)
  # A wall at player height must be solid in the actual save on both first-storey layers.
  for x,z in mask:
   if any((x+dx,z+dz) not in mask for dx,dz in N4) and all(mass(S.name(reg,x,y+h,z)) for h in (1,2)):
    walls[x,z].append((index,y));wallset[index].add((x,z))
 for q,edge in wallset.items():
  ident,rot,where=identifiers[q]
  if where!='OLD':continue
  dx,dz=S.A.rot(1,0,rot)
  for side in (-1,1):
   ax,az=dx*side,dz*side
   for x,z in edge:
    if (x+ax,z+az) in edge:continue
    for dist in range(1,5):
     others=walls.get((x+dist*ax,z+dist*az))
     if others:
      for other,oy in others:
       if q>=other or identifiers[other][1]!=rot or identifiers[other][2]!='OLD':continue
       if any(yy==oy for k,yy in walls[x,z] if k==q):
        matches[(q,other,dist-1)]+=1
      break
 # At least three matching columns make a side seam; corner-only near-neighbours do not count.
 # Each pair is charged only its narrowest qualifying gap. A zero gap means abutting solid walls, not sharing a block.
 bypair={}
 for (a,b,gap),columns in sorted(matches.items(),key=lambda v:v[0][-1]):
  if columns>=3:bypair.setdefault((a,b),[gap,columns])
 return dict(**dict(d),homes_by_max_original_fill_blocks=dict(sorted(fill.items())),homes_by_max_original_cut_blocks=dict(sorted(cut.items())),homes_by_longest_vertical_exposed_edge_stack=dict(sorted(vis.items())),homes_by_outside_edge_glazing_touching_saved_soil=dict(sorted(window.items())),old_same_heading_resident_pairs_with_at_least_three_parallel_lower_wall_columns_by_clear_gap=dict(sorted(collections.Counter(a[0] for a in bypair.values()).items())),example_qualifying_street_pairs=[dict(houses=[a,b],clear_gap=v[0],matching_lower_wall_columns=v[1]) for (a,b),v in sorted(bypair.items(),key=lambda p:(p[1][0],-p[1][1],p[0]))[:10]])

with tempfile.TemporaryDirectory() as td:
 a,al,aw=read(o.old,o.old_wards,Path(td)/'old.json');b,bl,bw=read(o.new,o.new_wards,Path(td)/'new.json')
 assert a['report']['seed']==b['report']['seed'] and a['ground']==b['ground']
 anchor=a['anchors'][o.axis]['OLD'];f32={p for p in al if math.dist(p,anchor)<=32}
 result=dict(seed=a['report']['seed'],xz=o.xz,survey_axis=o.axis,before_sha=a['report']['jar_sha256'],after_sha=b['report']['jar_sha256'],
  official_before=a['report']['historical_ward_projections'][o.axis]['occupancy']['OLD'],official_after=b['report']['historical_ward_projections'][o.axis]['occupancy']['OLD'],
  fixed_old_land=membership(al,a['roof'],b['roof']),fixed_old_core_r32=membership(f32,a['roof'],b['roof']),eligible_fixed_old_land_converted_to_road_or_square=len(al&b['public']),old_domain_retained=len(al&bl),old_domain_lost=len(al-bl),new_domain_added=len(bl-al),
  original_floor_mask_and_frontage_before=massdetail(a,aw),original_floor_mask_and_frontage_after=massdetail(b,bw),
  limits=['No rescaling or gate reinterpretation: official OLD density comes from unchanged ward_density.py; fixed control uses literally the same dry non-public cells and absolute coordinates as release A.', 'Before/after true raised roof mask, no marker blocks; world data are FULL Anvil from ordinary Fabric structure starts.', 'Original cut/fill is difference between finished floor elevation and original native ocean-floor terrain under exact authored floor masks, not a reconstruction of block edits. Upper-terrace, roof and interior windows are not all assessed by the edge-glazing check.', 'Lateral pairs require same orientation and finished floor elevation, three distinct matching lateral solid wall columns at y+1,+2; finer staggered rows or open side balconies are deliberately not counted. Collision and reached-bed checks are in the separate city/world audit.'])
 if o.map:
  from PIL import Image,ImageDraw,ImageFont
  def ft(size):
   try:return ImageFont.truetype("DejaVuSans.ttf",size)
   except OSError:return ImageFont.load_default()
  # One pixel per SOURCE column before 2x nearest-neighbour scaling. Identical world bounds in all panels.
  extent=a['env']|b['env'];x0=min(x for x,z in extent)-4;x1=max(x for x,z in extent)+4;z0=min(z for x,z in extent)-4;z1=max(z for x,z in extent)+4
  w=x1-x0+1;h=z1-z0+1;scale=2;sw=w*scale;sh=h*scale;margin=18
  paper='#f3eee1';ink='#253732';card=Image.new('RGB',(3*sw+4*margin,sh+151),paper);draw=ImageDraw.Draw(card)
  draw.text((margin,12),'Старый квартал / одна и та же земля до и после',font=ft(22),fill=ink)
  draw.text((margin,44),f'Сид {a["report"]["seed"]}  ·  X {o.xz[0]}  Z {o.xz[1]}  ·  схема измерения, не скриншот',font=ft(14),fill=ink)
  for col,(s0,title) in enumerate(((a,'0.25: исходная застройка'),(b,'Кандидат: новая застройка'),(None,'Изменения на исходной земле'))):
   im=Image.new('RGB',(w,h),'#eeeadf');pix=im.load()
   for x,z in extent:
    pt=x,z;inA=pt in al;cur=s0 or a
    if not inA:
     c=(203,214,209) if pt in cur['wet'] else (220,216,205) if pt in cur['public'] else (226,223,215)
    elif s0 is None:
     was=pt in a['roof'];now=pt in b['roof'];c=(30,115,91) if now and not was else (202,103,71) if was and not now else (91,102,94) if now else (247,230,184)
    else:c=(61,75,66) if pt in s0['roof'] else (247,230,184)
    pix[x-x0,z-z0]=c
   I=im.resize((sw,sh),Image.Resampling.NEAREST);dx=margin+col*(sw+margin);card.paste(I,(dx,101));draw.text((dx,75),title,font=ft(15),fill=ink)
   ax,az=anchor;X=dx+(ax-x0+.5)*scale;Y=101+(az-z0+.5)*scale;draw.ellipse((X-2,Y-2,X+2,Y+2),fill='#c38d27')
  yy=sh+115;draw.text((margin,yy),'Тёмный: крыши  ·  песочный: другая земля старого квартала  ·  зелёный: новая застройка  ·  терракота: утраченная',font=ft(14),fill=ink)
  draw.text((3*sw+3*margin-105,yy),'Север ↑',font=ft(14),fill=ink)
  o.map.parent.mkdir(parents=True,exist_ok=True);card.save(o.map)
 o.out.parent.mkdir(parents=True,exist_ok=True);o.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('fixed_old_land','fixed_old_core_r32','official_before','official_after')}))
