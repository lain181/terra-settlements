package dev.terrasettlements;

import java.util.function.IntBinaryOperator;
public final class TerrainFitAudit {
    static int checks;
    static void need(boolean b,String why){if(!b)throw new AssertionError(why);checks++;}
    static TerrainFit.PlainSurvey landscape(IntBinaryOperator ground,IntBinaryOperator depth,IntBinaryOperator plains){
        return new TerrainFit.PlainSurvey(){
            public int ground(int x,int z){return ground.applyAsInt(x,z);}
            public int top(int x,int z){return ground(x,z)+depth.applyAsInt(x,z);}
            public boolean openPlain(int x,int y,int z){return plains.applyAsInt(x,z)!=0;}
        };
    }
    public static void main(String[] args){
        IntBinaryOperator field=(x,z)->70,drain=(x,z)->0,grass=(x,z)->1;
        need(TerrainFit.connectedPlain(landscape(field,drain,grass),0,0),"broad plain");
        need(TerrainFit.connectedPlain(landscape((x,z)->70+Math.floorDiv(x,24)+Math.floorDiv(z,64),(x,z)->(x>95&&z>65)?4:0,grass),0,0),"rolling connected plain/one edge pond");
        need(!TerrainFit.connectedPlain(landscape((x,z)->70+Math.floorDiv(x,2),drain,grass),0,0),"one steep mountainside");
        need(!TerrainFit.connectedPlain(landscape(field,(x,z)->x>45?4:0,grass),0,0),"estuary");
        need(!TerrainFit.connectedPlain(landscape(field,(x,z)->x==8?4:0,grass),0,0),"river ONLY at edge midpoints divides city");
        need(!TerrainFit.connectedPlain(landscape((x,z)->x==8?54:70,drain,grass),0,0),"one-block ravine divides field");
        need(!TerrainFit.connectedPlain(landscape(field,drain,(x,z)->Math.abs(x)<20?1:0),0,0),"not a vast plain biome");
        var flat=new TerrainFit(70,13,14);
        for(int i=0;i<130;i++)flat.sample(70,true,false,false);
        need(flat.floor(68,73,71)==70,"avoid raising entire pad to road");
        var ridge=new TerrainFit(70,13,14);
        for(int i=0;i<120;i++)ridge.sample(i<65?70:66,true,false,false);
        need(ridge.floor(70,70,70)==TerrainFit.NO_FLOOR,"no 4-block plinth over half a lot");
        var bench=new TerrainFit(70,13,14);
        for(int i=0;i<120;i++)bench.sample(i<5?66:70,true,false,false);
        need(bench.floor(70,70,70)==70,"small downhill corner can step down");
        bench.sample(67,false,true,true);
        need(bench.floor(70,70,70)==TerrainFit.NO_FLOOR,"entrance high above landing");
        var well=new TerrainFit(70,26,26);for(int i=0;i<400;i++)well.sample(i==14?66:70,true,false,false);
        need(well.floor(70,70,70)==TerrainFit.NO_FLOOR,"no unsupported monumental corner");
        int mesh=0;for(int z=-132;z<=132;z++)for(int x=-132;x<=132;x++)if(TerrainFit.borePoint(x,z))mesh++;
        need(mesh<=1156,"bound for metropolitan boring mesh "+mesh);
        System.out.println("TerrainFit: "+checks+" fixture assertions; "+mesh+" staggered bore sites across 265x265.");
    }
}
