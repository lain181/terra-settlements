package dev.terrasettlements;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;
/** Controlled level mountain terrace. Classifier sees an actual dry high plateau and surrounding slopes.
 * This is a geometric fixture, NOT a natural generated Minecraft world. */
public final class SelectedArchitectureSurvey {
  static final class Bench implements SiteTerrain {
    public Surface column(int x,int z){int y=125+Math.max(0,Math.abs(z)-77)*2;return new Surface(y,y);}
    public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}
    public AlpineSiting.Profile alpine(){return AlpineSiting.inspect(this,0,0,2,"minecraft:meadow",63);}
  }
  public static void main(String[] args){SharedConstants.tryDetectVersion();Bootstrap.bootStrap();var land=new Bench();if(land.alpine()!=AlpineSiting.Profile.MOUNTAIN)throw new AssertionError("mountain classifier");
    for(int s=0;s<36;s++){var result=testPlanAt(land,0,0,2,s,0,0,Palette.ALPINE);if(result.isEmpty())continue;var r=result.get();for(var p:r.pieces())if(p.blueprint.equals("v19_trek_wooden_manor")){
      var b=BlueprintCatalog.byId(p.blueprint);if(p.role!=HALL||p.w!=29||p.d!=48||p.resident||!b.approved())throw new AssertionError();
      for(var f:b.floor_mask){var g=land.column(p.x+rx(f[0],f[1],p.r),p.z+rz(f[0],f[1],p.r));if(g.wet()||p.y-g.ground()>3||g.ground()-p.y>1)throw new AssertionError("not supported");}
      System.out.printf("MANOR_GEOMETRY_OK seed=%d x=%d y=%d z=%d w=%d d=%d role=%d confirmed dry area=%d%n",s,p.x,p.y,p.z,p.w,p.d,p.role,b.floor_mask.length);return;}}
    System.out.println("MANOR_SEARCH_EMPTY: no feasible vacant authored manor parcel in 36 fully planned fixture towns");}
}
