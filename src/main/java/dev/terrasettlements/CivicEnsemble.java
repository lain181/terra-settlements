package dev.terrasettlements;

/** Stable, history-led commissions. Never change the meaning of an already saved blueprint ID.
 * The rejected experimental alternatives are intentionally absent from the production catalogue.
 */
final class CivicEnsemble {
    private CivicEnsemble() {}
    /** Same program + same reserved W/D on the SAME street side, before giving up a lot.
     * Only the selected first choice can be a regional alternate; fallback never introduces a
     * rejected prototype. Existing saved IDs bypass this planning-only function. */
    static java.util.List<String> sameLot(String selected) {
        final String prefix="v07_24_atelier_";
        if(!selected.startsWith(prefix))return java.util.List.of(selected);
        String role=selected.substring(prefix.length());
        String stem=switch(role) {case "abbey"->"cathedral";case "fondaco"->"exchange";
            case "assize"->"court";case "signoria"->"palace";default->role;};
        if(!java.util.Set.of("cathedral","exchange","court","palace").contains(stem))return java.util.List.of(selected);
        String original="v07_24_"+stem, refurbished=prefix+stem;
        return selected.equals(refurbished)?java.util.List.of(selected,original):java.util.List.of(selected,refurbished,original);
    }
    static String blueprint(String base,long identity,SettlementHistory.Charter charter){
        if(base==null||!base.startsWith("v07_24_"))return base;
        String role=base.substring("v07_24_".length());
        if(!java.util.Set.of("cathedral","exchange","court","palace").contains(role))return base;
        String id="v07_24_atelier_"+role;
        return BlueprintCatalog.byId(id)!=null?id:base;
    }
}
