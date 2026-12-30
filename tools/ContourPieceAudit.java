package dev.terrasettlements;

import java.util.ArrayList;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

/**
 * Stamps the actual criticised forge using native 26.3 block states and the real
 * postProcess writer. Detached deterministic WorldGenLevel: not a running server.
 * Both old-format NBT and new-format NBT run, with each piece crossing chunk seams.
 */
public final class ContourPieceAudit {
    static void need(boolean b,String why){if(!b)throw new AssertionError(why);}
    public static void main(String[] args) {
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
        var bp=BlueprintCatalog.byId("v17_rural_village_forge");
        int oldBirch=0,newBirch=0,total=0;
        for(int r=0;r<4;r++){
            var grate=new ArrayList<Integer>();
            var sample=new ArrayList<int[]>();
            for(int v=0;v<=bp.d+1;v++)for(int u=-bp.w/2-2;u<=bp.w/2+2;u++){
                if(bp.distanceToFloor(u,v)!=1||bp.columns.containsKey(BlueprintCatalog.key(u,v)))continue;
                grate.add(u);grate.add(v);grate.add(-3);grate.add(1);sample.add(new int[]{u,v});
            }
            need(sample.size()>=4,"no exposed forge skirt");
            var p=SettlementPiece.blueprintBuilding(bp.roles[0],Palette.BIRCH,15,80,-1,bp.w,bp.d,r,33L,false,grate.stream().mapToInt(Integer::intValue).toArray(),bp.id);
            var n=new CompoundTag();n.store("BB",BoundingBox.CODEC,p.getBoundingBox());p.addAdditionalSaveData(null,n);
            var after=new SettlementPiece(null,n);
            need(after.contour,"lost new saved grading version");
            n.remove("Contour");var before=new SettlementPiece(null,n);need(!before.contour,"mutated old grading version");
            var old=CraftAudit.construct(before,true);var newer=CraftAudit.construct(after,true);
            var wholeOld=CraftAudit.construct(before,false);var wholeNew=CraftAudit.construct(after,false);
            need(old.blocks().equals(wholeOld.blocks()),"legacy seam at "+r);
            need(newer.blocks().equals(wholeNew.blocks()),"new seam at "+r);
            for(var pt:sample){
                var cap=CraftAudit.at(p,pt[0],0,pt[1]);
                if(old.blocks().getOrDefault(cap,CraftAudit.AIR).is(Blocks.BIRCH_PLANKS))oldBirch++;
                if(newer.blocks().getOrDefault(cap,CraftAudit.AIR).is(Blocks.BIRCH_PLANKS))newBirch++;
                var low=CraftAudit.at(p,pt[0],-2,pt[1]);
                need(newer.blocks().getOrDefault(low,CraftAudit.AIR).is(Blocks.ANDESITE),"expected local low stone tread "+low);
                total++;
            }
        }
        need(oldBirch==total&&newBirch==0,"legacy vs new exposed birch counts");
        System.out.printf("Forge apron: %d exposed birch caps before, %d after, %d supported andesite treads; 4 rotations × old/new NBT × chunked/whole matched.%n",oldBirch,newBirch,total);
    }
}
