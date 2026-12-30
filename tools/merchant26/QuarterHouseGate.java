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
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.block.Blocks;

/** Native clipped SettlementPiece replay, then an ordinary player from the lane to every functional space.
 * Measures actual Minecraft collision shapes for a 0.6 x 1.8 player, including stairs and open wooden doors.
 * The substrate is flat. Joining and naturally generated terrain are separate planner/region gates. */
public class QuarterHouseGate {
    record Use(String trade,int[][] points){}
    static final Map<String,Use> TARGETS=Map.of(
       "v26_cloth_factors_house",new Use("WEAVER",new int[][]{{0,1,0},{-1,1,3},{0,1,9},{-1,1,13},{1,6,7},{-1,6,6}}),
       "v26_bakers_passage",new Use("BAKER",new int[][]{{0,1,0},{-3,1,2},{2,1,0},{3,1,0},{2,1,6},{3,1,7},{-2,1,10},{1,5,4},{2,5,3}}),
       "v26_chartmakers_gable",new Use("MAPMAKER",new int[][]{{0,1,0},{-1,1,2},{0,1,9},{1,1,11},{1,6,7},{-1,6,6}}),
       "v26_printers_court",new Use("PRINTER",new int[][]{{0,1,0},{2,1,3},{0,1,7},{0,1,10},{2,1,11},{-2,1,12},{-3,5,6},{1,5,3},{2,5,3}}));
    public static void main(String[] args)throws Exception {
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
        int cases=0,voxels=0,routes=0,issues=0;boolean quick=args.length!=0;
        try(var resources=new MultiPackResourceManager(PackType.SERVER_DATA,List.of(ServerPacksSource.createVanillaPackSource().fullResources()))){
            TagLoader.loadTagsForExistingRegistries(resources,new RegistryAccess.ImmutableRegistryAccess(List.of(BuiltInRegistries.BLOCK))).forEach(p->p.apply());
            if(!Blocks.GRANITE.defaultBlockState().is(BlockTags.BASE_STONE_OVERWORLD)
                ||!Blocks.ANDESITE.defaultBlockState().is(BlockTags.STONE_ORE_REPLACEABLES))
                throw new AssertionError("Native feature-host tag fixture was not loaded");
            System.setProperty("terra.audit.blueprintPrefix","v26_");
            BlueprintRuntimeAudit.main(new String[0]);System.clearProperty("terra.audit.blueprintPrefix");
            for(var e:new TreeMap<>(TARGETS).entrySet()) for(int west=0;west<=(MerchantFrontages.supportsUpper(e.getKey())?2:1);west++)
            for(int east=0;east<=(MerchantFrontages.supportsUpper(e.getKey())?2:1);east++) for(boolean mirrored:new boolean[]{false,true}){
                String original=e.getKey()+(mirrored?"_mirrored":"");
                String id=MerchantFrontages.end(original,west,east);
                if(!MerchantFrontages.base(id).equals(e.getKey()))throw new AssertionError(id);var bp=BlueprintCatalog.byId(id);
                if(bp==null || bp.beds!=1 || BlueprintCatalog.choices().contains(bp))throw new AssertionError("Wrong offer or beds: "+id);
                var base=BlueprintCatalog.byId(original);
                if(bp.w!=base.w||bp.d!=base.d||bp.height!=base.height||!bp.floor.equals(base.floor)
                    ||!Arrays.equals(bp.spawn,base.spawn))
                    throw new AssertionError("Flank changed siting contract: "+id);
                // Upper-only window treatment must NOT open or erode the lower wall.
                if(west==MerchantFrontages.UPPER || east==MerchantFrontages.UPPER){
                    int side=bp.w/2;
                    var safe=CraftAudit.construct(SettlementPiece.blueprintBuilding(base.roles[0],Palette.VALLEY,
                        15,80,-1,base.w,base.d,0,9,false,new int[0],original),true);
                    var chosenPiece=SettlementPiece.blueprintBuilding(bp.roles[0],Palette.VALLEY,
                        15,80,-1,bp.w,bp.d,0,9,false,new int[0],id);
                    var chosen=CraftAudit.construct(chosenPiece,true);
                    for(int u:new int[]{-side,side}) if((u<0?west:east)==MerchantFrontages.UPPER){
                        int panes=0;
                        for(int v=0;v<bp.d;v++)for(int h=0;h<bp.height;h++){
                            var pos=CraftAudit.at(chosenPiece,u,h,v);
                            var a=safe.level().getBlockState(pos);var b=chosen.level().getBlockState(pos);
                            if(h<=4&&!a.equals(b))throw new AssertionError("Raised side changed lower wall: "+id+" at "+u+","+h+","+v);
                            if(h>4&&b.is(Blocks.GLASS_PANE)&&!a.equals(b))panes++;
                        }
                        if(panes!=4)throw new AssertionError("Raised side must add exactly four upper panes: "+id+" "+panes);
                    }
                }
                // Structure pieces execute before some placed world features. A
                // raw ore host can pass every detached placement fixture yet
                // turn into gravel or copper ore in the generated save.
                // Clay plaster and crafted roof masonry remain intentionally unchanged;
                // underground sculk and root feature interactions are not tested here.
                for (int i=0;i<bp.palette.length;i++) {
                    var s=bp.state(i,0,Palette.VALLEY);
                    if(s.is(BlockTags.BASE_STONE_OVERWORLD)||s.is(BlockTags.STONE_ORE_REPLACEABLES)
                        ||s.is(BlockTags.DEEPSLATE_ORE_REPLACEABLES)||s.is(BlockTags.HEIGHT_SPECIFIC_ORE_REPLACEABLES)
                        ||s.is(BlockTags.DIRT)||s.is(BlockTags.SAND)||s.is(BlockTags.MOSS_REPLACEABLE))
                        throw new AssertionError("Natural feature replacement host in authored "+id+": "+s);
                }
                var room=InteriorLife.inspect(bp);
                if(!room.trade().name().equals(e.getValue().trade)||room.containers().isEmpty())throw new AssertionError("workplace/stock "+id+" "+room);
                var table="/data/terra_settlements/loot_table/chests/"+room.trade().table()+".json";
                if(QuarterHouseGate.class.getResource(table)==null)throw new AssertionError("missing loot table "+table);
                for(int r=0;r<(quick?1:4);r++){
                    var piece=SettlementPiece.blueprintBuilding(bp.roles[0],Palette.VALLEY,15,80,-1,bp.w,bp.d,r,481550,false,new int[0],id);
                    var world=CraftAudit.construct(piece,true);
                    for(int i=0;i<bp.blocks.length;i+=4){
                        var at=CraftAudit.at(piece,bp.blocks[i],bp.blocks[i+1],bp.blocks[i+2]);var expected=bp.state(bp.blocks[i+3],r,Palette.VALLEY);
                        if(!world.level().getBlockState(at).equals(expected))throw new AssertionError("cell mismatch "+id+" "+at+" expected "+expected);voxels++;
                    }
                    var surface=new TrekWalkGate.Surface(piece,bp,world,new TrekWalkGate.Def(new int[]{-bp.w/2,1,-1},new int[]{bp.w/2,12,bp.d}));
                    for(int[] point:e.getValue().points){
                        int[] target={point[0]*(mirrored?-1:1),point[1],point[2]};
                        int steps=surface.go(new TrekWalkGate.P(1,16,-3),target,.6);routes++;
                        if(steps<0){System.out.println("UNREACHABLE "+id+" rot "+r+" "+Arrays.toString(target));issues++;}
                    }
                    // For a private flat behind a public passage, the route after the
                    // real upper door into the bedroom is an additional separate check.
                    if(e.getKey().equals(MerchantFrontages.PRINTER)||e.getKey().equals(MerchantFrontages.BAKER)){
                        boolean print=e.getKey().equals(MerchantFrontages.PRINTER);
                        int u=mirrored?-1:1, z=print?3:4;
                        if(!(world.level().getBlockState(CraftAudit.at(piece,u,5,z)).getBlock() instanceof net.minecraft.world.level.block.DoorBlock))
                            throw new AssertionError("lost internal door "+id);
                        int step=surface.go(new TrekWalkGate.P(2*u+1,80,2*z+1),new int[]{2*u,5,3},.6);
                        routes++;if(step<0){System.out.println("BED BEHIND DOOR "+id+" rot "+r);issues++;}
                    }cases++;
                }
            }
        }
        System.out.printf("Quarter: %d native chunk-clipped placements, %d expected occupied states, %d walking targets, %d route issues.%n",cases,voxels,routes,issues);
        if(issues>0)throw new AssertionError("Rejected: native collision gate");
    }
}
