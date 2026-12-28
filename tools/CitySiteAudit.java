package dev.terrasettlements;

import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

/** Pure acceptance checks; tests the site filter independently of plot fit. */
public class CitySiteAudit {
    static void check(String id,int profile,int shore,int expected){
        var world=StreetFormAudit.terrain(profile,0);
        int chance=SettlementPlan.citySiteChance(id,0,shore,world,0,0);
        if(chance!=expected)throw new AssertionError(id+" "+chance+" expected "+expected);
        int passed=0;
        for(int i=0;i<10000;i++)
            if(SettlementPlan.acceptCitySite(i,chance))passed++;
        System.out.printf("%s terrain=%d accepted=%d/10000%n",id,profile,passed);
        if(Math.abs(passed-chance*100)>200)throw new AssertionError("site distribution");
    }
    public static void main(String[] args) {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        for(String id:new String[]{"plains","sunflower_plains","snowy_plains","meadow"})
            check("minecraft:"+id,0,0,100);
        check("minecraft:forest",0,0,10);
        check("minecraft:beach",1,1,34);
        check("minecraft:plains",3,0,2);
        check("terra_alpina:scottish_highlands",3,0,2);
        int cases=0;
        for(var bp:BlueprintCatalog.all()){
            for(int r=0;r<4;r++)for(int i=0;i<bp.palette.length;i++)
                bp.state(i,r,Palette.WHITEPORT);
            if(bp.terraceHouse()){
                if(bp.w!=7||bp.floor_mask.length!=7*bp.d)throw new AssertionError(bp.id);
                cases++;
            }
        }
        System.out.println("Validated terrace variants including reflections: "+cases);
        if(cases<6)throw new AssertionError("missing urban models");
    }
}
