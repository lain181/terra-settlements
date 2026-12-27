package dev.terrasettlements;

/** Local street pattern and land use. Only the resulting pieces are serialized. */
enum SettlementKind {
    LEGACY, HAMLET, FARM, FISHING, MARKET_TOWN, HARBOUR, TRADE_CITY, CAPITAL, FORTRESS;

    static SettlementKind choose(int tier, long variant, boolean coast, Palette p) {
        if (tier == 0) return HAMLET;
        if (tier == 1) return coast ? FISHING : FARM;
        if (tier == 2) return coast ? HARBOUR : MARKET_TOWN;
        if (coast) return HARBOUR;
        int choice = Math.floorMod(variant, 6);
        if (choice < 2) return FORTRESS;
        if (choice < 4 || p == Palette.DESERT || p == Palette.BADLANDS) return TRADE_CITY;
        return CAPITAL;
    }

    int budget(int tier, long variant) {
        int band = Math.floorMod(variant, 3);
        if (this == LEGACY) return new int[]{7,16,36,52}[tier];
        if (tier == 0) return 7;
        if (tier == 1) return 13 + band*3;
        if (tier == 2) return 30 + band*5;
        if (this == FORTRESS) return 60 + band*5;
        if (this == CAPITAL) return 64 + band*5;
        if (this == HARBOUR) return 68 + band*7;
        return 84 + band*7;
    }
}
