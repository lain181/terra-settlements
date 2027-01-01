package dev.terrasettlements;

import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;

/** Survey vacant land in the street frame. Coarse cells rank proposals only.
 * Actual road slices, lot footprints, foundations and access are checked at
 * full resolution by Planner, including narrow streams missed here. */
final class PlainGrowth {
    record Run(int u,int v,int du,int dv,int length,int bend,int score,long tie) {
        int endU(){return u+du*length+dv*bend;}
        int endV(){return v+dv*length-du*bend;}
    }
    private static final int R=132, W=2*R+1, N=33, C=16;
    private static final int[][] DIR={{1,0},{-1,0},{0,1},{0,-1}};
    private final int[] height=new int[N*N];
    private final boolean[] joined=new boolean[N*N];
    private final byte[] occupied=new byte[W*W];
    private final int cx,cz,axis;
    private int area;
    private static int cell(int u,int v){return C+Math.clamp((u+4)>>3,-C,C)+N*(C+Math.clamp((v+4)>>3,-C,C));}
    private static int index(int u,int v){return u+R+(v+R)*W;}
    private static boolean inside(int u,int v){return Math.abs(u)<=R&&Math.abs(v)<=R;}
    private int U(int x,int z){return rx(x-cx,z-cz,-axis);}
    private int V(int x,int z){return rz(x-cx,z-cz,-axis);}

    interface Boundary { boolean open(int x,int z); }
    PlainGrowth(SiteTerrain land,int x,int z,int axis,Boundary boundary){
        this.cx=x;this.cz=z;this.axis=axis;
        boolean[] usable=new boolean[N*N];
        int centre=land.ground(x,z);
        for(int j=0;j<N;j++)for(int i=0;i<N;i++){
            int u=(i-C)*8,v=(j-C)*8,k=j*N+i;
            int wx=x+rx(u,v,axis),wz=z+rz(u,v,axis);
            Surface s=land.column(wx,wz);height[k]=s.ground();
            usable[k]=!s.wet()&&Math.abs(height[k]-centre)<=18&&boundary.open(wx,wz);
        }
        int first=C*N+C;if(!usable[first])return;
        int[] queue=new int[N*N];int head=0;
        joined[first]=true;queue[area++]=first;
        while(head<area){
            int k=queue[head++],i=k%N,j=k/N;
            for(var d:DIR){
                int a=i+d[0],b=j+d[1],q=b*N+a;
                if(a<0||b<0||a>=N||b>=N||!usable[q]||joined[q]||Math.abs(height[k]-height[q])>3)continue;
                int u=4*(i+a-2*C),v=4*(j+b-2*C);
                var m=land.column(x+rx(u,v,axis),z+rz(u,v,axis));
                if(m.wet()||Math.abs(height[k]-m.ground())>2||Math.abs(height[q]-m.ground())>2)continue;
                joined[q]=true;queue[area++]=q;
            }
        }
    }

