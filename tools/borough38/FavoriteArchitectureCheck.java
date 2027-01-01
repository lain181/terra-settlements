package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

/** Catalogue contract with actual Minecraft registry: no old model removed,
 * no profession or terrain requirement changed by preferences/material-only derivatives. */
public final class FavoriteArchitectureCheck {
    static void same(String id,String derivative){var a=BlueprintCatalog.byId(id);var b=BlueprintCatalog.byId(derivative);
        if(a==null||b==null||!Arrays.equals(a.roles,b.roles)||!Arrays.equals(a.contexts,b.contexts)||!Arrays.equals(a.families,b.families)||
           !Arrays.equals(a.blocks,b.blocks)||!Arrays.deepEquals(a.floor_mask,b.floor_mask)||!Arrays.equals(a.spawn,b.spawn)||a.w!=b.w||a.d!=b.d||a.height!=b.height||a.beds!=b.beds||!b.approved())throw new AssertionError(id);
        if(!FavoriteArchitecture.newAddress(id).equals(derivative)||!FavoriteArchitecture.base(derivative).equals(id))throw new AssertionError("new address "+id);int changed=0;
        if(a.palette.length!=b.palette.length)throw new AssertionError("palette "+id);for(int i=0;i<a.palette.length;i++)if(!a.palette[i].equals(b.palette[i])){
            changed++;for(int q=0;q<4;q++){var old=a.state(i,q,Palette.VALLEY);var n=b.state(i,q,Palette.VALLEY);if(!old.getValues().toList().equals(n.getValues().toList())||!old.getFluidState().equals(n.getFluidState())||old.hasBlockEntity()!=n.hasBlockEntity())throw new AssertionError("material shape state "+id);}}
        System.out.printf("FAVORITE_MATERIAL_OK %s changed palette entries %d beds %d%n",derivative,changed,b.beds);}
    public static void main(String[] args){SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        for(String id:FavoriteArchitecture.EXACT){var bp=BlueprintCatalog.byId(id);if(bp==null||!bp.generates())throw new AssertionError("owner selection missing "+id);}
        var tiny=BlueprintCatalog.byId("city_narrow_jetty_rowhouse");if(!tiny.generates()||tiny.beds==0||!tiny.role(BuildingUse.TOWNHOUSE)||FavoriteArchitecture.preference(tiny.id)<=FavoriteArchitecture.preference("v28_crest_04"))throw new AssertionError("preferred original");
        same("v17_fantasy_posting_inn","v17_fantasy_posting_inn_lime38");same("v19_trek_plains_cottage","v19_trek_plains_cottage_lime38");same("v21_guild_03","v21_guild_03_lime38");
        if(!AlpineSiting.Profile.MOUNTAIN.allows("v19_trek_plains_cottage_lime38")||AlpineSiting.Profile.SNOWY_MOUNTAIN.allows("v19_trek_plains_cottage_lime38"))throw new AssertionError("alpine eligibility");
        var eligible=BlueprintCatalog.all().stream().filter(p->p.id.startsWith("v28_pine_")||p.id.startsWith("v28_row_pine_")).filter(p->!p.mirror).count();if(eligible!=47)throw new AssertionError("taiga removed "+eligible);
        System.out.printf("FAVORITES_NATIVE_OK exact=%d retained taiga street originals=%d%n",FavoriteArchitecture.EXACT.size(),eligible);
    }
}
