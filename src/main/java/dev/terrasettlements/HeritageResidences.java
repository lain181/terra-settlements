package dev.terrasettlements;

/** These are built, inhabited addresses, not another palette or a generic prefab pool.
 * Placement is intentionally opt-in after independent review of the exact model bytes. */
final class HeritageResidences {
    static final String DYER="v25_rombik_dyers_lodging", WATCH="v25_trek_tidewatch", COURT="v25_port_loom_court";
    static final String[] IDS={DYER,WATCH,COURT};
    static boolean owns(String id){return DYER.equals(id)||WATCH.equals(id)||COURT.equals(id);}
    static boolean site(String id, int tier, boolean nearWater, boolean hillside, boolean inCore,
                        SettlementKind kind, int roadWidth, boolean backLane, long location){
        // No rare city landmark on every corner. The hash is local, independent of generator call order.
        if (tier<1 || Math.floorMod(location,5L)>2L)return false;
        if(WATCH.equals(id))return (nearWater||hillside) && (tier<3||!inCore||backLane);
        if(tier<2)return false;
        if(COURT.equals(id))return nearWater && (roadWidth<=2||backLane);
        // A colour works belongs in a market or near a water source, fronting a lane with deliveries.
        return DYER.equals(id)&&(nearWater || kind==SettlementKind.MARKET_TOWN || kind==SettlementKind.TRADE_CITY
                    ||kind==SettlementKind.CAPITAL)&& (inCore||backLane);
    }
    private HeritageResidences(){}
}
