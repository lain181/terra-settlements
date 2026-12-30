package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.world.level.block.Blocks;
/** Independent from the compiler: verify actual native block states at chunk boundaries and player-width routes.
   Ground is level for this isolated unit fixture. Full generated terrain + screenshot is a separate release gate. */
public class ResidenceGate {
 static final Map<String,int[][]> TARGETS=Map.of(
   "v25_trek_tidewatch",new int[][]{{0,1,7},{0,1,8},{0,5,11},{0,5,8}},
   "v25_rombik_dyers_lodging",new int[][]{{-4,1,3},{-3,1,6},{3,1,10},{5,1,10},{3,6,9}},
   "v25_port_loom_court",new int[][]{{3,1,10},{2,1,12},{-3,1,1},{-4,1,4},{-3,4,1}});
 public static void main(String[] args)throws Exception{
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
  int states=0,cases=0,broken=0,rotLimit=args.length==0?4:1;
  try(var resources=new MultiPackResourceManager(PackType.SERVER_DATA,List.of(ServerPacksSource.createVanillaPackSource().fullResources()))){
    TagLoader.loadTagsForExistingRegistries(resources,new RegistryAccess.ImmutableRegistryAccess(List.of(BuiltInRegistries.BLOCK))).forEach(p->p.apply());
    if(rotLimit==4){for(String id:new TreeSet<>(TARGETS.keySet())){System.setProperty("terra.audit.blueprintPrefix",id);BlueprintRuntimeAudit.main(new String[0]);}System.clearProperty("terra.audit.blueprintPrefix");}
    for(var e:new TreeMap<>(TARGETS).entrySet()){
     var bp=BlueprintCatalog.byId(e.getKey());if(bp==null)throw new AssertionError(e.getKey()+" missing");
     var family=Arrays.stream(Palette.values()).filter(bp::exactFamily).findFirst().orElseThrow();
     for(int r=0;r<rotLimit;r++){
       var piece=SettlementPiece.blueprintBuilding(bp.roles[0],family,15,80,-1,bp.w,bp.d,r,481550,false,new int[0],bp.id);
       var result=CraftAudit.construct(piece,true);
       for(int i=0;i<bp.blocks.length;i+=4){
        var at=CraftAudit.at(piece,bp.blocks[i],bp.blocks[i+1],bp.blocks[i+2]);var expected=bp.state(bp.blocks[i+3],r,family);
        if(!result.level().getBlockState(at).equals(expected)){System.out.println("cell mismatch "+bp.id+" "+at+" expected "+expected+" actual "+result.level().getBlockState(at));broken++;}states++;}
       var surface=new TrekWalkGate.Surface(piece,bp,result,new TrekWalkGate.Def(new int[]{-bp.w/2,1,-1},new int[]{bp.w/2,Math.min(bp.height,16),bp.d}));
       for(int[] target:e.getValue()){
        var start=new TrekWalkGate.P(1,16,-3);int step=surface.go(start,target,.6);System.out.println(bp.id+" R"+r+" walk to "+Arrays.toString(target)+": "+step+" half-steps");if(step<0)broken++;
       }
       cases++;
     }
    }
  }
  System.out.println("Completed native cases="+cases+" compared states="+states+" failed checks="+broken);
  if(broken!=0)throw new AssertionError("Residential gate failed "+broken+" checks");
 }
}
