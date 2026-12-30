package dev.terrasettlements;

import java.util.Set;

/** These four originals have blind party walls by default. Variants are exposed-end
 * treatments of the same four plans, not additional independent buildings. */
final class MerchantFrontages {
    static final String CLOTH="v26_cloth_factors_house",BAKER="v26_bakers_passage",
        CHART="v26_chartmakers_gable",PRINTER="v26_printers_court";
    static final int CLOSED=0, OPEN=1, UPPER=2;
    private static final Set<String> HOUSES=Set.of(CLOTH,BAKER,CHART,PRINTER);
    private static final String[][] SUFFIXES={
        {"","_east_end","_east_upper"},
        {"_west_end","_both_ends","_west_end_east_upper"},
        {"_west_upper","_west_upper_east_end","_both_upper"}
    };
    static boolean owns(String id){return HOUSES.contains(base(id));}
    static boolean supportsUpper(String id){String b=base(id);return CHART.equals(b)||PRINTER.equals(b);}
    static String base(String id){
        if(id==null)return "";
        String s=id.endsWith("_mirrored")?id.substring(0,id.length()-9):id;
        // The compound suffixes end with shorter suffixes. Match longest first.
        for(String suffix:new String[]{"_west_end_east_upper","_west_upper_east_end","_both_upper","_west_upper",
            "_east_upper","_both_ends","_west_end","_east_end"})
            if(s.endsWith(suffix))return s.substring(0,s.length()-suffix.length());
        return s;
    }
    /** west/east are LOCAL smaller/larger u, before piece rotation, after mirroring. */
    static String end(String id,boolean westOpen,boolean eastOpen){
        return end(id,westOpen?OPEN:CLOSED,eastOpen?OPEN:CLOSED);
    }
    /** UPPER means only occupied upper window bays have exposure; lower door and
     * boundary remain closed. The planner must verify visibility at exact voxel heights. */
    static String end(String id,int west,int east){
        if(!owns(id))return id;
        if(!supportsUpper(id)){if(west==UPPER)west=CLOSED;if(east==UPPER)east=CLOSED;}
        if(west<0||west>UPPER||east<0||east>UPPER)throw new IllegalArgumentException("Invalid merchant flank modes");
        boolean mirror=id.endsWith("_mirrored");
        if(mirror){int tmp=west;west=east;east=tmp;}
        return base(id)+SUFFIXES[west][east]+(mirror?"_mirrored":"");
    }
    private MerchantFrontages(){}
}
