package dev.terrasettlements;

import java.util.*;
import dev.terrasettlements.SettlementPlan.Cell;

/** Negative styles are stored in the existing Cells array. Positive styles
 * still describe ordinary pavement, engineered crossings and crops. */
final class RoadSteps {
    private static final int[] DX={1,0,-1,0}, DZ={0,1,0,-1};
    static final int LANDING=-5;
    private static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    static Collection<Cell> plan(Collection<Cell> input) {
        Map<Long,Cell> grid=new HashMap<>();
        for(Cell c:input)grid.put(key(c.x(),c.z()),c);
        List<Cell> result=new ArrayList<>(input.size());
        for(Cell c:input){
            int style=c.style();
            if(style>=0 && style<=2) {
                int down=0,up=0;
                for(int i=0;i<4;i++){
                    Cell n=grid.get(key(c.x()+DX[i],c.z()+DZ[i]));
                    if(n==null||n.style()>3)continue;
                    int rise=n.y()-c.y();
                    if(rise==-1)down|=1<<i;
                    if(rise==1)up|=1<<i;
                }
                // Cut the upper block. The first tread then lies exactly
                // half a block above the approach, without raising the road.
                if(down!=0){
                    int facing=(Integer.numberOfTrailingZeros(down)+2)%4;
                    if(Integer.bitCount(down)>1 && up!=0)
                        facing=Integer.numberOfTrailingZeros(up);
                    style=up==0 && (Integer.bitCount(down)>1 || style==0)
                        ? LANDING : -1-facing;
                }
            }
            result.add(style==c.style()?c:new Cell(c.x(),c.y(),c.z(),style));
        }
        return result;
    }
}
