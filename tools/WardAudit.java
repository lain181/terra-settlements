package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.BuildingUse.*;
import static dev.terrasettlements.SettlementPlan.*;

/** Functional checks on production pieces and official 26.3 data. Synthetic terrain; no in-game screenshot claims. */
public class WardAudit {
    static SiteTerrain fixture(int mode){return new SiteTerrain(){
        public Surface column(int x,int z){
            int h=mode==1?80+(int)Math.floor(z*.11+2*Math.sin(x/23.)):mode==2?81+(int)Math.floor(z*.025+Math.sin(x/21.)):79;
            return mode==2&&z>=39?new Surface(74,81):new Surface(h,h);
        }
        public boolean marine(int x,int y,int z){return mode==2&&z>=39;}
        public int maxY(){return 319;}
    };}
    static void check(boolean b,String s){if(!b)throw new AssertionError(s);}
    static boolean same(Result a,Result b){
        if(a.pieces().size()!=b.pieces().size())return false;
        for(int i=0;i<a.pieces().size();i++){
            var p=a.pieces().get(i);var q=b.pieces().get(i);
            if(p.x!=q.x||p.y!=q.y||p.z!=q.z||p.w!=q.w||p.d!=q.d||p.r!=q.r||p.role!=q.role||p.seed!=q.seed||
                p.resident!=q.resident||!p.blueprint.equals(q.blueprint)||!Arrays.equals(p.cells,q.cells)||!Arrays.equals(p.grade,q.grade))return false;
        }return true;
    }
    // Project real blueprint voxels to ground level. We need a continuous
    // encounter with another building after crossing PUBLIC PAVEMENT, not
    // the distance between a front door and an imaginary parcel edge.
    static long addr(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    static List<Integer> opposing(Result r){
        var road=new HashSet<Long>();var fronts=new HashMap<Long,SettlementPiece>();
        for(var p:r.pieces()){
            if(p.role==ROAD){for(int i=0;i<p.cells.length;i+=4)road.add(addr(p.cells[i],p.cells[i+2]));continue;}
            if(p.cells!=null||streetFixture(p.role)||p.role==COURTYARD||p.role==DOCK)continue;
            var bp=BlueprintCatalog.byId(p.blueprint);if(bp==null)continue;
            var mask=new HashMap<Long,Integer>();
            for(int i=0;i<bp.blocks.length;i+=4){
                int h=bp.blocks[i+1];if(h<1||h>3)continue;
                String block=bp.palette[bp.blocks[i+3]].Name();
                if(block.equals("minecraft:air")||block.equals("minecraft:structure_void"))continue;
                int u=bp.blocks[i],v=bp.blocks[i+2];
                mask.merge(addr(p.x+rx(u,v,p.r),p.z+rz(u,v,p.r)),1<<h,(a,b)->a|b);
            }
            mask.forEach((k,bits)->{if(Integer.bitCount(bits)>=2)fronts.put(k,p);});
        }
        var gaps=new ArrayList<Integer>();
        for(var p:r.pieces())if(p.resident){
            int dx=rx(0,-1,p.r),dz=rz(0,-1,p.r);boolean paved=false;
            for(int j=1;j<=35;j++){
                long key=addr(p.x+j*dx,p.z+j*dz);paved|=road.contains(key);var other=fronts.get(key);
                if(paved&&other!=null&&other!=p){gaps.add(j-1);break;}
            }
        }
        return gaps;
    }
    static String report(Result r,boolean witness){
        int lamps=0,trees=0,inner=0,houses=0;var kit=new TreeMap<String,Integer>();
        for(var p:r.pieces()){
            if(p.role==LAMP)lamps++;if(p.role==STREET_TREE)trees++;
            if(p.resident){houses++;if(Math.hypot(p.x-r.x(),p.z-r.z())<=32)inner++;}
            var bp=BlueprintCatalog.byId(p.blueprint);
            if(p.resident&&bp!=null&&bp.approved())kit.merge(bp.archetype(),1,Integer::sum);
        }
        check(lamps>0&&lamps<=19,"street lamp excess/absence "+lamps);
        check(trees>0&&trees<=12,"tree bench excess/absence "+trees);
        if(witness){
            check(inner>=4,"empty market core: "+inner);
            check(houses>=29,"too few inhabited frontages on representative flat site: "+houses);
            check(kit.size()>=3,"not enough distinct new houses on representative site: "+kit);
            var gaps=opposing(r);long close=gaps.stream().filter(g->g>=6&&g<=10).count();
            check(close>=9,"lost walkable facing facades 6..10 blocks apart: "+gaps);
        }
        return "homes="+houses+", R32 residential doorways="+inner+", lights="+lamps+", trees="+trees+", kit="+kit;
    }
    public static void main(String[] args){
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        check(BlueprintCatalog.byId("v07_16_weavers_jettied_close")!=null,"approved weaver control must be on test classpath");
        var land=fixture(0);
        var witness=testPlanAt(land,4248,6664,3,12345,0,0,Palette.VALLEY).orElseThrow();
        var repeat=testPlanAt(land,4248,6664,3,12345,0,0,Palette.VALLEY).orElseThrow();
        check(same(witness,repeat),"identical seed/position produced different pieces, grade, or paving");
        PlannerAudit.audit("same-coordinate-flat-fixture",witness,3,land); CityAudit.fixtures(witness);
        System.out.println("Same-coordinate synthetic witness: "+report(witness,true));
        for(int mode=0;mode<3;mode++)for(long seed:new long[]{101,105,73109}){
            var terrain=fixture(mode);var plan=testPlan(terrain,3,seed,0,mode==2?1:0,mode==2?Palette.COAST:Palette.VALLEY).orElseThrow();
            PlannerAudit.audit("ward/m"+mode+"/s"+seed,plan,3,terrain); CityAudit.fixtures(plan);
            System.out.println(mode+"/"+seed+": "+report(plan,false));
        }
    }
}
