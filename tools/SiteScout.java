package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadType;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import dev.terraalpina.terrain.*;
/** Optional Alpha11 native candidate scout, no game-world modification. */
public class SiteScout {
 record S(int x,int z,int first,double rank){}
 public static void main(String[] args){
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  long seed=Long.parseLong(args[0]);int desired=Integer.parseInt(args[1]);
  int generation=Integer.parseInt(System.getenv().getOrDefault("TERRA_GENERATION","22"));boolean mountain=Boolean.parseBoolean(System.getenv().getOrDefault("TERRA_MOUNTAIN","false"));
  var p=new RandomSpreadStructurePlacement(33,12,RandomSpreadType.LINEAR,10387312);
  List<S> sites=new ArrayList<>();
  if(args.length>3){for(int i=3;i<args.length;i+=2)sites.add(new S(Integer.parseInt(args[i]),Integer.parseInt(args[i+1]),desired,0));}
  else for(int j=-12;j<=12;j++)for(int i=-12;i<=12;i++){
   var pos=p.getPotentialStructureChunk(seed,i*33,j*33);
   var rng=new WorldgenRandom(new LegacyRandomSource(0));rng.setLargeFeatureSeed(seed,pos.x(),pos.z());
   int n=rng.nextInt(100),first=n>=94?3:n>=73?2:n>=23?1:0;if(first!=desired)continue;
   int x=pos.getMiddleBlockX(),z=pos.getMiddleBlockZ();double wet=BiomeClimate.oceanWeight(seed,x,z);if(wet>.03)continue;
   double rank=BiomeClimate.borealPlainWeight(seed,x,z)*3-BiomeClimate.alpineWeight(seed,x,z)*4-BiomeClimate.volcanicHighlandWeight(seed,x,z)*2-Math.hypot(x,z)*.00008;
   if(mountain){double alpine=BiomeClimate.alpineWeight(seed,x,z);rank=-Math.abs(alpine-.42)*8+BiomeClimate.borealPlainWeight(seed,x,z)*.4-Math.hypot(x,z)*.000025;}
   sites.add(new S(x,z,first,rank));
  }
  sites.sort(Comparator.comparingDouble(S::rank).reversed());
  var t=new TerrainGenerator(seed,new WorldgenConfig(WorldgenConfig.Quality.STANDARD,120,generation));
  for(var s:sites.stream().limit(Integer.parseInt(args[2])).toList()){
   var terrain=new SettlementPlan.SiteTerrain(){
    public SettlementPlan.Surface column(int x,int z){var r=t.regionAt(x,z);int h=(int)Math.floor(r.heightAt(x,z));return new SettlementPlan.Surface(h,Math.max(h,r.waterAt(x,z)));}
    public boolean marine(int x,int y,int z){return BiomeClimate.oceanWeight(seed,x,z)>.25;}
    public int maxY(){return 703;}
   };
   int[] scores={0,0},shore={0,0};var g=terrain.column(s.x,s.z);if(g.wet())continue;
   for(int a=0;a<2;a++){
    int plus=0,minus=0;
    for(int d:new int[]{16,24,36,48})for(int u:new int[]{-18,0,18}){
     if(terrain.column(s.x+SettlementPlan.rx(u,d,a),s.z+SettlementPlan.rz(u,d,a)).wet())plus++;
     if(terrain.column(s.x+SettlementPlan.rx(u,-d,a),s.z+SettlementPlan.rz(u,-d,a)).wet())minus++;
    }
    shore[a]=Math.max(plus,minus)<3?0:plus>=minus?1:-1;
    for(int sign:new int[]{-1,1}){int last=g.ground();for(int d=5;d<=55;d+=5){var v=terrain.column(s.x+SettlementPlan.rx(d*sign,0,a),s.z+SettlementPlan.rz(d*sign,0,a));scores[a]+=v.wet()?22:Math.min(18,Math.abs(v.ground()-last)*2);last=v.ground();}}
    if(shore[a]!=0)scores[a]-=18;
   }
   long localSeed=seed^(((long)s.x<<32)^(s.z&0xffffffffL))^0x432510a04dc4bfa5L;
   localSeed^=localSeed>>>30;localSeed*=0xbf58476d1ce4e5b9L;localSeed^=localSeed>>>27;localSeed*=0x94d049bb133111ebL;localSeed^=localSeed>>>31;
   int axis=Math.abs(scores[0]-scores[1])<=5?((int)localSeed&1):scores[0]<=scores[1]?0:1;
   var found=SettlementPlan.testPlanAt(terrain,s.x,s.z,desired,seed,axis,shore[axis],Palette.TAIGA);
   if(found.isEmpty())found=SettlementPlan.testPlanAt(terrain,s.x,s.z,desired,seed,1-axis,shore[1-axis],Palette.TAIGA);
   if(found.isPresent()&&System.getenv("TERRA_MAP_DIR")!=null)try{
    var out=java.nio.file.Path.of(System.getenv("TERRA_MAP_DIR"));java.nio.file.Files.createDirectories(out);
    var m=MorphologyAudit.metrics(found.get(),terrain,desired,-1,seed);
    java.nio.file.Files.writeString(out.resolve("native-t"+desired+"-"+s.x+"-"+s.z+".json"),new com.google.gson.Gson().toJson(m));
    System.out.println("RINGS "+Arrays.toString((double[])m.get("ringCoverage"))+" rowAlignment "+m.get("alignedFraction"));
   }catch(java.io.IOException e){throw new RuntimeException(e);}
   var ys=found.map(q->q.pieces().stream().filter(v->v.resident).mapToInt(v->v.y).summaryStatistics()).orElse(new IntSummaryStatistics());
   System.out.println("EXACT height/mixed start "+s+" base="+g+" buildings="+found.map(q->q.pieces().stream().filter(v->v.role!=SettlementPlan.ROAD&&v.role!=TerrainWorks.FIELDS&&v.role!=SettlementPlan.COURTYARD).count()).orElse(0L)+" homes="+found.map(q->q.pieces().stream().filter(v->v.resident).count()).orElse(0L)+" fields="+found.map(q->q.pieces().stream().filter(v->v.role==TerrainWorks.FIELDS).mapToInt(v->v.cells.length/4).sum()).orElse(0)+" homeY="+ys+" blueprints="+found.map(q->q.pieces().stream().filter(v->!v.blueprint.isEmpty()).count()).orElse(0L)+" originals="+found.map(q->q.pieces().stream().filter(v->!v.blueprint.isEmpty()&&BlueprintCatalog.byId(v.blueprint).original()).count()).orElse(0L)+" designs="+found.map(q->q.pieces().stream().filter(v->!v.blueprint.isEmpty()).map(v->v.blueprint).distinct().count()).orElse(0L)+" docks="+found.map(q->q.pieces().stream().filter(v->v.role==SettlementPlan.DOCK).count()).orElse(0L));System.out.flush();
  }
 }
}
