package dev.terrasettlements;
import java.lang.reflect.*;import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;
public final class ManorParcelCheck {
 public static void main(String[] args) throws Exception {SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
   var land=new SelectedArchitectureSurvey.Bench();
   Class<?> planner=Class.forName("dev.terrasettlements.SettlementPlan$Planner"), heights=Class.forName("dev.terrasettlements.SettlementPlan$NativeHeights");
   Constructor<?> ctor=planner.getDeclaredConstructors()[0], hc=heights.getDeclaredConstructor(int.class,int.class); ctor.setAccessible(true);hc.setAccessible(true);
   Method cell=planner.getDeclaredMethod("roadCell",int.class,int.class,int.class,int.class,int.class);cell.setAccessible(true);
   Method lot=planner.getDeclaredMethod("placeLot",Node.class,boolean.class,int.class,int.class,Lot.class,boolean.class);lot.setAccessible(true);
   Field pieces=planner.getDeclaredField("buildings");pieces.setAccessible(true);
   var blueprint=BlueprintCatalog.byId("v19_trek_wooden_manor");
   for(int a:new int[]{0,1,2,3})for(int z=-65;z<=-40;z+=5)for(int seed=1;seed<8;seed++){
    Object p=ctor.newInstance(land,0,0,2,a,hc.newInstance(0,0),Palette.ALPINE,(long)seed,0,false);
    boolean ok=true; for(int u=-21;u<=21;u++)ok&=(boolean)cell.invoke(p,u,z,125,1,2);
    for(int v=z;v<=0;v++)ok&=(boolean)cell.invoke(p,-21,v,125,1,2);
    if(!ok)continue;
    if((boolean)lot.invoke(p,new Node(0,z,125),true,1,0,new Lot(HALL,blueprint.w,blueprint.d,blueprint.w+5,false,blueprint.id),true)){
     var h=(SettlementPiece)((List<?>)pieces.get(p)).getLast();for(var f:blueprint.floor_mask){var g=land.column(h.x+rx(f[0],f[1],h.r),h.z+rz(f[0],f[1],h.r));if(g.wet()||h.y-g.ground()>3||g.ground()-h.y>1)throw new AssertionError("not supported");}
     System.out.printf("MANOR_DRY_PARCEL_OK %s at (%d,%d,%d) w=%d d=%d floor=%d road=true\n",h.blueprint,h.x,h.y,h.z,h.w,h.d,blueprint.floor_mask.length);return;
    }
   } throw new AssertionError("No positive isolated parcel fixture");
 }
}
