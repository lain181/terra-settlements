package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;
public final class FlatPolishAudit{
 public static void main(String[] args){
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  var terrain=new SiteTerrain(){
    public Surface column(int x,int z){return new Surface(-61,-61);}
    public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}
  };
  for(int axis:new int[]{0,1}) {var r=testPlanAt(terrain,-3032,2200,3,12345,axis,0,Palette.VALLEY);
    if(r.isEmpty()){System.out.println("flat rejected");continue;}
    var homes=r.get().pieces().stream().filter(p->p.resident).count();var marks=r.get().pieces().stream().map(p->p.blueprint).filter(id->id.startsWith("v07_24_")).toList();
    System.out.println("Flat axis="+axis+" form="+r.get().form()+" homes="+homes+" monuments="+marks);
  }
 }
}
