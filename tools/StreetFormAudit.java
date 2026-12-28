package dev.terrasettlements;

import com.google.gson.Gson;
import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

/** Exercise the normal planner, including fallbacks and rotated coastlines. */
public class StreetFormAudit {
    static SettlementPlan.SiteTerrain terrain(int profile,int axis) {
        return new SettlementPlan.SiteTerrain() {
            public SettlementPlan.Surface column(int x,int z){
                int u=SettlementPlan.rx(x,z,-axis),v=SettlementPlan.rz(x,z,-axis);
                int y=82;
                if(profile==1 && v>=40+Math.round(9*Math.cos(u/18.0)))return new SettlementPlan.Surface(74,80);
                if(profile==2 && u>=20 && u<=28)return new SettlementPlan.Surface(76,80);
                if(profile==5)y+=Math.floor(15*Math.exp(-(u*u+v*v)/2500.0));
                if(profile==3)y+=Math.floor(.30*v+4*Math.sin(u/19.0));
                if(profile==4 && v<=-38+Math.round(7*Math.sin(u/17.0)))return new SettlementPlan.Surface(74,80);
                return new SettlementPlan.Surface(y,y);
            }
            public boolean marine(int x,int y,int z){return (profile==1||profile==4)&&column(x,z).wet();}
            public int maxY(){return 703;}
        };
    }
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var out=Path.of(args[0]);
        Files.createDirectories(out);
        var gson=new Gson();
        var forms=new TreeSet<String>();
        for(int profile=0;profile<6;profile++){
            for(long seed:profile==0?new long[]{1,2,3,4,5,6,7,8,9,10}:new long[]{1,2,3,4}){
                int axis=profile==0?0:(int)(seed-1);
                int coast=profile==1?1:profile==4?-1:0;
                var world=terrain(profile,axis);
                var plan=SettlementPlan.testPlan(world,3,seed,axis,coast,Palette.VALLEY).orElseThrow();
                PlannerAudit.audit(plan.form(),plan,3,world);
                var m=MorphologyAudit.metrics(plan,world,3,profile,seed);
                m.put("axis",axis);
                forms.add(plan.form());
                if(profile==1 || profile==4){
                    if(!plan.form().equals("HARBOUR") || plan.pieces().stream().noneMatch(p->p.role==SettlementPlan.DOCK))
                        throw new AssertionError("harbour missing dock");
                }
                if(profile==2 && !plan.form().equals("CROSSING"))throw new AssertionError("lost river crossing");
                if(profile==5 && !plan.form().equals("HILLTOP"))throw new AssertionError("lost hilltop");
                if(seed==1){
                    var again=SettlementPlan.testPlan(world,3,seed,axis,coast,Palette.VALLEY).orElseThrow();
                    var repeated=MorphologyAudit.metrics(again,world,3,profile,seed);
                    repeated.put("axis",axis);
                    if(!gson.toJson(m).equals(gson.toJson(repeated)))throw new AssertionError("plan changed on repeat");
                }
                if(plan.form().equals("CROSSING")&&plan.pieces().stream().noneMatch(p->{
                    if(p.role!=SettlementPlan.ROAD)return false;
                    for(int i=3;i<p.cells.length;i+=4)if(p.cells[i]==TerrainWorks.BRIDGE)return true;
                    return false;
                }))throw new AssertionError("no bridge");
                Files.writeString(out.resolve("p"+profile+"-s"+seed+".json"),gson.toJson(m));
            }
        }
        System.out.println("Forms: "+forms);
        if(!forms.containsAll(List.of("OLD_TOWN","FORK","GRID","HILLTOP","HILLSIDE","CROSSING","HARBOUR")))
            throw new AssertionError("missing forms "+forms);
    }
}
