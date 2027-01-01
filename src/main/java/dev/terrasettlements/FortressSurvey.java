package dev.terrasettlements;

import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;

/** Local to one structure-start attempt. The street and wall share THIS footprint.
 * Nothing is read from existing chunks or written to the compressed piece format. */
final class FortressSurvey {
    interface Ground { Surface at(int u,int v); }
    enum Setting { INLAND, RIDGE, RIVER, HEADLAND }
    enum Entry { MARKET, LANE, GALLERY }
    record Part(String name,int role,int u,int v,int turn,boolean publicMouth) {}
    record Point(int u,int v) {}
    final Setting setting;
    final Entry[] entries=new Entry[4];final int[] radius=new int[4];
    final List<Part> parts=new ArrayList<>();
    final boolean[] interior=new boolean[201*201];
    private final Ground site; private final long seed;private final SettlementHistory history;
    private static long hash(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
    int die(int i,int lim){return Math.floorMod(hash(seed+89301371L*i),lim);}
    static Point xy(int a,int h,int turn){return new Point(rx(a,-h,turn),rz(a,-h,turn));}
    Surface at(int a,int h,int turn){return site.at(rx(a,-h,turn),rz(a,-h,turn));}
    static int idx(int u,int v){return (v+100)*201+u+100;}
    boolean unavailable(int u,int v){return Math.abs(u)>100||Math.abs(v)>100||!interior[idx(u,v)];}
    boolean mouth(int u,int v){
        int t=Math.abs(u)>Math.abs(v)?(u>0?1:3):(v>0?2:0);
        return entries[t]!=Entry.GALLERY && Math.min(Math.abs(u),Math.abs(v))<=(entries[t]==Entry.MARKET?2:1);
    }
    int reach(int t){return entries[t]==Entry.GALLERY?radius[t]-11:Math.min(98,radius[t]+15);}
    private static int dist(SettlementHistory.Anchor a,Point p){return a.distance(p.u,p.v);}
    private int profile(int a,int r,int t,int w){
        int hi=-10000,lo=10000,wet=0;
        for(int[] d:new int[][]{{0,0},{-w,0},{w,0},{0,-3},{0,3}}){
            var s=at(a+d[0],r+d[1],t);
            if(s.wet())wet++;lo=Math.min(lo,s.ground());hi=Math.max(hi,s.ground());
        }
        // Terrace first, closely observed shoreline next. A seed breaks ties;
        // it cannot turn underwater land into a piece of wall.
        return wet*260+Math.max(0,hi-lo-1)*13+(hi-lo)*3;
    }
    private void part(String name,int role,int a,int h,int t,boolean isGate){
        var p=xy(a,h,t);parts.add(new Part(name,role,p.u,p.v,t,isGate));
    }
    FortressSurvey(Ground site,long seed,SettlementHistory history){
        this.site=site;this.seed=seed;this.history=history;
        int wetDirs=0,minH=10000,maxH=-10000;int[] wet=new int[4];
        int[] height=new int[4],shoreRadius={120,120,120,120},approach=new int[4];
        for(int t=0;t<4;t++){
            for(int r:new int[]{32,50,68,85,96})for(int a:new int[]{-21,0,21}){
                Surface s=at(a,r,t);if(s.wet()){wet[t]++;shoreRadius[t]=Math.min(shoreRadius[t],r);continue;}
                minH=Math.min(minH,s.ground());maxH=Math.max(maxH,s.ground());
            }
            if(wet[t]>=3)wetDirs++;
            height[t]=at(0,68,t).ground();
        }
        setting=wetDirs>=2?Setting.HEADLAND:wetDirs==1?Setting.RIVER:maxH-minH>=12?Setting.RIDGE:Setting.INLAND;
        // Grow the longer pair of curtains towards the widest dry ledge. On
        // open ground an old trade gate, not four matching radii, sets the axis.
        int gradeNS=profile(0,68,0,9)+profile(0,68,2,9)+Math.abs(height[0]-height[2])*4;
        int gradeEW=profile(0,68,1,9)+profile(0,68,3,9)+Math.abs(height[1]-height[3])*4;
        int longAxis=Math.abs(gradeNS-gradeEW)<12?die(512,2):gradeNS<=gradeEW?0:1;
        int deepBend=die(543,4);
        for(int t=0;t<4;t++){
            Point p=xy(0,78,t);int work=dist(history.workyard(),p),trade=dist(history.exchange(),p);
            int want=((t&1)==longAxis?88:69)+(Math.min(work,trade)<65?5:0)-(dist(history.crofts(),p)<49?11:0)
                -(wet[t]>0?Math.max(5,93-shoreRadius[t]):0)-((setting==Setting.RIDGE&&height[t]<site.at(0,0).ground()-3)?9:0);
            if(setting==Setting.RIDGE)want-=8+Math.min(14,Math.abs(height[t]-site.at(0,0).ground()));
            want=Math.clamp(want+die(7+t,9)-4,36,92);
            int best=Integer.MAX_VALUE;
            for(int r=36;r<=93;r+=3){
                int grade=profile(0,r,t,7);
                int price=grade*3+Math.abs(r-want)*3+die(31*t+r,4);
                if(price<best){best=price;radius[t]=r;}
            }
            int r=radius[t],h=at(0,r,t).ground();
            int bad=0;for(int a:new int[]{-2,0,2})for(int off:new int[]{-9,6,12}){
                var s=at(a,r+off,t);bad+=s.wet()?350:Math.max(0,Math.abs(s.ground()-h)-1)*13;
            }
            approach[t]=bad+Math.min(trade,work)/4+die(531+t,6);
        }
        Integer[] order={0,1,2,3};Arrays.sort(order,Comparator.comparingInt(t->approach[t]));
        Arrays.fill(entries,Entry.GALLERY);
        entries[order[0]]=Entry.MARKET;entries[order[1]]=Entry.LANE;
        if(approach[order[2]]<110 && (history.stages()==5||setting==Setting.INLAND))entries[order[2]]=Entry.LANE;
        int[][] n=new int[4][2];
        // Pick each corner's x and z INDEPENDENTLY. A bank can pull the west
        // corner in without pulling in the eastern town or mirroring it.
        for(int t=0;t<4;t++){
            int prev=(t+3)&3,low=Integer.MAX_VALUE;
            for(int i=3;i<=6;i++)for(int j=3;j<=6;j++){
                int a=12+11*i,h=12+11*j;
                if(Math.abs(h-radius[t])>i*10||Math.abs(a-radius[prev])>j*10)continue;
                Point p=xy(-a,h,t);
                int wantA=Math.clamp(radius[prev]-(t==deepBend?31:16)+die(420+t,19)-9,39,78);
                int wantH=Math.clamp(radius[t]-(t==deepBend?14:23)+die(458+t,19)-9,39,78);
                int ward=dist(history.crofts(),p)<49?-9:dist(history.workyard(),p)<51?7:0;
                int score=profile(-a,h,t,4)*3+Math.abs(a-wantA-ward)+Math.abs(h-wantH-ward);
                if(score<low){low=score;n[t][0]=i;n[prev][1]=j;}
            }
        }
        int[][][] curves=new int[4][2][];var polygon=new ArrayList<Point>();
        for(int t=0;t<4;t++)for(int side=0;side<2;side++){
            int sign=side==0?-1:1,neighbour=(t+sign)&3,count=n[t][side],end=12+11*n[neighbour][1-side];
            curves[t][side]=course(t,sign,count,radius[t],end);
        }
        // Ordered clockwise, including the gate deck and actual octagonal
        // corner. This is also the order in which the playable parapet joins.
        for(int t=0;t<4;t++){
            int next=(t+1)&3;
            String mouth=entries[t]==Entry.MARKET?"market":entries[t]==Entry.LANE?"postern":"gallery";
            part("v07_25_fort_"+mouth,entries[t]==Entry.GALLERY?BuildingUse.WALL:BuildingUse.GATE,0,radius[t]+4,t,entries[t]!=Entry.GALLERY);
            polygon.add(xy(-7,radius[t],t));polygon.add(xy(7,radius[t],t));
            int[] d=curves[t][1];
            for(int j=0;j<d.length-1;j++){
                wall(t,1,j,d);polygon.add(xy(18+11*j,d[j+1],t));
            }
            int a=12+11*n[t][1],h=12+11*n[next][0];polygon.add(xy(a,h,t));
            part("v07_22_round",BuildingUse.BASTION,a,h+4,t,false);
            d=curves[next][0];
            for(int j=d.length-2;j>=0;j--){
                wall(next,-1,j,d);polygon.add(xy(-(8+11*j),d[j],next));
            }
        }
        raster(polygon);
    }
    private void wall(int t,int s,int j,int[] d){
        int delta=d[j]-d[j+1],n=d.length-1;
        // Intermediate towers occur at a real change in direction, or on
        // ONE historically important reach. Not a mirrored turret every 33m.
        int bend=j>0&&j+2<d.length?Math.abs(d[j-1]-2*d[j]+d[j+1]):0;
        boolean tower=bend>=5||j==n/2 && s>0&&entries[t]==Entry.MARKET;
        boolean mirror=delta==0?s<0:s*delta<0;
        // Only the bays which actually flank the market / one craft lane
        // get working inspection rooms opening landwards. A blind cliff face is not a shop.
        boolean bay=!tower&&j==0&&(entries[t]==Entry.MARKET||entries[t]==Entry.LANE&&s<0);
        part((bay?"v07_25_fort_bay_":"v07_22_"+(tower?"drum_":"walk_"))+Math.abs(delta)+(mirror?"_mirrored":""),BuildingUse.WALL,s*(13+11*j),Math.max(d[j],d[j+1])+4,t,false);
    }
    /** A shortest feasible chain around the two fixed endpoints. Compare
     * only a few block shelves per joint; no unbounded terrain flood/search. */
    private int[] course(int t,int s,int n,int start,int end){
        int[][] cost=new int[n+1][101],parent=new int[n+1][101];
        for(int[] row:cost)Arrays.fill(row,100000000);
        cost[0][start]=0;
        for(int i=1;i<=n;i++){
            int target=(int)Math.round(start+(end-start)*(double)i/n);
            int min=Math.max(Math.max(32,target-9),start-10*i),max=Math.min(Math.min(94,target+9),start+10*i);
            for(int r=min;r<=max;r++){
                if(i==n&&r!=end||Math.abs(r-end)>10*(n-i))continue;
                if(i!=n&&r!=target&&r%3!=0&&r!=Math.clamp(end,min,max))continue;
                int ideal=target+(i==n?0:((die(t*93+s*17+10,9)-4)*Math.min(i,n-i)));
                int emp=profile(s*(7+11*i),r,t,3);
                for(int prev=Math.max(32,r-10);prev<=Math.min(94,r+10);prev++){
                    if(cost[i-1][prev]>=100000000)continue;
                    int grade=at(s*(8+11*i),r,t).ground()-at(s*(8+11*(i-1)),prev,t).ground();
                    int price=cost[i-1][prev]+emp+Math.abs(r-ideal)*2+Math.abs((r-prev)*n-(end-start))/2+Math.max(0,Math.abs(grade)-1)*6;
                    if(price<cost[i][r]){cost[i][r]=price;parent[i][r]=prev;}
                }
            }
        }
        int[] out=new int[n+1];out[n]=end;
        if(cost[n][end]==100000000){for(int i=0;i<n;i++)out[i]=(int)Math.round(start+(end-start)*(double)i/n);}
        else for(int i=n;i>0;i--)out[i-1]=parent[i][out[i]];
        return out;
    }
    private void raster(List<Point> pts){
        // Scanline interior is computed once; onRampart is O(1) for every
        // later wall/road/house test even when the shape bends inward.
        for(int v=-99;v<=99;v++){
            double[] cuts=new double[pts.size()];int sz=0;
            for(int i=0;i<pts.size();i++){
                Point p=pts.get(i),q=pts.get((i+1)%pts.size());double z=v+.001;
                if((p.v>z)==(q.v>z))continue;
                cuts[sz++]=p.u+(z-p.v)*(q.u-p.u)/(q.v-p.v);
            }
            Arrays.sort(cuts,0,sz);
            for(int i=0;i+1<sz;i+=2)for(int u=(int)Math.ceil(cuts[i]);u<cuts[i+1];u++)interior[idx(u,v)]=true;
        }
        for(int i=0;i<pts.size();i++){
            Point p=pts.get(i),q=pts.get((i+1)%pts.size());int count=Math.max(1,Math.max(Math.abs(q.u-p.u),Math.abs(q.v-p.v)));
            for(int j=0;j<=count;j++){
                int u=p.u+(int)Math.round((q.u-p.u)*j/(double)count),v=p.v+(int)Math.round((q.v-p.v)*j/(double)count);
                for(int a=-6;a<=6;a++)for(int b=-6;b<=6;b++)if(Math.abs(u+a)<=100&&Math.abs(v+b)<=100)interior[idx(u+a,v+b)]=false;
            }
        }
    }
}
