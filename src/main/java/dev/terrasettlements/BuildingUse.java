package dev.terrasettlements;

/** Stable serialized role ids. IDs 0–12 belong to the 0.1.0 recipes. */
final class BuildingUse {
    static final int TOWNHOUSE=13, MERCHANT=14, INN=15, SMITHY=16, BAKERY=17,
        CARPENTER=18, POTTERY=19, FISHERY=20, WAREHOUSE=21, STABLE=22,
        CHAPEL=23, GUILDHALL=24, BATHHOUSE=25, WEAVER=26, APOTHECARY=27,
        GRANARY=28, EDGE_COTTAGE=29;

    private BuildingUse() {}
    static boolean modern(int role){return role>=TOWNHOUSE&&role<=EDGE_COTTAGE;}
    static boolean residential(int role){
        return switch(role){
            case TOWNHOUSE,MERCHANT,INN,SMITHY,BAKERY,CARPENTER,POTTERY,FISHERY,WEAVER,APOTHECARY,EDGE_COTTAGE->true;
            default->false;
        };
    }
    static int maxHeight(int role){
        return switch(role){
            case CHAPEL,GUILDHALL->24;
            case TOWNHOUSE,MERCHANT,INN,WEAVER,APOTHECARY->22;
            default->19;
        };
    }
    static String label(int role){
        return switch(role){
            case TOWNHOUSE->"townhouse"; case MERCHANT->"merchant house"; case INN->"inn";
            case SMITHY->"smithy"; case BAKERY->"bakery"; case CARPENTER->"carpentry workshop";
            case POTTERY->"pottery"; case FISHERY->"fishery"; case WAREHOUSE->"warehouse";
            case STABLE->"stable"; case CHAPEL->"chapel"; case GUILDHALL->"guildhall";
            case BATHHOUSE->"bathhouse"; case WEAVER->"weavery"; case APOTHECARY->"apothecary";
            case GRANARY->"granary"; case EDGE_COTTAGE->"edge cottage"; default->"legacy building";
        };
    }
}
