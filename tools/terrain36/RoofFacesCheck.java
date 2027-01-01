package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;

/** Authentic Minecraft registry: prove slope, facing, waterlogging & stair/solid/slab shape are identical.
 * Only numbered mask entries verified by roof_tones.py can ever enter this code path, on newly named pieces. */
public final class RoofFacesCheck {
    public static void main(String[] args){
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();int n=0,comparisons=0,plans=0;
        var materials=new TreeMap<String,Integer>();
        for(var e:VernacularRoof.Stock.ROOFS.entrySet()){
            var bp=BlueprintCatalog.byId(e.getKey());var mask=e.getValue().faces();if(bp==null||!(bp.id.startsWith("v28_")&&bp.source.equals("Terra Settlements / original street houses 28")||bp.id.startsWith("v37_close_")&&bp.source.equals("Terra Settlements / original court houses 37")||bp.id.startsWith("v38_deep_close_")&&bp.source.equals("Terra Settlements / original deep burgage 38"))||mask.isEmpty())throw new AssertionError(e.getKey());plans++;
            for(int j=mask.nextSetBit(0);j>=0;j=mask.nextSetBit(j+1)){
                int i=j*4;if(i+3>=bp.blocks.length)throw new AssertionError();n++;
                for(int r=0;r<4;r++){
                    BlockState source=bp.state(bp.blocks[i+3],r,Palette.VALLEY);
                    for(var tone:VernacularRoof.IDS){var t=tone.apply(source);if(!source.getValues().toList().equals(t.getValues().toList())||(t.getBlock() instanceof StairBlock)!=(source.getBlock() instanceof StairBlock)||(t.getBlock() instanceof SlabBlock)!=(source.getBlock() instanceof SlabBlock)||t.hasBlockEntity()||!source.getFluidState().equals(t.getFluidState()))throw new AssertionError(e.getKey()+":"+i+" "+source+"→"+t);comparisons++;}
                }
            }
        }
        if(VernacularRoof.saved(-1)!=0||VernacularRoof.saved(371)!=0||VernacularRoof.saved(0)!=0)throw new AssertionError();
        for(int i=0;i<1000;i++)for(var f:List.of("sun","quay","crest","guild","pine","lagoon")){
            if(VernacularRoof.choose(f,i,32,12,"v19_trek_foo")!=0)throw new AssertionError();
            String id="v28_"+f+"_11";int a=VernacularRoof.choose(f,i,32,12,id);if(a!=VernacularRoof.choose(f,i,32,12,id))throw new AssertionError();
            if(f.equals("sun")&&a!=0)throw new AssertionError();if(a==VernacularRoof.Tone.PRISM.ordinal()||a==VernacularRoof.Tone.JUNGLE.ordinal())throw new AssertionError("bright random roof");
            if(VernacularRoof.choose("crest",i,32,12,"v28_crest_04")!=0)throw new AssertionError("approved roof changed");if(a!=0)materials.merge(f+":"+VernacularRoof.IDS[a],1,Integer::sum);
        }
        System.out.printf("ROOF_FACES_NATIVE_OK roofs=%d authoredFaceCells=%d preserveProperties=%d choices=%s%n",plans,n,comparisons,materials);
    }
}
