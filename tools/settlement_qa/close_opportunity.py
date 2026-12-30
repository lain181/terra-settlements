#!/usr/bin/env python3
"""Replanning experiment only: find realistic native-terrain 2-bank closes.
Original existing resident blueprints are removed only in a counterfactual
layout, never from a save. Compares measured OLD coverage on same fixed land.
"""
from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path
import argparse,hashlib,json,math,sys
import numpy as np
import frontage_capacity as capacity
D=capacity.DIR

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--survey',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--models',type=Path,required=True);p.add_argument('--axis',type=int,default=1);p.add_argument('--out',type=Path,required=True);p.add_argument('--minimum',type=int,default=4);p.add_argument('--maximum',type=int,default=32);p.add_argument('--movable-decor',action='store_true');p.add_argument('--replan-streets',action='store_true',help='compact redundant old road sections while retaining grade-1 native trunk to every former entrance and radial exits');o=p.parse_args();m=capacity.load_masks(o);S=m.S
 a=argparse.Namespace;land=m.land;old=m.old;gx,gz=m.x0,m.z0;ground=m.ground;shape=m.shape
 # Native residential owners: an overlap costs the entire OLD roof in the saved
 # piece, including the part not used by a replacement. Preserve handcrafted
 # weaver/heritage and architectural landmarks. Prior city access preserved.
 ids={}; costs={}; owner=np.full(shape,-1,np.int32)
 immutable=m.wet|~m.env|~m.good|m.ornamental if not o.movable_decor else m.wet|~m.env|~m.good
 if o.movable_decor:
  for role, mask in m.byrole.items():
   if role not in ('35','39'):immutable|=mask # lamps/trees only allowed to move in sensitivity run
 native_roofs=set();local_roofs={}
 for i,q in enumerate(m.pieces):
  if q['Role'] in S.OMIT or not (q.get('BlueprintId')or 0<q['W']<120 and 0<q['D']<120):continue
  rr,_=S.building_body(m.reg,q);native_roofs|=rr;local_roofs[i]=rr; old_rr=sum(1 for x,z in rr if old[z-gz,x-gx]);
  keep=not q.get('Resident') or not q.get('BlueprintId','').startswith('v22_') or q['Role']==26 or old_rr==0
  corners=m.rect(q);xs,zs=zip(*corners);sl=np.s_[min(zs)-gz:max(zs)-gz+1,min(xs)-gx:max(xs)-gx+1]
  if keep:
   immutable[sl]=1
   dx,dz=D[q['Rot']&3];m.stamp(immutable,[(q['X']-k*dx,q['Z']-k*dz) for k in (1,2)])
  else:
   ids[i]={'id':q['BlueprintId'],'door':[q['X'],q['Z']],'old_roof':old_rr};costs[i]=old_rr;owner[sl]=i
   Dx,Dz=D[q['Rot']&3];
   # Hitting these approaches also forces the EXISTING resident to be replaced.
   for k in (1,2):
    z,x=m.pix(q['X']-k*Dx,q['Z']-k*Dz)
    if owner[z,x]==-1:owner[z,x]=i
 baseline_roof=sum(1 for x,z in native_roofs if old[z-gz,x-gx]);assert baseline_roof==m.metrics['whole_covered'],(baseline_roof,m.metrics)
 # Actual SOURCE column masks using ward_density saved-block inclusion rules;
 # observed final world coverage may differ (e.g. groundworks or collision).
 models=[]
 for f in sorted(o.models.glob('v26_*.json')):
  if f.stem.endswith(('_east_end','_west_end','_both_ends')):continue
  j=json.loads(f.read_text());palette=[v['Name'].split(':')[-1] for v in j['palette']];heights=defaultdict(list)
  for u,h,v,ii in zip(*[iter(j['blocks'])]*4):
   n=palette[ii]
   if h<1 or n in S.AIR or S.A.passable(n) or n.endswith(('_leaves','_pane','_wall','_fence','_bed','_chain','_sapling','_flower','_sign','_rail','_log')) or n in {'iron_bars','flower_pot','chain','water','bamboo','bell','cobweb','lantern','campfire','soul_campfire'} or n.startswith('potted_'):continue
   heights[u,v].append((h,n))
  roof=[uv for uv,h in heights.items()if max(x for x,n in h)>=4 and (len(h)>=3 or any(n.endswith(('_stairs','_slab','_tiles','_shingles'))for x,n in h if x>=4))]; offsets=[]
  for rot in range(4):
   xx,zz=zip(*(S.A.rot(u,v,rot)for u,v in roof));offsets.append((np.array(zz),np.array(xx)))
  models.append(a(id=j['id'],w=j['w'],d=j['d'],roof=roof,offs=offsets,sha=hashlib.sha256(f.read_bytes()).hexdigest()))
 assert len(models)==4, 'use the four original v26 models'
 walk=S.flood_road(m.roads,(m.cx,m.cz)); native_route={(x-gx,z-gz):m.roads[(x,z)]for x,z in walk};walkset=set(native_route)
 keep_public=m.pub.copy(); kept_way=set(walkset);terminal_count=0; missed=[]
 if o.replan_streets:
  # Retain two real cross-section cells wherever they exist, prioritizing the
  # medial, terrain-following route. Widening at junctions is preserved. The
  # analysis will not derive gains from converting old roads to measured land.
  from scipy import ndimage
  import heapq
  dist_to_verge=ndimage.distance_transform_edt(m.pub);plaza=min(walkset,key=lambda p:(p[0]+gx-m.cx)**2+(p[1]+gz-m.cz)**2); queue=[(0,plaza)];dg={plaza:0};parents={}
  while queue:
   score,v=heapq.heappop(queue)
   if score!=dg[v]:continue
   for dx,dz in D:
    w=v[0]+dx,v[1]+dz
    if w not in native_route or abs(native_route[v]-native_route[w])>1:continue
    pt=w[1],w[0];delta=10+int(30/(.25+dist_to_verge[pt]));cost=score+delta
    if cost<dg.get(w,10**18):dg[w]=cost;parents[w]=v;heapq.heappush(queue,(cost,w))
  # Per-house original door's nearest center-connected road + four genuinely
  # external cardinal street outlets stay connected on the graph after edits.
  terminals=set();protected_throats=set()
  for pp in m.pieces:
   if pp['Role'] in S.OMIT:continue
   dx,dz=D[pp['Rot']&3];x,z=pp['X']-gx,pp['Z']-gz
   nearest=min(((x+u,z+v)for u in range(-5,6)for v in range(-5,6)if(x+u,z+v)in dg),key=lambda q:((q[0]-x+dx)**2+(q[1]-z+dz)**2,q),default=None)
   if nearest is None:missed.append([x+gx,z+gz]);continue
   terminals.add(nearest)
   # Keep the entire old roadway inside a tiny porch-radius, not only one edge.
   protected_throats.update((x+u,z+v)for u in range(-2,3)for v in range(-2,3)if (x+u,z+v)in dg)
  for dx,dz in D:terminals.add(max(dg,key=lambda pp:dx*pp[0]+dz*pp[1]));
  terminal_count=len(terminals);core={plaza}
  for pt in sorted(terminals):
   while pt not in core:
    core.add(pt);pt=parents[pt]
  # Widen on TWO sides within original public route. No new cells eaten here;
  # e.g. a three-block trunk keeps all three, broad alleys can shed one verge.
  kept_way=set(core)|protected_throats
  for x,z in core:
   kept_way.update((x+dx,z+dz)for dx,dz in D if (x+dx,z+dz)in dg and abs(native_route[x,z]-native_route[x+dx,z+dz])<=1)
  keep_public[:]=False
  for x,z in kept_way:keep_public[z,x]=True
  for q in m.pieces:
   if q['Role']!=11:continue
   if q.get('Cells'):
    it=iter(q['Cells']);m.stamp(keep_public,[(x,z)for x,_,z,t in zip(it,it,it,it)])
   else:m.fill_rect(keep_public,m.rect(q))
 int_old=np.pad(old.astype(int).cumsum(0).cumsum(1),((1,0),(1,0))); no_rooms=immutable|keep_public;I=np.pad(no_rooms.astype(int).cumsum(0).cumsum(1),((1,0),(1,0)))
 def isum(ii,t,l,b,r):return int(ii[b,r]-ii[t,r]-ii[b,l]+ii[t,l])
 # dx,dz: interior normal. Map is keyed by local tile x,z.
 @lru_cache(maxsize=None)
 def plot(x,z,rot,model):
  dx,dz=D[rot];h=models[model];hw=h.w//2;t=min(z,z+dz*(h.d-1))-abs(dx)*hw;l=min(x,x+dx*(h.d-1))-abs(dz)*hw;b=t+(h.d if dz else h.w);r=l+(h.d if dx else h.w)
  if not(0<=l<r<=m.nx and 0<=t<b<=m.nz)or isum(I,t,l,b,r):return None
  oldcount=isum(int_old,t,l,b,r)
  if oldcount<h.w*h.d*.8:return None
  mask=ground[t:b,l:r]; span=int(mask.max())-int(mask.min()); y=int(np.median(mask)); entrance=int(ground[z,x]); road_pos=(x-dx+gx,z-dz+gz); doory=native_route[x-dx,z-dz] if (x-dx,z-dz) in kept_way else int(ground[z-dz,x-dx]);
  if span>3 or abs(entrance-y)>1 or abs(y-doory)>1:return None
  oz,ox=h.offs[rot];roof=int(old[z+oz,x+ox].sum());displaced={int(i)for i in np.unique(owner[t:b,l:r])if i>=0};return a(u=x,v=z,r=rot,i=model,box=(t,l,b,r),roof=roof,debit=displaced,span=span,mid=y)
 def make(cells,qx,qz,across,normal,side):
  fwdx,fwdz=D[across];nx,nz=D[normal];count=len(cells);dp=[(0,())for i in range(count+1)]
  for j in range(count):
   if j and dp[j][0]<dp[j-1][0]:dp[j]=dp[j-1]
   for mi,h in enumerate(models):
    # place upstream facade edge at station j, does not fill earlier cells
    if j+h.w>count:continue
    y=j+h.w//2; doorx=qx+y*fwdx+nx*(2 if side else 1);doorz=qz+y*fwdz+nz*(2 if side else 1);c=plot(doorx,doorz,normal,mi)
    if not c:continue
    if dp[j][1] and dp[j][1][-1].i==mi:continue # no identical adjacent house on a bank
    # score a single face block then debit WHOLE displaced owners, once in final
    # union. Adjacent parcels use zero overhead; actual legal footprints do not
    # share the same Minecraft block.
    v=dp[j][0]+c.roof-.62*sum(costs[i]for i in c.debit)+2
    if v>dp[j+h.w][0]: dp[j+h.w]=v,dp[j][1]+(c,)
  for j in range(1,len(dp)):
   if dp[j-1][0]>dp[j][0]:dp[j]=dp[j-1]
  return dp[-1][1]

 def h(x,z):return native_route[(x,z)] if (x,z) in kept_way else int(ground[z,x])
 groups=[];seen=set()
 # Two banks either side of a 2-wide prospective close. Old streets may stay
 # as they are; retained old public cells are still unavailable for new roofs.
 for qx,qz in sorted(kept_way):
  if not 0<qx<m.nx-1 or not 0<qz<m.nz-1:continue
  # Oldward is dry-only; on a road consult radius 4 local geometric anchor.
  if not old[max(0,qz-4):qz+5,max(0,qx-4):qx+5].any():continue
  for along,(fx,fz) in enumerate(D):
   north=(along+1)%4; south=(along-1)%4;nx,nz=D[north]
   # Start both sidewalk cells on the actually connected street or doorstep.
   if (qx+nx,qz+nz)not in kept_way:continue
   # Start at a T junction along an old street OR leaving a road; sample every
   # sixth older station for the former to compare pre-existing street banks.
   if (qx-fx,qz-fz)in walkset and (qx+fx,qz+fz)in walkset and (qx+qz)%5:continue
   cells=[]
   for j in range(o.maximum):
    x,z=qx+j*fx,qz+j*fz;e=((x,z),(x+nx,z+nz))
    if any(not (0<u<m.nx-1 and 0<v<m.nz-1)or immutable[v,u]for u,v in e):break
    if abs(h(*e[0])-h(*e[1]))>1 or (j and any(abs(h(u,v)-h(u-fx,v-fz))>1 for u,v in e)):break
    cells.append(e)
   if len(cells)<min(h.w for h in models)*2:continue
   # prefixes permit small, useful cul-de-sacs, not just maximal lanes.
   for ln in sorted({min(18,len(cells)),min(24,len(cells)),len(cells)}):
    cells2=cells[:ln]; A=make(cells2,qx,qz,along,south,False);B=make(cells2,qx,qz,along,north,True);cc=A+B
    if len(cc)<o.minimum or min(len(A),len(B))<1:continue
    uid=tuple(sorted((b.u,b.v,b.r,b.i)for b in cc))
    if uid in seen:continue
    seen.add(uid);rr=set(p for col in cells2 for p in col);offs={int(owner[v,u])for u,v in rr if owner[v,u]>=0};offs|=set().union(*(b.debit for b in cc));roof=sum(b.roof for b in cc);debit=sum(costs[i]for i in offs);net=roof-debit
    if net<=0:continue
    groups.append(a(roofs=cc,net=net,debit=debit,owners=offs,lane=rr,pub=len(rr-walkset),root=(qx,qz),direction=(fx,fz),len=ln,bank=[len(A),len(B)]))
 def desc(c):return dict(xz=[c.u+gx,c.v+gz],rot=c.r,model=models[c.i].id,old_source_roof=c.roof,grade=c.span)
 def show(g):return dict(local_reference_area=local_fixed(g),lane_start=[g.root[0]+gx,g.root[1]+gz],axis=g.direction,station_count=g.len,new_lane_ground_cells=g.pub,banks=g.bank,net_added_old_roof=g.net,removed_saved_old_roof=g.debit,replaced=[ids[k] for k in sorted(g.owners)],houses=[desc(c)for c in g.roofs])
 groups.sort(key=lambda g:(-g.net,g.pub,-len(g.roofs),g.root))
 def local_fixed(g):
  # The same land mask and saved roof classifier as the whole ward, restricted
  # only to the six (or more/less) proposed lot corners' convex hull. Label as
  # local so the district target cannot be mistaken for a citywide measured pass.
  from PIL import Image,ImageDraw
  pts=set()
  for c in g.roofs:
   t,l,b,r=c.box;pts.update(((l,t),(l,b-1),(r-1,t),(r-1,b-1)))
  im=Image.new('1',(m.nx,m.nz));ImageDraw.Draw(im).polygon(capacity.hull(pts),fill=1);domain=old&np.asarray(im,dtype=bool);den=int(domain.sum());base=sum(1 for x,z in native_roofs if domain[z-gz,x-gx]);gone=set().union(*(local_roofs[k]for k in g.owners));lost=sum(1 for x,z in gone if domain[z-gz,x-gx]);new=sum(c.roof for c in g.roofs)
  return dict(old_fixed_dry_nonpublic=den,original_actual_roof=base,charged_removed_local_actual_roof=lost,planned_new_source_roof=new,original_native_pct=round(100*base/den,2),projected_pct=round(100*(base-lost+new)/den,2))
 # Conservative independent compatibility: do not claim gains twice even when
 # two good groups share charges; require all their access/plots disjoint.
 chosen=[];taken=set();removed=set();
 for g in groups:
  if g.owners&removed:continue
  pts=set(g.lane)
  for c in g.roofs:
   t,l,b,r=c.box;pts.update((x,z)for z in range(t,b)for x in range(l,r))
  if pts&taken:continue
  chosen.append(g);taken|=pts;removed|=g.owners
 n=sum(g.net for g in chosen);report=dict(note='Feasibility scenario, NOT in-game generated coverage or global optimum. Existing 0.25 civic/heritage and paved network retained, generic v22 residential removal charged in full against OLD even if partially intersected; new street area never deducted from denominator. Source structural masks of four new buildings, no fake closed-yard footprint. 2-wide max-grade-one alley anchored to native roads, whole plot dry and bearing, span <=3, native entrance/floor grade <=1. Native roof/passability/collision/repetition plus street-level QA still required. Four structures alone cannot replace a diverse catalogue.',baseline_jar=m.baseline['jar_sha256'],native_survey_sha256=hashlib.sha256(o.survey.read_bytes()).hexdigest(),blueprint_sha256={h.id:h.sha for h in models},old_fixed_dry_land=land,native_roof=baseline_roof,movable_minor_decor=o.movable_decor,old_roof_in_replaceable_generic_homes=sum(costs.values()),original_reference_roof_by_model={h.id:len(h.roof)for h in models},hypothetical_street_replan=o.replan_streets,original_connected_road_cells=len(walkset),retained_road_cells=len(kept_way),retained_terminal_count=terminal_count,missing_terminal_origins=missed,candidates=len(groups),top=show(groups[0])if groups else None,compatible_examples=[show(g) for g in chosen],total_net_new_old_source_roof=n,projected_old_pct_fixed_baseline_denominator=round(100*(baseline_roof+n)/land,2));o.out.write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items()if k not in ('note','compatible_examples','top')}); print('top',None if not groups else [(g.root[0]+gx,g.root[1]+gz,g.direction,g.bank,g.net,g.pub)for g in chosen]);
if __name__=='__main__':main()
