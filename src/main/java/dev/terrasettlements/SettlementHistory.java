package dev.terrasettlements;

import java.util.ArrayList;
import java.util.List;
import static dev.terrasettlements.BuildingUse.*;

/**
 * A charter is written before any new piece is placed. Its anchors are on
 * surveyed DRY ground, in street-local coordinates, not four arbitrary compass
 * quadrants. They are planning targets, not permission to build over a gully.
 * No global history, clock, cross-chunk writes or new persisted piece types.
 */
record SettlementHistory(Origin origin, Economy economy, Charter charter, int stages,
                         Anchor oldTown, Anchor exchange, Anchor workyard, Anchor crofts) {
    enum Origin { HAVEN, FERRY, LAKESHORE, HILLFORT, PASS, CLEARING, GRANGE, WAYSIDE, PRIORY }
    enum Economy { FISH, FREIGHT, GRAIN, WOOL, TIMBER, METAL, MERCERS }
    enum Charter { MARCH, GUILD, CUSTOMS, SEE, CROWN, COMMONS }
    enum Ward { OLD, EXCHANGE, YARD, CROFT }
    record Anchor(int u,int v) {
        int distance(int x,int z) { return Math.abs(x-u)+Math.abs(z-v); }
    }
    private record Plot(Anchor a,int h,int relief,int water) {}
    private static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
    private static int die(long s,int bound){return Math.floorMod(mix(s),bound);}
    private static int sat(int n,int lo,int hi){return Math.max(lo,Math.min(hi,n));}
    static SettlementHistory inspect(SettlementPlan.SiteTerrain terrain,int x,int z,int tier,int axis,Palette climate,long identity) {
        // Nine by nine, at scales tied to the area actually permitted at this tier.
        // Look only at base terrain. A previous city's blocks are not input.
        int step=switch(tier){case 0->6;case 1->9;case 2->13;default->18;};
        var heights=new SettlementPlan.Surface[9][9];int min=Integer.MAX_VALUE,max=Integer.MIN_VALUE,wet=0,tidal=0;
        var water=new ArrayList<Anchor>();
        for(int i=0;i<9;i++)for(int j=0;j<9;j++){
            int u=(i-4)*step,v=(j-4)*step;
            int wx=x+SettlementPlan.rx(u,v,axis),wz=z+SettlementPlan.rz(u,v,axis);
            var col=terrain.column(wx,wz);heights[i][j]=col;
            if(col.wet()){
                wet++; water.add(new Anchor(u,v));
                if(tidal<2 && terrain.marine(wx,col.top(),wz))tidal++;
            } else { min=Math.min(min,col.ground());max=Math.max(max,col.ground()); }
        }
        // Opposite dry banks with an observed wet band distinguish a plausible
        // ferry from a single shoreline. A lake or bounded broad water body
        // should not be turned into a port because of a random seed tag.
        int narrowCrossings=0;
        for(int i=0;i<9;i++)for(int j=0;j<9;j++)if(heights[i][j].wet()){
            if(i>0&&i<8&&!heights[i-1][j].wet()&&!heights[i+1][j].wet()
              ||j>0&&j<8&&!heights[i][j-1].wet()&&!heights[i][j+1].wet())narrowCrossings++;
        }
        var dry=new ArrayList<Plot>(81);
        for(int i=0;i<9;i++)for(int j=0;j<9;j++)if(!heights[i][j].wet()){
            int u=(i-4)*step,v=(j-4)*step,h=heights[i][j].ground(),cost=0;
            for(int k=0;k<4;k++){
                var neighbour=heights[sat(i+(k==0?1:k==1?-1:0),0,8)][sat(j+(k==2?1:k==3?-1:0),0,8)];
                if(!neighbour.wet())cost=Math.max(cost,Math.abs(h-neighbour.ground()));
            }
            int bank=step*12;for(var w:water)bank=Math.min(bank,w.distance(u,v));
            dry.add(new Plot(new Anchor(u,v),h,cost,bank));
        }
        int relief=dry.isEmpty()?0:max-min;
        int choice=die(identity^0x73a954c9L,100);
        boolean highland=climate==Palette.ALPINE||climate==Palette.SNOW||climate==Palette.HIGHLAND;
        boolean timber=climate==Palette.TAIGA||climate==Palette.DARKWOOD||climate==Palette.BIRCH;
        Origin origin;
        if(wet>=2 && tidal>=1)origin=Origin.HAVEN;
        else if(narrowCrossings>=2)origin=Origin.FERRY;
        else if(wet>=2)origin=Origin.LAKESHORE;
        else if(relief>=step && (highland||relief>=step*2))origin=choice<70?Origin.PASS:Origin.HILLFORT;
        else if(timber)origin=Origin.CLEARING;
        else if(tier>=2&&choice<21)origin=Origin.PRIORY;
        else if(tier<2&&choice<76||choice<39)origin=Origin.GRANGE;
        else origin=Origin.WAYSIDE;
        int roll=die(identity^0x1de28471L,100);
        Economy economy=switch(origin){
            case HAVEN,LAKESHORE,FERRY->tier<=1||roll<33?Economy.FISH:roll<81?Economy.FREIGHT:Economy.MERCERS;
            case CLEARING->roll<75?Economy.TIMBER:Economy.WOOL;
            case PASS,HILLFORT->roll<45?Economy.METAL:roll<77?Economy.WOOL:Economy.FREIGHT;
            case GRANGE->roll<56?Economy.GRAIN:Economy.WOOL;
            case PRIORY->roll<48?Economy.WOOL:Economy.GRAIN;
            case WAYSIDE->roll<28?Economy.GRAIN:roll<52?Economy.WOOL:roll<73?Economy.TIMBER:Economy.MERCERS;
        };
        Charter charter=switch(origin){
            case HAVEN,LAKESHORE,FERRY->roll<67?Charter.CUSTOMS:Charter.GUILD;
            case HILLFORT->roll<77?Charter.MARCH:Charter.CROWN;
            case PASS->roll<55?Charter.MARCH:Charter.COMMONS;
            case PRIORY->Charter.SEE;
            default->switch(die(identity^0x473c82daL,7)){case 0->Charter.CROWN;case 1->Charter.SEE;case 2->Charter.MARCH;case 3,4->Charter.COMMONS;default->Charter.GUILD;};
        };
        int stages=switch(tier){case 0->1;case 1->2+die(identity^0x22421L,2);case 2->3+die(identity^0x22421L,2);default->4+die(identity^0x22421L,2);};
        var anchors=new ArrayList<Anchor>(4);
        for(var ward:Ward.values()){
            Plot best=null;int bestScore=Integer.MAX_VALUE;
            for(Plot p:dry){
                Anchor a=p.a;int radius=Math.max(Math.abs(a.u),Math.abs(a.v));
                int target=switch(ward){case OLD->step;case EXCHANGE->2*step;case YARD->3*step;case CROFT->4*step;};
                int score=Math.abs(target-radius)*2+p.relief*6+die(identity^((long)a.u<<30)^a.v^(211L*(1+ward.ordinal())),step+5);
                // Factor geography into the order in which the first households
                // can occupy each direction. Prefer separate nuclei, not concentric rings.
                for(Anchor taken:anchors){int d=taken.distance(a.u,a.v);
                    score+=Math.max(0,(ward==Ward.CROFT?4:3)*step-d)*4;if(d==0)score+=250;}
                boolean waterside=origin==Origin.HAVEN||origin==Origin.LAKESHORE||origin==Origin.FERRY;
                if(waterside&&ward!=Ward.CROFT)score+=Math.min(p.water,4*step)*(ward==Ward.YARD?4:2);
                if(ward==Ward.CROFT){score+=p.relief*9+Math.max(0,2*step-p.water)*2;}
                if(ward==Ward.OLD&&origin==Origin.HILLFORT)score-=sat(p.h-heights[4][4].ground(),-24,24)*4;
                if(ward==Ward.YARD&&(economy==Economy.METAL||economy==Economy.TIMBER))score+=Math.abs(p.h-min-step/2);
                if(score<bestScore){best=p;bestScore=score;}
            }
            // Entirely wet sites can be inspected/tested; build() still rejects.
            anchors.add(best==null?new Anchor(0,0):best.a);
        }
        return new SettlementHistory(origin,economy,charter,stages,anchors.get(0),anchors.get(1),anchors.get(2),anchors.get(3));
    }

    private Anchor position(Ward focus){return switch(focus){case OLD->oldTown;case EXCHANGE->exchange;case YARD->workyard;case CROFT->crofts;};}
    Ward wardAt(int u,int v) {
        int best=oldTown.distance(u,v);Ward ward=Ward.OLD;
        int level=stages>=3?4:stages==2?3:2;
        // A hamlet has a croft, not a financial or metalworking district.
        for(int i=1;i<level;i++){
            Ward candidate=i==1?Ward.CROFT:i==2?Ward.YARD:Ward.EXCHANGE;
            int d=position(candidate).distance(u,v);
            if(candidate==Ward.CROFT)d+=7;
            if(d<best){best=d;ward=candidate;}
        }
        return ward;
    }
    boolean waterFirst(){return switch(origin){case HAVEN,FERRY,LAKESHORE->true;default->false;};}
    int district(int u,int v,int inherited){
        if(stages==1)return inherited;
        return switch(wardAt(u,v)){
            case CROFT->SettlementPlan.EDGE;
            case YARD->SettlementPlan.CRAFT;
            case EXCHANGE->SettlementPlan.TRADE;
            case OLD->origin==Origin.PRIORY?SettlementPlan.QUIET:inherited;
        };
    }
    Anchor centreFor(int role){
        return switch(role){
            case BuildingUse.CHAPEL->origin==Origin.PRIORY||charter==Charter.SEE?oldTown:exchange;
            case BuildingUse.GUILDHALL,BuildingUse.COURT,BuildingUse.PARLIAMENT,SettlementPlan.MARKET,BuildingUse.MERCHANT->exchange;
            case BuildingUse.CASTLE->charter==Charter.MARCH?oldTown:exchange;
            case BuildingUse.SMITHY,BuildingUse.WEAVER,BuildingUse.CARPENTER,BuildingUse.WAREHOUSE,BuildingUse.FISHERY,BuildingUse.POTTERY->workyard;
            case SettlementPlan.MILL,SettlementPlan.BARN,BuildingUse.GRANARY,BuildingUse.STABLE->crofts;
            default->null;
        };
    }
    int studioRole(){return switch(economy){
        case FISH->FISHERY;case FREIGHT->WAREHOUSE;case GRAIN->BAKERY;case WOOL->WEAVER;
        case TIMBER->CARPENTER;case METAL->SMITHY;case MERCERS->MERCHANT;};}
    int useBias(Ward ward,int role){
        return switch(ward){
            case OLD -> role==TOWNHOUSE||role==BAKERY||role==INN?-12:0;
            case EXCHANGE -> role==MERCHANT||role==WEAVER||role==INN?-27:role==EDGE_COTTAGE?12:0;
            case YARD -> role==studioRole()?-38:role==CARPENTER||role==SMITHY||role==WEAVER||role==POTTERY||role==WAREHOUSE?-13:0;
            case CROFT -> role==EDGE_COTTAGE||role==GRANARY||role==STABLE?-28:role==MERCHANT||role==INN?14:0;
        };
    }
}
