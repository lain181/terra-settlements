package dev.terrasettlements;

/** Horizontal local bounds for one piece/chunk intersection, rotations in quarter turns. */
record BlueprintWindow(int u0,int v0,int u1,int v1) {
    static BlueprintWindow forClip(int x,int z,int rotation,int x0,int z0,int x1,int z1){
        int a=SettlementPlan.rx(x0-x,z0-z,-rotation), b=SettlementPlan.rz(x0-x,z0-z,-rotation);
        int c=SettlementPlan.rx(x1-x,z1-z,-rotation), d=SettlementPlan.rz(x1-x,z1-z,-rotation);
        return new BlueprintWindow(Math.min(a,c),Math.min(b,d),Math.max(a,c),Math.max(b,d));
    }
    boolean contains(int u,int v){return u>=u0&&u<=u1&&v>=v0&&v<=v1;}
}
