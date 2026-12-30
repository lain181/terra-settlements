package dev.terrasettlements;

import java.util.*;
import java.lang.reflect.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import static dev.terrasettlements.SettlementPlan.*;

/** An actual planner AND vanilla-state write replay. The watercourse is supplied
 * as a known cross-section; this is explicitly NOT a native seed screenshot. */
public class StreetPublicAudit {
 static void need(boolean b,String why){if(!b)throw new AssertionError(why);}
 static long k(int x,int z){return StreetWorks.key(x,z);}
 record River(int x,int z,int rot,int span,int shores) implements SiteTerrain {
     int u(int X,int Z){return rx(X-x,Z-z,-rot);}int v(int X,int Z){return rz(X-x,Z-z,-rot);}
     public Surface column(int X,int Z){int u=u(X,Z);return u>=1&&u<=span?new Surface(shores>=83?74:77,80):new Surface(shores,shores);}
     public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}
     BlockState original(BlockPos p){var t=column(p.getX(),p.getZ());return p.getY()<=t.ground()?Blocks.STONE.defaultBlockState():p.getY()<=t.top()?Blocks.WATER.defaultBlockState():Blocks.AIR.defaultBlockState();}
 }
 static Map<BlockPos,BlockState> place(List<SettlementPiece> pp,River src,boolean reverse){
  var blocks=new HashMap<BlockPos,BlockState>();var pieces=new ArrayList<>(pp);if(reverse)Collections.reverse(pieces);
  for(var p:pieces){var bounds=p.getBoundingBox();BoundingBox chunk=new BoundingBox((p.x>>4)*16,-64,(p.z>>4)*16,(p.x>>4)*16+15,319,(p.z>>4)*16+15);
   WorldGenLevel lv=(WorldGenLevel)Proxy.newProxyInstance(StreetPublicAudit.class.getClassLoader(),new Class<?>[]{WorldGenLevel.class},(o,m,args)->switch(m.getName()){
    case "getBlockState"->{BlockPos a=(BlockPos)args[0];need(chunk.isInside(a),"read crossed chunk "+a);yield blocks.getOrDefault(a,src.original(a));}
    case "setBlock"->{BlockPos a=((BlockPos)args[0]).immutable();need(chunk.isInside(a)&&bounds.isInside(a),"write outside piece/clip");blocks.put(a,(BlockState)args[1]);yield true;}
    case "isOutsideBuildHeight"->false;case "getMinY"->-64;case "getHeight"->384;case "getMaxY"->319;
    default->{if(m.isDefault())yield InvocationHandler.invokeDefault(o,m,args);throw new UnsupportedOperationException(m.toString());}
   });p.postProcess(lv,null,null,null,chunk,null,null);
  }return blocks;
 }
 @SuppressWarnings("unchecked")
 static int bridge(int rot,int width,int span,Palette p,int tier,int banks,boolean accepted)throws Exception{
    var src=new River(15,-17,rot,span,banks);var cl=Class.forName("dev.terrasettlements.SettlementPlan$Planner");var co=cl.getDeclaredConstructors()[0];co.setAccessible(true);
    Object planner=co.newInstance(src,15,-17,tier,rot,new HashMap<Long,Surface>(),p,739L,0,false);
    var rc=cl.getDeclaredMethod("roadCell",int.class,int.class,int.class,int.class,int.class);rc.setAccessible(true);
    for(int u=-3;u<=0;u++)for(int v=-width;v<=width;v++)rc.invoke(planner,u,v,banks,1,1);
    var br=cl.getDeclaredMethod("bridge",int.class,int.class,int.class,int.class,int.class,int.class,int.class);br.setAccessible(true);
    var ns=(List<Node>)br.invoke(planner,0,0,1,0,banks,width,1);var fd=cl.getDeclaredField("roads");fd.setAccessible(true);var roads=(Map<Long,Cell>)fd.get(planner);
    if(!accepted){need(ns.isEmpty()&&roads.values().stream().noneMatch(StreetWorks::bridge),"unsafe span not rejected atomically");return 0;}
    need(ns.size()==span+1,"missing span/landing");var lanes=List.of(new Lane(ns,true,width,TRADE));var marks=StreetWorks.survey(roads,lanes,List.of(),src.x,src.z,src.rot,tier,4,false,0,p,src);
    var pieces=SettlementPiece.roads(p,roads.values(),119L,marks);var written=place(pieces,src,false);
    need(written.equals(place(pieces,src,true)),"seam/direction");
    int stair=0,fair=0,minFair=0,piers=0;boolean stone=span>=8&&tier>=2&&p!=Palette.TAIGA&&p!=Palette.MARSH;
    for(int u=1;u<=span;u++){
      var n=ns.get(u-1);if(n.y()>=83){fair++;minFair=Math.max(minFair,fair);}else fair=0;
      for(int v=-Math.max(width,1);v<=Math.max(width,1);v++){
        int x=src.x+rx(u,v,rot),z=src.z+rz(u,v,rot);var deck=new BlockPos(x,n.y(),z);BlockState state=written.get(deck);need(state!=null&&!state.isAir(),"missing deck");
        boolean rail=Math.abs(v)==Math.max(width,1);
        if(!rail){int prior=u==1?banks:ns.get(u-2).y(),next=ns.get(u).y();int dir=prior==n.y()-1?rot:next==n.y()-1?(rot+2)&3:-1;
          if(dir>=0){need(state.getBlock() instanceof StairBlock&&state.getValue(BlockStateProperties.HORIZONTAL_FACING)==StreetWorks.DIR[dir],"wrong ramp "+u);stair++;}
          for(int h=1;h<=2;h++)need(written.get(deck.above(h)).isAir(),"head obstruction");}
        else if(!stone){var f=written.get(deck.above());need(f.is(Blocks.SPRUCE_FENCE),"no railing");if(u>1&&u<span)need(rot%2==0?f.getValue(BlockStateProperties.EAST)&&f.getValue(BlockStateProperties.WEST):f.getValue(BlockStateProperties.NORTH)&&f.getValue(BlockStateProperties.SOUTH),"disconnected railing");}
        if(u>=3&&u<=span-2)for(int h=src.column(x,z).ground();h<=Math.min(82,n.y()-1);h++)need(!written.containsKey(deck.atY(h)),"centre ferry/riverbed obstructed");
        if(rail&&(u==1||u==span))for(int h=src.column(x,z).ground()+1;h<=80;h++){var below=deck.atY(h);need(written.get(below)!=null&&!written.get(below).isAir(),"floating shore pier");piers++;}
      }
    }
    need(minFair>=3&&(stair>0||banks>=83),"no navigation bay or arrival stairs");return piers;
 }
 static void contour(){
     var route=ContourLane.find(new Node(0,0,80),new Node(10,0,85),(x,z,y,dx,dz)->{
        if(x<0||x>10||z<0||z>4||x>=4&&x<=6&&z<3)return null;
        return 80+x/2;
     });need(!route.isEmpty()&&route.stream().anyMatch(n->n.v()>=3),"hiking bypass missing");
     for(int i=1;i<route.size();i++){var a=route.get(i-1);var b=route.get(i);need(Math.abs(a.y()-b.y())<=1&&Math.abs(a.u()-b.u())+Math.abs(a.v()-b.v())==1,"cliff jump");}
     need(ContourLane.find(new Node(0,0,80),new Node(10,0,85),(x,z,y,dx,dz)->null).isEmpty(),"built on unsafe ground");
     System.out.println("contour pass: "+route.size()+" landing/path cells; impassable cliff rejected");
 }
 static void complete(int mode,long seed){
     var land=WardAudit.fixture(mode);var plan=testPlan(land,3,seed,0,mode==2?1:0,mode==2?Palette.COAST:Palette.VALLEY).orElseThrow();
     var styles=new EnumMap<StreetWorks.Finish,Integer>(StreetWorks.Finish.class);int stairs=0,lands=0,lamps=0;
     for(var p:plan.pieces()){if(p.role==BuildingUse.LAMP)lamps++;if(p.role!=ROAD)continue;need(p.publicWay!=null&&p.publicWay.length==p.cells.length/4,"missing street manifest");
        for(int i=0;i<p.publicWay.length;i++){int s=p.cells[i*4+3];if(s<=2){styles.merge(StreetWorks.Finish.values()[p.publicWay[i]&15],1,Integer::sum);if(s==-5)lands++;else if(s<0)stairs++;}}}
     need(lamps>=1,"unlit settlement");need(styles.size()>=4,"unarticulated pavement");if(mode==1)need(stairs>0,"flat hillside");
     System.out.println("mode="+mode+" seed="+seed+" lights="+lamps+" stairs="+stairs+" landings="+lands+" dry finishes="+styles);
 }
 public static void main(String[] args)throws Exception{
    SharedConstants.tryDetectVersion();Bootstrap.bootStrap();int n=0,piers=0;
    for(int rot=0;rot<4;rot++)for(int width=0;width<=2;width++)for(int len:new int[]{7,12}){
       piers+=bridge(rot,width,len,len==7?Palette.TAIGA:Palette.VALLEY,2,80,true);n++;}
    piers+=bridge(3,2,12,Palette.VALLEY,2,84,true);n++; // high banks over full 6-block depth
    bridge(0,1,3,Palette.VALLEY,2,80,false);bridge(1,1,25,Palette.TAIGA,1,80,false);contour();
    System.out.printf("%d actual bridge layouts; %d wet shore bearing writes; 0 central-water/seabed modifications, 0 cross-chunk reads/writes; 2 denials%n",n,piers);
    for(int m=0;m<3;m++)complete(m,105);complete(1,73109);
 }
}
