package dev.terrasettlements;
import dev.terrasettlements.SettlementPlan.Cell;
import java.util.*;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.state.BlockState;
public class Audit{
 static void check(boolean ok){if(!ok)throw new AssertionError();}
 static Cell c(int x,int y,int z){return new Cell(x,y,z,1);}
 static List<Cell> plan(Cell... cells){return new ArrayList<>(RoadSteps.plan(Arrays.asList(cells)));}
 public static void main(String[] args){
  int[] dx={1,0,-1,0}, dz={0,1,0,-1};
  Direction[] dirs={Direction.EAST,Direction.SOUTH,Direction.WEST,Direction.NORTH};
  int checks=0;
  for(int n:new int[]{-17,-16,-1,0,15,16})for(int i=0;i<4;i++){
   Cell a=c(n,65,n), b=c(n+dx[i],66,n+dz[i]), d=c(n+2*dx[i],67,n+2*dz[i]);
   var line=plan(a,b,d);check(line.getFirst().style()==1);
   for(var p:Palette.values())for(int j=1;j<3;j++){
    var stair=RoadSurface.select(null,line.get(j).style(),p);
    check(stair.facing==dirs[i]);checks++;
   }
   var turn=plan(a,b,c(b.x()+dz[i],66,b.z()-dx[i]));
   check(turn.get(1).style()==-1-i);
   check(plan(d,b,a).get(1).style()==line.get(1).style());
  }
  check(plan(c(0,3,0),c(1,2,0),c(0,2,1)).getFirst().style()==-5);
  check(plan(c(0,3,0),new Cell(1,4,0,0)).getLast().style()==-5);
  check(plan(c(0,3,0),new Cell(1,4,0,3)).getLast().style()==3);
  check(plan(c(0,3,0),c(1,3,0)).getLast().style()==1);
  var base=new BlockState();check(RoadSurface.select(base,2,Palette.VALLEY)==base);
  check(RoadSurface.select(base,-5,Palette.DESERT)==Palette.DESERT.slab);
  System.out.println(checks+" direction checks, seams, landings, turns, special styles OK");
 }
}
