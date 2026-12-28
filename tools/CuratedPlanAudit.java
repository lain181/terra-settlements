package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

/** Does not score art. Measures what selection actually uses after the independent review.
 * "Approved" means the exact signed-off asset; "old functional" and "legacy shell" are
 * reported separately so the reappearance of old housing cannot hide behind an asset count.
 */
public final class CuratedPlanAudit {
    static void report(String label,SettlementPlan.Result plan){
        var all=new TreeMap<String,Integer>();var res=new TreeMap<String,Integer>();var oldHomes=new TreeMap<String,Integer>();var oldPublic=new TreeMap<String,Integer>();int raw=0;var doors=new ArrayList<String>();
        for(var piece:plan.pieces()){
            if(piece.cells!=null||piece.role==SettlementPlan.COURTYARD||piece.role==SettlementPlan.DOCK||BuildingUse.streetFixture(piece.role))continue;
            var bp=BlueprintCatalog.byId(piece.blueprint);String id=bp==null?"recipe:"+BuildingUse.label(piece.role):bp.archetype();
            if(bp!=null && !bp.generates())throw new AssertionError("Quarantined asset in new plan: "+piece.blueprint);
            if(bp!=null&&bp.approved()){
                all.merge(id,1,Integer::sum);
                if(piece.resident){res.merge(id,1,Integer::sum);doors.add(id+"@"+piece.x+","+piece.y+","+piece.z);}
            }else if(piece.resident){oldHomes.merge(id,1,Integer::sum);if(bp==null)raw++;}
            else oldPublic.merge(id,1,Integer::sum);
        }
        int n=res.values().stream().mapToInt(i->i).sum(),l=oldHomes.values().stream().mapToInt(i->i).sum();
        System.out.printf("%s approved residences=%d/%d (%d different); approved all=%s; legacy residences=%s; old public/service=%s; procedural residences=%d; approved entrances=%s%n",label,n,n+l,res.size(),all,oldHomes,oldPublic,raw,doors);
    }
    public static void main(String[] args){
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        var prior=BlueprintCatalog.byId("v07_16_bakehouse_yard");
        if(prior==null||prior.generates()||!BlueprintCatalog.byId("v07_16_weavers_jettied_close").approved())throw new AssertionError("lost old save or visual veto");
        for(var p:BlueprintCatalog.all())if(p.generates() && ArchitectureReview.reviewedCollection(p.id)&&!p.approved())throw new AssertionError(p.id);
        var land=WardAudit.fixture(0);
        report("native city spot",SettlementPlan.testPlanAt(land,4248,6664,3,12345,0,0,Palette.VALLEY).orElseThrow());
        report("native village spot",SettlementPlan.testPlanAt(land,216,40,1,12345,0,0,Palette.VALLEY).orElseThrow());
        for(int mode=0;mode<3;mode++)for(long seed:new long[]{101,105,73109}){
            var sea=mode==2;var sample=SettlementPlan.testPlan(WardAudit.fixture(mode),3,seed,0,sea?1:0,sea?Palette.COAST:Palette.VALLEY).orElseThrow();
            report("city/m"+mode+"/s"+seed,sample);
        }
    }
}
