package dev.terrasettlements;
import java.util.*;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.QuartPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.server.level.ServerLevel;
import static dev.terrasettlements.SettlementPlan.*;
/** Targeted natural structure survey. Reads the actual noise map and natural random-spread
 * placements; never invokes /place, a forced structure location, or injected building. */
public final class SelectedArchitectureRuntime implements ModInitializer {
  static void run(ServerLevel w){var src=w.getChunkSource();var gen=src.getGenerator();var random=src.getGeneratorState().randomState();var resolver=gen.getBiomeSource().createUncachedResolver(random);var key=new HashMap<Long,Surface>();
    java.util.function.BiFunction<Integer,Integer,Surface> column=(x,z)->key.computeIfAbsent(((long)x<<32)^(z&0xffffffffL),k->new Surface(gen.getBaseHeight(x,z,Heightmap.Types.OCEAN_FLOOR_WG,w,random)-1,gen.getBaseHeight(x,z,Heightmap.Types.WORLD_SURFACE_WG,w,random)-1));
    var land=new AlpineSiting.Terrain(){public int ground(int x,int z){return column.apply(x,z).ground();}public int top(int x,int z){return column.apply(x,z).top();}};
    String target=System.getProperty("terra.qa.target","v19_trek_wooden_manor");boolean manor=target.equals("v19_trek_wooden_manor");record Site(ChunkPos cp,int quality,long distance,String biome){}var sites=new ArrayList<Site>();int span=Integer.getInteger("terra.qa.regions",12),ox=Integer.getInteger("terra.qa.cx",0),oz=Integer.getInteger("terra.qa.cz",0);
    var positions=new LinkedHashSet<ChunkPos>();for(var set:src.getGeneratorState().possibleStructureSets())if(set.value().placement() instanceof RandomSpreadStructurePlacement spread&&set.value().structures().stream().anyMatch(a->a.structure().value() instanceof SettlementStructure))
      for(int a=-span;a<=span;a++)for(int b=-span;b<=span;b++)positions.add(spread.getPotentialStructureChunk(w.getSeed(),(ox>>4)+a*spread.spacing(),(oz>>4)+b*spread.spacing()));
    int mountains=0;
    for(var cp:positions){int x=cp.getMiddleBlockX(),z=cp.getMiddleBlockZ();var g=column.apply(x,z);if(g.wet()||manor&&g.ground()<gen.getSeaLevel()+32)continue;
      String biome=resolver.getNoiseBiome(QuartPos.fromBlock(x),QuartPos.fromBlock(g.ground()+1),QuartPos.fromBlock(z)).unwrapKey().map(k->k.identifier().toString()).orElse("");
      if(either(biome,"ocean","river","jagged_peaks","lake_"))continue;
      if(manor&&AlpineSiting.inspect(land,x,z,2,biome,gen.getSeaLevel())==AlpineSiting.Profile.NONE)continue;mountains++;
      // Coarse dry rectangular bench ranking before invoking expensive true starts.
      int best=-100000;
      for(int du:new int[]{-52,-32,0,32,52})for(int dv:new int[]{-52,-32,0,32,52}){
        if(Math.hypot(du,dv)<34||Math.hypot(du,dv)>76)continue;
        for(int rot=0;rot<2;rot++){int lo=1000,hi=-1000,wet=0;int width=manor?14:4,depth=manor?23:7,step=manor?7:4;
          for(int u=-width;u<=width;u+=step)for(int v=-depth;v<=depth;v+=step){var t=column.apply(x+du+rx(u,v,rot),z+dv+rz(u,v,rot));if(t.wet())wet++;lo=Math.min(lo,t.ground());hi=Math.max(hi,t.ground());}
          best=Math.max(best,50-8*(hi-lo)-12*wet);}}
      if(best<0&&manor)continue;long dx=x-(long)ox,dz=z-(long)oz;sites.add(new Site(cp,best,dx*dx+dz*dz,biome));}
    sites.sort(Comparator.comparingInt(Site::quality).reversed().thenComparingLong(Site::distance));
    System.out.printf("SELECTED38 SEARCH target=%s eligible=%d prefiltered=%d%n",target,mountains,sites.size());int checked=0,limit=Integer.getInteger("terra.qa.limit",28);
    for(var candidate:sites){if(++checked>limit)break;var cp=candidate.cp;System.out.printf("SELECTED38 checking %d %s %s quality=%d%n",checked,cp,candidate.biome,candidate.quality);
      var chunk=src.getChunk(cp.x(),cp.z(),ChunkStatus.STRUCTURE_STARTS,true);
      for(var st:chunk.getAllStarts().values())if(st.isValid())for(var piece:st.getPieces())if(piece instanceof SettlementPiece p&&p.blueprint.equals(target)){
        var bp=BlueprintCatalog.byId(p.blueprint);int verified=0;
        for(int i=0;i<bp.blocks.length&&verified<3;i+=4){int u=bp.blocks[i],h=bp.blocks[i+1],v=bp.blocks[i+2];var expected=bp.state(bp.blocks[i+3],p.r,p.p);if(h<=0||expected.isAir()||expected.hasBlockEntity()||!expected.getFluidState().isEmpty())continue;var pos=new BlockPos(p.x+rx(u,v,p.r),p.y+h,p.z+rz(u,v,p.r));var actual=w.getBlockState(pos);if(actual.getBlock()!=expected.getBlock())continue;verified++;}
        if(verified<3)throw new AssertionError("physical blocks not found");int houses=(int)st.getPieces().stream().filter(q->q instanceof SettlementPiece b&&b.resident).count();
        System.out.printf("SELECTED38 SUCCESS seed=%d start=%s id=%s role=%d x=%d y=%d z=%d physical=%d houses=%d checks=%d biome=%s%n",w.getSeed(),cp,target,p.role,p.x,p.y,p.z,verified,houses,checked,candidate.biome);return;}
    }
    throw new AssertionError("No permitted exact target within bounded natural candidate search");}
  static boolean either(String m,String... terms){for(String t:terms)if(m.contains(t))return true;return false;}
  public void onInitialize(){ServerLifecycleEvents.SERVER_STARTED.register(server->{try{run(server.overworld());}catch(Throwable t){t.printStackTrace();System.out.println("SELECTED38 FAILURE "+t);}});}
}
