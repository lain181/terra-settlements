package dev.terrasettlements;

/**
 * The earthwork budget is for the occupied building, not its bounding rectangle.
 * Heights are original base terrain; this class does not read or write chunks.
 */
final class TerrainFit {
    static final int NO_FLOOR = Integer.MIN_VALUE, MAX_RISE = 8, MAX_BORES = 2560;
    private static final int BINS=2*MAX_RISE+1;
    private final int origin;
    private final int[] load = new int[BINS], verge = new int[BINS], landing = new int[BINS];
    private int occupied, walked;
    private final boolean broad;
    TerrainFit(int first, int width, int depth) {origin=first; broad=width>=19||depth>=24;}

    /** Ring two is a natural bank, not a second square of supporting masonry. */
    boolean sample(int y,boolean body,boolean approach,boolean insideWalk){
        int bin=y-origin+MAX_RISE;
        if(bin<0||bin>=BINS)return false;
        if(body){load[bin]++;occupied++;}
        else if(insideWalk){verge[bin]++;walked++;}
        if(approach)landing[bin]++;
        return true;
    }
    int floor(int low,int high,int door){
        int selected=NO_FLOOR,best=Integer.MAX_VALUE;
        if(occupied==0)return selected;
        for(int y=low;y<=high;y++){
            int fill=0,cut=0,deep=0,edge=0;boolean bad=false;
            for(int i=0;i<BINS;i++){
                int f=y-(i+origin-MAX_RISE),w=load[i];
                if(w>0){
                    if(f>(broad?3:4)||f< -1){bad=true;break;}
                    if(f>0){fill+=w*f;if(f>=3)deep+=w;}else cut-=w*f;
                }
                if(landing[i]>0&&(f< -1||f>2)){bad=true;break;}
                // Non-door side and rear verges may descend two steps with the ground.
                if(verge[i]>0){if(f>5){bad=true;break;}edge+=verge[i]*Math.max(0,Math.abs(f)-(f>0?2:0));}
            }
            // Isolated steps are fine. A blanket of 2+ fill across most of the plot is not.
            if(bad||8L*deep>occupied+8 || 5L*fill>(broad?5L:6L)*occupied
                  ||10L*cut>8L*occupied || edge>2*(walked+1))continue;
            int price=4*fill+5*cut+edge+Math.abs(y-door)*Math.max(2,occupied/15);
            if(price<best||price==best&&Math.abs(y-door)<Math.abs(selected-door)){selected=y;best=price;}
        }
        return selected;
    }

    /** At most one boring per 8x8 grid cell, staggered across adjacent rows. */
    static boolean borePoint(int x,int z){
        return Math.floorMod(z,8)==4&&Math.floorMod(x+4*Math.floorMod(Math.floorDiv(z,8),2),8)==4;
    }
    interface PlainSurvey {
        int ground(int x,int z); int top(int x,int z);
        boolean openPlain(int x,int y,int z);
    }
    /**
     * A buildable connected plain, not an axis-perfect 257-square flat tile.
     * Ignore inaccessible corners outside the city; one cliff, river or grove
     * needn't erase the whole city. No filled/flattened tiles are generated.
     */
    static boolean connectedPlain(PlainSurvey s,int cx,int cz){
        final int edge=17,mid=8,n=edge*edge;int[] ys=new int[n],queue=new int[n];
        boolean[] traversable=new boolean[n],seen=new boolean[n];
        int centre=s.ground(cx,cz);boolean[] grass=new boolean[n];
        if(!s.openPlain(cx,centre,cz)||s.top(cx,cz)>centre)return false;
        for(int j=0;j<edge;j++)for(int i=0;i<edge;i++){
            int wx=cx+(i-mid)*16,wz=cz+(j-mid)*16,k=j*edge+i;
            int y=s.ground(wx,wz);ys[k]=y;
            traversable[k]=s.top(wx,wz)<=y&&Math.abs(y-centre)<=16;
            // Five rows/columns spanning ±96, 48-block spacing; hills beyond
            // this contiguous agricultural catchment don't change its identity.
            if(i%3==2&&j%3==2&&traversable[k])grass[k]=s.openPlain(wx,y,wz);
        }
        if(!traversable[mid*edge+mid])return false;
        int first=mid*edge+mid,head=0,tail=1;seen[first]=true;queue[0]=first;
        int grassHits=0,tagHits=0;long sumX=0,sumZ=0,sumXX=0,sumZZ=0,sumXZ=0;
        while(head<tail){
            int k=queue[head++],iz=k/edge,ix=k%edge,wx=cx+(ix-mid)*16,wz=cz+(iz-mid)*16;
            int px=ix-mid,pz=iz-mid;
            sumX+=px;sumZ+=pz;sumXX+=px*px;sumZZ+=pz*pz;sumXZ+=px*pz;
            if(ix%3==2&&iz%3==2){tagHits++;if(grass[k])grassHits++;}
            for(int d=0;d<4;d++){
                int di=(d==0?1:d==1?-1:0),dj=(d==2?1:d==3?-1:0);
                int i=ix+di,j=iz+dj; if(i<0||j<0||i>=edge||j>=edge)continue;
                int q=j*edge+i;if(seen[q]||!traversable[q]||Math.abs(ys[q]-ys[k])>4)continue;
                int bx=wx+di*8,bz=wz+dj*8,by=s.ground(bx,bz);
                if(s.top(bx,bz)>by||Math.max(Math.abs(by-ys[q]),Math.abs(by-ys[k]))>3)continue;
                seen[q]=true;queue[tail++]=q;
            }
        }
        if(tail<128||grassHits<8||grassHits*2<tagHits)return false;
        // An elongated valley may hold a city. A one-road ledge cannot. The
        // smaller principal spread checks real available depth irrespective of
        // orientation; unlike four equal quadrants it admits bends and headlands.
        double xx=(double)sumXX/tail-Math.pow((double)sumX/tail,2);
        double zz=(double)sumZZ/tail-Math.pow((double)sumZ/tail,2);
        double xz=(double)sumXZ/tail-((double)sumX/tail)*((double)sumZ/tail);
        return (xx+zz-Math.hypot(xx-zz,2*xz))*.5>=4.0;
    }
}
