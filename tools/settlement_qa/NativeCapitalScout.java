package dev.terrasettlements.qa;
import java.nio.file.*; import java.util.*; import java.io.*;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.server.level.ServerLevel; import net.minecraft.core.QuartPos;import net.minecraft.world.level.levelgen.*;
import net.minecraft.world.level.levelgen.structure.placement.*;
/** QA observer. Reads native base terrain; never changes generator, weight, seed or blocks. Positives are ONLY hints until confirmed in a fresh FULL saved region without this observer. */
public final class NativeCapitalScout implements ModInitializer {
 record Pair(int u,int v){} static final List<Pair> QUICK=List.of(new Pair(0,0),new Pair(40,40),new Pair(-40,-40),new Pair(-40,40),new Pair(40,-40),new Pair(-128,-128),new Pair(128,128),new Pair(-128,128),new Pair(128,-128),new Pair(0,48),new Pair(48,0),new Pair(-48,0),new Pair(0,-48),new Pair(0,128),new Pair(-128,0),new Pair(128,0),new Pair(0,-128));
 static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);} static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
 public void onInitialize(){ServerLifecycleEvents.SERVER_STARTED.register(s->{var t=new Thread(()->{try{scan(s.overworld());}catch(Throwable e){e.printStackTrace();}},"qa-observer");t.setDaemon(true);t.start();});}
 static void scan(ServerLevel l)throws Exception{
  var cs=l.getChunkSource();var gen=cs.getGenerator();var rs=cs.randomState();long seed=l.getSeed();int sea=gen.getSeaLevel(),rad=Integer.getInteger("qa.rad",1600),limit=Integer.getInteger("qa.limit",6),cnt=0,grid=0,score=0, plausible=0,positive=0;var p=new RandomSpreadStructurePlacement(33,12,RandomSpreadType.LINEAR,10387312);
  var rng=new WorldgenRandom(new LegacyRandomSource(0));long tick=System.nanoTime();try(PrintWriter out=new PrintWriter(new FileWriter("native-scout.tsv"),true)){
   out.println("sample\tx\tz\tground\tbiome\tworldseed\tsampled-grid-ring"); outer:for(int r=Integer.getInteger("qa.start",0);r<=rad;r++)for(int side=0;side<(r==0?1:4);side++)for(int k=-r;k<(r==0?1:r);k++){
    int i=switch(side){case 0->k;case 1->r;case 2->-k;default->-r;},j=switch(side){case 0->-r;case 1->k;case 2->r;default->-k;};grid++;var pos=p.getPotentialStructureChunk(seed,i*33,j*33);if(Math.floorMod(pos.x(),33)<2||Math.floorMod(pos.x(),33)>18||Math.floorMod(pos.z(),33)<2||Math.floorMod(pos.z(),33)>18)continue;
    rng.setLargeFeatureSeed(seed,pos.x(),pos.z());if(rng.nextInt(100)<89)continue;int x=pos.getMiddleBlockX(),z=pos.getMiddleBlockZ();long ds=mix(seed^key(x,z)^0x432510a04dc4bfa5L);if(Math.floorMod(mix(ds^0x7a51d36bL),8)!=0)continue;cnt++;
    if(cnt%2000==0){System.out.println("QA_SCOUT_PROGRESS grid="+grid+" eligible="+cnt+" score="+score+" quick="+plausible+" hits="+positive+" elapsed="+(System.nanoTime()-tick)/1e9);}
    // Avoid work on biomes with a non-VALLEY palette. This additional sampling at sea level can miss suitable areas (not a proof of absence).
    String rough=l.getUncachedNoiseBiome(x>>2,sea>>2,z>>2).unwrapKey().map(ky->ky.identifier().toString()).orElse("");if(!possible(rough))continue;
    int center=gen.getBaseHeight(x,z,Heightmap.Types.OCEAN_FLOOR_WG,l,rs)-1;if(center<sea-1||center>=155)continue;
    String bio=l.getUncachedNoiseBiome(x>>2,(center+1)>>2,z>>2).unwrapKey().map(ky->ky.identifier().toString()).orElse("");if(!possible(bio))continue;score++;
    int[] seen=new int[1089];Arrays.fill(seen,Integer.MIN_VALUE);int lo=center,hi=center;boolean ok=true;
    for(Pair q:QUICK){int u=q.u,v=q.v,y=gen.getBaseHeight(x+u,z+v,Heightmap.Types.OCEAN_FLOOR_WG,l,rs)-1; seen[(v+128)/8*33+(u+128)/8]=y;
      if(y<sea-1 || Math.max(Math.abs(u),Math.abs(v))<=48&&Math.abs(center-y)>3 || (hi=Math.max(hi,y))-(lo=Math.min(lo,y))>10){ok=false;break;}}
    if(!ok)continue;plausible++;for(int v=-128;v<=128&&ok;v+=8)for(int u=-128;u<=128;u+=8){int idx=(v+128)/8*33+(u+128)/8,y=seen[idx]; if(y==Integer.MIN_VALUE)y=seen[idx]=gen.getBaseHeight(x+u,z+v,Heightmap.Types.OCEAN_FLOOR_WG,l,rs)-1;
       if(y<sea-1 || Math.max(Math.abs(u),Math.abs(v))<=48&&Math.abs(center-y)>3 || (hi=Math.max(hi,y))-(lo=Math.min(lo,y))>10 || u> -128&&Math.abs(seen[idx-1]-y)>3 || v> -128&&Math.abs(seen[idx-33]-y)>3 || gen.getBaseHeight(x+u,z+v,Heightmap.Types.WORLD_SURFACE_WG,l,rs)-1>y){ok=false;break;}}
    if(ok){positive++;out.printf("%d\t%d\t%d\t%d\t%s\t%d\t%d%n",cnt,x,z,center,bio,seed,r);System.out.printf("QA_SCOUT_HIT %d %d %d %s %d%n",x,center,z,bio,cnt);if(positive>=limit)break outer;}
   }System.out.printf("QA_SCOUT_DONE %d %d %d %d %d%n",grid,cnt,score,plausible,positive);
  }
 }static boolean possible(String id){return id.equals("minecraft:plains")||id.equals("minecraft:sunflower_plains")||id.equals("minecraft:forest")||id.equals("minecraft:flower_forest");}
}
