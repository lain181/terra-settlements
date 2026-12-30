package dev.terrasettlements;

import java.util.*;
import static dev.terrasettlements.SettlementPlan.Node;

/** Last resort for an actual pair of roads on a hillside. Never pave while
 * searching. State remembers the arrival heading: a steep flight must meet
 * a level turn/landing, not turn 90 degrees halfway through its last riser. */
final class ContourLane {
    interface Survey { Integer height(int u,int v,int fromY,int du,int dv); }
    private record State(int u,int v,int y,int heading,boolean rising){}
    private record Step(State state,int cost,int guess,int serial){}
    static List<Node> find(Node a,Node b,Survey survey){
        int span=Math.abs(b.u()-a.u())+Math.abs(b.v()-a.v()),rise=Math.abs(b.y()-a.y());
        if(span<8||span>55||rise<4||rise*7<span)return List.of();
        int x0=Math.min(a.u(),b.u())-8,x1=Math.max(a.u(),b.u())+8,z0=Math.min(a.v(),b.v())-8,z1=Math.max(a.v(),b.v())+8;
        int limit=1200,serial=0;State start=new State(a.u(),a.v(),a.y(),4,false);
        var parent=new HashMap<State,State>();var cost=new HashMap<State,Integer>();cost.put(start,0);
        var open=new PriorityQueue<Step>(Comparator.comparingInt(Step::guess).thenComparingInt(Step::serial));open.add(new Step(start,0,0,serial++));
        while(!open.isEmpty()&&limit-->0){
            var step=open.remove();State s=step.state;if(step.cost!=cost.get(s))continue;
            if(s.u==b.u()&&s.v==b.v()&&s.y==b.y()){
                var path=new ArrayList<Node>();for(State i=s;i!=null;i=parent.get(i))path.add(new Node(i.u,i.v,i.y));
                Collections.reverse(path);return path.size()<=span*2+5?List.copyOf(path):List.of();
            }
            for(int d=0;d<4;d++){
                if(s.heading<4&&((s.heading+2)&3)==d)continue;
                int dx=StreetWorks.DX[d],dz=StreetWorks.DZ[d],x=s.u+dx,z=s.v+dz;
                if(x<x0||x>x1||z<z0||z>z1)continue;
                Integer y=survey.height(x,z,s.y,dx,dz);if(y==null||Math.abs(y-s.y)>1||y<Math.min(a.y(),b.y())-2||y>Math.max(a.y(),b.y())+2)continue;
                boolean sloped=y!=s.y,turn=s.heading<4&&s.heading!=d;if(turn&&s.rising&&sloped)continue;
                State n=new State(x,z,y,d,sloped);int g=step.cost+4+(sloped?5:0)+(turn?3:0);
                if(g>=cost.getOrDefault(n,Integer.MAX_VALUE))continue;
                cost.put(n,g);parent.put(n,s);int h=4*(Math.abs(x-b.u())+Math.abs(z-b.v()))+5*Math.abs(y-b.y());open.add(new Step(n,g,g+h,serial++));
            }
        }return List.of();
    }
}
