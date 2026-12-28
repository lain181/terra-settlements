package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.block.Blocks;
/** Complete native vanilla block tags before asking fern/cake/torch/bed survival;
 * the old lightweight bootstrap fixture alone omits official pack tag membership. */
public class TrekNativeGate {
 public static void main(String[] args)throws Exception{
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  try(var resources=new MultiPackResourceManager(PackType.SERVER_DATA,List.of(ServerPacksSource.createVanillaPackSource().fullResources()))){
   var existing=new RegistryAccess.ImmutableRegistryAccess(List.of(BuiltInRegistries.BLOCK));
   var pending=TagLoader.loadTagsForExistingRegistries(resources,existing);
   pending.forEach(p->p.apply());
   if(!Blocks.GRASS_BLOCK.defaultBlockState().is(BlockTags.SUPPORTS_VEGETATION))throw new AssertionError("Vanilla block tags missing");
   System.out.println("Actual vanilla grass_block support positive; "+pending.stream().mapToInt(p->p.size()).sum()+" official block tags loaded.");
   System.setProperty("terra.audit.blueprintPrefix","v19_trek_");
   BlueprintRuntimeAudit.main(new String[0]);
   // In addition to ordinary native support tests, check every manifest voxel is actually
   // written, including garden/snow, for each orientation of the production piece.
   int ids=0,cases=0,writes=0;
   for(var bp:BlueprintCatalog.all())if(bp.id.startsWith("v19_trek_")){
    var family=Arrays.stream(Palette.values()).filter(o->bp.exactFamily(o)).findFirst().orElseThrow();
    for(int r=0;r<4;r++){
     var p=SettlementPiece.blueprintBuilding(bp.roles[0],family,15,80,-1,bp.w,bp.d,r,84332,false,new int[0],bp.id);
     var result=CraftAudit.construct(p,true);
     for(int i=0;i<bp.blocks.length;i+=4){
      var pos=CraftAudit.at(p,bp.blocks[i],bp.blocks[i+1],bp.blocks[i+2]);var expected=bp.state(bp.blocks[i+3],r,family);
      if(!result.level().getBlockState(pos).equals(expected))throw new AssertionError("Wrong saved state in "+bp.id+" at "+pos);
      writes++;
     }
     cases++;
    }ids++;
   }
   if(ids!=6||cases!=24||writes!=88656)throw new AssertionError("Wrong coverage "+ids+" "+cases+" "+writes);
   System.out.println("Exact native source-derived model states: "+writes+" placed checks; 6 actual buildings x 4 rotations.");
  }
 }
}
