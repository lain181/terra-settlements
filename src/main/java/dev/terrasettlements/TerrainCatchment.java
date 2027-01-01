package dev.terrasettlements;

import java.util.Arrays;
import java.util.Comparator;
import java.util.PriorityQueue;
import static dev.terrasettlements.SettlementPlan.*;

/** Public land reachable from the market. A coarse walking-cost graph shapes
 * proposals, not blocks: exact doors, foundations, water, bridges and roads
 * still have their independent checks. No chunk loads or global seed caches. */
final class TerrainCatchment {
    static final int STEP=12, MAX=132, INF=16384;
    private static final int[][] D={{1,0},{0,1},{-1,0},{0,-1},{1,1},{-1,1},{1,-1},{-1,-1}};
    private record Visit(int k, double cost){}
    private final int h,n,radius,span;
    private final short[] grid;
    private final int[] dryHeight;
    private final boolean[] wet;
    private final double[] dist;
    private static long bits(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
    private static double phase(long v){return ((bits(v)>>>11)*0x1.0p-53)*2*Math.PI;}

    TerrainCatchment(SiteTerrain land,int x,int z,int tier,int axis,long identity){
        // Entire 23x23 maximum grid remains within the native 8-chunk reference area.
        h=new int[]{5,7,9,11}[tier];n=h*2+1;radius=h*STEP;span=2*radius+1;
        dryHeight=new int[n*n];wet=new boolean[n*n];dist=new double[n*n];
        int cy=land.ground(x,z); double xx=0,xz=0,zz=0;
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            int u=(i-h)*STEP,v=(j-h)*STEP,k=i+n*j;
            Surface s=land.column(x+u,z+v);dryHeight[k]=s.ground();wet[k]=s.wet();
            // The useful direction is the real valley or watershed, not the
            // bounding rectangle of the structure start.
            if(s.wet()||u*u+v*v>radius*radius)continue;
            double w=1.0/(1+Math.pow(Math.abs(s.ground()-cy)/7.0,2));
            xx+=w*u*u;xz+=w*u*v;zz+=w*v*v;
        }
        double t=phase(identity^0x221fL),f=phase(identity^0xb71dL);
        double aniso=Math.hypot(xx-zz,2*xz)/Math.max(1,xx+zz);
        double angle=aniso>.11?0.5*Math.atan2(2*xz,xx-zz):((axis&1)*Math.PI/2+.68*Math.sin(t));
        double ax=Math.cos(angle),az=Math.sin(angle);
        Arrays.fill(dist,INF);int middle=h+h*n;dist[middle]=0;
        PriorityQueue<Visit> queue=new PriorityQueue<>(Comparator.comparingDouble(Visit::cost).thenComparingInt(Visit::k));
        queue.add(new Visit(middle,0));
        while(!queue.isEmpty()){
            Visit v=queue.poll();int k=v.k;
            if(v.cost!=dist[k])continue;
            int ix=k%n,iz=k/n;
            for(var d:D){
                int a=ix+d[0],b=iz+d[1];if(a<0||b<0||a>=n||b>=n)continue;
                int q=a+b*n;
                // One bank cell can be reached so real docks and short, fully
                // surveyed bridges still work. Do not spend a city out at sea.
                if(wet[k]&&wet[q])continue;
                if(d[0]!=0&&d[1]!=0&&wet[ix+b*n]&&wet[a+iz*n])continue;
                int dz=Math.abs(dryHeight[q]-dryHeight[k]);
                if(!wet[k]&&!wet[q]&&dz>9)continue;
                double du=d[0]*ax+d[1]*az,dv=d[1]*ax-d[0]*az;
                double cost=STEP*Math.hypot(.87*du,(1.04+.26*Math.min(1,aniso*2))*dv);
                cost+= wet[k]||wet[q]?19:Math.max(0,dz-1)*1.5+Math.max(0,dz-3)*2.5;
                // Two unrelated historic approaches make irregular lobes,
                // without cutting holes in the centre or clearing their banks.
                double theta=Math.atan2(b-h,a-h);
                cost*=1-.09*Math.cos(theta-f)-.08*Math.cos(3*theta-t);
                double next=v.cost+cost;
                if(next<dist[q]){dist[q]=next;queue.add(new Visit(q,next));}
            }
        }
        // Three-quarters of the hot path is parcel rejection. Cache the
        // interpolated field at block resolution, then each lookup is O(1).
        grid=new short[span*span];
        for(int v=-radius;v<=radius;v++)for(int u=-radius;u<=radius;u++){
            int p=u+radius,q=v+radius,i=Math.min(n-2,p/STEP),j=Math.min(n-2,q/STEP);
            double a=p/(double)STEP-i,b=q/(double)STEP-j;
            double nw=dist[i+j*n],ne=dist[i+1+j*n],sw=dist[i+(j+1)*n],se=dist[i+1+(j+1)*n];
            double close=Math.min(Math.min(nw,ne),Math.min(sw,se));
            // An inaccessible corner must not make its entire adjacent dry
            // street unbuildable. A full disconnected cell still stays out.
            double horizon=close+37;
            double z0=Math.min(nw,horizon)*(1-a)+Math.min(ne,horizon)*a;
            double z1=Math.min(sw,horizon)*(1-a)+Math.min(se,horizon)*a;
            grid[p+q*span]=(short)Math.min(INF,Math.round((z0*(1-b)+z1*b)*4));
        }
    }
    int cost4(int dx,int dz){
        return Math.abs(dx)>radius||Math.abs(dz)>radius?INF:grid[(dx+radius)+(dz+radius)*span];
    }
    boolean allows(int dx,int dz,int budget){return cost4(dx,dz)<=4*budget;}
}
