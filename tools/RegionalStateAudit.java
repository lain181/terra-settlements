package dev.terrasettlements;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
/** Ensure every eligible regional material replacement supports its exact block states. */
public class RegionalStateAudit {
 public static void main(String[] args) {
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  int combinations=0,states=0;
  for(var bp:BlueprintCatalog.all())for(var family:Palette.values()){
   if(bp.familyPenalty(family)>=1000)continue;
   for(int i=0;i<bp.palette.length;i++)for(int r=0;r<4;r++){bp.state(i,r,family);states++;}
   combinations++;
  }
  System.out.printf("REGIONAL_STATES %d combinations %d exact rotated states PASS%n",combinations,states);
 }
}
