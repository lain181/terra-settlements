package dev.terrasettlements;

import java.util.*;

/** Explicit owner-selected architectural references. This is a soft, bounded
 * aesthetic preference, NEVER a permission to change climate, role, terrain,
 * founding record, surveyed occupancy, old saved blueprint IDs or copy limits. */
final class FavoriteArchitecture {
    static final Set<String> EXACT=Set.of("v28_crest_01","v28_crest_04","v28_crest_07","v28_crest_13","v28_crest_19","v28_crest_26",
        "v28_guild_02","v28_guild_04","v28_row_guild_19","v25_rombik_dyers_lodging","city_narrow_jetty_rowhouse",
        "v07_16_weavers_jettied_close","v07_08_valley_open_forge","v07_10_cooper","v07_merchant_hall_and_stock_court",
        "v17_fantasy_posting_inn","v19_trek_plains_cottage","v21_crest_01","v21_crest_13","v22_crest_01","v22_crest_13",
        "v21_guild_02","v21_guild_03","v22_row_guild_02","v19_trek_wooden_manor","v17_map_windmill");
    private static final Set<String> CREST=Set.of("01","04","07","13","19","26"),GUILD=Set.of("02","03","04","19");
    static String base(String id){return id==null?"":id.replace("_mirrored","").replace("_lime38","");}
    private static final java.util.concurrent.ConcurrentMap<String,Integer> WEIGHTS=new java.util.concurrent.ConcurrentHashMap<>();
    static int preference(String id){return id==null?0:WEIGHTS.computeIfAbsent(id,FavoriteArchitecture::weight);}
    private static int weight(String id){String k=base(id);if(k.equals("city_narrow_jetty_rowhouse"))return 46;
        if(EXACT.contains(k))return 26;
        if(k.matches("v(21|22|28)_(row_)?crest_\\d{2}")&&CREST.contains(k.substring(k.length()-2)))return 20;
        if(k.matches("v(21|22|28)_(row_)?guild_\\d{2}")&&GUILD.contains(k.substring(k.length()-2)))return 20;
        // All taiga houses remain welcome. No narrowing to one of the pine plans.
        if(k.matches("v(21|22|28)_(row_)?pine_\\d{2}"))return 9;
        // Same original architectural plan numbers in a different local construction kit,
        // not cross-climate transplantation of the crest blocks.
        if(k.matches("v(21|22|28)_(row_)?(quay|lagoon|sun)_\\d{2}")&&(CREST.contains(k.substring(k.length()-2))||GUILD.contains(k.substring(k.length()-2))))return 12;
        return 0;
    }
    static int cataloguePreference(BlueprintCatalog.Blueprint bp,Palette p){return bp.exactFamily(p)?preference(bp.id):0;}
    // Select the approved older original only when it is this same culture and
    // exact slot; retain the full street repertoire. Original catalogue IDs stay loadable.
    static String streetVersion(String culture,int slot,long town,String defaultId){
        String suffix=String.format(Locale.ROOT,"%02d",slot);
        if(culture.equals("guild")&&slot==3&&BlueprintCatalog.byId("v21_guild_03_lime38")!=null)return "v21_guild_03_lime38";
        boolean older=(culture.equals("crest")&&(slot==1||slot==13))||(culture.equals("guild")&&slot==2)||culture.equals("pine");
        if(older&&Math.floorMod(town^slot*0x9E3779B9L,5)==0){String id="v21_"+culture+"_"+suffix;var b=BlueprintCatalog.byId(id);if(b!=null&&b.generates())return id;}
        return defaultId;
    }
    static boolean keepExact(String id,long town,long house){String k=base(id);
        if(k.equals("v22_row_guild_02")||k.equals("v22_crest_01")||k.equals("v22_crest_13"))return Math.floorMod(house^town,3)==0;
        return k.startsWith("v22_pine_")||k.startsWith("v22_row_pine_")?Math.floorMod(house^town,5)==0:false;
    }
    static String derivative(String id){String k=base(id);return switch(k){
        case "v17_fantasy_posting_inn" -> "v17_fantasy_posting_inn_lime38";
        case "v19_trek_plains_cottage" -> "v19_trek_plains_cottage_lime38";
        case "v21_guild_03" -> "v21_guild_03_lime38";
        default -> id;};}
    static String newAddress(String id){String derived=derivative(id);if(derived.equals(id))return id;if(id.endsWith("_mirrored"))derived+="_mirrored";return BlueprintCatalog.byId(derived)!=null?derived:id;}
    static boolean superseded(String id,Map<String,BlueprintCatalog.Blueprint> known){String k=derivative(id);if(k.equals(id)||base(id).equals(id.replace("_mirrored",""))==false)return false;if(id.endsWith("_mirrored"))k+="_mirrored";return known.containsKey(k);}
    private FavoriteArchitecture(){}
}
