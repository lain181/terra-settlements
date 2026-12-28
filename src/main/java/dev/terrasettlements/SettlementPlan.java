package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.QuartPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import static dev.terrasettlements.BuildingUse.*;

/**
 * Settlement morphology v5: asymmetric, graded, nucleated street districts. First plan a terrain-conforming public street graph,
 * then face contiguous lots toward its actual traversable frontage. No arbitrary
 * independently placed buildings. All decisions use deterministic base heights.
 */
final class SettlementPlan {
    record Result(int x,int y,int z,List<SettlementPiece> pieces,String form) {}
    record Surface(int ground,int top) { boolean wet(){return top>ground;} }
    record Cell(int x,int y,int z,int style){}
    record Pad(int y,int min,int max){}
    record GradePad(int y,int min,int max,int[] skirt){}
    record Node(int u,int v,int y){}
    record Lane(List<Node> nodes,boolean horizontal,int width,int district){}
    record Lot(int role,int w,int d,int step,boolean resident,String blueprint){}
    static final int COTTAGE=0, LONGHOUSE=1, WORKSHOP=2, HALL=3, FARM=4, MILL=5, TOWER=6, MARKET=7, DOCK=8, LIGHTHOUSE=9, BARN=10, COURTYARD=11, ROAD=12;
    static final int TRADE=0, CRAFT=1, QUIET=2, EDGE=3, QUAY=4;
    static final int CORE=50;
    private static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    private static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
    interface SiteTerrain {
        Surface column(int x,int z);
        boolean marine(int x,int y,int z);
        int maxY();
    }
    private enum Layout { REGIONAL, TERRACES, DISTRICTS, ORIGINAL, LEGACY }
    private static final Layout[] URBAN_LAYOUTS=Layout.values();
    private static final Layout[] RURAL_LAYOUTS={Layout.ORIGINAL,Layout.LEGACY};
    private static final class Planner {
        final SiteTerrain terrain;
        final int x,z,tier,axis,shoreSide;
        final long seed;
        final Palette palette;
        final Layout layout;
        final boolean legacyArchitecture;
        final Map<Long,Surface> heights;
        final Map<Long,Cell> roads = new LinkedHashMap<>();
        final List<SettlementPiece> buildings=new ArrayList<>();
        final List<Lane> lanes=new ArrayList<>();
        final Map<Long,Cell> fields=new LinkedHashMap<>();
        int homes,homeCapacity,innerHomes,secondaryHomes,radius;
        int civic;
        Planner(SiteTerrain terrain,int x,int z,int tier,int axis,Map<Long,Surface> heights,Palette palette,long seed,int shoreSide,Layout layout){
            this.terrain=terrain;this.x=x;this.z=z;this.tier=tier;this.axis=axis;this.heights=heights;this.palette=palette;this.seed=seed;this.shoreSide=shoreSide;this.layout=layout;this.legacyArchitecture=layout==Layout.LEGACY;
        }
        Surface at(int x,int z){return terrain.column(x,z);}
        int X(int u,int v){return x + rx(u,v,axis);}
        int Z(int u,int v){return z + rz(u,v,axis);}
        Cell roadAt(int u,int v){return roads.get(key(X(u,v),Z(u,v)));}
        Surface local(int u,int v){return at(X(u,v),Z(u,v));}
        int coreRadius(){return new int[]{20,30,39,45}[tier];}
        int reachRadius(){return new int[]{48,64,84,99}[tier];}
        double radial(int u,int v){return Math.hypot(u,v);}
        boolean within(int wx,int wz){
            double dx=wx-x,dz=wz-z,n=Math.hypot(dx,dz);
            // Anisotropic softly scalloped land budget, no rectangular corners.
            double sx=((seed>>>8)&1)==0?1.06:.92,sz=((seed>>>10)&1)==0?1.04:.94;
            double shiftX=((seed>>>12)&1)==0?.06:-.06,shiftZ=((seed>>>14)&1)==0?.07:-.07;
            double limit=reachRadius()*(1+shiftX*dx/(n+1)+shiftZ*dz/(n+1));
            return Math.abs(dx)<=99&&Math.abs(dz)<=99&&Math.hypot(dx/sx,dz/sz)<=limit;
        }
        // Preserve the dry bank. A road may touch standing water at its own
        // elevation, but must never become a lower channel that fills with it.
        int bankTop(int wx,int wz){
            int top=Integer.MIN_VALUE;
            for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){Surface q=at(wx+d[0],wz+d[1]);if(q.wet())top=Math.max(top,q.top);}
            return top;
        }
        boolean reserved(int wx,int wz){
            for(var b:buildings){var bb=b.getBoundingBox();if(wx>=bb.minX()&&wx<=bb.maxX()&&wz>=bb.minZ()&&wz<=bb.maxZ())return true;}
            return false;
        }
        boolean roadCell(int u,int v,int y,int style,int clearance){
            int wx=X(u,v),wz=Z(u,v);Surface g=at(wx,wz);
            if(!within(wx,wz)||g.wet()||g.ground<y-clearance||g.ground>y+clearance||bankTop(wx,wz)>y)return false;
            Cell prior=roads.get(key(wx,wz));
            if(prior!=null)return Math.abs(prior.y-y)<=1;
            if(reserved(wx,wz))return false;
            roads.put(key(wx,wz),new Cell(wx,y,wz,style));return true;
        }
        // Validate an entire street cross section before committing its blocks.
        // Stepped centerline plus bounded cuts/fills; intersections must meet at
        // a walkable level. Never tunnel through the hill or dam water.
        boolean canSlice(int u,int v,int dx,int dz,int y,int width){
            for(int d=-width;d<=width;d++){
                int a=u+dz*d,b=v-dx*d;
                Surface g=local(a,b);Cell old=roadAt(a,b);
                if(!within(X(a,b),Z(a,b))||g.wet()||Math.abs(g.ground-y)>3||bankTop(X(a,b),Z(a,b))>y||
                    old!=null&&Math.abs(old.y-y)>1||old==null&&reserved(X(a,b),Z(a,b)))return false;
            }
            return true;
        }
        void slice(int u,int v,int dx,int dz,int y,int width,int style){
            for(int d=-width;d<=width;d++)roadCell(u+dz*d,v-dx*d,y,style,3);
        }
        List<Node> trace(int u0,int v0,int dx,int dz,int len,int width,int bend,int district) {
            return trace(u0,v0,dx,dz,len,width,bend,district,0);
        }
        List<Node> trace(int u0,int v0,int dx,int dz,int len,int width,int bend,int district,int curvature) {
            Cell start=roadAt(u0,v0);
            if(start==null)return List.of();
            int u=u0,v=v0,last=start.y(),deviation=0;
            int style=tier>=2?1:0;
            long shape=mix(seed^key(X(u0,v0),Z(u0,v0))^dx^((long)dz<<32));
            double sway=curvature==0?0:Math.min(4,Math.abs(curvature)/2.0)*(((shape>>>12)&1)==0?1:-1);
            List<Node> path=new ArrayList<>();path.add(new Node(u,v,last));
            int contour=0;
            for(int i=1;i<=len;i++) {
                if(routed() && district==QUAY && (i-1)%4==0){
                    // Project the look-ahead point onto the shore normal.
                    int side=rz(1,0,wetDir);
                    int shore=firstWater(wetDir,-side*(u+dx*4));
                    if(shore!=0)contour=dx*(v0-side*(shore-7));
                }
                if(terraces() && !routed() && bend>0 && dx!=0 && (i-1)%8==0){
                    // Pick the next stretch from actual contours. Keep a straight
                    // run when lateral movement would not save a climb.
                    double bestCost=Double.POSITIVE_INFINITY;
                    for(int offset=Math.max(-bend,deviation-5);offset<=Math.min(bend,deviation+5);offset++){
                        double cost=1.6*Math.abs(offset-deviation)+.3*Math.abs(offset);
                        for(int ahead:new int[]{4,8,12}){
                            Surface h=local(u+dx*Math.min(ahead,len-i+1),v0-dx*offset);
                            cost+=h.wet()?28:Math.abs(h.ground-start.y)*2.8;
                        }
                        if(cost<bestCost){bestCost=cost;contour=offset;}
                    }
                }
                int bestSide=99,bestY=0,bestTurnY=0;double best=Double.POSITIVE_INFINITY;
                for(int side:new int[]{0,-1,1}){
                    if(Math.abs(deviation+side)>bend)continue;
                    int tu=u+dz*side,tv=v-dx*side,nu=tu+dx,nv=tv+dz;
                    Surface t=local(tu,tv),g=local(nu,nv);
                    if(g.wet()||t.wet()||Math.abs(t.ground-last)>3)continue;
                    int turnY=side==0?last:Math.clamp(Math.max(t.ground,bankTop(X(tu,tv),Z(tu,tv))),last-1,last+1);
                    Cell oldTurn=roadAt(tu,tv);if(oldTurn!=null)turnY=oldTurn.y;
                    Cell old=roadAt(nu,nv);
                    int y=old!=null?old.y:Math.clamp(Math.max(g.ground,bankTop(X(nu,nv),Z(nu,nv))),turnY-1,turnY+1);
                    if(Math.abs(turnY-last)>1||Math.abs(y-turnY)>1||Math.abs(g.ground-y)>2)continue;
                    if(!canSlice(nu,nv,dx,dz,y,width)||
                        side!=0&&!canSlice(tu,tv,dx,dz,turnY,width))continue;
                    // Align with broad contour; choose an occasional one-block
                    // bend only if it improves terrain fit.
                    double t0=i/(double)Math.max(1,len);
                    double desired=curvature*t0+sway*Math.sin(2*Math.PI*t0);
                    double q=Math.abs(g.ground-y)*5+Math.abs(y-last)*2+
                        Math.abs(deviation+side-desired)*(curvature==0?.24:2.4)+Math.abs(side)*1.3;
                    if(terraces() && bend>0){
                        // No seeded waveform. Read ahead across the street and both
                        // building lines, so a curve has to earn its cost.
                        q=6*Math.abs(g.ground-y)+3*Math.abs(y-last)+4*Math.abs(side);
                        if(routed()){
                            double target=district==QUAY?contour:curvature*t0;
                            q+=Math.abs(deviation+side-target)*7;
                        }else if(dx!=0)q+=Math.abs(deviation+side-contour)*5.5;
                        for(int ahead:new int[]{3,7,12}){
                            int pu=nu+ahead*dx,pv=nv+ahead*dz;
                            Surface center=local(pu,pv);
                            if(center.wet()){q+=12;continue;}
                            q+=Math.min(12,Math.abs(center.ground-y))*1.6;
                            for(int off:new int[]{-9,9}){
                                Surface flank=local(pu+off*dz,pv-off*dx);
                                q+=flank.wet()?4:Math.max(0,Math.abs(flank.ground-center.ground)-2)*.7;
                            }
                        }
                    }
                    if(q<best){best=q;bestSide=side;bestY=y;bestTurnY=turnY;}
                }
                if(bestSide==99){
                    var crossing=bridge(u,v,dx,dz,last,width,style);
                    if(crossing.isEmpty())break;
                    path.addAll(crossing);
                    var end=crossing.getLast();u=end.u;v=end.v;last=end.y;
                    i+=crossing.size()-1;continue;
                }
                if(bestSide!=0){
                    u+=dz*bestSide;v-=dx*bestSide;deviation+=bestSide;
                    slice(u,v,dx,dz,bestTurnY,width,style);
                    path.add(new Node(u,v,bestTurnY));
                }
                u+=dx;v+=dz;last=bestY;
                slice(u,v,dx,dz,last,width,style);
                path.add(new Node(u,v,last));
            }
            if(path.size()>4)lanes.add(new Lane(List.copyOf(path),dx!=0,width,district));
            return List.copyOf(path);
        }
        // Bridge only an observed narrow, coherent water channel. A crossing
        // must end on walkable dry land; avoid seas, deep gorges and dams.
        List<Node> bridge(int u,int v,int dx,int dz,int last,int width,int style){
            Surface first=local(u+dx,v+dz);if(!first.wet()||width<1)return List.of();
            int water=first.top,deck=Math.max(last,water+2);
            if(Math.abs(deck-last)>1)return List.of();
            int span=0;
            for(int j=1;j<=19;j++){
                int a=u+dx*j,b=v+dz*j;Surface g=local(a,b);
                if(!g.wet()){span=j-1;break;}
                if(g.top!=water||deck-g.ground>7)return List.of();
                for(int d=-width;d<=width;d++){
                    int qu=a+dz*d,qv=b-dx*d;Surface m=local(qu,qv);
                    if(!within(X(qu,qv),Z(qu,qv))||!m.wet()||m.top!=water||deck-m.ground>7||roadAt(qu,qv)!=null)return List.of();
                }
            }
            if(span<3||span>18)return List.of();
            int au=u+dx*(span+1),av=v+dz*(span+1);Surface bank=local(au,av);
            int by=Math.clamp(bank.ground,deck-1,deck+1);
            if(Math.abs(bank.ground-by)>1||!canSlice(au,av,dx,dz,by,width))return List.of();
            var nodes=new ArrayList<Node>();
            for(int j=1;j<=span;j++){
                int a=u+dx*j,b=v+dz*j;nodes.add(new Node(a,b,deck));
                for(int d=-width;d<=width;d++){
                    int wx=X(a+dz*d,b-dx*d),wz=Z(a+dz*d,b-dx*d);
                    roads.put(key(wx,wz),new Cell(wx,deck,wz,Math.abs(d)==width?TerrainWorks.RAIL:TerrainWorks.BRIDGE));
                }
            }
            slice(au,av,dx,dz,by,width,style);nodes.add(new Node(au,av,by));return nodes;
        }
        // A block connector is accepted atomically only if it reaches its
        // second existing street. This makes actual closed blocks where terrain
        // permits rather than creating streets that just aim at them.
        boolean link(Node a,Node b,int width) {
            if(a.u!=b.u&&a.v!=b.v)return false;
            var backup=new LinkedHashMap<>(roads);int previousLanes=lanes.size();
            int dx=Integer.signum(b.u-a.u),dz=Integer.signum(b.v-a.v);
            int len=Math.abs(b.u-a.u)+Math.abs(b.v-a.v);
            if(len<2)return false;
            var path=trace(a.u,a.v,dx,dz,len,width,0,CRAFT);
            Node end=path.isEmpty()?a:path.getLast();
            if(end.u!=b.u||end.v!=b.v||Math.abs(end.y-b.y)>1){
                roads.clear();roads.putAll(backup);while(lanes.size()>previousLanes)lanes.removeLast();return false;
            }
            return true;
        }
        boolean hubCell(int u,int v,int r){
            if(Math.abs(u)>r||Math.abs(v)>r)return false;
            if(u==0||v==0)return true;
            double shear=((seed>>>22)&1)==0?.15:-.15;
            double aspect=(seed&64)==0?.80:1.04;
            double flare=((seed>>>27)&1)==0?.18:-.18;
            return (u*u+v*v/aspect+shear*u*v)<=r*r*(1.02+flare*u/r);
        }
        boolean createSquare(int y) {
            int target=terraces()?(tier==3?7:5):new int[]{4,5,7,9}[tier];
            for(int sz=target;sz>=3;sz-=2){
                boolean safe=true;
                for(int v=-sz;v<=sz&&safe;v++)for(int u=-sz;u<=sz;u++){
                    if(!hubCell(u,v,sz))continue;
                    var a=local(u,v);if(a.wet()||Math.abs(a.ground-y)>3||bankTop(X(u,v),Z(u,v))>y){safe=false;break;}
                }
                if(!safe)continue;
                radius=sz;
                for(int v=-radius;v<=radius;v++)for(int u=-radius;u<=radius;u++)if(hubCell(u,v,radius))roadCell(u,v,y,tier==0?0:2,3);
                return true;
            }
            return false;
        }
        Pad pad(int bx,int bz,int rot,int w,int d,int step,int maxRelief,int maxCut) {
            int half=w/2,min=100000,max=-100000,total=0,n=0;
            for(int v=-3;v<=d+1;v+=step)for(int u=-half-2;u<=half+2;u+=step) {
                int wx=bx+rx(u,v,rot),wz=bz+rz(u,v,rot);
                Surface g=at(wx,wz);
                if(!within(wx,wz)||g.wet())return null;
                min=Math.min(min,g.ground);max=Math.max(max,g.ground);total+=g.ground;n++;
                if(max-min>maxRelief)return null;
            }
            int y=Math.max(max-maxCut,(int)Math.round(total/(double)n));
            if(y-min>9||y+36>terrain.maxY())return null;
            return new Pad(y,min,max);
        }
        GradePad gradePad(int bx,int bz,int rot,int w,int d,int step,int junctionY,int climb,BlueprintCatalog.Blueprint bp) {
            int a=w/2,min=100000,max=-100000,total=0,n=0,required=Integer.MIN_VALUE;
            // Every cell of the enlarged property is checked, not just the
            // house center. Higher front/inside ground would hide windows.
            for(int v=-3;v<=d+1;v+=step)for(int u=-a-2;u<=a+2;u+=step){
                int wx=bx+rx(u,v,rot),wz=bz+rz(u,v,rot);Surface g=at(wx,wz);
                if(!within(wx,wz))return null;
                int dist=bp==null?-1:bp.distanceToFloor(u,v);
                if(bp!=null&&dist>2&&!bp.columns.containsKey(BlueprintCatalog.key(u,v)))continue;
                if(g.wet())return null;
                min=Math.min(min,g.ground);max=Math.max(max,g.ground);total+=g.ground;n++;
                boolean outer=bp!=null?dist>=2:Math.abs(u)==a+2||v==d+1;
                int allowed=outer?3:v<0?1:bp!=null&&dist>0?2:Math.abs(u)<=a&&v<d?1:2;
                required=Math.max(required,g.ground-allowed);
                if(!outer)required=Math.max(required,bankTop(wx,wz));
                if(max-min>11)return null;
            }
            if(n==0)return null;
            int low=Math.max(junctionY-climb,required),high=Math.min(junctionY+climb,min+8);
            if(low>high)return null;
            int floor=Math.clamp((int)Math.round(total/(double)n),low,high);
            if(floor+36>terrain.maxY())return null;
            var skirt=new ArrayList<Integer>();
            if(step==1)for(int v=-3;v<=d+1;v++)for(int u=-a-2;u<=a+2;u++){
                int distance=bp==null?-1:bp.distanceToFloor(u,v);
                if(bp==null&&Math.abs(u)<=a&&v>=0&&v<d||bp!=null&&(distance==0||distance>2))continue;
                int original=at(bx+rx(u,v,rot),bz+rz(u,v,rot)).ground;
                int kind=bp!=null?distance:Math.abs(u)==a+2||v==d+1?2:1;
                // The door approach is owned by the connected road piece.
                if(v<0&&Math.abs(u)<=1)continue;
                skirt.add(u);skirt.add(v);skirt.add(original-floor);skirt.add(kind);
            }
            return new GradePad(floor,min,max,skirt.stream().mapToInt(Integer::intValue).toArray());
        }
        boolean collides(SettlementPiece piece) {
            var bb=piece.getBoundingBox();
            if(!within(bb.minX(),bb.minZ())||!within(bb.minX(),bb.maxZ())||!within(bb.maxX(),bb.minZ())||!within(bb.maxX(),bb.maxZ()))return true;
            for(SettlementPiece other:buildings){
                var ob=other.getBoundingBox();
                // Reserve horizontal land use, not merely intersecting y-ranges:
                // a high cottage may not float above a lower building.
                if(bb.intersects(ob.minX(),ob.minZ(),ob.maxX(),ob.maxZ()))return true;
            }
            return false;
        }
        int distance(Node n){return (int)Math.round(radial(n.u,n.v));}
        boolean isInner(Node n){return distance(n)<=coreRadius();}
        String context(){return new String[]{"hamlet","village","town","city"}[tier];}
        boolean plot(Node n,boolean horizontal,int side,int roadWidth,Lot lot,boolean secondary) {
            // Preserve a compact frontage on flat ground; only lengthen a
            // driveway when the raised foundation needs additional steps.
            for(int extension=0;extension<=3;extension++)if(plotAt(n,horizontal,side,roadWidth,lot,secondary,extension))return true;
            return false;
        }
        Palette masonry(){return tier==3?Palette.WHITEPORT:palette;}
        boolean plotAt(Node n,boolean horizontal,int side,int roadWidth,Lot lot,boolean secondary,int extension) {
            Cell junction=roadAt(n.u,n.v);
            if(junction==null||junction.style>=TerrainWorks.BRIDGE)return false;
            BlueprintCatalog.Blueprint bp=BlueprintCatalog.byId(lot.blueprint);
            boolean attached=bp!=null && bp.terraceHouse();
            boolean row=attached || terraces() && bp!=null && distance(n)<=coreRadius()+17 && bp.rowSafe;
            boolean canTight=row || bp!=null&&isInner(n)&&tier>=2&&bp.w<=11;
            boolean tight=canTight&&extension==0;
            int gap=roadWidth+(canTight?3:4)+extension;
            int rot=(axis+(horizontal?(side>0?0:2):(side>0?3:1)))&3;
            int offsetU=horizontal?0:side,offsetV=horizontal?side:0;
            int fx=X(n.u+offsetU*gap,n.v+offsetV*gap),fz=Z(n.u+offsetU*gap,n.v+offsetV*gap);
            int xa=Integer.MAX_VALUE,za=Integer.MAX_VALUE,xb=Integer.MIN_VALUE,zb=Integer.MIN_VALUE,half0=lot.w/2+(attached?0:row?1:2);
            for(int u:new int[]{-half0,half0})for(int v:new int[]{-3,lot.d+1}){
                int xx=fx+rx(u,v,rot),zz=fz+rz(u,v,rot);if(!within(xx,zz))return false;
                xa=Math.min(xa,xx);xb=Math.max(xb,xx);za=Math.min(za,zz);zb=Math.max(zb,zz);
            }
            for(var other:buildings){var ob=other.getBoundingBox();if(ob.intersects(xa,za,xb,zb))return false;}
            for(int v=0;v<=lot.d+1;v++)for(int u=-half0;u<=half0;u++)if(roads.containsKey(key(fx+rx(u,v,rot),fz+rz(u,v,rot))))return false;
            GradePad base=gradePad(fx,fz,rot,lot.w,lot.d,2,junction.y,1+extension,bp);
            if(base==null)return false;
            base=gradePad(fx,fz,rot,lot.w,lot.d,1,junction.y,1+extension,bp);
            if(base==null)return false;
            long pseed=mix(seed^key(fx,fz)^lot.role);
            if(row){
                int[] cells=base.skirt;
                int kept=0;
                for(int j=0;j<cells.length;j+=4)if(Math.abs(cells[j])<=half0){
                    System.arraycopy(cells,j,cells,kept,4);kept+=4;
                }
                base=new GradePad(base.y,base.min,base.max,Arrays.copyOf(cells,kept));
            }
            var piece=bp==null?SettlementPiece.gradedBuilding(lot.role,masonry(),fx,base.y,fz,lot.w,lot.d,rot,pseed,lot.resident,base.skirt):SettlementPiece.blueprintBuilding(lot.role,masonry(),fx,base.y,fz,lot.w,lot.d,rot,pseed,lot.resident,base.skirt,bp.id,row);
            if(collides(piece))return false;
            if(tight)for(var e:bp.columns.entrySet()){
                int u=(int)(e.getKey()>>32),v=(int)(long)e.getKey();
                if(v<0&&bp.lowOccupancy.contains(e.getKey())&&roads.containsKey(key(fx+rx(u,v,rot),fz+rz(u,v,rot))))return false;
            }
            // Do not put foundations over an existing street or alley; eaves
            // and the apron may occupy its frontage, never the main building.
            int half=lot.w/2;
            for(int v=0;v<=lot.d+1;v++)for(int u=-half-2;u<=half+2;u++)
                if(roads.containsKey(key(fx+rx(u,v,rot),fz+rz(u,v,rot))))return false;
            List<Cell> path=new ArrayList<>();
            int prev=junction.y;
            for(int i=1;i<gap;i++){
                int by=(int)Math.round(junction.y+(base.y-junction.y)*Math.clamp((i-roadWidth)/(double)Math.max(1,gap-3-roadWidth),0.0,1.0));
                // The exact inherited street level wins near the junction.
                Cell mid=roadAt(n.u+offsetU*i,n.v+offsetV*i);
                if(i>=gap-3)by=base.y;
                if(mid!=null){
                    if(i>=gap-3&&mid.y!=base.y)return false;
                    by=mid.y;
                }
                if(Math.abs(by-prev)>1)return false;
                for(int off=-1;off<=1;off++){
                    int ru=n.u+offsetU*i+(horizontal?off:0),rv=n.v+offsetV*i+(horizontal?0:off);
                    Surface g=local(ru,rv);Cell old=roadAt(ru,rv);
                    if(g.wet()||Math.abs(g.ground-by)>3||bankTop(X(ru,rv),Z(ru,rv))>by||old!=null&&(Math.abs(old.y-by)>1||(i>=gap-3&&old.y!=base.y)))return false;
                    int wx=X(ru,rv),wz=Z(ru,rv);
                    if(bp!=null&&i>=gap-3){
                        int lu=rx(wx-fx,wz-fz,(4-rot)&3),lv=rz(wx-fx,wz-fz,(4-rot)&3);
                        if(bp.lowOccupancy.contains(BlueprintCatalog.key(lu,lv))){
                            if(off==0||old!=null)return false;
                            // The stair/porch post belongs to its lot, not the
                            // public route. Keep center threshold unobstructed.
                            continue;
                        }
                    }
                    // A driveway cannot pass through another building.
                    for(SettlementPiece b:buildings)if(b.getBoundingBox().isInside(new net.minecraft.core.BlockPos(wx,by,wz)))return false;
                    path.add(new Cell(wx,by,wz,tier>=2?1:0));
                }
                prev=by;
            }
            if(Math.abs(base.y-prev)>1)return false;
            for(var c:path)roads.putIfAbsent(key(c.x,c.z),c);
            buildings.add(piece);
            if(lot.resident){homes++;homeCapacity+=bp==null?1:Math.max(1,bp.beds);if(isInner(n))innerHomes++;if(secondary)secondaryHomes++;}
            if(lot.role==HALL||lot.role==GUILDHALL||lot.role==MARKET||lot.role==CHAPEL)civic++;
            return true;
        }
        Map<String,Integer> architectureUsage(){
            var used=new HashMap<String,Integer>();
            for(var b:buildings){var bp=BlueprintCatalog.byId(b.blueprint);if(bp!=null)used.merge(bp.archetype(),1,Integer::sum);}
            return used;
        }
        Lot lot(int role,int w,int d,int spacing,boolean resident){return lot(role,w,d,spacing,resident,mix(seed^role^((long)w<<32)^d));}
        Lot rowLot(int role,boolean resident,long variant){
            if(tier!=3)return null;
            var bp=BlueprintCatalog.rowHouse(role,variant);
            if(bp==null)return null;
            return new Lot(role,bp.w,bp.d,bp.w,resident && bp.beds>0,bp.id);
        }
        Lot lot(int role,int w,int d,int spacing,boolean resident,long variant){
            Lot street=rowLot(role,resident,variant);
            if(street!=null)return street;
            var usage=architectureUsage();
            var bp=legacyArchitecture?BlueprintCatalog.selectLegacy(role,palette,w,d,variant,context()):BlueprintCatalog.select(role,palette,w,d,variant,context(),resident,usage);
            if(!legacyArchitecture&&bp==null&&resident&&role!=EDGE_COTTAGE&&role!=TOWNHOUSE){
                bp=BlueprintCatalog.select(role,palette,w,d,variant,context(),false,usage);
            }
            if(bp==null)return new Lot(role,w,d,spacing,resident,"");
            int step=bp.w+5+Math.max(0,spacing-w-5);
            return new Lot(role,bp.w,bp.d,step,resident&&bp.beds>0,bp.id);
        }
        Lot compactLot(int role,int w,int d,int spacing,boolean resident,long variant){
            Lot street=rowLot(role,resident,variant);
            if(street!=null)return street;
            var bp=legacyArchitecture?BlueprintCatalog.compactLegacy(role,palette,w,d,resident,variant,context()):BlueprintCatalog.compact(role,palette,w,d,resident,variant,context(),architectureUsage());
            if(bp==null)return new Lot(role,w,d,spacing,resident,"");
            return new Lot(role,bp.w,bp.d,bp.w+5,resident&&bp.beds>0,bp.id);
        }
        boolean nearWater(Node n){
            for(int d:new int[]{8,16,24})for(int sign:new int[]{-1,1})
                if(local(n.u+d*sign,n.v).wet()||local(n.u,n.v+d*sign).wet())return true;
            return false;
        }
        int countRole(int role){return (int)buildings.stream().filter(b->b.role==role).count();}
        int roleLimit(int role){
            return switch(role){
                case EDGE_COTTAGE,TOWNHOUSE->100;
                case MILL,BARN,GRANARY,STABLE,APOTHECARY->tier==3?2:1;
                case FISHERY,WAREHOUSE,INN,MERCHANT->tier==3?3:2;
                default->tier==3?4:tier==2?3:1;
            };
        }
        int selectRole(int[] roles,int which){
            for(int i=0;i<roles.length;i++){int role=roles[(which+i)%roles.length];if(countRole(role)<roleLimit(role))return role;}
            return EDGE_COTTAGE;
        }
        // Preserve the original placement pass as a last resort on hard sites.
        boolean terraces(){return layout==Layout.TERRACES || layout==Layout.REGIONAL;}
        boolean routed(){return layout==Layout.REGIONAL && form!=Form.HILLSIDE && form!=Form.GRID;}
        boolean urban(){return tier>=2 && (terraces() || layout==Layout.DISTRICTS);}
        Node marketFront;
        boolean byMarket(Node n){
            return marketFront!=null && Math.hypot(n.u-marketFront.u,n.v-marketFront.v)<=19;
        }
        int urbanRole(Node n,int district,int which){
            if(byMarket(n))return selectRole(new int[]{MERCHANT,BAKERY,INN,TOWNHOUSE,APOTHECARY,MERCHANT,WEAVER,TOWNHOUSE},which);
            if(district==QUIET)return selectRole(new int[]{TOWNHOUSE,TOWNHOUSE,WEAVER,TOWNHOUSE,BAKERY,TOWNHOUSE,TOWNHOUSE,APOTHECARY},which);
            if(district==CRAFT)return selectRole(new int[]{SMITHY,TOWNHOUSE,CARPENTER,WEAVER,POTTERY,TOWNHOUSE,CARPENTER,TOWNHOUSE},which);
            return selectRole(new int[]{MERCHANT,TOWNHOUSE,INN,BAKERY,TOWNHOUSE,MERCHANT,TOWNHOUSE,APOTHECARY},which);
        }
        Lot choose(Node n, int district, int side, int serial){
            int dist=distance(n);long h=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^(side*0x9E3779B97F4A7C15L));
            boolean central=tier>=2&&isInner(n);
            int which=Math.floorMod((int)h+serial,8);
            int extra=(int)((h>>>19)&1)*2;
            boolean dockside=(shoreSide!=0 || district==QUAY || form==Form.CROSSING)&&nearWater(n);
            if(urban() && dockside && (district==QUAY || !byMarket(n)) && district!=TRADE && (serial&1)==0){
                if(countRole(FISHERY)<=countRole(WAREHOUSE) && countRole(FISHERY)<roleLimit(FISHERY))
                    return lot(FISHERY,9,11+extra,15,true,h);
                if(countRole(WAREHOUSE)<roleLimit(WAREHOUSE))return lot(WAREHOUSE,11,14+extra,17,false,h);
            }
            if(dockside&&!central&&((serial&3)==0)&&countRole(FISHERY)<roleLimit(FISHERY))return lot(FISHERY,9,11+extra,15,true,h);
            if(dockside&&district!=TRADE&&(serial&3)==1&&countRole(WAREHOUSE)<roleLimit(WAREHOUSE))return lot(WAREHOUSE,11,14+extra,17,false,h);
            if(central || byMarket(n) || terraces() && dist<=coreRadius()+14){
                int[] trade={TOWNHOUSE,MERCHANT,BAKERY,TOWNHOUSE,INN,TOWNHOUSE,WEAVER,APOTHECARY};
                int[] craft={SMITHY,TOWNHOUSE,CARPENTER,BAKERY,POTTERY,TOWNHOUSE,WEAVER,TOWNHOUSE};
                int role=urban()?urbanRole(n,district,which):selectRole(district==CRAFT?craft:trade,which);
                int w=role==INN||role==MERCHANT?13:11;
                return lot(role,w,14+extra,w+5,true,h);
            }
            if(tier<=1&&dist<32){
                // Predominantly agricultural households, not a row of city shops.
                int[] uses=tier==0?new int[]{EDGE_COTTAGE,EDGE_COTTAGE,EDGE_COTTAGE,BARN,EDGE_COTTAGE,CARPENTER,EDGE_COTTAGE,WEAVER}:new int[]{EDGE_COTTAGE,EDGE_COTTAGE,BAKERY,EDGE_COTTAGE,CARPENTER,WEAVER,SMITHY,EDGE_COTTAGE};
                int role=selectRole(uses,which);return lot(role,9+extra,11+extra,15+extra,residential(role),h);
            }
            // Edge courtyards are wider but no isolated homes beyond the street graph.
            if(dist>=coreRadius()+10){
                int[] edge={EDGE_COTTAGE,STABLE,CARPENTER,BARN,GRANARY,EDGE_COTTAGE,MILL,WEAVER};
                int role=selectRole(edge,which);int w=role==EDGE_COTTAGE?9:11;
                return lot(role,w,role==STABLE?14:12,20,residential(role),h);
            }
            int[] near={EDGE_COTTAGE,SMITHY,BAKERY,EDGE_COTTAGE,MERCHANT,EDGE_COTTAGE,INN,CARPENTER};
            int role=selectRole(near,which);int w=role==INN?13:9+extra;
            return lot(role,w,role==INN?16:12+extra,tier>=2?18:16,true,h);
        }
        void frontage(Lane lane,boolean inner,int cap){
            var path=lane.nodes;boolean horizontal=lane.horizontal;
            for(int side:new int[]{-1,1}){
                int i=2,serial=0,failures=0;
                Node lastAccepted=null;
                while(i<path.size()-2&&buildings.size()<cap){
                    Node n=path.get(i);
                    if(distance(n)<radius+1||isInner(n)!=inner){i++;continue;}
                    int dist=distance(n);
                    // Open much more land between buildings toward the fringe.
                    if(!inner&&dist>coreRadius()+(terraces()?17:7)){
                        long density=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^side);
                        int q=Math.floorMod((int)density,100);
                        int keep=Math.clamp(78-(dist-coreRadius())*2,24,75);
                        if(q>=keep){i+=3;continue;}
                    }
                    // Don't stack fronts at multiple near-identical bend nodes.
                    if(lastAccepted!=null&&Math.abs(n.u-lastAccepted.u)+Math.abs(n.v-lastAccepted.v)<(tier==3?7:9)){i++;continue;}
                    Lot wanted=choose(n,lane.district,side,serial);boolean placed=false;
                    boolean secondary=lane.district!=TRADE;
                    // Exhaust the larger plot along several frontage positions
                    // before shortening its depth; avoid needless tiny houses.
                    List<Lot> options=new ArrayList<>();options.add(wanted);
                    long variant=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^side^serial);
                    if(tier==3 && !wanted.blueprint.startsWith("harbour_") && dist<=coreRadius()+17){
                        var dwelling=rowLot(TOWNHOUSE,true,variant);
                        if(dwelling!=null)options.add(dwelling);
                    }
                    if(!wanted.blueprint.startsWith("harbour_")){
                        var alternative=legacyArchitecture?BlueprintCatalog.smallerOriginalLegacy(wanted.role,palette,wanted.w,wanted.d,wanted.blueprint,variant,context()):BlueprintCatalog.smallerOriginal(wanted.role,palette,wanted.w,wanted.d,wanted.blueprint,variant,context(),architectureUsage());
                        if(alternative!=null)options.add(new Lot(wanted.role,alternative.w,alternative.d,alternative.w+5,wanted.resident&&alternative.beds>0,alternative.id));
                        if(wanted.d>13)options.add(compactLot(wanted.role,wanted.w,13,wanted.step,wanted.resident,variant));
                        if(wanted.w>9||wanted.d>12)options.add(compactLot(wanted.role,9,12,14,wanted.resident,variant));
                        if(wanted.blueprint.startsWith("v07_")){
                            var old=BlueprintCatalog.compactLegacy(wanted.role,palette,wanted.w,wanted.d,wanted.resident,variant,context());
                            if(old!=null)options.add(new Lot(wanted.role,old.w,old.d,old.w+5,wanted.resident&&old.beds>0,old.id));
                        }
                    }
                    // A commercial district still needs occupied houses.
                    // Failed full-size storefronts may yield to a real compact
                    // dwelling, not leave every otherwise buildable lot empty.
                    if(tier>=2&&inner&&innerHomes<(tier==3?8:4))options.add(compactLot(TOWNHOUSE,11,12,16,true,variant));
                    else if(!inner&&homes<(tier==3?18:tier==2?10:4))options.add(compactLot(EDGE_COTTAGE,9,12,14,true,variant));
                    tries: for(Lot candidate:options)for(int shift=0;shift<=4&&i+shift<path.size()-1;shift++){
                        Node q=path.get(i+shift);
                        if(isInner(q)!=inner)continue;
                        if(plot(q,horizontal,side,lane.width,candidate,secondary)){wanted=candidate;i+=shift;lastAccepted=q;placed=true;break tries;}
                    }
                    if(placed){serial++;failures=0;
                        int jitter=Math.floorMod((int)mix(variant^serial),inner?4:7);
                        if(wanted.blueprint.startsWith("harbour_") && dist<=coreRadius()+17)i+=wanted.w;
                        else if(terraces() && dist<=coreRadius()+17)i+=Math.max(8,wanted.w/2+6);
                        else i+=Math.max(9,wanted.step+(inner?jitter-1:4+jitter+Math.max(0,(dist-coreRadius())/7)));
                    }
                    else {failures++;i+=terraces()?2:4;if(failures>5&&lastAccepted!=null)break;}
                }
            }
        }
        void infill(int cap,boolean inner){
            record Front(Node node,Lane lane,int side,long tie){}
            var fronts=new ArrayList<Front>();
            for(Lane lane:List.copyOf(lanes))for(int i=1;i<lane.nodes.size()-1;i+=2){
                Node n=lane.nodes.get(i);
                if(distance(n)<radius+1||isInner(n)!=inner)continue;
                for(int side:new int[]{1,-1})fronts.add(new Front(n,lane,side,mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^side)));
            }
            // Fill the topological core first; peripheral development remains
            // sparse rather than carpet-filling the last available lots.
            fronts.sort(Comparator.comparingInt((Front f)->distance(f.node)/6).thenComparingLong(Front::tie));
            int initial=buildings.size(),attempt=0,target=inner?cap:Math.min(cap,initial+(tier==3?5:tier==2?4:3));
            for(var f:fronts){
                if(buildings.size()>=target||++attempt>360)break;
                if(!inner&&distance(f.node)>coreRadius()+17&&Math.floorMod(f.tie,3)!=0)continue;
                boolean core=tier>=2&&inner;
                int role=core?TOWNHOUSE:EDGE_COTTAGE;
                if(core&&(!urban()||byMarket(f.node)||f.lane.district==TRADE)&&countRole(MERCHANT)<roleLimit(MERCHANT)&&Math.floorMod(f.tie,6)==0)role=MERCHANT;
                var lot=compactLot(role,core?11:9,core?13:12,14,true,f.tie);
                if(plot(f.node,f.lane.horizontal,f.side,f.lane.width,lot,f.lane.district!=TRADE))continue;
                if(core){
                    lot=compactLot(TOWNHOUSE,9,11,14,true,f.tie);
                    plot(f.node,f.lane.horizontal,f.side,f.lane.width,lot,true);
                }
            }
        }
        void expandDistricts(int cap){
            if(tier==0)return;
            record Growth(Node n,Lane lane,int side,int free,long tie){}
            var options=new ArrayList<Growth>();
            for(Lane lane:List.copyOf(lanes))for(int j=4;j<lane.nodes.size()-2;j+=4){
                Node n=lane.nodes.get(j);int dist=distance(n);
                if(dist<radius+3||dist>coreRadius()+12)continue;
                for(int side:new int[]{1,-1}){
                    int du=lane.horizontal?0:side,dv=lane.horizontal?side:0;
                    int free=0;
                    for(int forward:new int[]{6,12,18,24})for(int cross:new int[]{-5,0,5}){
                        int a=n.u+du*forward+(lane.horizontal?cross:0),b=n.v+dv*forward+(lane.horizontal?0:cross);
                        if(!within(X(a,b),Z(a,b))||reserved(X(a,b),Z(a,b)))continue;
                        Surface g=local(a,b);if(!g.wet()&&Math.abs(g.ground-n.y)<=Math.max(4,forward/3))free++;
                    }
                    if(free>=7)options.add(new Growth(n,lane,side,free,mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^side)));
                }
            }
            options.sort(Comparator.comparingInt((Growth g)->-(g.free*7-Math.abs(distance(g.n)-coreRadius()/2)*2)).thenComparingLong(Growth::tie));
            int grown=0,tried=0,target=Math.min(cap,new int[]{7,16,30,72}[tier]);
            for(var g:options){
                if(buildings.size()>=target||grown>=(tier==3?6:tier==2?3:2)||++tried>65)break;
                int du=g.lane.horizontal?0:g.side,dv=g.lane.horizontal?g.side:0;
                var roadBackup=new LinkedHashMap<>(roads);int laneBefore=lanes.size(),buildingBefore=buildings.size();
                int h0=homes,c0=homeCapacity,i0=innerHomes,s0=secondaryHomes,civic0=civic;
                int length=(tier==1?14:22)+Math.floorMod((int)g.tie,11);
                var path=trace(g.n.u,g.n.v,du,dv,length,1,7,QUIET,signedCurve(g.tie,5));
                if(path.size()>=12){
                    for(int side:new int[]{1,-1})for(int j=3;j<path.size()-2&&buildings.size()<target;j+=3){
                        Node n=path.get(j);
                        int role=tier>=2&&isInner(n)?TOWNHOUSE:EDGE_COTTAGE;
                        int w=role==TOWNHOUSE?11:9;
                        var lot=compactLot(role,w,13,w+4,true,mix(g.tie^j^side));
                        if(plot(n,du!=0,side,1,lot,true))j+=Math.max(5,lot.step-3);
                    }
                }
                if(buildings.size()-buildingBefore>=2){grown++;continue;}
                roads.clear();roads.putAll(roadBackup);while(lanes.size()>laneBefore)lanes.removeLast();while(buildings.size()>buildingBefore)buildings.removeLast();
                homes=h0;homeCapacity=c0;innerHomes=i0;secondaryHomes=s0;civic=civic0;
            }
        }
        int signedCurve(long id,int magnitude){return (mix(seed^id)&1)==0?magnitude:-magnitude;}
        List<Node> arm(int dir,int length,int width,int bend,int district,int id){
            int du=switch(dir&3){case 0->1;case 2->-1;default->0;};
            int dv=switch(dir&3){case 1->1;case 3->-1;default->0;};
            return trace(du*radius,dv*radius,du,dv,length-radius,width,bend,district,signedCurve(id,Math.max(2,bend-2)));
        }
        Node atDistance(List<Node> path,int desired){
            return path.stream().filter(n->distance(n)>=radius+4).min(Comparator.comparingInt(n->Math.abs(distance(n)-desired))).orElse(null);
        }
        List<Node> branch(List<Node> arm,boolean armHorizontal,int side,int preferred,int length,int salt){
            Node n=atDistance(arm,preferred);if(n==null||Math.abs(distance(n)-preferred)>10)return List.of();
            int du=armHorizontal?0:side,dv=armHorizontal?side:0;
            return trace(n.u,n.v,du,dv,length,1,7,CRAFT,signedCurve(salt,5));
        }
        // Short, unequal block edges join actual existing roads. A failed
        // bend is rolled back; on rough terrain a district stays a cul-de-sac.
        boolean organicLink(Node a,Node b,int width,int salt){
            if(a==null||b==null)return false;
            int len=Math.abs(a.u-b.u)+Math.abs(a.v-b.v);if(len<9||len>38)return false;
            if(a.u==b.u||a.v==b.v)return link(a,b,width);
            var backup=new LinkedHashMap<>(roads);int before=lanes.size();
            boolean firstU=(mix(seed^salt)&1)==0;
            int midU=firstU?b.u:a.u,midV=firstU?a.v:b.v;
            var p=trace(a.u,a.v,Integer.signum(midU-a.u),Integer.signum(midV-a.v),Math.abs(midU-a.u)+Math.abs(midV-a.v),width,0,QUIET);
            Node end=p.isEmpty()?a:p.getLast();
            if(end.u==midU&&end.v==midV){
                var q=trace(end.u,end.v,Integer.signum(b.u-end.u),Integer.signum(b.v-end.v),Math.abs(b.u-end.u)+Math.abs(b.v-end.v),width,0,QUIET);
                Node finish=q.isEmpty()?end:q.getLast();
                if(finish.u==b.u&&finish.v==b.v&&Math.abs(finish.y-b.y)<=1)return true;
            }
            roads.clear();roads.putAll(backup);while(lanes.size()>before)lanes.removeLast();return false;
        }
        // Find dry, buildable shelves for long streets. Sample both frontages,
        // favour a level run and keep enough room for two back-to-back plots.
        int corridor(int sign,boolean horizontal,int reach){
            int best=0; double cost=Double.POSITIVE_INFINITY;
            int preferred=(horizontal?38:42)+2*Math.floorMod((int)mix(seed^sign^(horizontal?51:83)),4);
            for(int offset=32;offset<=50;offset+=2){
                int line=offset*sign,prev=local(0,0).ground,wet=0;
                double score=Math.abs(offset-preferred)*1.5;
                for(int t=-reach;t<=reach;t+=4){
                    int u=horizontal?t:line,v=horizontal?line:t;
                    Surface a=local(u,v);
                    if(a.wet()){wet++;score+=45;continue;}
                    if(t!=-reach)score+=Math.abs(a.ground-prev)*3;
                    prev=a.ground;
                    for(int side:new int[]{-1,1}){
                        Surface b=local(u+(horizontal?0:side*12),v+(horizontal?side*12:0));
                        score+=b.wet()?9:Math.max(0,Math.abs(b.ground-a.ground)-1)*2;
                    }
                }
                if(wet<=reach/5 && score<cost){best=line;cost=score;}
            }
            return best;
        }
        // Choose from the actual shore, relief and channel at this site. Local
        // u follows the trading route, v points across it. A flat site may
        // have a planned quarter, an old circuit, or a fork in the highway.
        private enum Form { OLD_TOWN, FORK, GRID, HILLSIDE, HILLTOP, HARBOUR, CROSSING }
        Form form;
        int wetDir,waterDistance,farBank;
        Node focus;
        int firstWater(int dir,int across){
            for(int d=10;d<=54;d+=2){
                if(local(rx(d,across,dir),rz(d,across,dir)).wet()){
                    if(local(rx(d-1,across,dir),rz(d-1,across,dir)).wet())d--;
                    return d;
                }
            }
            return 0;
        }
        Form chooseForm(){
            int sea=-1;
            for(int dir:new int[]{1,3,0,2}){
                int near=firstWater(dir,0);
                if(near==0)continue;
                int left=firstWater(dir,-12),right=firstWater(dir,12);
                if(left==0 && right==0)continue;
                int end=near;
                while(end-near<=18 && local(rx(end,0,dir),rz(end,0,dir)).wet())end++;
                if(end-near>=3 && end-near<=18 && end<=49 &&
                        local(rx(near,0,dir),rz(near,0,dir)).top-local(rx(near,0,dir),rz(near,0,dir)).ground<=5){
                    wetDir=dir;waterDistance=near;farBank=end;
                    return Form.CROSSING;
                }
                if((dir&1)==1 && end-near>18 && (sea<0 || near<waterDistance)){
                    sea=dir;waterDistance=near;
                }
            }
            if(sea>=0){wetDir=sea;return Form.HARBOUR;}
            int low=Integer.MAX_VALUE,high=Integer.MIN_VALUE;
            for(int u=-36;u<=36;u+=12)for(int v=-36;v<=36;v+=12){
                Surface g=local(u,v);
                if(!g.wet()){low=Math.min(low,g.ground);high=Math.max(high,g.ground);}
            }
            int summit=local(0,0).ground,drop=0;
            for(int dir=0;dir<4;dir++){
                Surface rim=local(rx(36,0,dir),rz(36,0,dir));
                if(!rim.wet() && summit-rim.ground>=5)drop++;
            }
            if(drop>=3 && high<=summit+2)return Form.HILLTOP;
            if(high-low>=14)return Form.HILLSIDE;
            return switch(Math.floorMod((int)mix(seed^0x726f6164L),5)){
                case 0->Form.GRID;
                case 1,2->Form.OLD_TOWN;
                default->Form.FORK;
            };
        }
        // A run has a destination rather than per-block random turns. All
        // segments still use trace() for height, clearance and bridge checks.
        List<Node> run(Node start,int dir,int len,int width,int district,int drift){
            if(start==null||len<=0)return List.of();
            return trace(start.u,start.v,rx(1,0,dir),rz(1,0,dir),len,width,
                district==QUAY?18:Math.abs(drift)+4,district,drift);
        }
        Node hub(){return new Node(0,0,roadAt(0,0).y);}
        Node endOf(List<Node> path){return path.isEmpty()?null:path.getLast();}
        Node along(List<Node> path,int i){return path.size()<=i?null:path.get(i);}
        void oldTown(){
            int flip=(seed&1)==0?1:-1,reach=tier==3?74:58;
            int north=flip>0?1:3,south=(north+2)&3;
            // An offset, chamfered belt around the old market. Short spokes
            // terminate at the belt, with longer roads only at selected gates.
            var east=run(hub(),0,reach,2,TRADE,flip*7);
            var west=run(hub(),2,reach-10,2,TRADE,flip*4);
            var upper=run(hub(),north,38,1,QUIET,flip*6);
            var lower=run(hub(),south,reach-6,1,CRAFT,flip*9);
            for(int side:new int[]{1,-1}){
                int dir=side==1?0:2;
                var trunk=side==1?east:west;
                Node gate=atDistance(trunk,side==1?37:41);
                for(int sign:new int[]{1,-1}){
                    Node crown=atDistance(sign==1?upper:lower,sign==1?34:39);
                    if(gate==null || crown==null)continue;
                    int zone=side==sign?QUIET:CRAFT;
                    var edge=run(crown,dir,20+Math.floorMod((int)mix(seed+side*7+sign),8),1,zone,side*sign*flip*4);
                    Node corner=endOf(edge);
                    if(corner==null)continue;
                    int delta=gate.u-corner.u;
                    int len=Math.abs(gate.v-corner.v);
                    if(len>0 && len<56)run(corner,gate.v>corner.v?1:3,len,1,zone,
                        Integer.signum(gate.v-corner.v)*Math.clamp(delta,-len,len));
                    if(side==sign && tier==3)run(corner,dir,28,1,zone,-flip*7);
                }
            }
        }
        void hilltop(){
            // The broad road approaches from the gentlest available saddle.
            // Houses face a chamfered circuit below the civic summit.
            int entry=0,best=Integer.MAX_VALUE;
            for(int dir=0;dir<4;dir++){
                int cost=0,prev=hub().y;
                for(int d=6;d<=60;d+=6){
                    Surface a=local(rx(d,0,dir),rz(d,0,dir));
                    int step=Math.abs(a.ground-prev);
                    cost+=a.wet()?80:step*step;
                    prev=a.ground;
                }
                if(cost<best){best=cost;entry=dir;}
            }
            var approach=run(hub(),entry,tier==3?74:58,2,TRADE,0);
            focus=atDistance(approach,32);
            for(int sign:new int[]{-1,1}){
                int cross=entry+sign;
                var spoke=run(hub(),cross,sign>0?60:41,1,sign>0?QUIET:CRAFT,0);
                Node gate=atDistance(spoke,36);
                for(int turn:new int[]{-1,1}){
                    int dir=turn>0?entry:entry+2;
                    int district=turn>0?CRAFT:QUIET;
                    Node corner=endOf(run(gate,dir,25,1,district,turn*sign*9));
                    Node join=endOf(run(corner,cross+2,27,1,district,-turn*sign*11));
                    if(turn<0 && sign>0)run(join,dir,tier==3?29:19,1,QUIET,5);
                    if(turn==sign)run(corner,dir,27,1,CRAFT,sign*10);
                }
            }
        }
        void forkTown(){
            int dir=(seed&1)==0?0:2,reach=tier==3?76:60;
            int bias=(seed&4)==0?1:-1;
            var trunk=run(hub(),dir+2,reach,2,TRADE,bias*5);
            // The market sits at the split. Streets open out in a fan and
            // then straighten, leaving irregular wedges for workshops.
            focus=endOf(run(hub(),dir,14,2,TRADE,0));
            for(int s:new int[]{1,-1}){
                int turn=dir+s;
                var fork=run(focus,turn,s==bias?32:25,1,s==bias?TRADE:CRAFT,s*16);
                Node elbow=endOf(fork);
                run(elbow,dir,reach-32,1,s==bias?TRADE:QUIET,-s*6);
                run(elbow,turn,tier==3?24:15,1,QUIET,-s*5);
                var back=run(atDistance(trunk,s==bias?31:43),turn,tier==3?55:42,1,s==bias?QUIET:CRAFT,s*6);
                Node junction=atDistance(back,46);
                run(junction,dir+2,26,1,QUIET,s*6);
                run(junction,dir,35,1,CRAFT,-s*4);
            }
            run(focus,dir,reach-18,1,QUIET,0);
        }
        void crossingTown(){
            int reach=tier==3?73:59;
            var crossing=run(hub(),wetDir,reach,2,TRADE,0);
            var landward=run(hub(),wetDir+2,reach-6,2,TRADE,6);
            if(crossing.stream().noneMatch(n->roadAt(n.u,n.v)!=null && roadAt(n.u,n.v).style==TerrainWorks.BRIDGE))return;
            focus=along(crossing,Math.max(0,waterDistance-6));
            Node landing=along(crossing,farBank+6);
            for(int sign:new int[]{1,-1}){
                int turn=wetDir+sign;
                var street=run(waterDistance<30?hub():focus,turn,reach-8,1,sign>0?QUIET:CRAFT,sign*4);
                run(atDistance(street,36),wetDir+2,45,1,CRAFT,sign*7);
                run(landing,turn,sign>0?reach-16:reach-30,1,sign>0?CRAFT:QUIET,sign*4);
                run(atDistance(landward,36),turn,33,1,QUIET,-sign*3);
            }
        }
        void harbourTown(){
            int reach=tier==3?75:59,inland=wetDir+2;
            int quayEnd=(seed&1)==0?-1:1;
            focus=endOf(run(hub(),wetDir,Math.max(3,waterDistance-7),2,TRADE,0));
            var rise=run(hub(),inland,reach-12,1,QUIET,6);
            for(int sign:new int[]{-1,1}){
                int dir=wetDir+sign;
                var waterfront=run(focus,dir,reach-(sign==quayEnd?8:21),1,QUAY,0);
                var main=run(hub(),dir,reach,2,TRADE,-sign*5);
                Node cross=atDistance(main,sign==quayEnd?36:48);
                run(cross,inland,sign==quayEnd?48:32,1,sign==quayEnd?CRAFT:QUIET,sign*6);
                run(atDistance(rise,36),dir,reach-18,1,QUIET,sign*5);
                if(cross!=null && !waterfront.isEmpty()){
                    Node dock=waterfront.stream().min(Comparator.comparingInt(n->Math.abs(n.u-cross.u))).orElseThrow();
                    int distance=Math.abs(dock.v-cross.v);
                    if(distance>5 && distance<55)run(cross,wetDir,distance,1,CRAFT,0);
                }
            }
        }
        boolean variedStreets(){
            form=chooseForm();
            switch(form){
                case GRID -> terraceStreets();
                case HILLSIDE -> terraceStreets();
                case HILLTOP -> hilltop();
                case OLD_TOWN -> oldTown();
                case FORK -> forkTown();
                case HARBOUR -> harbourTown();
                case CROSSING -> {crossingTown();if(focus==null)return false;}
            }
            return true;
        }

        void terraceStreets(){
            int reach=tier==3?78:62, cross=tier==3?60:47;
            var east=arm(0,reach,2,12,TRADE,45);
            var west=arm(2,reach-4,2,12,TRADE,79);
            int left=corridor(-1,false,cross/2),right=corridor(1,false,cross/2);
            for(int sign:new int[]{-1,1}){
                int shelf=corridor(sign,true,cross);
                var spine=arm(sign>0?1:3,cross,1,8,sign==shoreSide?CRAFT:QUIET,123);
                if(spine.isEmpty() || shelf==0)continue;
                Node start=spine.stream().min(Comparator.comparingInt(n->Math.abs(n.v-shelf))).orElseThrow();
                if(Math.abs(start.v-shelf)>4)continue;
                for(int direction:new int[]{-1,1}){
                    int length=cross-direction*start.u;
                    trace(start.u,start.v,direction,0,length,1,10,sign==shoreSide||direction<0?CRAFT:QUIET);
                }
            }
            for(int line:new int[]{left,right}){
                if(line==0)continue;
                var path=line<0?west:east;
                Node start=path.stream().min(Comparator.comparingInt(n->Math.abs(n.u-line))).orElse(null);
                if(start==null||Math.abs(start.u-line)>3)continue;
                for(int sign:new int[]{-1,1})
                    trace(start.u,start.v,0,sign,cross-sign*start.v,1,6,line<0?CRAFT:QUIET);
            }
        }
        void organicStreets(){
            int main=new int[]{30,43,64,80}[tier];
            int shortMain=main-(6+Math.floorMod((int)seed,8));
            int width=tier>=2?2:1;
            var east=arm(0,main,width,tier>=2?13:8,TRADE,45);
            var west=arm(2,shortMain,width,tier>=2?11:8,TRADE,79);
            if(tier==0){
                if((seed&3)!=0)branch(east,true,(seed&4)==0?1:-1,15,12,93);
                return;
            }
            int side=(shoreSide!=0?-shoreSide:((seed&8)==0?1:-1));
            int dir=side>0?1:3;
            var north=arm(dir,tier==1?29:tier==2?44:62,1,9,QUIET,123);
            if(tier==1){
                if((seed&3)==0)branch(west,true,-side,19,17,173);
                else branch(east,true,side,21,15,127);
                branch(west,true,-side,28,12,181);
                return;
            }
            List<Node> south;
            if((seed&32)==0){
                var fork=((seed&16)==0?east:west);Node n=atDistance(fork,tier==3?17:15);
                south=n==null?arm(dir==1?3:1,tier==2?35:53,width,9,CRAFT,247):
                    trace(n.u,n.v,0,-side,tier==2?31:48,width,11,CRAFT,signedCurve(247,9));
            }else south=arm(dir==1?3:1,tier==2?35:53,width,9,CRAFT,247);
            var b1=branch(east,true,side,tier==2?25:32,tier==2?25:34,273);
            var b2=branch(west,true,-side,tier==2?26:35,tier==2?24:31,389);
            if(shoreSide!=0){
                var inland=branch(west,true,side,tier==2?25:32,tier==2?24:35,397);
                if(inland.size()>=17){Node end=inland.getLast();trace(end.u,end.v,1,0,tier==2?24:35,1,8,CRAFT,signedCurve(401,6));}
            }
            if(tier==2){
                branch(north,false,-1,33,23,395);
                if(!b1.isEmpty())organicLink(b1.getLast(),atDistance(north,29),1,403);
                return;
            }
            var b3=branch(north,false,-1,35,34,411);
            var b4=branch(south,false,1,27,34,557);
            if((seed&16)==0){branch(east,true,-side,53,24,583);branch(west,true,side,49,20,589);}
            else {branch(west,true,side,44,27,589);branch(east,true,-side,47,19,583);}
            branch(north,false,1,46,24,591);
            branch(south,false,-1,40,25,593);
            if(!b1.isEmpty())organicLink(b1.getLast(),atDistance(north,39),1,601);
            if(!b2.isEmpty())organicLink(b2.getLast(),atDistance(south,35),1,607);
            if(!b3.isEmpty())organicLink(b3.getLast(),atDistance(west,38),1,613);
            if(!b4.isEmpty())organicLink(b4.getLast(),atDistance(east,40),1,617);
        }
        boolean civicFront(Node n,int side,Lot l){return plot(n,true,side,0,l,false);}
        // A paved apron opens directly off the high street. Stage only new
        // cells. A rejected plot must leave every inherited road unchanged.
        boolean marketCourt(Node n,Lane lane,int side,Lot market){
            int depth=tier==3?5:3, half=tier==3?6:5;
            var added=new ArrayList<Long>();
            boolean placed=false;
            try{
                for(int row=0;row<=lane.width+depth;row++){
                    int span=half-(row==lane.width+depth?1:0);
                    for(int cross=-span;cross<=span;cross++){
                        int u=n.u+(lane.horizontal?cross:side*row);
                        int v=n.v+(lane.horizontal?side*row:cross);
                        Cell old=roadAt(u,v);
                        if(old!=null){
                            if(old.style>=TerrainWorks.BRIDGE || Math.abs(old.y-n.y)>1)return false;
                            continue;
                        }
                        if(!roadCell(u,v,n.y,2,2))return false;
                        added.add(key(X(u,v),Z(u,v)));
                    }
                }
                if(added.size()<half*depth)return false;
                placed=plot(n,lane.horizontal,side,lane.width+depth,market,false);
                return placed;
            }finally{
                if(!placed)for(long k:added)roads.remove(k);
            }
        }
        int landmarkCost(Node n,Lane lane,int role,int preferred){
            int cost=Math.abs(distance(n)-preferred);
            if(!urban())return cost;
            if(role==MARKET && focus!=null)cost=(int)Math.hypot(n.u-focus.u,n.v-focus.v);
            if((form==Form.HILLSIDE || form==Form.HILLTOP) && (role==GUILDHALL || role==CHAPEL))
                cost-=4*(n.y-local(0,0).ground);
            int district=role==CHAPEL?QUIET:role==BATHHOUSE?CRAFT:TRADE;
            return cost+(lane.district==district?0:18);
        }
        boolean placeLandmark(int role,int w,int d,int preferred,int minimum,int maximum){
            record Front(Node n,Lane lane){}
            var sites=new ArrayList<Front>();
            for(Lane lane:lanes)for(int i=1;i<lane.nodes.size()-1;i+=2){
                Node n=lane.nodes.get(i);if(distance(n)>=minimum&&distance(n)<=maximum)sites.add(new Front(n,lane));
            }
            sites.sort(Comparator.comparingInt(a->landmarkCost(a.n,a.lane,role,preferred)));
            Lot landmark=lot(role,w,d,w+5,false);
            if(urban() && role==MARKET){
                for(var a:sites){
                    if(a.lane.district!=TRADE && a.lane.district!=QUAY)continue;
                    for(int side:new int[]{1,-1})if(marketCourt(a.n,a.lane,side,landmark)){
                        marketFront=a.n;
                        return true;
                    }
                }
            }
            for(var a:sites)for(int side:new int[]{1,-1}){
                if(plot(a.n,a.lane.horizontal,side,a.lane.width,landmark,false)){
                    if(urban() && role==MARKET)marketFront=a.n;
                    return true;
                }
            }
            return false;
        }
        void civicSquare(int y){
            if(tier==0)return;
            if(tier==1){
                placeLandmark(CHAPEL,13,16,19,10,32);
                return;
            }
            placeLandmark(tier==3?GUILDHALL:MARKET,tier==3?19:13,tier==3?21:11,15,10,30);
            placeLandmark(CHAPEL,tier==3?17:13,tier==3?19:16,21,12,39);
            if(tier==3){placeLandmark(MARKET,13,11,26,14,42);placeLandmark(BATHHOUSE,13,15,37,24,54);}
        }
        boolean tryLighthouse(int x0,int y,int z0,int rot){
            Pad p=pad(x0,z0,rot,7,7,1,8,2);
            if(p==null||Math.abs(p.y-y)>4)return false;
            var b=SettlementPiece.building(LIGHTHOUSE,masonry(),x0,p.y,z0,7,7,rot,mix(seed^key(x0,z0)),false);
            if(collides(b))return false;
            // A lighthouse is a coastal satellite; it must sit beside the
            // landing and not occupy a lane.
            for(int v=0;v<=7;v++)for(int u=-4;u<=4;u++)
                if(roads.containsKey(key(x0+rx(u,v,rot),z0+rz(u,v,rot))))return false;
            buildings.add(b);return true;
        }
        void shore() {
            if(tier==0)return;
            var entries = new ArrayList<>(roads.values());
            // Prefer a waterfront route already associated with the settlement.
            entries.sort(Comparator.comparingInt(c->Math.abs(c.x-x)+Math.abs(c.z-z)));
            int checked=0;
            for(int a=0;a<entries.size();a+=Math.max(1,entries.size()/40)){
                Cell c=entries.get(a);if(++checked>52)break;
                for(int rot=0;rot<4;rot++){
                    int gx=rx(0,1,rot),gz=rz(0,1,rot);
                    int distance=1,water=-1000;boolean safe=true;
                    for(;distance<=24;distance++){
                        Surface cur=at(c.x+gx*distance,c.z+gz*distance);
                        if(cur.wet()){water=cur.top;break;}
                        if(Math.abs(cur.ground-c.y)>7){safe=false;break;}
                    }
                    if(!safe||distance<2||distance>24||Math.abs(c.y-water)>Math.min(7,distance-1))continue;
                    int px=c.x+gx*(distance-1),pz=c.z+gz*(distance-1);
                    for(int e=2;e<=11&&safe;e++)for(int d=-2;d<=2;d++) {
                        Surface wet=at(px+rx(d,e,rot),pz+rz(d,e,rot));
                        if(!wet.wet()||wet.top!=water||wet.top-wet.ground>12){safe=false;break;}
                    }
                    if(!safe)continue;
                    var dock=SettlementPiece.building(DOCK,masonry(),px,water+1,pz,5,13,rot,mix(seed^key(px,pz)),false);
                    if(collides(dock))continue;
                    var path=new ArrayList<Cell>();int last=c.y;
                    for(int j=1;j<distance&&safe;j++){
                        int by=(int)Math.round(c.y+(water+1-c.y)*j/(double)(distance-1));
                        Cell old=roads.get(key(c.x+rx(0,j,rot),c.z+rz(0,j,rot)));
                        if(old!=null)by=old.y;
                        if(Math.abs(by-last)>1){safe=false;break;}last=by;
                        for(int d=-1;d<=1;d++){
                            int qx=c.x+rx(d,j,rot),qz=c.z+rz(d,j,rot);Surface qq=at(qx,qz);
                            if(qq.wet()||Math.abs(qq.ground-by)>3||!within(qx,qz)){safe=false;break;}
                            Cell q=roads.get(key(qx,qz));if(q!=null&&Math.abs(q.y-by)>1){safe=false;break;}
                            for(SettlementPiece b:buildings)if(b.getBoundingBox().isInside(new net.minecraft.core.BlockPos(qx,by,qz)))safe=false;
                            path.add(new Cell(qx,by,qz,0));
                        }
                    }
                    if(!safe||Math.abs(last-water-1)>1)continue;
                    path.forEach(a2->roads.putIfAbsent(key(a2.x,a2.z),a2));buildings.add(dock);
                    boolean marine=false;
                    for(int j:new int[]{16,24,32,40}) {
                        int mx=px+gx*j,mz=pz+gz*j;var m=at(mx,mz);
                        if(!m.wet()||m.top!=water)break;
                        if(terrain.marine(mx,water,mz)){marine=true;break;}
                    }
                    if(marine)for(int side:new int[]{1,-1})if(tryLighthouse(px+rx(side*8,-7,rot),water+1,pz+rz(side*8,-7,rot),rot))break;
                    return;
                }
            }
        }
        boolean fieldFree(int wx,int wz){
            if(!within(wx,wz)||roads.containsKey(key(wx,wz))||fields.containsKey(key(wx,wz)))return false;
            for(SettlementPiece b:buildings){var bb=b.getBoundingBox();if(wx>=bb.minX()&&wx<=bb.maxX()&&wz>=bb.minZ()&&wz<=bb.maxZ())return false;}
            return true;
        }
        // Round/irregular field boundaries follow a local grade. A field starts
        // immediately from a walkable street; fragmented patches are discarded.
        boolean field(Node n,Lane lane,int side,int serial){
            boolean horizontal=lane.horizontal;
            long h=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^serial);
            int half=(tier<=1?7:10)+Math.floorMod((int)h,tier<=1?5:6),depth=(tier<=1?13:18)+Math.floorMod((int)(h>>>21),tier<=1?7:10);
            int start=lane.width+1;
            var candidate=new LinkedHashMap<Long,Cell>();var entry=new ArrayList<Long>();
            int total=0;
            for(int v=0;v<depth;v++)for(int u=-half;u<=half;u++){
                int taper=(v<2||v>=depth-2)?3:(v<4||v>=depth-4)?1:0;
                int jag=Math.floorMod((int)mix(h^v),3)-1;
                if(Math.abs(u)>half-taper+jag)continue;
                total++;
                int a=n.u+(horizontal?u:side*(start+v)),b=n.v+(horizontal?side*(start+v):u);
                int wx=X(a,b),wz=Z(a,b);Surface g=at(wx,wz);
                if(!fieldFree(wx,wz)||g.wet()||Math.abs(g.ground-n.y)>7)continue;
                boolean escarpment=false;
                for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){Surface q=at(wx+d[0],wz+d[1]);if(!q.wet()&&Math.abs(q.ground-g.ground)>2)escarpment=true;}
                if(escarpment)continue;
                int type=5+Math.floorMod((int)(h>>>30),3);
                // Irrigated strips within four horizontal blocks of all crops;
                // narrow paths delineate each terraced field from the village.
                int style=v==0||v==depth-1||Math.abs(u)>=half-taper+jag?TerrainWorks.FIELD_EDGE:Math.floorMod(u+half+2,7)==0?TerrainWorks.IRRIGATION:type;
                long k=key(wx,wz);candidate.put(k,new Cell(wx,g.ground,wz,style));
                if(v==0){int ox=horizontal?0:side,oz=horizontal?side:0;Cell prior=roadAt(a-ox,b-oz);if(prior!=null&&prior.style<TerrainWorks.BRIDGE&&Math.abs(prior.y-g.ground)<=1)entry.add(k);}
            }
            if(candidate.size()<total*.64||entry.isEmpty())return false;
            // Flood fill one connected field from its actual road-facing edge.
            Set<Long> seen=new LinkedHashSet<>();ArrayDeque<Long> queue=new ArrayDeque<>();long first=entry.get(entry.size()/2);seen.add(first);queue.add(first);
            while(!queue.isEmpty()){
                Cell a=candidate.get(queue.remove());
                for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){long k=key(a.x+d[0],a.z+d[1]);Cell b=candidate.get(k);if(b!=null&&Math.abs(a.y-b.y)<=1&&seen.add(k))queue.add(k);}
            }
            if(seen.size()<(tier<=1?100:160)||seen.size()<total*.55)return false;
            for(long k:seen){
                Cell a=candidate.get(k);int style=a.style;
                // The irregular perimeter is an actual path, not crops dangling
                // over missing ground, and narrow gaps remain untouched.
                for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}})if(!seen.contains(key(a.x+d[0],a.z+d[1])))style=TerrainWorks.FIELD_EDGE;
                fields.put(k,new Cell(a.x,a.y,a.z,style));
            }
            return true;
        }
        void farmland(){
            if(palette==Palette.DESERT||palette==Palette.BADLANDS)return;
            int wanted=new int[]{2,4,3,2}[tier],count=0,serial=0;
            // At least one approach field on the fringe; use the open ends of
            // the rural lanes rather than inserting squares inside city blocks.
            var attempts=new ArrayList<Map.Entry<Node,Lane>>();
            for(Lane lane:lanes)for(int i=5;i<lane.nodes.size()-2;i+=5){Node n=lane.nodes.get(i);if(distance(n)>=Math.max(radius+8,coreRadius()-4))attempts.add(Map.entry(n,lane));}
            attempts.sort(Comparator.comparingInt((Map.Entry<Node,Lane> a)->distance(a.getKey())).reversed());
            for(var a:attempts){
                for(int side:new int[]{1,-1}){
                    if(field(a.getKey(),a.getValue(),side,serial++))count++;
                    if(count>=wanted)return;
                }
                if(serial>80)return;
            }
        }
        // Final graph is a discrete walkable network, not mere geometric closeness.
        boolean connected() {
            Set<Long> seen=new HashSet<>();ArrayDeque<Cell> queue=new ArrayDeque<>();
            Cell start=roadAt(0,0);if(start==null)return false;
            queue.add(start);seen.add(key(start.x,start.z));
            while(!queue.isEmpty()){
                Cell a=queue.remove();
                for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){
                    long k=key(a.x+d[0],a.z+d[1]);Cell b=roads.get(k);
                    if(b!=null&&Math.abs(a.y-b.y)<=1&&seen.add(k))queue.add(b);
                }
            }
            return seen.size()==roads.size();
        }
        void trimUnusedTips(){
            // All roads within the historic center remain, including alternate
            // walking loops. Outside it retain road cells on a shortest
            // walkable path to every actual doorway/field/dock and their width.
            long root=key(x,z);if(!roads.containsKey(root))return;
            var predecessor=new HashMap<Long,Long>();var queue=new ArrayDeque<Long>();
            queue.add(root);predecessor.put(root,root);
            while(!queue.isEmpty()){
                long k=queue.remove();Cell a=roads.get(k);
                for(int[] q:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){
                    long n=key(a.x+q[0],a.z+q[1]);Cell b=roads.get(n);
                    if(b!=null&&Math.abs(a.y-b.y)<=1&&!predecessor.containsKey(n)){predecessor.put(n,k);queue.add(n);}
                }
            }
            Set<Long> keep=new HashSet<>();
            for(var c:roads.values())if(Math.hypot(c.x-x,c.z-z)<=coreRadius()+4)keep.add(key(c.x,c.z));
            Set<Long> targets=new HashSet<>();
            for(var b:buildings){
                for(int j=1;j<=6;j++){long k=key(b.x+rx(0,-j,b.r),b.z+rz(0,-j,b.r));if(roads.containsKey(k))targets.add(k);}
            }
            for(var f:fields.values())for(int[] q:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){
                long k=key(f.x+q[0],f.z+q[1]);if(roads.containsKey(k))targets.add(k);
            }
            // Keep the two useful approach endpoints of the principal country
            // road even when no buildings occupy its very end.
            lanes.stream().filter(l->l.district==TRADE).limit(2).forEach(l->{if(!l.nodes.isEmpty()){Node n=l.nodes.getLast();targets.add(key(X(n.u,n.v),Z(n.u,n.v)));}});
            for(var k:targets)if(predecessor.containsKey(k)){long a=k;while(keep.add(a)&&a!=root)a=predecessor.get(a);}
            // Preserve street width and bridges attached to retained travel.
            Set<Long> wide=new HashSet<>(keep);
            for(long k:keep){int wx=(int)(k>>32),wz=(int)k;for(int u=-2;u<=2;u++)for(int v=-2;v<=2;v++){
                long n=key(wx+u,wz+v);if(roads.containsKey(n))wide.add(n);
            }}
            var backup=new LinkedHashMap<>(roads);roads.keySet().removeIf(k->!wide.contains(k));
            if(!connected()){roads.clear();roads.putAll(backup);}
        }
        double[] density(){
            var used=new HashSet<Long>();double extent=0;
            for(var b:buildings){
                var bp=BlueprintCatalog.byId(b.blueprint);
                if(bp!=null){for(int[] f:bp.floor_mask){int wx=b.x+rx(f[0],f[1],b.r),wz=b.z+rz(f[0],f[1],b.r);used.add(key(wx,wz));extent=Math.max(extent,Math.hypot(wx-x,wz-z));}}
                else for(int u=-b.w/2;u<=b.w/2;u++)for(int v=0;v<b.d;v++){
                    int wx=b.x+rx(u,v,b.r),wz=b.z+rz(u,v,b.r);used.add(key(wx,wz));extent=Math.max(extent,Math.hypot(wx-x,wz-z));
                }
            }
            if(extent<6)return new double[]{0,0,0};
            int[] occupied=new int[3],usable=new int[3];
            for(long k:used){int wx=(int)(k>>32),wz=(int)k;occupied[Math.min(2,(int)(Math.hypot(wx-x,wz-z)*3/extent))]++;}
            // Sample dry road-adjacent buildable ground, not impossible cliffs
            // or huge square corners. Deterministic 3x3 sampling bounds cost.
            int e=(int)Math.ceil(extent);
            for(int dz=-e;dz<=e;dz+=3)for(int dx=-e;dx<=e;dx+=3){
                double r=Math.hypot(dx,dz);if(r>extent)continue;
                int wx=x+dx,wz=z+dz,band=Math.min(2,(int)(r*3/extent));long k=key(wx,wz);
                if(used.contains(k)){usable[band]+=9;continue;}
                if(roads.containsKey(k))continue;Surface g=at(wx,wz);if(g.wet())continue;
                boolean dry=true;for(int[] delta:new int[][]{{2,0},{-2,0},{0,2},{0,-2}}){Surface q=at(wx+delta[0],wz+delta[1]);if(q.wet()||Math.abs(q.ground-g.ground)>3)dry=false;}
                if(dry)usable[band]+=9;
            }
            return new double[]{occupied[0]/(double)Math.max(1,usable[0]),occupied[1]/(double)Math.max(1,usable[1]),occupied[2]/(double)Math.max(1,usable[2])};
        }
        Optional<Result> build() {
            int y=at(x,z).ground;
            if(!createSquare(y))return Optional.empty();
            if(layout==Layout.REGIONAL){
                if(!variedStreets())return Optional.empty();
            }else if(terraces())terraceStreets();else organicStreets();
            // Reserve a viable waterfront before residential lots occupy the shore.
            shore();
            civicSquare(y);
            // Dense central frontages are filled first; side streets receive
            // trades and residential courts; the outer districts remain sparse.
            int cap=new int[]{7,16,36,94}[tier];
            for(Lane lane:List.copyOf(lanes))frontage(lane,true,tier>=2?cap-(tier==3?12:7):cap);
            infill(tier>=2?Math.min(cap-(tier==3?10:5),buildings.size()+10):Math.min(cap,buildings.size()+4),true);
            for(Lane lane:List.copyOf(lanes))frontage(lane,false,cap);
            infill(cap,false);
            expandDistricts(cap);
            if(tier>=2){
                infill(Math.min(cap,buildings.size()+(tier==3?5:3)),true);
                if(tier==3)infill(Math.min(cap,buildings.size()+3),false);
            }
            int minimum=new int[]{2,4,8,14}[tier],capacity=new int[]{2,5,10,19}[tier];
            if(homes<minimum||homeCapacity<capacity||tier>=2&&(innerHomes<(tier==3?6:3)||secondaryHomes<(tier==3?5:3)||civic==0)){
                if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("tier%d reject homes%d cap%d inner%d secondary%d civic%d buildings%d%n",tier,homes,homeCapacity,innerHomes,secondaryHomes,civic,buildings.size());
                return Optional.empty();
            }
            if(tier==3&&buildings.size()<(shoreSide!=0?24:27)){if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("tier3 city size reject B%d H%d%n",buildings.size(),homes);return Optional.empty();}
            if(tier>=2){
                double[] density=density();
                // On a quay or at a crossing, long rows on the banks can be
                // denser than the market by the water. Keep a substantial core
                // and a distinct falloff at the edge even on these sites.
                boolean banks=tier==3 && (form==Form.CROSSING || form==Form.HARBOUR)
                    && density[0]>=.38 && density[0]>=density[1]*.78;
                double centerToMiddle=banks?.78:(shoreSide!=0?.87:.93);
                double centerToEdge=banks?1.15:1.35;
                if(density[0]<density[1]*centerToMiddle||density[1]<density[2]*1.12||density[0]<density[2]*centerToEdge){
                    if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("tier%d density reject %s homes%d buildings%d%n",tier,Arrays.toString(density),homes,buildings.size());
                    return Optional.empty();
                }
            }
            farmland();
            trimUnusedTips();
            if(!connected())return Optional.empty();
            buildings.add(SettlementPiece.building(COURTYARD,masonry(),x,y,z,5,5,axis,seed,false));
            var result=new ArrayList<SettlementPiece>();result.addAll(SettlementPiece.roads(masonry(),roads.values(),seed));result.addAll(buildings);result.addAll(SettlementPiece.fields(palette,fields.values(),seed));
            return Optional.of(new Result(x,y,z,List.copyOf(result),form!=null?form.name():layout.name()));
        }
    }
    static int rx(int u,int v,int r){return switch(r&3){case 0->u;case 1->-v;case 2->-u;default->v;};}
    static int rz(int u,int v,int r){return switch(r&3){case 0->v;case 1->u;case 2->-v;default->-u;};}
    private static Surface surface(Structure.GenerationContext ctx,Map<Long,Surface> cache,int x,int z){
        return cache.computeIfAbsent(key(x,z),k->new Surface(
            ctx.chunkGenerator().getBaseHeight(x,z,Heightmap.Types.OCEAN_FLOOR_WG,ctx.heightAccessor(),ctx.randomState())-1,
            ctx.chunkGenerator().getBaseHeight(x,z,Heightmap.Types.WORLD_SURFACE_WG,ctx.heightAccessor(),ctx.randomState())-1));
    }
    private static int shoreSign(Structure.GenerationContext ctx,Map<Long,Surface> heights,int x,int z,int axis){
        int plus=0,minus=0;
        for(int d:new int[]{16,24,36,48})for(int u:new int[]{-18,0,18}){
            if(surface(ctx,heights,x+rx(u,d,axis),z+rz(u,d,axis)).wet())plus++;
            if(surface(ctx,heights,x+rx(u,-d,axis),z+rz(u,-d,axis)).wet())minus++;
        }
        return Math.max(plus,minus)<3?0:plus>=minus?1:-1;
    }
    /** If the new vernacular catalogue would make a viable old site
     * impossible (steep or unusually narrow plots), preserve its proven
     * 0.6 geometry. No safety limit is weakened. Each plan is isolated. */
    private static Optional<Result> planWithFallback(SiteTerrain terrain,int x,int z,int tier,int axis,Map<Long,Surface> heights,Palette palette,long seed,int shore){
        for(Layout layout:tier<2?RURAL_LAYOUTS:URBAN_LAYOUTS){
            var result=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shore,layout).build();
            if(result.isPresent())return result;
        }
        return Optional.empty();
    }
    /** Use the exact same planner with a hermetic height source in tests. */
    static Optional<Result> testPlan(SiteTerrain terrain,int tier,long seed,int axis,int shoreSide,Palette palette) {
        return planWithFallback(terrain,0,0,tier,axis,new HashMap<>(),palette,seed,shoreSide);
    }
    static Optional<Result> testPlanAt(SiteTerrain terrain,int x,int z,int tier,long worldSeed,int axis,int shoreSide,Palette palette) {
        return planWithFallback(terrain,x,z,tier,axis,new HashMap<>(),palette,mix(worldSeed^key(x,z)^0x432510a04dc4bfa5L),shoreSide);
    }
    // A site lottery, separate from geometry checks. Keep every level plains
    // candidate. Only dry columns vote on relief, so bays do not count as cliffs.
    static int citySiteChance(String biome,int shoreX,int shoreZ,SiteTerrain terrain,int x,int z){
        int[] heights=new int[25];int count=0;
        for(int i=-40;i<=40;i+=20)for(int j=-40;j<=40;j+=20){
            Surface s=terrain.column(x+i,z+j);
            if(!s.wet())heights[count++]=s.ground;
        }
        if(count<10)return 0;
        Arrays.sort(heights,0,count);
        int relief=heights[count-1-count/10]-heights[count/10];
        String path=biome.substring(biome.indexOf(':')+1);
        boolean plains=path.equals("plains") || path.endsWith("_plains") ||
            path.equals("meadow") || path.endsWith("_grassland") || path.equals("grassland");
        if(relief>13)return 2;
        if(relief>7)return plains?35:6;
        if(plains)return 100;
        return shoreX!=0 || shoreZ!=0 || path.contains("coast") || path.contains("beach")?34:10;
    }
    static boolean acceptCitySite(long seed,int chance){
        return Math.floorMod(mix(seed^0x4349545953495445L),100)<chance;
    }
    static Optional<Result> create(Structure.GenerationContext ctx,int tier) {
        int x=ctx.chunkPos().getMiddleBlockX(),z=ctx.chunkPos().getMiddleBlockZ();
        var heights=new HashMap<Long,Surface>();Surface g=surface(ctx,heights,x,z);
        var biome=ctx.biomeResolver().getNoiseBiome(QuartPos.fromBlock(x),QuartPos.fromBlock(g.ground+1),QuartPos.fromBlock(z));
        if(!ctx.validBiome().test(biome))return Optional.empty();
        String id=biome.unwrapKey().map(k->k.identifier().toString()).orElse("");
        if(g.wet()||id.contains("ocean")||id.endsWith(":river")||id.contains("lake_")||id.contains("jagged_peaks"))return Optional.empty();
        int shoreX=shoreSign(ctx,heights,x,z,0),shoreZ=shoreSign(ctx,heights,x,z,1);
        var palette=Palette.select(id,g.ground,shoreX!=0||shoreZ!=0);
        long seed=mix(ctx.seed() ^ key(x,z) ^ 0x432510a04dc4bfa5L);
        SiteTerrain terrain=new SiteTerrain(){
            public Surface column(int wx,int wz){return surface(ctx,heights,wx,wz);}
            public boolean marine(int wx,int y,int wz){return ctx.biomeResolver().getNoiseBiome(QuartPos.fromBlock(wx),QuartPos.fromBlock(y),QuartPos.fromBlock(wz)).is(net.minecraft.tags.BiomeTags.IS_OCEAN);}
            public int maxY(){return ctx.heightAccessor().getMaxY();}
        };
        if(tier==3 && !acceptCitySite(seed,citySiteChance(id,shoreX,shoreZ,terrain,x,z)))return Optional.empty();
        int scoreX=0,scoreZ=0,lastX=g.ground,lastZ=g.ground;
        for(int sign:new int[]{-1,1}){
            lastX=g.ground;lastZ=g.ground;
            for(int d=5;d<=55;d+=5){
                Surface a=surface(ctx,heights,x+d*sign,z),b=surface(ctx,heights,x,z+d*sign);
                scoreX+=a.wet()?22:Math.min(18,Math.abs(a.ground-lastX)*2);
                scoreZ+=b.wet()?22:Math.min(18,Math.abs(b.ground-lastZ)*2);
                lastX=a.ground;lastZ=b.ground;
            }
        }
        // Travel follows natural valleys/contours; favour a shore-parallel
        // principal street if a coherent lateral water frontage is present.
        if(shoreX!=0)scoreX-=18;if(shoreZ!=0)scoreZ-=18;
        int axis=Math.abs(scoreX-scoreZ)<=5?((int)seed&1):scoreX<=scoreZ?0:1;
        Optional<Result> plan=Optional.empty();
        for(Layout layout:tier<2?RURAL_LAYOUTS:URBAN_LAYOUTS){
            plan=new Planner(terrain,x,z,tier,axis,heights,palette,seed,axis==0?shoreX:shoreZ,layout).build();
            if(plan.isEmpty())plan=new Planner(terrain,x,z,tier,1-axis,heights,palette,seed,axis==0?shoreZ:shoreX,layout).build();
            if(plan.isPresent())break;
        }
        return plan;
    }
}
