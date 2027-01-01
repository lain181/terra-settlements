package dev.terrasettlements;

import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;

/** A route belongs to one settlement. All addresses are local to its actual
 * street plan. Final bearings and the edition are stored in the piece seed so
 * that visiting the last stop first never depends on which chunks were built. */
final class Chronicle {
    static final String PREFIX="v29_story_";
    record Address(Node n,boolean horizontal,int side,int width,int score,long salt) {}
    static String id(SettlementHistory h,String region,int step){
        String detail=step==0?h.origin().name():step==1?h.economy().name():h.charter().name();
        // Each post rules out one receiver. The last number is the live
        // human line. Persist the choice in the model ID, independent of
        // chunk order and the direction bits in the old city seed.
        int roll=Math.floorMod(Objects.hash(h.origin().ordinal(),h.economy().ordinal(),
                h.charter().ordinal(),h.oldTown().u(),h.workyard().v(),region),6);
        int gate=1+roll%3,stall=1+(roll%3+1+roll/3)%3;
        int mark=step==0?gate:step==1?stall:6-gate-stall;
        return PREFIX+step+"_"+detail.toLowerCase(Locale.ROOT)+"_"+region+"_n30"+mark;
    }
    static int edition(SettlementHistory h,long identity){
        // A city gets one of eight dossiers for its founding landscape.
        // Old pieces occupy slots 0..35, with arbitrary upper seed bits.
        int series=(int)((identity^(identity>>>29)^h.economy().ordinal()^h.stages())&7);
        return encode(series*9+h.origin().ordinal());
    }
    static int encode(int issue){
        if(issue<0||issue>=72)throw new IllegalArgumentException("Invalid dossier");
        return 36+issue%18+((issue/18)<<6);
    }
    private static int dossier(long seed){
        int slot=(int)((seed>>>3)&63L);
        if(slot<36||slot>=54)return -1;
        return slot-36+18*(int)((seed>>>9)&3);
    }
    static int bearing(int dx,int dz){
        // 0 is north. World Z increases towards the south.
        return Math.floorMod((int)Math.round(Math.atan2(dx,-dz)*4/Math.PI),8);
    }
    static long stamp(long base,int edition,int arrow){
        long mask=edition<36?511L:2047L;
        return (base&~mask)|((long)edition<<3)|(arrow&7L);
    }
    static String loot(String ordinary,SettlementPiece p){
        if(!p.blueprint.startsWith(PREFIX))return ordinary;
        int step=p.blueprint.charAt(PREFIX.length())-'0';
        int edition=(int)((p.seed>>>3)&63L);
        if(step<0||step>2)return ordinary;
        int compass=step==2?0:(int)(p.seed&7L);
        if(edition>=36){
            int issue=dossier(p.seed);
            return mark(p.blueprint)==0||issue<0?ordinary:"underseal/c"+issue+"_"+step+"_"+compass;
        }
        String folder=mark(p.blueprint)==0?"chronicles/":"nightwatch/";
        return folder+"c"+edition+"_"+step+"_"+compass;
    }
    private static int mark(String id){
        if(!id.startsWith(PREFIX)||!id.startsWith("_n30",id.length()-5))return 0;
        int n=id.charAt(id.length()-1)-'0';
        return n>=1&&n<=3?n:0;
    }
    // Ground-floor record, three reels and one hidden cylinder.
    private static int receiver(int u,int h,int v){
        if(h==5&&v==4&&u>=-1&&u<=1)return u+2;
        return u==0&&h==7&&v==5?4:0;
    }
    static boolean stocked(boolean selected,SettlementPiece p,int u,int h,int v){
        if(mark(p.blueprint)==0)return selected;
        if(u==-1&&h==1&&v==1)return true;
        return p.blueprint.startsWith(PREFIX+"2_")&&receiver(u,h,v)>0;
    }
    static String loot(String ordinary,SettlementPiece p,int u,int h,int v){
        int live=mark(p.blueprint);
        int line=receiver(u,h,v);
        if(live==0||line==0||!p.blueprint.startsWith(PREFIX+"2_"))return loot(ordinary,p);
        int edition=(int)((p.seed>>>3)&63L);
        int voice=line==4?3:Math.floorMod(line-live,3);
        if(edition>=36){
            int issue=dossier(p.seed);
            return issue<0?ordinary:"underseal/r"+issue+"_"+voice;
        }
        return "nightwatch/r"+edition+"_"+voice;
    }
    static List<Address> addresses(List<Lane> lanes,SettlementHistory h,int step,
                                  List<Node> selected,long seed,int radius){
        var result=new ArrayList<Address>();
        var aim=step==0?h.oldTown():step==1?h.workyard():h.exchange();
        for(var lane:lanes){
            var ns=lane.nodes();
            for(int j=1;j<ns.size()-1;j+=2){
                Node n=ns.get(j);
                for(int s:new int[]{-1,1}){
                    int extent=lane.width()+6;
                    int u=n.u()+(lane.horizontal()?0:s*extent),v=n.v()+(lane.horizontal()?s*extent:0);
                    int r=Math.max(Math.abs(u),Math.abs(v));
                    if(r<9||r>radius-4)continue;
                    int nearest=999;
                    for(var a:selected)nearest=Math.min(nearest,Math.abs(a.u()-u)+Math.abs(a.v()-v));
                    if(nearest<27)continue;
                    long salt=seed^(u*0x7f4a7c159e3779b9L)^(v*0x632be59bd9b4e019L);
                    int cost=aim.distance(u,v)*2+Math.floorMod(salt^(salt>>>26),13);
                    if(step==0)cost+=r+Math.max(0,2-lane.width())*9;
                    if(step==1)cost+=Math.max(0,38-r)*3;
                    if(step==2)cost+=Math.max(0,52-r)*4+Math.max(0,51-nearest)*3;
                    result.add(new Address(n,lane.horizontal(),s,lane.width(),cost,salt));
                }
            }
        }
        result.sort(Comparator.comparingInt(Address::score).thenComparingLong(Address::salt));
        return result;
    }
    // Walk only the connected pavement. Penalize backtracking on the
    // preceding leg so two routes prefer opposite sides of a broad street.
    private record Visit(long key,int cost){}
    private static List<Cell> path(Map<Long,Cell> roads,Cell from,Cell to,Set<Long> previous){
        var queue=new PriorityQueue<>(Comparator.comparingInt(Visit::cost).thenComparingLong(Visit::key));
        var distance=new HashMap<Long,Integer>();
        var parent=new HashMap<Long,Long>();
        long first=StreetWorks.key(from.x(),from.z()),end=StreetWorks.key(to.x(),to.z());
        distance.put(first,0);queue.add(new Visit(first,0));
        while(!queue.isEmpty()){
            var v=queue.poll();
            if(v.cost!=distance.get(v.key))continue;
            if(v.key==end){
                var route=new ArrayList<Cell>();
                for(long k=end;;k=parent.get(k)){
                    route.add(roads.get(k));
                    if(k==first)break;
                }
                Collections.reverse(route);
                return route;
            }
            Cell a=roads.get(v.key);
            for(int i=0;i<4;i++){
                long k=StreetWorks.key(a.x()+StreetWorks.DX[i],a.z()+StreetWorks.DZ[i]);
                Cell b=roads.get(k);
                if(b==null||StreetWorks.rail(b)||Math.abs(b.y()-a.y())>1)continue;
                int cost=v.cost+5+(previous.contains(k)?2:0)+(b.y()==a.y()?0:1);
                if(cost>=distance.getOrDefault(k,Integer.MAX_VALUE))continue;
                distance.put(k,cost);parent.put(k,v.key);queue.add(new Visit(k,cost));
            }
        }
        return List.of();
    }
    static void inlay(Map<Long,Cell> roads,List<SettlementPiece> lots,Map<Long,Byte> marks,int x,int z){
        var stops=new Cell[4];
        for(var b:lots)if(b.blueprint.startsWith(PREFIX)){
            int step=b.blueprint.charAt(PREFIX.length())-'0';
            stops[step+1]=roads.get(StreetWorks.key(b.x+rx(0,-1,b.r),b.z+rz(0,-1,b.r)));
        }
        if(stops[1]==null||stops[2]==null||stops[3]==null)return;
        stops[0]=roads.values().stream().filter(c->c.style()<=2).min(
                Comparator.comparingInt(c->Math.abs(x-c.x())+Math.abs(z-c.z()))).orElseThrow();
        var previous=new HashSet<Long>();
        var paint=new LinkedHashMap<Long,Byte>();
        for(int leg=0;leg<3;leg++){
            var route=path(roads,stops[leg],stops[leg+1],previous);
            if(route.isEmpty())return;
            int last=-4;
            for(int i=0;i<route.size();i++){
                Cell c=route.get(i);
                long k=StreetWorks.key(c.x(),c.z());
                previous.add(k);
                if(c.style()>2||paint.containsKey(k)||Math.max(Math.abs(x-c.x()),Math.abs(z-c.z()))<=2)continue;
                boolean flat=true;
                for(int d=0;d<4;d++){
                    var n=StreetWorks.neighbor(roads,c,d,1);
                    if(n!=null&&n.style()<=3&&n.y()==c.y()-1){flat=false;break;}
                }
                if(!flat)continue;
                boolean turn=i>0&&i<route.size()-1&&route.get(i-1).x()!=route.get(i+1).x()
                        &&route.get(i-1).z()!=route.get(i+1).z();
                if(i-last>=4||turn&&i-last>=2||i==route.size()-1){
                    paint.put(k,(byte)(10+leg));last=i;
                }
            }
        }
        marks.putAll(paint);
    }
    private Chronicle(){}
}
