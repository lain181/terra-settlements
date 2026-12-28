package dev.terrasettlements;

/** Stable serialized role ids. IDs 0–12 belong to the 0.1.0 recipes. */
final class BuildingUse {
    static final int TOWNHOUSE=13, MERCHANT=14, INN=15, SMITHY=16, BAKERY=17,
        CARPENTER=18, POTTERY=19, FISHERY=20, WAREHOUSE=21, STABLE=22,
        CHAPEL=23, GUILDHALL=24, BATHHOUSE=25, WEAVER=26, APOTHECARY=27,
        GRANARY=28, EDGE_COTTAGE=29;
    // 30 is TerrainWorks.FIELDS. These are blueprint-only roles.
    static final int COURT=31, PARLIAMENT=32, PARK=33, FOUNTAIN=34,
        LAMP=35, WALL=36, BASTION=37, GATE=38, STREET_TREE=39, CASTLE=40;

    private BuildingUse() {}
    static boolean streetFixture(int role){return role>=LAMP&&role<=STREET_TREE;}
    static boolean modern(int role){return role>=TOWNHOUSE&&role<=EDGE_COTTAGE;}
    static boolean residential(int role){
        return switch(role){
            case TOWNHOUSE,MERCHANT,INN,SMITHY,BAKERY,CARPENTER,POTTERY,FISHERY,WEAVER,APOTHECARY,EDGE_COTTAGE->true;
            default->false;
        };
    }
    static int maxHeight(int role){
        return switch(role){
            case CHAPEL,GUILDHALL,CASTLE->36;
            case TOWNHOUSE,MERCHANT,INN,WEAVER,APOTHECARY->22;
            default->19;
        };
    }
    static String label(int role){
        return switch(role){
            case CASTLE->"castle"; case COURT->"courthouse"; case PARLIAMENT->"parliament";
            case PARK->"park"; case FOUNTAIN->"fountain plaza";
            case STREET_TREE->"tree bench";
            case LAMP->"lantern"; case WALL->"curtain wall"; case BASTION->"bastion"; case GATE->"gatehouse";
            case TOWNHOUSE->"townhouse"; case MERCHANT->"merchant house"; case INN->"inn";
            case SMITHY->"smithy"; case BAKERY->"bakery"; case CARPENTER->"carpentry workshop";
            case POTTERY->"pottery"; case FISHERY->"fishery"; case WAREHOUSE->"warehouse";
            case STABLE->"stable"; case CHAPEL->"chapel"; case GUILDHALL->"guildhall";
            case BATHHOUSE->"bathhouse"; case WEAVER->"weavery"; case APOTHECARY->"apothecary";
            case GRANARY->"granary"; case EDGE_COTTAGE->"edge cottage"; default->"legacy building";
        };
    }
}