    private void mark(int x,int z,byte what){
        int u=U(x,z),v=V(x,z);
        if(inside(u,v))occupied[index(u,v)]=what;
    }
    private void reserve(SettlementPiece b){
        var box=b.getBoundingBox();
        for(int x=box.minX();x<=box.maxX();x++)for(int z=box.minZ();z<=box.maxZ();z++)mark(x,z,(byte)2);
    }
    private boolean open(int u,int v,int roadHeight){
        if(!inside(u,v)||occupied[index(u,v)]!=0)return false;
        int k=cell(u,v);
        return joined[k]&&Math.abs(height[k]-roadHeight)<=2;
    }
    // A long road is useful only where at least one of its banks can
    // support a genuine plot. Vary the offset to follow a curving shelf.
    private Run survey(Node start,int du,int dv,int drift,long salt){
        int u=start.u(),v=start.v(),base=du*u+dv*v;
        if(base<14||base>=110||occupied[index(u,v)]!=1)return null;
        int limit=Math.min(78,R-5-base),value=0,last=0,net=0,blocks=0,score=0;
        for(int step=1;step<=limit;step++){
            int offset=Math.round((float)step*drift/limit);
            int a=u+du*step+dv*offset,b=v+dv*step-du*offset;
            if(!inside(a,b)||!joined[cell(a,b)])break;
            int state=occupied[index(a,b)];
            if(state==2||state==1&&step>5)break;
            if(step%4!=0)continue;
            int land=height[cell(a,b)],banks=0;
            for(int side:new int[]{-1,1}){
                if(open(a+dv*side*6,b-du*side*6,land)&&open(a+dv*side*13,b-du*side*13,land))banks++;
            }
            value+=banks==0?-5:banks==1?4:9;
            if(banks>0){
                blocks+=banks;
                if(value>score){score=value;last=step;net=offset;}
            }
        }
        if(last<20||last+base<72||blocks<6)return null;
        return new Run(u,v,du,dv,last,net,score+Math.min(base+last,125)/4-Math.abs(net)/2,salt);
    }
    List<Run> rank(List<Lane> lanes,Collection<Cell> roads,Collection<Cell> fields,
                   List<SettlementPiece> buildings,List<SettlementPiece> fixtures,long seed){
        if(area<220)return List.of();
        for(var c:roads)mark(c.x(),c.z(),(byte)(c.style()>2?2:1));
        for(var c:fields)mark(c.x(),c.z(),(byte)2);
        buildings.forEach(this::reserve);fixtures.forEach(this::reserve);
        var bids=new ArrayList<Run>();
        for(var lane:lanes){
            var path=lane.nodes();
            for(int i=path.size()-1;i>=0;i-=5){
                Node n=path.get(i);
                if(!inside(n.u(),n.v()))continue;
                for(var d:DIR){
                    long salt=seed^(n.u()*0x9e3779b97f4a7c15L)^(n.v()*0x632be59bd9b4e019L);
                    Run best=null;
                    for(int drift:new int[]{0,6,-6,12,-12}){
                        var r=survey(n,d[0],d[1],drift,salt);
                        if(r!=null&&(best==null||r.score()>best.score()))best=r;
                    }
                    if(best!=null)bids.add(best);
                }
            }
        }
        bids.sort(Comparator.comparingInt(Run::score).reversed().thenComparingLong(Run::tie));
        var selected=new ArrayList<Run>();
        for(var r:bids){
            boolean close=false;
            for(var p:selected)if(Math.abs(p.endU()-r.endU())+Math.abs(p.endV()-r.endV())<15){close=true;break;}
            if(!close)selected.add(r);
            if(selected.size()>=24)break;
        }
        return selected;
    }
    // Multi-source walking search from the far half of a new lane. Only a
    // short path through unclaimed, dry ground may connect existing streets.
    // Reserved building boxes include overhangs and the full grade skirt.
    List<Node> passage(SiteTerrain land,Lane lane,Map<Long,Cell> roads,
                       List<SettlementPiece> homes,List<SettlementPiece> fixtures){
        homes.forEach(this::reserve);
        fixtures.forEach(this::reserve);
        int[] from=new int[W*W],queue=new int[W*W];
        byte[] depth=new byte[W*W];
        int[] y=new int[W*W];
        int head=0,tail=0;
        var path=lane.nodes();
        for(int i=path.size()-1;i>=path.size()/2;i--){
            Node a=path.get(i);
            for(int off=-lane.width();off<=lane.width();off++){
                int u=a.u()+(lane.horizontal()?0:off),v=a.v()+(lane.horizontal()?off:0);
                if(!inside(u,v)||Math.max(Math.abs(u),Math.abs(v))<70)continue;
                var c=roads.get(key(u,v));
                if(c==null||c.style()>2)continue;
                int k=index(u,v);if(from[k]!=0)continue;
                from[k]=-1;queue[tail++]=k;y[k]=c.y();
            }
        }
        int limit=2200;
        while(head<tail&&limit-->0){
            int k=queue[head++],u=k%W-R,v=k/W-R;
            if(depth[k]>=46)continue;
            for(var d:DIR){
                int a=u+d[0],b=v+d[1];
                if(!inside(a,b)||!joined[cell(a,b)])continue;
                int q=index(a,b);
                if(from[q]!=0||occupied[q]==2)continue;
                var dest=roads.get(key(a,b));
                if(dest!=null){
                    if(depth[k]<12||dest.style()>2||Math.abs(dest.y()-y[k])>1)continue;
                    var route=new ArrayList<Node>();route.add(new Node(a,b,dest.y()));
                    for(int t=k;t>=0;t=from[t]-1)route.add(new Node(t%W-R,t/W-R,y[t]));
                    Collections.reverse(route);
                    return route;
                }
                int wx=cx+rx(a,b,axis),wz=cz+rz(a,b,axis);
                var s=land.column(wx,wz);
                if(s.wet()||Math.abs(s.ground()-y[k])>1)continue;
                // Don't turn while climbing two consecutive risers.
                if(depth[k]>0&&s.ground()!=y[k]&&y[k]!=y[from[k]-1]&&q-k!=k-(from[k]-1))continue;
                from[q]=k+1;depth[q]=(byte)(depth[k]+1);y[q]=s.ground();queue[tail++]=q;
            }
        }
        return List.of();
    }
    private long key(int u,int v){
        int x=cx+rx(u,v,axis),z=cz+rz(u,v,axis);
        return (long)x<<32^(z&0xffffffffL);
    }
    // Unlike the first outward survey, a later ward may turn into a dry
    // side valley or go back along a shelf behind the existing high street.
    List<Run> districts(List<Lane> lanes,Collection<Cell> roads,Collection<Cell> fields,
                        List<SettlementPiece> buildings,List<SettlementPiece> fixtures,long seed,
                        SettlementHistory h){
        if(area<170)return List.of();
        for(var c:roads)mark(c.x(),c.z(),(byte)(c.style()>2?2:1));
        for(var c:fields)mark(c.x(),c.z(),(byte)2);
        buildings.forEach(this::reserve);fixtures.forEach(this::reserve);
        var bids=new ArrayList<Run>();
        for(var lane:lanes){
            var path=lane.nodes();
            for(int j=path.size()-1;j>=0;j-=4){
                Node n=path.get(j);int u=n.u(),v=n.v();
                if(!inside(u,v)||occupied[index(u,v)]!=1||Math.max(Math.abs(u),Math.abs(v))<19)continue;
                for(int[] d:DIR){
                    int du=d[0],dv=d[1];
                    long tie=seed^(u*0x9e3779b97f4a7c15L)^(v*0x632be59bd9b4e019L)^du*29L^dv*211L;
                    int span=Math.min(93,126-u*du-v*dv);
                    if(span<16)continue;
                    // The old straight-first score always won on level ground.
                    // Aim minor streets toward a specific destination, not parallel
                    // to the preceding parcel. Keep a royal highway straight.
                    var dest=switch(h.wardAt(u+du*28,v+dv*28)){
                        case YARD->h.workyard(); case CROFT->h.crofts();
                        case EXCHANGE->h.exchange(); case OLD->h.oldTown();};
                    int want=Math.clamp((dest.u()-u)*dv-(dest.v()-v)*du,-15,15);
                    if(h.charter()==SettlementHistory.Charter.CROWN&&lane.district()==TRADE&&lane.width()>=2)want=0;
                    Run best=null;
                    for(int bend:new int[]{0,7,-7,15,-15}){
                        int score=0,top=0;
                        for(int t=1;t<=span;t++){
                            int drift=Math.round(bend*(float)t/span);
                            int a=u+t*du+dv*drift,b=v+t*dv-du*drift;
                            if(!inside(a,b)||!joined[cell(a,b)])break;
                            byte state=occupied[index(a,b)];
                            if(state==2||state==1&&t>5)break;
                            if(t%3!=0)continue;
                            int y=height[cell(a,b)],banks=0;
                            for(int s:new int[]{-1,1}){
                                if(open(a+dv*s*5,b-du*s*5,y)&&open(a+dv*s*10,b-du*s*10,y))banks++;
                            }
                            score+=banks==2?8:banks==1?3:-4;
                            if(t<18||score<=top)continue;
                            top=score;
                            int val=score+Math.max(0,48-h.workyard().distance(a,b))/3+
                                    Math.max(0,55-h.exchange().distance(a,b))/4-Math.abs(drift)/3;
                            // Different civic priorities compete for the same
                            // dry land. A charter may influence rank, never fit.
                            // Practical frontage, depth and slope still win. The
                            // pull is strongest at actual, well-surveyed endpoints.
                            int desired=Math.round(want*Math.min(1f,t/52f));
                            val-=Math.abs(drift-desired)*2;
                            var patron=h.charter();
                            if(patron==SettlementHistory.Charter.GUILD)val+=Math.max(0,42-h.workyard().distance(a,b)/2);
                            if(patron==SettlementHistory.Charter.COMMONS)val+=Math.max(0,47-h.crofts().distance(a,b)/2);
                            if(patron==SettlementHistory.Charter.CUSTOMS)val+=Math.max(0,40-h.exchange().distance(a,b)/2);
                            if(patron==SettlementHistory.Charter.MARCH)val+=Math.max(Math.abs(a),Math.abs(b))/6;
                            if(patron==SettlementHistory.Charter.CROWN&&want==0)val+=drift==0?10:0;
                            if(best==null||val>best.score())best=new Run(u,v,du,dv,t,drift,val,tie);
                        }
                    }
                    if(best!=null&&best.score()>=15)bids.add(best);
                }
            }
        }
        bids.sort(Comparator.comparingInt(Run::score).reversed().thenComparingLong(Run::tie));
        var selected=new ArrayList<Run>();
        for(var r:bids){
            boolean near=false;
            for(var c:selected)if(Math.abs(c.endU()-r.endU())+Math.abs(c.endV()-r.endV())<12){near=true;break;}
            if(!near)selected.add(r);
            if(selected.size()>=26)break;
        }
        return selected;
    }
}
