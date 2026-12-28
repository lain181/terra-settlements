package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;

/** Walk a 0.6 x 1.8 block body from the street over the actually placed geometry.
 * Uses native collision boxes, half-block step heights and doors the player opens,
 * not a comparison of the number of job and bed IDs in a JSON file.
 * This is a conservative proof of a usable route, not a full game pathfinder. */
public class RuralAccessAudit {
 record Step(int u,int h,int v) {} // h in half-blocks
 static String name(BlockState s){return CraftAudit.name(s);}
 static BlockState at(SettlementPiece piece,CraftAudit.Result r,int u,int h,int v){
  return r.level().getBlockState(CraftAudit.at(piece,u,h,v));
 }
 static boolean empty(SettlementPiece p,CraftAudit.Result r,int u,double y,int v,double high) {
  for(int h=(int)Math.floor(y-.5); h<Math.ceil(y+high);h++){
   BlockPos pos=CraftAudit.at(p,u,h,v); BlockState s=r.level().getBlockState(pos);
   if(name(s).endsWith("_door"))s=s.setValue(BlockStateProperties.OPEN,true);
   for(var a:s.getCollisionShape(r.level(),pos).toAabbs()){
    if(a.maxX>.201 && a.minX<.799 && a.maxZ>.201 && a.minZ<.799 && a.maxY+h>y+.001 && a.minY+h<y+high-.001)return false;
   }
  }
  return true;
 }
 static boolean ladder(SettlementPiece p,CraftAudit.Result r,Step x){return at(p,r,x.u,x.h/2,x.v).is(Blocks.LADDER)||at(p,r,x.u,(x.h-1)/2,x.v).is(Blocks.LADDER);}
 static boolean habitable(SettlementPiece p,CraftAudit.Result r,Step x){double y=x.h*.5;return empty(p,r,x.u,y,x.v,1.8)&&(!empty(p,r,x.u,y-.08,x.v,.08)||ladder(p,r,x));}
 static boolean adjacent(Step a,Step b){ return Math.abs(a.u-b.u)+Math.abs(a.v-b.v)<=1&&Math.abs(a.h-b.h)<=2; }
 public static void main(String[] args) {
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();int n=0;
  for(var bp:BlueprintCatalog.all())if(bp.id.startsWith("v17_rural_"))for(int rot=0;rot<4;rot++){
   var piece=SettlementPiece.blueprintBuilding(bp.roles[0],Palette.VALLEY,15,80,-1,bp.w,bp.d,rot,83,false,new int[0],bp.id);
   var r=CraftAudit.construct(piece,true); Set<Step> allowed=new HashSet<>(),visited=new HashSet<>(); Map<Step,Step> parent=new HashMap<>();
   for(int u=-bp.w/2;u<=bp.w/2;u++)for(int v=-2;v<bp.d;v++)for(int h=1;h<=bp.height*2;h++){var x=new Step(u,h,v);if(habitable(piece,r,x))allowed.add(x);}
   var start=new Step(0,2,-2);if(!allowed.contains(start))throw new AssertionError("unwalkable approach "+bp.id+start);
   var q=new ArrayDeque<Step>();q.add(start);visited.add(start);
   while(!q.isEmpty()){
    var a=q.remove();
    for(var d:new int[][]{{1,0},{-1,0},{0,1},{0,-1},{0,0}})for(int dy=-1;dy<=1;dy++){
     var b=new Step(a.u+d[0],a.h+dy,a.v+d[1]);
     if(d[0]==0&&d[1]==0&&!ladder(piece,r,a)&&!ladder(piece,r,b))continue;
     if(!allowed.contains(b)||!visited.add(b))continue;
     parent.put(b,a);q.add(b);
    }
   }
   if(!visited.contains(new Step(bp.spawn[0],bp.spawn[1]*2,bp.spawn[2])))
    throw new AssertionError("resident spawn across blocked doorway "+bp.id+" rot="+rot);
   Map<String,Integer> goals=new TreeMap<>();
   for(int u=-bp.w/2;u<=bp.w/2;u++)for(int v=0;v<bp.d;v++)for(int h=0;h<=bp.height;h++){
    var s=at(piece,r,u,h,v);String id=name(s);
    if(!(id.endsWith("_bed")&&s.getValue(BlockStateProperties.BED_PART).getSerializedName().equals("head")) && !Set.of("smoker","crafting_table","furnace","blast_furnace","stonecutter").contains(id)) continue;
    var target=new Step(u,h*2,v);var targets=new HashSet<Step>();targets.add(target);
    // Both halves of the same bed can actually be used. Do not treat a headboard backed by
    // shelves as an inaccessible bed if its foot has a valid bedside tile.
    if(id.endsWith("_bed")){
     var head=CraftAudit.at(piece,u,h,v);
     for(var d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){
      var foot=CraftAudit.at(piece,u+d[0],h,v+d[1]);var f=r.level().getBlockState(foot);
      if(f.is(s.getBlock())&&f.getValue(BlockStateProperties.BED_PART).getSerializedName().equals("foot")&&foot.relative(f.getValue(BlockStateProperties.HORIZONTAL_FACING)).equals(head))targets.add(new Step(u+d[0],h*2,v+d[1]));
     }
     if(targets.size()!=2)throw new AssertionError("incomplete or reversed bed "+bp.id+" "+target);
    }
    var reach=visited.stream().filter(x->targets.stream().anyMatch(t->adjacent(x,t))).findFirst();
    if(reach.isEmpty())throw new AssertionError("unreachable: "+bp.id+" rot="+rot+" "+id+" "+target);
    int steps=0;for(var i=reach.get();i!=null;i=parent.get(i))steps++;
    goals.merge(id,1,Integer::sum);
   }
   if(rot==0)System.out.println(bp.id+" street-to-spawn/POI verified: "+goals);
   n++;
  }
  if(n==0)throw new AssertionError("empty sample");System.out.println("RURAL ACCESS CASES "+n);
 }
}
