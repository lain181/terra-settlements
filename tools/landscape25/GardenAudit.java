package dev.terrasettlements;

import java.util.*;
import java.lang.reflect.*;
import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import static dev.terrasettlements.SettlementPlan.*;

/** Actual 26.3 registered block states + real piece writer/NBT, detached
 * world for exhaustive adversarial geometry cases; native save proof separate. */
public final class GardenAudit {
 static void need(boolean b,String m){if(!b)throw new AssertionError(m);}
 static final int H=76;static int builds=0;
 static class Ground implements SiteTerrain {int mode;int probes;
  Ground(int m){mode=m;}public Surface column(int x,int z){probes++;int h=mode==2?(x%2==0?H:H+8):H;return new Surface(h,mode==1?h+3:h);}
  public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}}
 static Map<BlockPos,BlockState> stamp(SettlementPiece p,boolean chunked,boolean reverse,boolean water,BlockPos obstruction){
  var stamp=new HashMap<BlockPos,BlockState>();var clip=new BoundingBox[]{null};
  WorldGenLevel lev=(WorldGenLevel)Proxy.newProxyInstance(GardenAudit.class.getClassLoader(),new Class<?>[]{WorldGenLevel.class},(a,m,v)->switch(m.getName()){
    case "getBlockState"->{var q=(BlockPos)v[0];need(clip[0].isInside(q),"read beyond current chunk "+q);yield stamp.getOrDefault(q,(q.equals(obstruction)?Blocks.OAK_LOG:q.getY()>H?Blocks.AIR:water?Blocks.WATER:Blocks.GRASS_BLOCK).defaultBlockState());}
    case "setBlock"->{var q=((BlockPos)v[0]).immutable();need(p.getBoundingBox().isInside(q)&&clip[0].isInside(q),"escaped declared bounds");need(!q.equals(obstruction),"overwrote timber");stamp.put(q,(BlockState)v[1]);yield true;}
    case "isOutsideBuildHeight"->false;default->throw new UnsupportedOperationException(m.toString());});
  var b=p.getBoundingBox();var clips=new ArrayList<BoundingBox>();if(chunked){for(int cx=b.minX()>>4;cx<=b.maxX()>>4;cx++)for(int cz=b.minZ()>>4;cz<=b.maxZ()>>4;cz++)clips.add(new BoundingBox(cx*16,-64,cz*16,cx*16+15,319,cz*16+15));}else clips.add(b);
  if(reverse)Collections.reverse(clips);for(var c:clips){clip[0]=c;p.postProcess(lev,null,null,null,c,null,null);}builds++;return stamp;
 }
 static SettlementPiece sample(GardenPlots.Kind k,Palette p,int rot){int x=GardenPlots.tree(k)?8:15,z=GardenPlots.tree(k)?-8:-1;int[] cells=new int[100];int i=0;for(int u=-2;u<=2;u++)for(int v=-2;v<=2;v++){cells[i++]=x+rx(u,v,rot);cells[i++]=H;cells[i++]=z+rz(u,v,rot);cells[i++]=k.ordinal();}return SettlementPiece.garden(p,k,x,H,z,rot,19,cells,H,H);}
 static void weeding(){for(var k:GardenPlots.Kind.values()){
    var p=sample(k,Palette.VALLEY,1);var changes=new HashSet<BlockPos>();var cl=new BoundingBox(0,-64,-16,15,319,-1);
    var l=(WorldGenLevel)Proxy.newProxyInstance(GardenAudit.class.getClassLoader(),new Class<?>[]{WorldGenLevel.class},(a,m,v)->switch(m.getName()){
      case "getBlockState"->{var q=(BlockPos)v[0];need(cl.isInside(q),"weeding read across chunk");yield (q.getY()==H?Blocks.GRASS_BLOCK:q.getY()>H+2?Blocks.POPPY:Blocks.TALL_GRASS).defaultBlockState();}
      case "setBlock"->{var q=((BlockPos)v[0]).immutable();need(cl.isInside(q)&&p.getBoundingBox().isInside(q)&&q.getY()<=H+2,"wild verge or flowers mown");changes.add(q);yield true;}
      default->throw new UnsupportedOperationException(m.toString());});
    GardenPlots.weed(p,l,cl);need(changes.isEmpty()!=(k==GardenPlots.Kind.PHYSIC||k==GardenPlots.Kind.KITCHEN||k==GardenPlots.Kind.TRELLIS),"wrong stewardship "+k);}}
 static long stencil(SettlementDecoration.CanopyMask m,boolean modern,SettlementPiece p){long n=0;SettlementDecoration.protect(m,p,modern);for(int x=m.minX-20;x<m.minX+36;x++)for(int z=m.minZ-20;z<m.minZ+36;z++)if(m.at(x,z))n++;return n;}
 public static void main(String[] args){SharedConstants.tryDetectVersion();Bootstrap.bootStrap();long start=System.nanoTime();int nativeWrites=0;
  for(var k:GardenPlots.Kind.values())for(var p:new Palette[]{Palette.VALLEY,Palette.SNOW,Palette.CHERRY,Palette.DESERT,Palette.MARSH})for(int r=0;r<4;r++){
    var s=sample(k,p,r);CompoundTag n=new CompoundTag();n.store("BB",BoundingBox.CODEC,s.getBoundingBox());s.addAdditionalSaveData(null,n);var saved=new SettlementPiece(null,n);
    need(Arrays.equals(s.cells,saved.cells)&&saved.role==47,"saved geometry changed");var a=stamp(s,false,false,false,null);var b=stamp(saved,true,false,false,null);var c=stamp(saved,true,true,false,null);
    need(!a.isEmpty()&&a.equals(b)&&b.equals(c),"chunk or reload mismatch "+k);nativeWrites+=a.size();need(stamp(saved,true,false,true,null).isEmpty(),"built on liquid");
    if(GardenPlots.tree(k)){need(stamp(saved,true,false,false,new BlockPos(s.x,H+5,s.z)).isEmpty(),"damaged crowded canopy");need(a.values().stream().noneMatch(v->v.getBlock().toString().contains("_log")),"exposed log limb");}
  }
  weeding();
  // Entire historical rounding stencil still exact, including negative coords and max range.
  var halo=new SettlementDecoration.CanopyMask(-32,16);var source=new ArrayList<int[]>();Random rng=new Random(7461);
  for(int n=0;n<11;n++){int dx=rng.nextInt(48)-16,dz=rng.nextInt(48)-16;halo.add(-32+dx,16+dz,true);source.add(new int[]{dx,dz});}
  for(int dx=-23;dx<=40;dx++)for(int dz=-23;dz<=40;dz++){boolean expected=false;for(var q:source)if((dx-q[0])*(dx-q[0])+(dz-q[1])*(dz-q[1])<=20)expected=true;need(halo.at(-32+dx,16+dz)==expected,"legacy mismatch");}
  var noted=BlueprintCatalog.reviewed().stream().filter(v->v.id.contains("trek_")&&v.d>=10).findFirst().orElseThrow();var model=SettlementPiece.blueprintBuilding(noted.roles[0],Palette.ALPINE,0,H,0,noted.w,noted.d,0,1,false,null,noted.id);
  long old=stencil(new SettlementDecoration.CanopyMask(0,0),false,model),actual=stencil(new SettlementDecoration.CanopyMask(0,0),true,model);need(actual<old,"not a softer natural edge");
  var owners=new ArrayList<SettlementPiece>();for(int i=0;i<32;i++)owners.add(SettlementPiece.building(BuildingUse.EDGE_COTTAGE,Palette.VALLEY,i%8*20,H,i/8*20,7,9,i%4,i*2647,true));
  var road=new ArrayList<Cell>();for(int z=-24;z<80;z++)road.add(new Cell(11,H,z,z%4==0?TerrainWorks.BRIDGE:1));owners.addAll(SettlementPiece.roads(Palette.VALLEY,road,33));
  var g=new Ground(0);var out=GardenPlots.plan(owners,g,(x,z)->true,70,30,3,291);need(out.size()>=4,"failed dry sampling");int good=out.size(),checks=0;
  for(var p:out){for(int i=0;i<p.cells.length;i+=4){int x=p.cells[i],z=p.cells[i+2];need(Math.abs(x-11)>1,"grew in bridge apron");for(var b:owners)if(b.cells==null){var bb=b.getBoundingBox();need(!(x>=bb.minX()-1&&x<=bb.maxX()+1&&z>=bb.minZ()-1&&z<=bb.maxZ()+1),"grew through facade/window");checks++;}}}
  need(GardenPlots.plan(owners,new Ground(1),(x,z)->true,70,30,3,291).isEmpty(),"chose a flooded plot");need(GardenPlots.plan(owners,new Ground(2),(x,z)->true,70,30,3,291).isEmpty(),"chose a cliff");
  System.out.printf(Locale.ROOT,"140 motifs × rotations/palettes; %d native writer cases; %d checked blocks; %d accepted dry plots; %d occupied-column comparisons, %d dry terrain reads. Sample authored canopy exclusion: %d old / %d new; all 4096 adjacent legacy test cells identical. Elapsed %.3f s incl. catalog/loading (not a server benchmark).%n",builds,nativeWrites,good,checks,g.probes,old,actual,(System.nanoTime()-start)/1e9);
 }
}
