package dev.terrasettlements;
import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;
/** Same origin/seed and political brief on four distinct artificial terrains.
 * Checks geometry, not claimed native chunk placement; full saved-city tests are separate. */
public final class FortressSurveyAudit {
 static void ok(boolean b){if(!b)throw new AssertionError();}
 static final class T implements SiteTerrain {
  final int recipe;T(int i){recipe=i;}
  public boolean marine(int x,int y,int z){return recipe==3&&column(x,z).wet();}
  public int maxY(){return 319;}
  public Surface column(int x,int z){
   boolean wet=switch(recipe){case 2->x>64;case 3->x>67||z>72;default->false;};
   int y=recipe==1?80+Math.floorDiv(x+z/3,6):72;
   return new Surface(wet?65:y,wet?72:y);
  }
 }
 public static void main(String[] args){
  net.minecraft.SharedConstants.tryDetectVersion();net.minecraft.server.Bootstrap.bootStrap();
  final long seed=137L;var outlines=new HashSet<String>();
  for(int n=0;n<4;n++){
   T map=new T(n);var history=SettlementHistory.inspect(map,0,0,3,0,Palette.VALLEY,seed);
   var used=new HashSet<Long>();var c=new FortressSurvey((u,v)->{used.add((((long)u)<<32)^(v&0xffffffffL));return map.column(u,v);},seed,history);
   var again=new FortressSurvey(map::column,seed,history);ok(c.parts.equals(again.parts));
   ok(c.setting.ordinal()==n&&!c.unavailable(0,0)&&c.unavailable(99,99)&&used.size()<12000);
   long major=Arrays.stream(c.entries).filter(q->q==FortressSurvey.Entry.MARKET).count(),minor=Arrays.stream(c.entries).filter(q->q==FortressSurvey.Entry.LANE).count();
   ok(major==1&&minor>=1&&minor<=2&&c.parts.size()>=28);
   long wetMouths=c.parts.stream().filter(FortressSurvey.Part::publicMouth).filter(p->map.column(p.u(),p.v()).wet()).count();ok(wetMouths==0);
   String fp=c.parts.stream().map(p->p.u()+":"+p.v()).reduce("",(a,b)->a+"/"+b);
   ok(outlines.add(fp));System.out.printf("%s radii=%s entries=%s parts=%d sampledColumns=%d wetMouths=%d shape=%08x%n",c.setting,Arrays.toString(c.radius),Arrays.toString(c.entries),c.parts.size(),used.size(),wetMouths,fp.hashCode());
  }
 }
}
