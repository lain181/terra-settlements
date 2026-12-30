package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;

/** Native 26.3 catalogue and block-state replay. Separate from saved-world
 * collision navigation; it does not claim that a villager has taken a job. */
public class InteriorLifeAudit {
    static void req(boolean b,String msg){if(!b)throw new AssertionError(msg);}
    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        var counts=new EnumMap<InteriorLife.Trade,Integer>(InteriorLife.Trade.class);
        int blueprints=0,beds=0,containers=0,stocks=0,empty=0;long start=System.nanoTime();
        for(var bp:BlueprintCatalog.all())if(bp.generates()){
            var q=InteriorLife.inspect(bp);
            req(q.bedHeads()==bp.beds,"bed count changed "+bp.id);
            blueprints++;beds+=bp.beds;containers+=q.containers().size();
            counts.merge(q.trade(),1,Integer::sum);
            for(long s:new long[]{654,12345,88599380,90693293,708788}){
                var stock=InteriorLife.choose(bp,s,bp.beds>0);
                req(stock.equals(InteriorLife.choose(bp,s,bp.beds>0)),"non-deterministic "+bp.id);
                if(stock.isPresent()){
                    stocks++;var chosen=stock.get();
                    req(q.containers().stream().anyMatch(a->a.pos().equals(chosen.position())),"unknown chosen block");
                    req(chosen.trade()!=InteriorLife.Trade.NONE,"decorative loot "+bp.id);
                    String loot="/data/terra_settlements/loot_table/chests/"+chosen.trade().table()+".json";
                    req(InteriorLifeAudit.class.getResource(loot)!=null,"missing "+loot);
                }else empty++;
            }
        }
        req(counts.size()>=12,"functional families collapsed "+counts);
        // Verify retained assets didn't gain geometry. Fresh piece and
        // old-save deserialization of exactly its tag without LifeVersion must
        // give byte-for-byte identical geometry in a clipped native replay.
        TerraSettlements.PIECE=SettlementPiece::new;CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
        String id="v22_guild_04";var bp=BlueprintCatalog.byId(id);
        var piece=SettlementPiece.blueprintBuilding(bp.roles[0],Palette.VALLEY,15,80,-1,bp.w,bp.d,0,654,false,new int[0],id);
        var tag=new net.minecraft.nbt.CompoundTag();
        piece.addAdditionalSaveData(null,tag);
        req(tag.getIntOr("LifeVersion",0)==1,"missing new start marker");
        // Constructor requires native BB in a normal structure start. Generate
        // the complete legacy tag exactly as it would have been saved earlier.
        tag.putIntArray("BB",new int[]{piece.getBoundingBox().minX(),piece.getBoundingBox().minY(),piece.getBoundingBox().minZ(),piece.getBoundingBox().maxX(),piece.getBoundingBox().maxY(),piece.getBoundingBox().maxZ()});
        tag.putInt("O",-1);tag.putInt("GD",0);tag.remove("LifeVersion");
        var old=new SettlementPiece(null,tag);req(old.lifeVersion==0,"legacy version defaults changed");
        var a=CraftAudit.construct(piece,true);var b=CraftAudit.construct(old,true);
        req(a.blocks().equals(b.blocks()),"legacy blueprint geometry changed");
        req(a.entities().keySet().equals(b.entities().keySet()),"legacy placed furniture differs");
        var dyer=BlueprintCatalog.byId(HeritageResidences.DYER);
        req(InteriorLife.newStockVersion(dyer.id,BuildingUse.WEAVER)==2,"new commissioned dyer");
        req(InteriorLife.newStockVersion(dyer.id,BuildingUse.TOWNHOUSE)==1,"uncommissioned residence");
        req(InteriorLife.newStockVersion(id,bp.roles[0])==1,"unrelated original");
        for(long s=0;s<64;s++){
            var usual=InteriorLife.choose(dyer,s,true);
            req(InteriorLife.forPiece(1,dyer,s,true,BuildingUse.WEAVER).equals(usual),"v1 changed");
            req(InteriorLife.forPiece(0,dyer,s,true,BuildingUse.WEAVER).isEmpty(),"v0 handled by generic path");
            req(InteriorLife.forPiece(2,dyer,s,false,BuildingUse.WEAVER).isEmpty(),"unoccupied inventory");
            req(InteriorLife.forPiece(2,dyer,s,true,BuildingUse.TOWNHOUSE).isEmpty(),"wrong commissioning role");
            var made=InteriorLife.forPiece(2,dyer,s,true,BuildingUse.WEAVER).orElseThrow();
            req(made.trade()==InteriorLife.Trade.WEAVER && made.position().h()==1 && made.position().v()==12,
                "commission uses original reachable dye cupboard");
        }
        System.out.printf("Native catalogue: %d blueprints, %d bed heads, %d usable ground storage addresses, %d stocked seed/asset pairs, %d unstocked, trade distribution %s, old NBT geometry identical, ms=%d%n",blueprints,beds,containers,stocks,empty,counts,(System.nanoTime()-start)/1000000);
    }
}
