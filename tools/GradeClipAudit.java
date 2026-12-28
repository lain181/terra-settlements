package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.block.Blocks;
/** Native block states with a detached chunk-bounded region. Check graded pieces,
 * rather than only ungraded authored geometry, never read another chunk. */
public class GradeClipAudit {
 public static void main(String[] args) {
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
  int count=0;
  for(var bp:BlueprintCatalog.all()) {
   if(!bp.id.startsWith("v07_") || BuildingUse.streetFixture(bp.roles[0]) || bp.role(SettlementPlan.DOCK))continue;
   Palette f=Arrays.stream(Palette.values()).filter(p->bp.familyPenalty(p)==0).findFirst().orElse(Palette.VALLEY);
   var g=new ArrayList<Integer>();
   for(int[] cell:bp.floor_mask){g.add(cell[0]);g.add(cell[1]);g.add(0);g.add(1);}
   for(int r=0;r<4;r++){
    var p=SettlementPiece.blueprintBuilding(bp.roles[0],f,15,80,-1,bp.w,bp.d,r,33L,false,g.stream().mapToInt(Integer::intValue).toArray(),bp.id);
    var chunked=CraftAudit.construct(p,true);var full=CraftAudit.construct(p,false);
    if(!chunked.blocks().equals(full.blocks()))throw new AssertionError("Graded chunk clipping "+bp.id+" rotation="+r);
    count++;
   }
  }
  System.out.printf("GRADED_CLIP %d cases, zero cross-chunk reads and differences%n",count);
 }
}
