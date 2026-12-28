package dev.terrasettlements;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

/** Pure planner geometry assertions; no world mutations. */
public class PlannerAudit {
    static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    static void checkBounds(SettlementPiece p,int[] cells){
        for(int i=0;i<cells.length;i+=4){
            int u=cells[i],v=cells[i+2];
            int x=p.x+SettlementPlan.rx(u,v,p.r),z=p.z+SettlementPlan.rz(u,v,p.r);
            if(!p.getBoundingBox().isInside(new net.minecraft.core.BlockPos(x,p.y,z)))
                throw new AssertionError("blueprint clipped: "+p.blueprint+" at "+u+","+v);
        }
    }
    static void audit(String name,SettlementPlan.Result r,int tier,SettlementPlan.SiteTerrain terrain){
        var roads=new HashMap<Long,Integer>();var fields=new HashSet<Long>();int bridge=0;var houses=new ArrayList<SettlementPiece>();int civic=0,homes=0,inner=0;var uses=new HashMap<Integer,Integer>();
        for(var p:r.pieces()){
            if(p.role==SettlementPlan.ROAD){
                for(int i=0;i<p.cells.length;i+=4){roads.put(key(p.cells[i],p.cells[i+2]),p.cells[i+1]);if(p.cells[i+3]==3||p.cells[i+3]==4)bridge++;}
            }else if(p.role==TerrainWorks.FIELDS){for(int i=0;i<p.cells.length;i+=4)fields.add(key(p.cells[i],p.cells[i+2]));}
            else if(p.role!=SettlementPlan.COURTYARD){houses.add(p);uses.merge(p.role,1,Integer::sum);
                if(p.resident){homes++;if(Math.max(Math.abs(p.x-r.x()),Math.abs(p.z-r.z()))<=SettlementPlan.CORE)inner++;}
            }
        }
        var seen=new HashSet<Long>();var q=new ArrayDeque<Long>();
        q.add(key(r.x(),r.z()));seen.add(q.peek());
        while(!q.isEmpty()){
            long a=q.remove();int x=(int)(a>>32),z=(int)a;
            for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){long b=key(x+d[0],z+d[1]);if(roads.containsKey(b)&&Math.abs(roads.get(a)-roads.get(b))<=1&&seen.add(b))q.add(b);}
        }
        if(seen.size()!=roads.size())throw new AssertionError("disconnected streets");
        int door=0,outer=0,overlap=0,graded=0,maxCut=0,maxFill=0,retaining=0,minFloor=99999,maxFloor=-99999,blueprints=0;
        Set<String> designs=new HashSet<>();
        for(int i=0;i<houses.size();i++){
            var p=houses.get(i);if(!p.blueprint.isEmpty()){blueprints++;designs.add(p.blueprint);}if(p.graded&&p.grade!=null){
                graded++;minFloor=Math.min(minFloor,p.y);maxFloor=Math.max(maxFloor,p.y);
                for(int v=-3;v<=p.d+1;v++)for(int u=-p.w/2-2;u<=p.w/2+2;u++){
                    int wx=p.x+SettlementPlan.rx(u,v,p.r),wz=p.z+SettlementPlan.rz(u,v,p.r);
                    var g=terrain.column(wx,wz);int delta=g.ground()-p.y;
                    var bp=BlueprintCatalog.byId(p.blueprint);int dist=bp==null?-1:bp.distanceToFloor(u,v);
                    if(bp!=null&&dist>2&&!bp.columns.containsKey(BlueprintCatalog.key(u,v)))continue;
                    boolean rim=bp!=null?dist>=2:Math.abs(u)==p.w/2+2||v==p.d+1;
                    int allowed=rim?3:v<0?1:bp!=null&&dist>0?2:Math.abs(u)<=p.w/2&&v<p.d?1:2;
                    if(g.wet()||delta>allowed||delta< -8)throw new AssertionError("unsafe grade "+delta+" limit "+allowed);
                    maxCut=Math.max(maxCut,delta);maxFill=Math.max(maxFill,-delta);
                }
                for(int j=0;j<p.grade.length;j+=4)if(p.grade[j+3]==2&&p.grade[j+2]>0)retaining++;
            }
            if(p.resident){
                long k=key(p.x+SettlementPlan.rx(0,-1,p.r),p.z+SettlementPlan.rz(0,-1,p.r));
                if(!seen.contains(k)||Math.abs(roads.get(k)-p.y)>1)throw new AssertionError("unlinked house "+p.role);
                door++;outer=Math.max(outer,Math.max(Math.abs(p.x-r.x()),Math.abs(p.z-r.z())));
            }
            if(!p.blueprint.isEmpty()){
                checkBounds(p,BlueprintCatalog.byId(p.blueprint).blocks);
                for(int idx=0;idx<p.grade.length;idx+=4){
                    int u=p.grade[idx],v=p.grade[idx+1];
                    int x=p.x+SettlementPlan.rx(u,v,p.r),z=p.z+SettlementPlan.rz(u,v,p.r);
                    if(!p.getBoundingBox().isInside(new net.minecraft.core.BlockPos(x,p.y,z)))
                        throw new AssertionError("grade outside plot: "+p.blueprint);
                }
            }
            for(int j=i+1;j<houses.size();j++){
                var b=p.getBoundingBox();var t=houses.get(j).getBoundingBox();
                if(b.intersects(t.minX(),t.minZ(),t.maxX(),t.maxZ()))overlap++;
            }
        }
        for(long k:fields){
            if(roads.containsKey(k))throw new AssertionError("field/site overlaps road");
            int x=(int)(k>>32),z=(int)k;
            for(var p:houses){var b=p.getBoundingBox();if(x>=b.minX()&&x<=b.maxX()&&z>=b.minZ()&&z<=b.maxZ())throw new AssertionError("field overlaps building");}
        }
        if(overlap!=0)throw new AssertionError("building overlap");
        double c=SettlementPlan.CORE;double coreD=inner/(4.*c*c),outerD=(homes-inner)/(4.*Math.max(1,outer*outer-c*c));
        if(tier==3&&(houses.size()<23||homes<14||inner<5))throw new AssertionError("undersized city");
        double area=houses.stream().filter(p->p.resident).mapToInt(p->p.w*p.d).average().orElse(0);
        System.out.printf(Locale.ROOT,"%s tier=%d buildings=%d homes=%d inner=%d outer=%d routes=%d linked=%d core_density=%.5f edge_density=%.5f farm_cells=%d bridge_cells=%d mean_home_area=%.1f roles=%s graded=%d max_cut=%d max_fill=%d retaining_cols=%d floor_range=%d blueprints=%d unique_designs=%d%n",name,tier,houses.size(),homes,inner,homes-inner,roads.size(),door,coreD,outerD,fields.size(),bridge,area,uses,graded,maxCut,maxFill,retaining,maxFloor-minFloor,blueprints,designs.size());
    }
    public static void main(String[] args) {
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        for(int profile=0;profile<8;profile++){
            final int mode=profile;
            var terrain=new SettlementPlan.SiteTerrain(){
                public SettlementPlan.Surface column(int x,int z) {
                    int h=switch(mode){
                        case 0->80;
                        case 1->80+(int)Math.floor(z*.11+3*Math.sin(x/23.));
                        case 2->80+(int)Math.floor(z*.10+2*Math.cos(x/27.));
                        case 4->82;
                        case 5->100+(int)Math.floor(z*.42+5*Math.sin(x/22.));
                        case 6->110+3*Math.floorDiv(z,11)+Math.clamp(Math.floorMod(z,11)-8,0,2)+(int)Math.floor(2*Math.sin(x/18.));
                        case 7->250+z*3;
                        default->80+(int)Math.floor(z*.24+5*Math.sin(x/15.));
                    };
                    if(mode==4&&x>=24&&x<=31)return new SettlementPlan.Surface(76,80);
                    if(mode==2&&z>=52)return new SettlementPlan.Surface(65,84);
                    return new SettlementPlan.Surface(h,h);
                }
                public boolean marine(int x,int y,int z){return mode==2&&z>52;}
                public int maxY(){return 703;}
            };
            for(int t=0;t<4;t++){
                var found=SettlementPlan.testPlan(terrain,t,12345,0,mode==2?1:0,Palette.VALLEY);
                if(found.isPresent()){if(mode==7)throw new AssertionError("uninhabitable cliff accepted");audit("profile"+profile,found.get(),t,terrain);}
                else System.out.printf("profile%d tier=%d rejected%n",profile,t);
            }
        }
    }
}
