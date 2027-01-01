package dev.terrasettlements;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** A quayside is a public street BETWEEN existing working landings, not another pier.
 * Coordinates in the metric are along the bank and towards its water. Survey is read-only.
 * Dynamic programming returns a continuous dry three-wide way or nothing; an island,
 * an intervening tidal inlet or a steep/distant shore is never paved over to make it fit. */
final class HarbourWalk {
    record Point(int x,int z,int y){}
    record Cell(int y,int shore,boolean paved){}
    interface Survey { Cell at(int x,int z); }
    static List<Point> follow(Point a,Point b,Survey survey){
        int span=b.x-a.x;if(span<16||span>96||Math.abs(b.z-a.z)>span/2+4)return List.of();
        final int T=19,half=T/2,inf=999999;int[][] cost=new int[span+1][T],back=new int[span+1][T];Cell[][] cells=new Cell[span+1][T];
        int[] line=new int[span+1];
        for(int i=0;i<=span;i++){
            Arrays.fill(cost[i],inf);Arrays.fill(back[i],-1);line[i]=a.z+(int)Math.round((b.z-a.z)*i/(double)span);
            for(int j=0;j<T;j++){
                int z=line[i]+j-half;
                if(i==0&&z!=a.z||i==span&&z!=b.z)continue;
                var c=survey.at(a.x+i,z);cells[i][j]=c;
                if(c==null||c.shore<2||c.shore>12||i==span&&c.y!=b.y)continue;
                if(i==0){if(c.y==a.y)cost[0][j]=0;continue;}
                int oldIndex=z-line[i-1]+half;
                for(int k=Math.max(0,oldIndex-1);k<=Math.min(T-1,oldIndex+1);k++){
                    if(cost[i-1][k]>=inf)continue;var prev=cells[i-1][k];int step=Math.abs(prev.y-c.y);if(step>1)continue;
                    int local=10+Math.abs(c.shore-5)*3+step*8+(oldIndex==k?0:3)-(c.paved?6:0);
                    if(cost[i-1][k]+local<cost[i][j]){cost[i][j]=cost[i-1][k]+local;back[i][j]=k;}
                }
            }
        }
        if(cost[span][half]>=inf)return List.of();int j=half;var path=new ArrayList<Point>();
        for(int i=span;i>=0;i--){int z=line[i]+j-half;path.add(new Point(a.x+i,z,cells[i][j].y));j=back[i][j];}
        Collections.reverse(path);return path;
    }
}
