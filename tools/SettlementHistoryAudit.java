package dev.terrasettlements;

import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;

/** Exercises actual catalogue, selection, pieces and geometry; only the supplied
 * height functions are synthetic. Arguments: number of complete plans to sample;
 * optional "quick" skips the (slower) same-plan repeat checks. These are not /tp coordinates. */
public final class SettlementHistoryAudit {
    static final long[] SEEDS={654,12345,88599380,90693293,708788};
    static final int C=168;
    static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
    static long id(long world){return mix(world ^ (((long)C<<32)^C) ^ 0x432510a04dc4bfa5L);}
    // 0=plain, 1=marine bay, 2=river, 3=woodland, 4=rocky pass, 5=cliff,
    // 6=drowned negative, 7=lake, 8=inland shelf with unbuildable corners.
    static SiteTerrain land(int mode){
        return new SiteTerrain(){
            public Surface column(int wx,int wz){
                int u=wx-C,v=wz-C;
                int h=switch(mode){
                    case 4->108+(int)Math.floor(v*.27+3*Math.sin(u/24.));
                    case 5->240+u*4+v;
                    case 8->81+(int)Math.floor(v*.06+2.7*Math.sin(u/36.)+1.6*Math.cos(v/18.));
                    default->80;
                };
                boolean wet=switch(mode){
                    case 1->v>=35+Math.floor(4*Math.sin(u/32.));
                    case 2->u>=22&&u<=40; case 6->true;case 7->v>=40;
                    case 8->u>76&&v< -55;default->false;
                };
                return wet?new Surface(74,80):new Surface(h,h);
            }
            public boolean marine(int x,int y,int z){return mode==1&&column(x,z).wet();}
            public int maxY(){return 511;}
        };
    }
    static Palette palette(int mode){return switch(mode){case 1->Palette.COAST;case 3->Palette.TAIGA;case 4,5->Palette.ALPINE;default->Palette.VALLEY;};}
    static void req(boolean value,String what){if(!value)throw new AssertionError(what);}
    static void demographics(){
        var origins=new HashSet<>();var economies=new HashSet<>();var charters=new HashSet<>();var versions=new HashSet<>();var oldSectors=new HashSet<>();
        long checks=0;int comparable=0;
        for(int mode:new int[]{0,1,2,3,4,7,8})for(int tier=0;tier<4;tier++)for(int s=0;s<128;s++){
            var t=land(mode);int axis=s%2;long seed=s<5?SEEDS[s]:s;
            var h=SettlementHistory.inspect(t,C,C,tier,axis,palette(mode),id(seed));
            var h2=SettlementHistory.inspect(t,C,C,tier,axis,palette(mode),id(seed));req(h.equals(h2),"unstable charter");
            if(tier<=1)req(h.stages()<=3,"early rural settlement claimed late expansion");
            if(tier==3&&mode==1)req(h.origin()==SettlementHistory.Origin.HAVEN,"marine misclassified");
            if(tier==3&&mode==2)req(h.origin()==SettlementHistory.Origin.FERRY,"river misclassified");
            if(tier==3&&mode==7)req(h.origin()==SettlementHistory.Origin.LAKESHORE,"inland shore has a marine origin");
            if((mode==0||mode==3||mode==4))req(!h.waterFirst(),"false inland harbour");
            for(var a:List.of(h.oldTown(),h.exchange(),h.workyard(),h.crofts()))
                req(!t.column(C+rx(a.u(),a.v(),axis),C+rz(a.u(),a.v(),axis)).wet(),"underwater ward anchor");
            if(tier>=2){
                int uw=h.workyard().u(),vw=h.workyard().v();
                req(h.wardAt(uw,vw)==SettlementHistory.Ward.YARD,"yard lost");req(h.district(uw,vw,QUIET)==CRAFT,"yard street failed");
                req(h.useBias(SettlementHistory.Ward.YARD,h.studioRole())<0,"specialization has no action");
                comparable++;
            }
            if(tier==3){versions.add(h);oldSectors.add(Integer.signum(h.oldTown().u())*3+Integer.signum(h.oldTown().v()));}
            origins.add(h.origin());economies.add(h.economy());charters.add(h.charter());checks++;
        }
        req(origins.size()>=8&&economies.size()>=7&&charters.size()>=6&&oldSectors.size()>=6,"collapsed styles");
        System.out.printf("charters=%d origins=%d economies=%d charters/forms=%d distinct-city-histories=%d old-core-sectors=%d functional-yard-checks=%d%n",checks,origins.size(),economies.size(),charters.size(),versions.size(),oldSectors.size(),comparable);
    }
    static long fingerprint(Result plan){
        long sum=961748941;
        for(var b:plan.pieces()){
            for(long i:new long[]{b.x,b.y,b.z,b.r,b.role,b.seed,b.blueprint.hashCode(),Arrays.hashCode(b.cells),Arrays.hashCode(b.grade)})sum=mix(sum^i);
        }
        return sum;
    }
    static void sample(int n,boolean repeat){
        var accepted=new int[4];var declined=new int[4];int[] low={999,999,999,999},high={0,0,0,0};long[] time=new long[n];
        long doorways=0,allPieces=0;var snapshots=new HashSet<Long>();int repeatChecks=0,controls=0;
        for(int i=0;i<n;i++){
            int tier=i<5?new int[]{3,2,1,3,0}[i] : i<17?3:i<42?2:i%3==0?1:0;
            int mode=i<5?new int[]{0,0,0,4,0}[i] : new int[]{0,1,2,3,4,7,8}[i%7];
            long world=i<5?SEEDS[i]:mix((long)i*1973);
            int axis=i<5?0:i%2;
            var t=land(mode);long start=System.nanoTime();
            var out=testPlanAt(t,C,C,tier,world,axis,mode==1||mode==7?(axis==0?1:0):0,palette(mode));
            time[i]=(System.nanoTime()-start)/1000000;
            if(out.isEmpty()){declined[tier]++;continue;}
            Result r=out.orElseThrow();int homes=0,households=0;
            Map<Long,Integer> roads=new HashMap<>();
            for(var b:r.pieces())if(b.role==ROAD)
                for(int j=0;j<b.cells.length;j+=4)roads.put(((long)b.cells[j]<<32)^(b.cells[j+2]&0xffffffffL),b.cells[j+1]);
            for(var b:r.pieces()){
                if(!b.resident)continue;households++;
                long door=((long)(b.x+rx(0,-1,b.r))<<32)^((b.z+rz(0,-1,b.r))&0xffffffffL);
                Integer road=roads.get(door);req(road!=null&&Math.abs(road-b.y)<=1,"orphan household entrance "+world);
                var bp=BlueprintCatalog.byId(b.blueprint);req(bp==null||bp.generates(),"blacklisted model");
                homes++;
            }
            long hash=fingerprint(r);req(snapshots.add(hash),"identical complete town from different seeds");
            low[tier]=Math.min(low[tier],homes);high[tier]=Math.max(high[tier],homes);
            if(i<5&&repeat){
                var r2=testPlanAt(t,C,C,tier,world,axis,0,palette(mode));req(r2.isPresent()&&WardAudit.same(r,r2.get()),"repeat "+world);
                repeatChecks++;
            }
            if(i<5)System.out.printf(Locale.ROOT,"witness seed=%d tier=%d terrain=%d homes=%d pieces=%d gradient=%.4f hash=%016x ms=%d%n",world,tier,mode,homes,r.pieces().size(),coreGradient(r,t),hash,time[i]);
            accepted[tier]++;doorways+=households;allPieces+=r.pieces().size();
        }
        // Impossible terrain must reject rather than promote a fake district.
        for(int mode:new int[]{5,6})for(long world:SEEDS){req(testPlanAt(land(mode),C,C,3,world,0,0,palette(mode)).isEmpty(),"accepted impossible "+mode+" / "+world);controls++;}
        Arrays.sort(time);System.out.println("full-plans="+n+" accepted="+Arrays.toString(accepted)+" refused="+Arrays.toString(declined)+" all-pieces="+allPieces+" linked-doors="+doorways+" homes-min="+Arrays.toString(low)+" max="+Arrays.toString(high)+" full-repeat-checks="+repeatChecks+" impossible-rejected="+controls+" latency-ms median/p95/max="+time[n/2]+"/"+time[Math.min(n-1,n*95/100)]+"/"+time[n-1]);
    }
    public static void main(String[] args){
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();demographics();
        if(args.length>0&&Integer.parseInt(args[0])>0)sample(Integer.parseInt(args[0]),args.length==1);
    }
}
