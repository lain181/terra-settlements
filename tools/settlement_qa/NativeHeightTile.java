package dev.terrasettlements.qa;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.concurrent.*;
import java.util.zip.GZIPOutputStream;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.levelgen.Heightmap;

/** Private QA observer. Absolutely no block writes, chunk forcing or modifications to the generator.
 * Runs in a separate save; the release save and its density must come from the unmodified production JAR. */
public final class NativeHeightTile implements ModInitializer {
  static int property(String key,int fallback){String s=System.getenv(key);return s==null?fallback:Integer.parseInt(s);}
  public void onInitialize(){
    ServerLifecycleEvents.SERVER_STARTED.register(server->{try{sample(server.overworld());}catch(Exception e){throw new IllegalStateException("height tile sampling failed",e);}});
  }
  static void sample(ServerLevel level) throws Exception {
    int cx=property("SETTLEMENT_QA_X",13784),cz=property("SETTLEMENT_QA_Z",21784);
    int radius=property("SETTLEMENT_QA_RADIUS",150),workers=property("SETTLEMENT_QA_WORKERS",3);
    if(radius<1||radius>512||workers<1||workers>16)throw new IllegalArgumentException("invalid tile dimensions or worker count");
    var cs=level.getChunkSource();var generator=cs.getGenerator();var rs=cs.randomState();
    boolean soil=property("SETTLEMENT_QA_BEARING",0)==1;
    int n=radius*2+1;int[][] ground=new int[n][n],top=new int[n][n];boolean[][] bearing=soil?new boolean[n][n]:null;
    var plains=net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.BIOME,net.minecraft.resources.Identifier.fromNamespaceAndPath("terra_settlements","capital_plains"));
    boolean[][] openPlain=soil?new boolean[n][n]:null,marine=soil?new boolean[n][n]:null;
    ExecutorService pool=Executors.newFixedThreadPool(workers);
    try {
      var jobs=new java.util.ArrayList<Callable<Void>>();
      for(int row=0;row<n;row++){final int j=row;jobs.add(()->{int z=cz-radius+j;for(int i=0;i<n;i++){
        int x=cx-radius+i;ground[j][i]=generator.getBaseHeight(x,z,Heightmap.Types.OCEAN_FLOOR_WG,level,rs)-1;
        top[j][i]=generator.getBaseHeight(x,z,Heightmap.Types.WORLD_SURFACE_WG,level,rs)-1;
        if(soil){
          int g=ground[j][i];var col=generator.getBaseColumn(x,z,level,rs);boolean ok=g-2>=level.getMinY();
          for(int y=g;y>=g-2&&ok;y--){var state=col.getBlock(y);ok=state.isSolid()&&state.getFluidState().isEmpty();}bearing[j][i]=ok;
          var biome=level.getUncachedNoiseBiome(x>>2,(g+1)>>2,z>>2);openPlain[j][i]=biome.is(plains);marine[j][i]=biome.is(net.minecraft.tags.BiomeTags.IS_OCEAN);
        }
      }return null;});}
      for(var future:pool.invokeAll(jobs))future.get();
    } finally {pool.shutdownNow();}
    String name="base_"+cx+"_"+cz+".tsv.gz"; Path temp=Path.of(name+".partial");
    try(var out=new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(temp)),StandardCharsets.UTF_8))){
      out.write("x\tz\tground\ttop"+(soil?"\tbearing\topenPlain\tmarine":"")+"\n");for(int j=0;j<n;j++)for(int i=0;i<n;i++)
        out.write((cx-radius+i)+"\t"+(cz-radius+j)+"\t"+ground[j][i]+"\t"+top[j][i]+(soil?"\t"+(bearing[j][i]?1:0)+"\t"+(openPlain[j][i]?1:0)+"\t"+(marine[j][i]?1:0):"")+"\n");
    }
    Files.move(temp,Path.of(name),StandardCopyOption.ATOMIC_MOVE);
    System.out.println("QA_HEIGHT_TILE seed="+level.getSeed()+" radius="+radius+" columns="+(n*n)+" file="+name);
  }
}
