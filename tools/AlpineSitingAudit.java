package dev.terrasettlements;

import java.util.function.IntBinaryOperator;
import static dev.terrasettlements.AlpineSiting.Profile.*;

public final class AlpineSitingAudit {
    static void need(boolean b,String why){if(!b)throw new AssertionError(why);}
    static AlpineSiting.Terrain terrain(IntBinaryOperator ground,IntBinaryOperator top){return new AlpineSiting.Terrain(){
        public int ground(int x,int z){return ground.applyAsInt(x,z);}
        public int top(int x,int z){return top.applyAsInt(x,z);}
    };}
    static AlpineSiting.Terrain dry(IntBinaryOperator f){return terrain(f,f);}
    static final AlpineSiting.Terrain mountains=dry((x,z)->112+Math.max(0,(Math.abs(z)-12)/2)+Math.floorMod(Math.floorDiv(x,51),2));
    static void only(AlpineSiting.Terrain t,int tier,String biome,AlpineSiting.Profile expected){
        var actual=AlpineSiting.inspect(t,0,0,tier,biome,63);
        need(actual==expected,biome+"/"+tier+" -> "+actual+" not "+expected);
    }
    public static void main(String[] args){
        for(int tier=0;tier<=2;tier++){
            for(String name:new String[]{"meadow","plains","forest","taiga","birch_forest","windswept_forest"})only(mountains,tier,"minecraft:"+name,MOUNTAIN);
            for(String name:new String[]{"grove","snowy_slopes","snowy_taiga"})only(mountains,tier,"minecraft:"+name,SNOWY_MOUNTAIN);
        }
        only(mountains,3,"minecraft:meadow",NONE);
        only(dry((x,z)->175),1,"minecraft:meadow",NONE);
        only(dry((x,z)->72),1,"minecraft:taiga",NONE);
        only(dry((x,z)->140+2*z),1,"minecraft:meadow",NONE);
        only(terrain((x,z)->110,(x,z)->116),1,"minecraft:meadow",NONE);
        for(String name:new String[]{"terra_alpina:scottish_highlands","terra_alpina:volcanic_uplands","terra_alpina:lake_deep","minecraft:desert","other:meadow","minecraft:jagged_peaks","minecraft:deep_dark","minecraft:stony_shore","minecraft:ocean","minecraft:river","minecraft:dark_forest"})only(mountains,1,name,NONE);
        need(SNOWY_MOUNTAIN.allows("v19_trek_snow_cottage")&&!MOUNTAIN.allows("v19_trek_snow_cottage"),"snow source site restriction");
        need(MOUNTAIN.allows("v19_trek_plains_cottage")&&!SNOWY_MOUNTAIN.allows("v19_trek_plains_cottage"),"green farm no snow site");
        for(var site:AlpineSiting.Profile.values())for(String id:new String[]{"v18_alpine_schwyz_stube","v19_trek_spruce_cottage_mirrored","v18_dutch_press","other","v19_trek_unreviewed"})need(!site.allows(id),"rejected/unknown/mirror architecture "+id);
        need(!NONE.allows("v19_trek_spruce_cottage"),"no generic landscape admission");
        need(!AlpineSiting.large(11,12,12) && !AlpineSiting.large(13,21,22) && AlpineSiting.large(31,28,22) && AlpineSiting.large(37,44,26) && AlpineSiting.large(29,48,46),"authored footprint groups");
        need(AlpineSiting.safeColumn(100,97,97,true,false),"modest plinth");
        need(!AlpineSiting.safeColumn(100,96,96,true,false),"no giant plinth");
        need(!AlpineSiting.safeColumn(100,95,98,false,false),"reject standing water");
        need(!AlpineSiting.safeColumn(100,102,102,false,false),"no buried source features");
        need(AlpineSiting.safeColumn(100,102,102,false,true),"thin topsoil on external apron");
        System.out.println("ALPINE_SITING_OK climates, relief, old/rejected exclusion, rarity footprint groups and precise grade limits");
    }
}
