package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.BuildingUse.*;
import static dev.terrasettlements.SettlementPlan.*;

/** Fixed scenarios for the 0.9 generator. Seeds are planner seeds, not world seeds. */
public class CityAudit {
    static SiteTerrain terrain(int scenario, int axis, boolean sea) {
        return new SiteTerrain() {
            public Surface column(int x,int z) {
                int u=axis==1?z:x, v=axis==1?-x:z;
                int h=80+(int)Math.floor(.023*v+Math.sin(u/22.)*1.6);
                if(scenario==6)h=80;
                if(scenario==7)h=80+(int)(Math.sin(u/14.)*5+Math.sin(v/19.)*3);
                if(sea && v>=33)return new Surface(75,81);
                return new Surface(h,h);
            }
            public boolean marine(int x,int y,int z){return sea && column(x,z).wet();}
            public int maxY(){return 319;}
        };
    }

    static void require(boolean value,String name) {
        if(!value)throw new AssertionError(name);
    }

    static long at(SettlementPiece p,int u,int v) {
        return PlannerAudit.key(p.x+rx(u,v,p.r),p.z+rz(u,v,p.r));
    }

    // Fixtures have padded chunk boxes, so only their real footprints matter.
    static void fixtures(Result result) {
        var occupied=new HashSet<Long>();
        var roads=new HashMap<Long,Integer>();
        for(var p:result.pieces()) {
            if(p.cells!=null) {
                for(int i=0;i<p.cells.length;i+=4) {
                    var k=PlannerAudit.key(p.cells[i],p.cells[i+2]);
                    occupied.add(k);
                    if(p.role==ROAD)roads.put(k,p.cells[i+1]);
                }
            } else if(!streetFixture(p.role)) {
                var b=p.getBoundingBox();
                for(int x=b.minX();x<=b.maxX();x++)for(int z=b.minZ();z<=b.maxZ();z++)
                    occupied.add(PlannerAudit.key(x,z));
            }
        }
        for(var p:result.pieces()) {
            if(!streetFixture(p.role))continue;
            var bp=BlueprintCatalog.byId(p.blueprint);
            require(bp!=null && bp.role(p.role) && !p.resident,"fixture metadata");
            for(var f:bp.floor_mask)require(occupied.add(at(p,f[0],f[1])),"fixture collision "+bp.id);
            if(p.role==GATE)for(int z=0;z<9;z++) {
                Integer road=roads.get(at(p,0,z));
                require(road!=null && Math.abs(road-p.y)<=1,"gate without a through road");
            }
        }
    }

    public static void main(String[] args) {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        int max=0,forts=0,parliaments=0;
        for(int seed=101;seed<=110;seed++)for(int scenario=0;scenario<8;scenario++) {
            boolean sea=scenario==1||scenario==3||scenario==5;
            int tier=Math.min(3,scenario/2+1),axis=seed%2;
            var land=terrain(scenario,axis,sea);
            var name="seed="+seed+" scenario="+scenario;
            var plan=testPlan(land,tier,seed,axis,sea?1:0,sea?Palette.COAST:Palette.VALLEY);
            require(plan.isPresent(),name);
            var result=plan.get();
            PlannerAudit.audit(name,result,tier,land);
            fixtures(result);
            int lots=0;
            var counts=new HashMap<Integer,Integer>();
            for(var p:result.pieces()) {
                counts.merge(p.role,1,Integer::sum);
                if(p.cells==null && !streetFixture(p.role) && p.role!=COURTYARD && p.role!=DOCK)lots++;
            }
            require(counts.containsKey(LAMP),name+" lighting");
            if(scenario==0)require(counts.containsKey(MILL)&&counts.containsKey(TerrainWorks.FIELDS),name+" farming");
            if(scenario==1)require(counts.containsKey(DOCK)&&counts.containsKey(FISHERY),name+" fishing");
            if(tier==3) {
                max=Math.max(max,lots);
                for(int role:new int[]{GUILDHALL,CHAPEL,COURT,PARK,FOUNTAIN,STREET_TREE})
                    require(counts.containsKey(role),name+" missing role "+role);
                if(counts.containsKey(PARLIAMENT))parliaments++;
            }
            if(counts.containsKey(GATE)||counts.containsKey(WALL)||counts.containsKey(BASTION)) {
                require(counts.getOrDefault(WALL,0)==48 && counts.getOrDefault(BASTION,0)==4
                    && counts.getOrDefault(GATE,0)==4,name+" incomplete walls");
                forts++;
            }
        }
        require(max>=80 && forts>0 && parliaments>0,"missing city variants");
        System.out.printf("80 scenarios, largest city %d lots, %d forts, %d parliaments%n",max,forts,parliaments);
    }
}
