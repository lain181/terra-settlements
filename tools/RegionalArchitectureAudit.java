package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadType;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import dev.terraalpina.terrain.*;
/** Same actual planner with synthetic waterfronts and native Alpina Gen26 coastal search. */
public class RegionalArchitectureAudit {
 static long seed=12345;
 static String describe(SettlementPlan.Result r){
  var all=new TreeMap<String,Integer>();
  for(var p:r.pieces())if(p.blueprint.startsWith("v07_"))all.merge(BlueprintCatalog.byId(p.blueprint).archetype(),1,Integer::sum);
  long homes=r.pieces().stream().filter(p->p.resident).count();
  long docks=r.pieces().stream().filter(p->p.role==SettlementPlan.DOCK).count();
  return "homes="+homes+" docks="+docks+" new="+all;
 }
 record S(int x,int z,double rank,Palette family){}
 public static void main(String[] args){
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  for(Palette family:new Palette[]{Palette.COAST,Palette.HIGHLAND,Palette.ATLANTIC}){
   var site=new SettlementPlan.SiteTerrain(){
    public SettlementPlan.Surface column(int x,int z){
     int h=(int)Math.floor(80+.06*z+Math.sin(x/22.)*2);
     if(z>=39)return new SettlementPlan.Surface(76,82);
     return new SettlementPlan.Surface(h,h);
    }
    public boolean marine(int x,int y,int z){return z>=39;}
    public int maxY(){return 703;}
   };
   for(int tier=1;tier<=3;tier++){
    var result=SettlementPlan.testPlan(site,tier,seed,0,1,family);
    System.out.println("SYNTH "+family+" "+tier+" "+result.map(RegionalArchitectureAudit::describe).orElse("rejected"));
   }
  }
  if(args.length==0)return;
  var placement=new RandomSpreadStructurePlacement(33,12,RandomSpreadType.LINEAR,10387312);
  List<S> candidates=new ArrayList<>();
  for(int j=-55;j<=55;j++)for(int i=-55;i<=55;i++){
   var pos=placement.getPotentialStructureChunk(seed,i*33,j*33);
   var rng=new WorldgenRandom(new LegacyRandomSource(0));rng.setLargeFeatureSeed(seed,pos.x(),pos.z());
   int n=rng.nextInt(100),tier=n>=94?3:n>=73?2:n>=23?1:0;
   if(tier!=1)continue;
   int x=pos.getMiddleBlockX(),z=pos.getMiddleBlockZ();
   double c=BiomeClimate.coastalSeaWeight(seed,x,z);if(c>.8)continue;
   double wet=0, dry=1;
   for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}})for(int r:new int[]{24,44,64,80}){
    var q=BiomeClimate.coastalSeaWeight(seed,x+r*d[0],z+r*d[1]);wet=Math.max(wet,q);dry=Math.min(dry,q);
   }
   if(wet<.15||dry>.72||wet-dry<.02)continue;
   double sc=BiomeClimate.scottishWeight(seed,x,z),vo=BiomeClimate.volcanicHighlandWeight(seed,x,z);
   Palette family=sc>.45?Palette.HIGHLAND:vo>.45?Palette.ATLANTIC:Palette.COAST;
   double rank=wet*2-dry-c*2-Math.hypot(x,z)*.00001+sc*.3;
   candidates.add(new S(x,z,rank,family));
  }
  candidates.sort(Comparator.comparingDouble(S::rank).reversed());
  System.out.println("CANDIDATES "+candidates.size());System.out.println(candidates.stream().limit(10).toList());
  var t=new TerrainGenerator(seed,new WorldgenConfig(WorldgenConfig.Quality.STANDARD,120,26));
  int found=0;
  for(S s:candidates.stream().limit(32).toList()){
   var site=new SettlementPlan.SiteTerrain(){
    public SettlementPlan.Surface column(int x,int z){var r=t.regionAt(x,z);int h=(int)Math.floor(r.heightAt(x,z));return new SettlementPlan.Surface(h,Math.max(h,r.waterAt(x,z)));}
    public boolean marine(int x,int y,int z){return BiomeClimate.oceanWeight(seed,x,z)>.25;}
    public int maxY(){return 703;}
   };
   var g=site.column(s.x,s.z);if(g.wet()||g.ground()>125)continue;
   for(int axis=0;axis<2;axis++){
    int plus=0,minus=0;
    for(int r:new int[]{16,24,36,48})for(int u:new int[]{-18,0,18}){
     if(site.column(s.x+SettlementPlan.rx(u,r,axis),s.z+SettlementPlan.rz(u,r,axis)).wet())plus++;
     if(site.column(s.x+SettlementPlan.rx(u,-r,axis),s.z+SettlementPlan.rz(u,-r,axis)).wet())minus++;
    }
    if(Math.max(plus,minus)<3)continue;
    int side=plus>=minus?1:-1;
    var plan=SettlementPlan.testPlanAt(site,s.x,s.z,1,seed,axis,side,s.family);
    if(plan.isEmpty())continue;
    String desc=describe(plan.get());System.out.println("COAST_SITE "+s+" centerY="+g.ground()+" axis="+axis+" side="+side+" "+desc);System.out.flush();
    if(++found>=3)return;
   }
  }
 }
}
