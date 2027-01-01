package dev.terrasettlements;

import java.util.*;
import it.unimi.dsi.fastutil.longs.Long2ObjectLinkedOpenHashMap;
import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import net.minecraft.core.QuartPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import static dev.terrasettlements.BuildingUse.*;

/**
 * Settlement morphology v3: asymmetric, graded, nucleated street districts. First plan a terrain-conforming public street graph,
 * then face contiguous lots toward its actual traversable frontage. No arbitrary
 * independently placed buildings. All decisions use deterministic base heights.
 */
final class SettlementPlan {
    enum Form { SETTLEMENT, PROVINCIAL_SEAT, MONUMENTAL_SEAT, CAPITAL }
    record Result(int x,int y,int z,List<SettlementPiece> pieces,Form form,Planner pending) {
        Result(int x,int y,int z,List<SettlementPiece> pieces,Form form){this(x,y,z,pieces,form,null);}
        Result inhabited(){
            if(pending==null)return this;var chosen=pending.intensified(this);
            return chosen.pending==null?chosen:new Result(chosen.x,chosen.y,chosen.z,chosen.pieces,chosen.form);
        }
        Result(int x,int y,int z,List<SettlementPiece> pieces){this(x,y,z,pieces,Form.SETTLEMENT);}
    }
    record Surface(int ground,int top) { boolean wet(){return top>ground;} }
    record Cell(int x,int y,int z,int style){}
    record Pad(int y,int min,int max){}
    record GradePad(int y,int min,int max,int[] skirt){}
    record Node(int u,int v,int y){}
    record Lane(List<Node> nodes,boolean horizontal,int width,int district){}
    record Lot(int role,int w,int d,int step,boolean resident,String blueprint){}
    static final int COTTAGE=0, LONGHOUSE=1, WORKSHOP=2, HALL=3, FARM=4, MILL=5, TOWER=6, MARKET=7, DOCK=8, LIGHTHOUSE=9, BARN=10, COURTYARD=11, ROAD=12;
    static final int TRADE=0, CRAFT=1, QUIET=2, EDGE=3;
    static final int CORE=50;
    private static final int[][] CARDINAL={{1,0},{-1,0},{0,1},{0,-1}};
    private static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    private static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
    interface SiteTerrain extends AlpineSiting.Terrain, TerrainFit.PlainSurvey {
        Surface column(int x,int z);
        default int ground(int x,int z){return column(x,z).ground;}
        default int top(int x,int z){return column(x,z).top;}
        default AlpineSiting.Profile alpine(){return AlpineSiting.Profile.NONE;}
        // Detached historical fixtures model deep, dry support unless a test specifies otherwise.
        default boolean bearing(int x,int z){return true;}
        default boolean openPlain(int x,int y,int z){return true;}
        boolean marine(int x,int y,int z);
        int maxY();
    }
    /** One cache per structure start, shared by rotations/fallbacks. No chunks retained. */
    private static final class Catchments implements SiteTerrain {
        final SiteTerrain base;
        final Map<Integer,TerrainCatchment> maps=new HashMap<>();
        Catchments(SiteTerrain base){this.base=base;}
        public Surface column(int x,int z){return base.column(x,z);}
        public boolean bearing(int x,int z){return base.bearing(x,z);}
        public boolean openPlain(int x,int y,int z){return base.openPlain(x,y,z);}
        public boolean marine(int x,int y,int z){return base.marine(x,y,z);}
        public int maxY(){return base.maxY();}
        public AlpineSiting.Profile alpine(){return base.alpine();}
        TerrainCatchment get(int x,int z,int tier,int axis,long identity){
            return maps.computeIfAbsent(tier*4+(axis&3),k->new TerrainCatchment(base,x,z,tier,axis,identity));
        }
    }
    private static final class Planner {
        final SiteTerrain terrain;
        final int x,z,tier,axis,shoreSide;
        final long seed;
        long regionalIdentity;
        // Created once per site/axis and shared by every layout retry; never serialized.
        SettlementHistory charter;
        SettlementHistory history(){
            if(charter==null)charter=SettlementHistory.inspect(terrain,x,z,tier,axis,palette,regionalIdentity);
            return charter;
        }
        final Palette palette;
        final boolean legacyArchitecture;
        final List<BlueprintCatalog.Blueprint> localResidential;
        final List<BlueprintCatalog.Blueprint> localPublic;
        final boolean curatedDistrict;
        final AlpineSiting.Profile alpine;
        final Map<String,Integer> reviewUseCache=new HashMap<>();
        SettlementPiece lastCounted; int countedSize=-1;
        boolean conservative, upgradedConservative,compactFabric;
        List<SettlementPiece> mustKeep=List.of();
        SettlementKind initialCharterKind;
        long layoutSalt;
        boolean exactPrior(){return conservative;}
        final NativeHeights heights;
        final Long2ObjectLinkedOpenHashMap<Cell> roads=new Long2ObjectLinkedOpenHashMap<>();
        final List<SettlementPiece> buildings=new ArrayList<>();
        final List<Lane> lanes=new ArrayList<>();
        final List<List<Node>> wardRoutes=new ArrayList<>();
        final Long2ObjectLinkedOpenHashMap<Cell> fields=new Long2ObjectLinkedOpenHashMap<>();
        int homes,homeCapacity,innerHomes,secondaryHomes,radius;
        final int westBudget,eastBudget,northBudget,southBudget;
        int civic;
        Planner(SiteTerrain terrain,int x,int z,int tier,int axis,NativeHeights heights,Palette palette,long seed,int shoreSide,boolean legacyArchitecture){
            this.terrain=terrain;this.x=x;this.z=z;this.tier=tier;this.axis=axis;this.heights=heights;this.palette=palette;this.seed=seed;this.regionalIdentity=seed;this.shoreSide=shoreSide;this.legacyArchitecture=legacyArchitecture;
            // The nearest candidate in a neighbouring default spacing-33 region
            // may occupy offset 0..20. Half that separation minus four blocks
            // leaves breathing room. A tight SOUTH edge must not cancel growth
            // toward the perfectly available north, west and east.
            int gx=Math.min(20,Math.floorMod(x>>4,33)),gz=Math.min(20,Math.floorMod(z>>4,33));
            westBudget=Math.min(OUTER,8*(13+gx)-4);eastBudget=Math.min(OUTER,8*(33-gx)-4);
            northBudget=Math.min(OUTER,8*(13+gz)-4);southBudget=Math.min(OUTER,8*(33-gz)-4);
            alpine=!legacyArchitecture&&tier<=2?terrain.alpine():AlpineSiting.Profile.NONE;
            localResidential=BlueprintCatalog.reviewed().stream().filter(bp->!HeritageResidences.owns(bp.id) && bp.beds>0 &&
                (AlpineSiting.author(bp.id)?alpineHome(bp):bp.exactFamily(palette))
                && Arrays.stream(bp.roles).anyMatch(r->residential(r)&&bp.contextPenalty(context(),r)<1000)).toList();
            localPublic=BlueprintCatalog.reviewed().stream().filter(bp->!AlpineSiting.author(bp.id)&&bp.exactFamily(palette)
                && Arrays.stream(bp.roles).anyMatch(r->!residential(r)&&bp.contextPenalty(context(),r)<1000)).toList();
            // A district needs more than one building in which to house people.
            // In an uncovered climate we retain the old region-specific architecture;
            // this is never a route back to a rejected 0.16 building.
            curatedDistrict=localResidential.stream().filter(bp->Arrays.asList(bp.contexts).contains(context())&&!bp.id.equals("v17_mpc_sailmakers_row")).count()>=2;
            kind=legacyArchitecture ? SettlementKind.LEGACY :
                 SettlementKind.choose(tier,mix(seed^0x9c5a052dL),shoreSide!=0,palette);
        }
        boolean alpineApproved(BlueprintCatalog.Blueprint bp){
            // No mirror, prefix-only authorization, climate substitution or
            // non-reviewed structure. The author catalogue has a second gate.
            return bp!=null&&bp.approved()&&alpine.allows(bp.id);
        }
        boolean alpineHome(BlueprintCatalog.Blueprint bp){
            return alpineApproved(bp)&&bp.beds>0&&bp.role(EDGE_COTTAGE)&&!AlpineSiting.large(bp.w,bp.d,bp.height);
        }
        boolean alpineCommission(BlueprintCatalog.Blueprint bp,int role,Node n,Map<String,Integer> used){
            if(!alpineApproved(bp))return false;
            int copies=used.getOrDefault(bp.id,0);
            if(alpineHome(bp)) return bp.role(role)&&copies<new int[]{2,3,5}[tier];
            if(copies>0||tier==0||!bp.role(role))return false;
            if(!AlpineSiting.large(bp.w,bp.d,bp.height))return role==CHAPEL;
            // Only one large authored estate/depot across the entire start.
            for(var b:buildings){var q=BlueprintCatalog.byId(b.blueprint);if(q!=null&&AlpineSiting.author(q.id)&&AlpineSiting.large(q.w,q.d,q.height))return false;}
            return distance(n)>= (tier==1?28:40) && distance(n)<= (tier==1?52:74);
        }
        boolean authorGrade(BlueprintCatalog.Blueprint bp,int fx,int fz,int rot,int floor){
            boolean big=AlpineSiting.large(bp.w,bp.d,bp.height);
            if(floor+bp.height+1>terrain.maxY())return false;
            // The input is an extracted map, not a resizable house shell.
            // Survey every occupied or near-source cell, including the garden
            // and walk. Do not cut its lower features or cover its footprint.
            for(int v=-3;v<=bp.d+1;v++)for(int u=-bp.w/2-2;u<=bp.w/2+2;u++){
                int dist=bp.distanceToFloor(u,v);boolean column=bp.columns.containsKey(BlueprintCatalog.key(u,v));
                if(dist>2&&!column)continue;
                var g=at(fx+rx(u,v,rot),fz+rz(u,v,rot));
                if(!AlpineSiting.safeColumn(floor,g.ground,g.top,big,!column&&dist>=1))return false;
            }
            return true;
        }
        Surface at(int x,int z){return terrain.column(x,z);}
        int X(int u,int v){return x + rx(u,v,axis);}
        int Z(int u,int v){return z + rz(u,v,axis);}
        Cell roadAt(int u,int v){return roads.get(key(X(u,v),Z(u,v)));}
        Surface local(int u,int v){return at(X(u,v),Z(u,v));}

        static final String PREFIX = "v07_09_";
        SettlementKind kind;
        // Sized for complete neighbourhoods while preserving the original
        // 99-block axial limit and the separation between random-spread starts.
        boolean city() { return tier == 3 && !legacyArchitecture; }
        boolean oldLayout(){return conservative||legacyArchitecture;}
        boolean fortified() { return kind == SettlementKind.FORTRESS; }
        boolean business() { return kind == SettlementKind.TRADE_CITY || kind == SettlementKind.HARBOUR; }

        List<Node> boulevard(int dir, int run, int width, int district, int bend) {
            int du = dir == 0 ? 1 : dir == 2 ? -1 : 0;
            int dv = dir == 1 ? 1 : dir == 3 ? -1 : 0;
            return trace(du*radius,dv*radius,du,dv,run-radius,width,Math.abs(bend),district,bend);
        }
        // Each avenue starts on a real road. Test each half independently:
        // a river or an escarpment may cut one short without killing the other.
        void crossStreet(List<Node> spine, boolean alongX, int offset, int extent, int district, int salt) {
            for (int sign : new int[]{-1,1}) {
                int target=offset+offset(salt+sign,4);
                Node n=atDistance(spine,target);
                if (n==null || Math.abs(distance(n)-target)>4)continue;
                int bend=signedCurve(salt+sign,fortified()?2:4+offset(salt+sign,3));
                trace(n.u,n.v,alongX?sign:0,alongX?0:sign,extent+offset(salt+sign,fortified()?3:9),1,Math.abs(bend),district,bend);
            }
        }
        // Avenue through a market and two feeder streets opening on DIFFERENT
        // plots, rather than a four-way intersection at the centre of every city.
        // Fortified towns reserve only their surveyed, dry entrances.
        void cityStreets() {
            if(conservative){priorCityStreets();return;}
            if(fortified()){gateTownStreets();return;}
            int mainWidth=2;
            var east=cityArm(0,91+offset(45,5),mainWidth,TRADE,121,7);
            var west=cityArm(2,87+offset(71,7),mainWidth,TRADE,122,6);
            marketFronts();
            int pivot=(mix(seed^257^layoutSalt)&1)==0?1:-1;
            var north=feeder(pivot>0?east:west,-1,147);
            var south=feeder(pivot>0?west:east,1,185);

            // Back-to-back parcels need a second street within walking
            // distance of the high street. Explicitly choose the four real
            // feeder-bank landings before large civic rectangles monopolise
            // them. Each arm stops in its district, not at a square city rim.
            for(int side:new int[]{-1,1}){
                var spoke=side>0?south:north;
                for(int sx:new int[]{-1,1}){
                    int salt=1041+side*43+sx*17;
                    Node n=nearCoordinate(spoke,false,side*(33+offset(salt,7)));
                    if(n==null||side*n.v<19)continue;
                    int full=(sx==side?62:49)+offset(salt+3,6);
                    int run=Math.clamp(full-sx*n.u,27,66);
                    var road=trace(n.u,n.v,sx,0,run,1,4,side==sx?TRADE:CRAFT,signedCurve(salt,2+Math.abs(offset(salt+9,1))));
                    if(road.size()>18&&side==sx)pairedFronts(2);
                }
            }
            // First stake real occupied street-front lots, THEN seek a site
            // for the palace or cathedral. Their large skirts must not turn
            // the whole inner ward into an exclusively ceremonial precinct.
            marketTrades();
            if(kind==SettlementKind.CAPITAL)landmark("v07_10_castle",CASTLE,44,68);
            // The fountain occupies a whole paved square asset. Secure it
            // while the market street still has room for a full 13x13 plot.
            landmark("place_fountain_square",FOUNTAIN,16,52);
            if(!landmark("v07_10_grand_cathedral",CHAPEL,30,64))
                landmark("v07_10_civic_cathedral",CHAPEL,31,63);
            if(!landmark("v07_10_grand_hall",GUILDHALL,24,65))
                landmark("v07_10_civic_rathaus",GUILDHALL,21,60);
            // Rear entrances and craftsmen's tenements need a through lane
            // within a short walk of the market. Two staggered crescents
            // bound the old centre; they are not a circular enclosing wall.
            for(int side:new int[]{-1,1})if(!compactFabric||side==(pivot>0?1:-1))marketBack(east,west,side);
            // Two offset mouths and a cut/bent corner give the block a front
            // street, side street and back lane, with enough depth for two lots.
            for(int q=0;q<4;q++) {
                int sx=(q&1)==0?1:-1,sv=q<2?1:-1,salt=572+q*19;
                var avenue=sx>0?east:west; var feeder=sv>0?south:north;
                if(avenue.isEmpty() || feeder.isEmpty())continue;
                int foot=feeder.getFirst().u;
                int innerU=Math.clamp(sx*foot+38+offset(salt,6),28,62),innerV=(compactFabric?46:35)+offset(salt+1,7);
                var inside=ward(avenue,feeder,sx,sv,innerU,innerV,salt,false);
                // Not every outer field gets a belt of houses. Close a second
                // ward in viable sectors, then stitch one narrow cross-passage
                // between the two rear lanes rather than crossing the whole map.
                // A town did not grow four equal belts in one generation.
                // If the inner ward is blocked by palace/rocks, try one
                // middle-sized arc; do not enclose an empty 80x80 field.
                int bias=Math.floorMod((int)(seed>>>14)+q,4);
                var sector=history().wardAt(sx*57,sv*49);
                if(sector==SettlementHistory.Ward.CROFT)bias=3; // retain the old field edge
                else if(sector==SettlementHistory.Ward.YARD)bias=0;
                else if(sector==SettlementHistory.Ward.EXCHANGE)bias=1;
                if(!inside.isEmpty()&&bias==3)continue;
                int u=inside.isEmpty()?57+offset(salt+2,5):bias==0?78+offset(salt+2,5):64+offset(salt+2,6);
                int v=inside.isEmpty()?49+offset(salt+3,6):bias==1?74+offset(salt+3,4):58+offset(salt+3,5);
                var outer=ward(avenue,feeder,sx,sv,u,v,salt+904,true);
                if(!compactFabric&&!inside.isEmpty()&&!outer.isEmpty())stitch(inside,outer,salt+52);
            }
            // The first viable close sits in a lived-in neighbourhood, before
            // secondary showpiece lots can monopolise all the vacant frontage.
            pairedFronts(4);
        }
        // A closed bank terrace is not a fourth monumental entrance. Survey
        // the thoroughfare, the smaller lanes and their actual approaches first.
        List<Node> gateApproach(int dir,int turn){
            var survey=circuit(); var entry=survey.entries[turn];
            return boulevard(dir,survey.reach(turn),entry==FortressSurvey.Entry.MARKET?2:1,
                entry==FortressSurvey.Entry.MARKET?TRADE:entry==FortressSurvey.Entry.LANE?CRAFT:QUIET,0);
        }
        void gateTownStreets(){
            var east=gateApproach(0,1);var west=gateApproach(2,3);
            var south=gateApproach(1,2);var north=gateApproach(3,0);
            if(!landmark("v07_10_castle",CASTLE,28,58))landmark("v07_10_castle_hill_keep",CASTLE,35,60);
            if(!landmark("v07_10_grand_cathedral",CHAPEL,24,58))landmark("v07_10_civic_cathedral",CHAPEL,25,60);
            if(!landmark("v07_10_grand_hall",GUILDHALL,21,59))landmark("v07_10_civic_rathaus",GUILDHALL,21,60);
            crossStreet(north,true,47+offset(2,6),65,TRADE,231);crossStreet(south,true,47+offset(3,7),65,CRAFT,243);
            crossStreet(east,false,48+offset(4,8),65,QUIET,257);crossStreet(west,false,48+offset(5,9),62,CRAFT,271);
        }
        void marketBack(List<Node> east,List<Node> west,int side){
            int salt=912+side*31;
            for(int attempt=0;attempt<8;attempt++){
                Node a=nearCoordinate(east,true,25+offset(salt+attempt*7,8));
                Node b=nearCoordinate(west,true,-(25+offset(salt+18+attempt*7,8)));
                if(a==null||b==null||a.u-b.u<31)return;
                int zu=side*(24+offset(salt+attempt*77,5)),zv=side*(24+offset(salt+attempt*83+9,5));
                if(zu*side<=a.v*side+13||zv*side<=b.v*side+13)continue;
                int u=a.u+offset(salt+attempt*5,3),w=b.u+offset(salt+7*attempt+14,4);
                var bends=List.of(new Corner(u,zu-side*3),new Corner(u-3,zu),new Corner(w+5,zv),new Corner(w,zv-side*4));
                if(!closedWay(a,b,bends,0,CRAFT).isEmpty())return;
            }
        }
        List<Node> feeder(List<Node> spine,int side,int salt){
            Node mouth=atDistance(spine,15+offset(salt,3));
            if(mouth==null) return cityArm(side>0?1:3,81,1,CRAFT,salt,6);
            int curve=signedCurve(salt,6+offset(salt+1,3));
            return trace(mouth.u,mouth.v,0,side,84+offset(salt+2,6),1,Math.abs(curve),CRAFT,curve);
        }
        Node nearCoordinate(List<Node> path,boolean horizontal,int goal){
            Node best=null;int delta=Integer.MAX_VALUE;
            for(Node n:path){int d=Math.abs((horizontal?n.u:n.v)-goal);if(d<delta){best=n;delta=d;}}
            return best;
        }
        record Corner(int u,int v){}
        // The image of a road is not its centreline: every cross-section and
        // every one-block step, including the inside of a bend, must be safe.
        // Use the existing cut/fill, grade and collision rules for both axes.
        List<Node> wardLeg(Node a,int bu,int bv,int width,int district){
            int du=bu-a.u,dv=bv-a.v,steps=Math.max(Math.abs(du),Math.abs(dv));
            if(steps==0)return List.of(a);
            boolean horizontal=Math.abs(du)>=Math.abs(dv);
            int dx=horizontal?Integer.signum(du):0,dz=horizontal?0:Integer.signum(dv);
            List<Node> path=new ArrayList<>();path.add(a);
            int u=a.u,v=a.v,last=a.y;
            for(int i=1;i<=steps;i++){
                int nu=a.u+(int)Math.round(du*(i/(double)steps)),nv=a.v+(int)Math.round(dv*(i/(double)steps));
                // If both coordinates change, lay the elbow at a cardinally
                // adjacent cell. Two diagonal pavement strips alone leave a gap.
                for(int j=0;j<2;j++){
                    int toU=j==0&&horizontal?u:nu,toV=j==0&&!horizontal?v:nv;
                    if(u==toU&&v==toV)continue;
                    // The gate avenues are laid first. Their existence must
                    // not let a later alley cut across an unbuilt chamfer.
                    if(fortified())for(int w=-width;w<=width;w++){
                        int su=toU+dz*w,sv=toV-dx*w;
                        if(roadAt(su,sv)==null&&onRampart(X(su,sv),Z(su,sv)))return List.of();
                    }
                    Surface g=local(toU,toV);Cell old=roadAt(toU,toV);
                    int floor=old==null?Math.clamp(Math.max(g.ground,bankTop(X(toU,toV),Z(toU,toV))),last-1,last+1):old.y;
                    if(Math.abs(floor-last)>1||Math.abs(floor-g.ground)>2||!canSlice(toU,toV,dx,dz,floor,width))return List.of();
                    slice(toU,toV,dx,dz,floor,width,1);
                    u=toU;v=toV;last=floor;path.add(new Node(u,v,last));
                }
            }
            if(steps>=5)lanes.add(new Lane(List.copyOf(path),horizontal,width,district));
            return path;
        }
        // All-or-nothing road construction. Both endpoints must meet an
        // ALREADY paved street at walking grade; bridges, walls and property
        // remain reserved. A failed route leaves no cells or frontage records.
        List<Node> closedWay(Node a,Node b,List<Corner> turns,int width,int district){
            var direct=directWay(a,b,turns,width,district);
            if(!direct.isEmpty()||a==null||b==null||width>1||!turns.isEmpty()||oldLayout()||contourAttempts>=4||
                roadAt(a.u,a.v)==null||roadAt(b.u,b.v)==null||Math.abs(a.y-b.y)<4)return direct;
            int span=Math.abs(a.u-b.u)+Math.abs(a.v-b.v);if(span<8||span>55||Math.abs(a.y-b.y)*7<span)return direct;
            contourAttempts++;
            var walk=ContourLane.find(a,b,(u,v,last,dx,dz)->{
                Surface ground=local(u,v);Cell old=roadAt(u,v);if(ground.wet()||old!=null&&old.style>=TerrainWorks.BRIDGE)return null;
                int h=old==null?Math.max(ground.ground,bankTop(X(u,v),Z(u,v))):old.y;
                return Math.abs(h-last)>1||Math.abs(h-ground.ground)>1||!canSlice(u,v,dx,dz,h,width)?null:h;
            });
            if(walk.size()<3)return direct;
            // Commit runs between each pair of level bends with the same full
            // cross-section/collision checks as any other existing-ways link.
            var via=new ArrayList<Corner>();
            for(int i=1;i<walk.size()-1;i++){
                var h=walk.get(i-1);var n=walk.get(i);var t=walk.get(i+1);
                if((n.u!=h.u)!=(n.u!=t.u))via.add(new Corner(n.u,n.v));
            }
            return via.isEmpty()?direct:directWay(a,b,via,width,district);
        }
        int contourAttempts;
        List<Node> directWay(Node a,Node b,List<Corner> turns,int width,int district){
            if(a==null||b==null||roadAt(a.u,a.v)==null||roadAt(b.u,b.v)==null)return List.of();
            var backup=new Long2ObjectLinkedOpenHashMap<>(roads);int savedLanes=lanes.size();
            var route=new ArrayList<Node>();route.add(a);
            var stops=new ArrayList<>(turns);stops.add(new Corner(b.u,b.v));
            for(Corner target:stops){
                var leg=wardLeg(route.getLast(),target.u,target.v,width,district);
                if(leg.isEmpty())break;
                route.addAll(leg.subList(1,leg.size()));
            }
            Node end=route.getLast();
            // A line that rides an existing avenue for most of its length is
            // not a new block. Require a genuine length of newly paved ground.
            if(end.u==b.u&&end.v==b.v&&Math.abs(end.y-b.y)<=1 && roads.size()-backup.size()>=Math.max(8,(route.size()-1)*(2*width+1)/2)){wardRoutes.add(List.copyOf(route));return route;}
            roads.clear();roads.putAll(backup);while(lanes.size()>savedLanes)lanes.removeLast();return List.of();
        }
        List<Node> ward(List<Node> axisRoad,List<Node> sideRoad,int sx,int sv,int along,int deep,int salt,boolean outer){
            Node b=nearCoordinate(sideRoad,false,sv*deep);
            if(b==null || sv*b.v<(outer?45:21))return List.of();
            // On a lake shore the parallel backstreet follows the last DRY
            // node, not the desired distance out in water.
            for(int trial=0;trial<5;trial++){
                Node a=nearCoordinate(axisRoad,true,sx*(along+(trial==0?0:trial%2==0?4*trial:-3*trial)));
                if(a==null || sx*(a.u-b.u)<(outer?34:21)||sv*(b.v-a.v)<17)continue;
                int cu=a.u+sx*offset(salt+trial*37+11,5),cv=b.v+sv*offset(salt+trial*23+12,5);
                int cut=4+Math.floorMod(mix(seed^salt^trial),6);
                var turns=List.of(new Corner(cu,cv-sv*cut),new Corner(cu-sx*cut,cv));
                var way=closedWay(a,b,turns,1,outer?QUIET:(salt%3==0?TRADE:CRAFT));
                if(!way.isEmpty())return way;
            }
            return List.of();
        }
        void stitch(List<Node> inner,List<Node> outer,int salt){
            // A short transverse alley connects two different streets. Keep
            // clear of the tips where the avenues already connect the blocks.
            for(int pct:new int[]{32,70,49,22}){
                int i=Math.clamp(inner.size()*(pct+offset(salt,7))/100,1,inner.size()-2);
                Node a=inner.get(i),b=null;double best=Double.POSITIVE_INFINITY;
                for(int j=outer.size()/5;j<outer.size()*4/5;j++){
                    Node n=outer.get(j);double d=Math.hypot(n.u-a.u,n.v-a.v);
                    if(d<best){b=n;best=d;}
                }
                if(b!=null&&best>=17&&best<=52 && !closedWay(a,b,List.of(),best<=40&&((salt&1)==0||best<33)?0:1,QUIET).isEmpty())return;
            }
        }

        int offset(int salt,int half){
            return Math.floorMod(mix(seed^salt^layoutSalt),2*half+1)-half;
        }
        List<Node> cityArm(int dir,int len,int width,int district,int salt,int bend){
            return boulevard(dir,len,width,district,signedCurve(salt,Math.max(0,bend+offset(salt+4,bend/2))));
        }

        void priorCrossStreet(List<Node> spine, boolean alongX, int offset, int extent, int district, int salt) {
            Node n = atDistance(spine,offset);
            if (n == null || Math.abs(distance(n)-offset)>4) return;
            for (int sign : new int[]{-1,1}) {
                int bend=fortified()?0:signedCurve(salt+sign,kind==SettlementKind.CAPITAL?5:2);
                trace(n.u,n.v,alongX?sign:0,alongX?0:sign,extent,1,Math.abs(bend),district,bend);
            }
        }
        void priorCityStreets() {
            boolean fort = fortified();
            int wide = kind == SettlementKind.CAPITAL ? 3 : 2;
            int span = fort ? 99 : 96;
            int bend = fort ? 0 : kind == SettlementKind.CAPITAL ? 6 : 3;
            var east = boulevard(0,span,wide,TRADE, signedCurve(121,bend));
            var west = boulevard(2,span,wide,TRADE, signedCurve(122,bend));
            var south = boulevard(1,span,2,CRAFT, signedCurve(123,bend));
            var north = boulevard(3,span,2,CRAFT, signedCurve(124,bend));
            if(fort||kind==SettlementKind.CAPITAL)landmark("v07_10_castle",CASTLE,31,60);
            int pitch = fort ? 43 : (business()?42:48) + Math.floorMod(seed>>>25,4);
            int length = fort ? 68 : 88;
            priorCrossStreet(north,true,pitch,length,TRADE,231);
            priorCrossStreet(south,true,pitch,length,CRAFT,243);
            // Parallel streets follow the inside bank. The harbour sits at
            // the actual waterline rather than being zoned on the inland side.
            if (shoreSide!=0) {
                var out = shoreSide>0 ? south : north;
                if (out.size()>6 && distance(out.getLast()) < pitch-4)
                    priorCrossStreet(out,true,distance(out.getLast())-2,length,TRADE,253);
            }
            int across = fort ? 45 : business()?56:64;
            priorCrossStreet(east,false,across,length-5,QUIET,257);
            priorCrossStreet(west,false,across-2,length-7,CRAFT,271);
            if (business()) {
                // Add narrow outer streets along the principal market axis.
                priorCrossStreet(north,true,81,68,QUIET,283);
                priorCrossStreet(south,true,81,70,QUIET,297);
            }
        }

        // Named lots are still subject to the same grade, doorway, capacity
        // and collision checks as catalogue-selected dwellings.
        Lot named(String name, int role, long variant) {
            String id = name.startsWith("v07_")||name.startsWith("v17_")||name.startsWith("v16_")||AlpineSiting.author(name) ? name : PREFIX+name;
            var bp = BlueprintCatalog.byId(id);
            if (bp == null || !bp.generates() || !bp.role(role) || (AlpineSiting.author(id)?!alpineApproved(bp):bp.familyPenalty(palette)>=1000) ||
                bp.contextPenalty(context(),role)>=1000) return null;
            boolean resident = residential(role);
            if (resident && bp.beds==0) return null;
            if ((variant&1)!=0 && BlueprintCatalog.byId(id+"_mirrored")!=null && BlueprintCatalog.byId(id+"_mirrored").generates()) id+="_mirrored";
            return new Lot(role,bp.w,bp.d,bp.w+5,resident,id);
        }
        boolean landmark(String name, int role, int ideal, int outer) {
            if(tier==3&&role==CASTLE){
                if(countRole(CASTLE)>0)return true;
                var trek=BlueprintCatalog.byId("v25_trek_charter_keep");
                if(trek!=null&&trek.approved()&&trek.exactFamily(palette)&&
                   (fortified()&&(circuit().setting!=FortressSurvey.Setting.HEADLAND || history().stages()==5)
                   ||!fortified()&&(history().origin()==SettlementHistory.Origin.PASS||history().origin()==SettlementHistory.Origin.HILLFORT))&&
                    siteLandmark(new Lot(CASTLE,trek.w,trek.d,trek.w+5,false,trek.id),name,role,ideal,outer))return true;
                // Keep geometry follows observed site history, not just a
                // regional lottery: narrow watch courts by water, high halls
                // on a ridge, residence at the inland town.
                int choice=fortified()?switch(circuit().setting){
                    case RIDGE->0;case RIVER,HEADLAND->2;case INLAND->history().charter()==SettlementHistory.Charter.MARCH?2:1;
                }:switch(history().origin()){
                    case HILLFORT,PASS->0;case FERRY,HAVEN,LAKESHORE->2;
                    default->Math.floorMod(mix(regionalIdentity^97232L),3);
                };
                for(int j=0;j<3;j++){
                    String id="v07_22_"+new String[]{"spire","palace","watch"}[(choice+j)%3];
                    var bp=BlueprintCatalog.byId(id);
                    if(siteLandmark(new Lot(CASTLE,bp.w,bp.d,bp.w+5,false,id),name,role,ideal,outer))return true;
                }
                return false;
            }
            return siteLandmark(named(name,role,mix(seed^role^ideal)),name,role,ideal,outer);
        }
        boolean siteLandmark(Lot wanted,String name,int role,int ideal,int outer){
            if (wanted==null) return false;
            var pairs = new ArrayList<Map.Entry<Node,Lane>>();
            for (Lane lane:lanes) for (int i=1;i<lane.nodes.size()-1;i+=3) {
                Node n=lane.nodes.get(i);
                int r=distance(n);
                if (r<radius+2 || r>outer) continue;
                if ((role==FISHERY || name.equals("v07_16_quayside_cloth_hall") || role==WAREHOUSE && name.startsWith("v07_10_port_")) && !nearWater(n)) continue;
                pairs.add(Map.entry(n,lane));
            }
            // Castles occupy defensible raised sites first, subject to the
            // exact same bounded terrain and road access checks as any lot.
            final int hubY=at(x,z).ground;
            // Public institutions still need an actual free street-facing parcel.
            // Distance to the right historical centre breaks a previously radial ring.
            final var focus=oldLayout()?null:history().centreFor(role);
            pairs.sort(Comparator.comparingInt(a->Math.abs(distance(a.getKey())-ideal)
                -(role==CASTLE?Math.clamp(a.getKey().y-hubY,-8,8)*2:0)
                +(focus==null?0:focus.distance(a.getKey().u,a.getKey().v)/3)));
            int attempts=0;
            for (var pair:pairs) {
                Node n=pair.getKey();Lane l=pair.getValue();
                int first=(mix(seed^key(n.u,n.v)^role)&1)==0 ? -1:1;
                for(int side:new int[]{first,-first}) {
                    var exact=BlueprintCatalog.byId(wanted.blueprint);
                    if(exact!=null&&exact.id.equals("v25_trek_charter_keep")){
                        // The original snow-free courtyard portal and full overhang
                        // must fit; never mirror, repaint, or substitute a tiny tower.
                        if(role==CASTLE&&tier==3&&exact.approved()&&exact.exactFamily(palette)&&
                            placeLot(n,l.horizontal,side,l.width,wanted,l.district!=TRADE))return true;
                    }else if(exact!=null && exact.approved() && !(tier==3 && residential(role))){
                        // A named commission needs its actual workshop, not a cheap
                        // substitute that merely fills the parcel and reports success.
                        if(commissionSite(exact,role,n,reviewedUsage()) && placeLot(n,l.horizontal,side,l.width,wanted,l.district!=TRADE))return true;
                    }else if (plot(n,l.horizontal,side,l.width,wanted,l.district!=TRADE)) return true;
                }
                if (++attempts>=(role==CASTLE||wanted.w>=23?120:64)) break;
            }
            return false;
        }
        // Follow the observed bank from a connected feeder. The normal trace
        // still checks the full width, dry land, occupied lots and grades.
        void quayStreet(){
            Node anchor=null; int best=10000;
            for(Lane l:lanes)for(Node n:l.nodes){
                if(n.v*shoreSide<radius || Math.abs(n.u)>40)continue;
                int d=bankDistance(n.u,n.v);
                if(d>12||d<3)continue;
                int cost=6*Math.abs(d-6)+Math.abs(n.u);
                if(cost<best){best=cost;anchor=n;}
            }
            if(anchor!=null)for(int sign:new int[]{1,-1})
                trace(anchor.u,anchor.v,sign,0,Math.clamp(62-sign*anchor.u,26,75),1,12,TRADE,0);
        }
        int bankDistance(int u,int v){
            for(int i=1;i<=14;i++)if(local(u,v+shoreSide*i).wet())return i;
            return 15;
        }
        void waterside() {
            if (shoreSide==0 || tier==0 || legacyArchitecture)return;
            // Find an actual dry bank along the shore-facing axis. Connect
            // an inland quay street to the village before assigning lots.
            if(city()&&!conservative)quayStreet();
            if (tier<=2) {
                int bank=1;
                while(bank<=52 && !local(0,shoreSide*bank).wet())bank++;
                if(bank<=52 && bank>radius+8) {
                    int target=bank-6;
                    var spur=trace(0,shoreSide*radius,0,shoreSide,target-radius,1,3,TRADE,0);
                    if(spur.size()>=4) {
                        Node head=spur.getLast();
                        for(int sign:new int[]{1,-1})
                            trace(head.u,head.v,sign,0,tier==1?28:41,1,4,TRADE,signedCurve(19+sign,2));
                    }
                }
            }
        }
        // Extend two or three populated sectors from existing radial streets.
        // A frontage still needs a dry, graded, reachable parcel.
        void outerBoroughs(){
            for(int turn=0;turn<4;turn++){
                int du=rx(0,-1,turn),dv=rz(0,-1,turn);
                int aim=fortified()?gateRadius(turn)-20:78+offset(601+turn,4);
                Node best=null;int cost=1000;
                for(var lane:lanes)for(Node n:lane.nodes){
                    int axial=n.u*du+n.v*dv,cross=Math.abs(n.u*dv-n.v*du);
                    if(Math.abs(axial-aim)>6 || cross>28)continue;
                    int q=Math.abs(axial-aim)*4+cross;
                    if(q<cost){cost=q;best=n;}
                }
                if(best==null)continue;
                for(int sign:new int[]{-1,1}){
                    int run=fortified()?54:74+offset(872+turn+sign,9);
                    trace(best.u,best.v,-dv*sign,du*sign,run,1,4,sign==1?CRAFT:QUIET,signedCurve(190+turn*3+sign,3));
                }
            }
        }
        void reserveFields() {
            if(kind!=SettlementKind.FARM || palette==Palette.DESERT || palette==Palette.BADLANDS)return;
            // The mill gets a site first. Reserve plots off two different
            // roads before workshops can consume every accessible field edge.
            int serial=0,placed=0;
            for(Lane l:lanes) {
                for(int i=l.nodes.size()-2;i>=4;i-=4) {
                    Node n=l.nodes.get(i);
                    if(distance(n)<22)break;
                    boolean used=false;
                    for(int side:new int[]{-1,1}) {
                        if(field(n,l,side,serial++)) { placed++; used=true;break; }
                    }
                    if(used)break;
                }
                if(placed>=3)return;
            }
        }
        // Doorways actually face the edge of the square, not a distant
        // avenue. Two or three small frontages, not another isolated monument.
        void marketFronts(){
            int placed=0;
            for(int side:new int[]{1,-1})for(int shift:new int[]{0,3,-3}){
                int v=side*radius;
                while(Math.abs(v)>1&&roadAt(shift,v)==null)v-=side;
                Cell c=roadAt(shift,v);if(c==null)continue;
                long variant=mix(seed^key(shift,v));Node n=new Node(shift,v,c.y);
                int role=side==1?MERCHANT:BAKERY;
                Lot shop=compactLot(role,11,13,14,true,variant);
                if(plot(n,true,side,0,shop,false)){if(++placed>=2)return;break;}
            }
        }
        void marketTrades(){
            // A town centre is a street of occupied shop-houses, not a ring of
            // freestanding civic models. Place a few adjacent frontages while
            // both sides of the high street are still available for siting.
            int used=0;
            for(Lane lane:List.copyOf(lanes)){
                if(lane.nodes.size()<8)continue;
                int side=(mix(seed^key(lane.nodes.getLast().u,lane.nodes.getLast().v))&1)==0?1:-1;
                int before=used;
                for(int i=2;i<lane.nodes.size()-1;i+=2){
                    Node n=lane.nodes.get(i);if(distance(n)>39)break;
                    long v=mix(seed^key(n.u,n.v)^side);
                    int role=before%2==0?(used==before?MERCHANT:WEAVER):(used==before?BAKERY:TOWNHOUSE);
                    var preferred=wardHouse(n,lane.district,side,v);
                    if(preferred==null)preferred=compactLot(role,9,12,14,true,v);
                    if(plot(n,lane.horizontal,side,lane.width,preferred,lane.district!=TRADE)){
                        used++;if(used>=6||used>=before+2)break;i+=preferred.w/2;
                    }
                }
                if(used>=6)break;
            }
        }
        // Join two existing frontages across the interior of large urban blocks.
        // Look perpendicular to the first lane, accept only a DIFFERENT target
        // lane and preserve enough clear ground on the sides for habitable lots.
        void throughCloses(){
            record Front(Node n,boolean horizontal,int lane){}
            record Match(Node a,Node b,boolean horizontal,int score,long tie){}
            var streets=List.copyOf(lanes);var front=new ArrayList<Front>();
            for(int k=0;k<streets.size();k++){
                Lane lane=streets.get(k);for(int j=3;j<lane.nodes.size()-3;j+=4){
                    Node n=lane.nodes.get(j);if(distance(n)>12&&distance(n)<80)front.add(new Front(n,lane.horizontal,k));
                }
            }
            var pairs=new ArrayList<Match>();
            for(int i=0;i<front.size();i++)for(int j=i+1;j<front.size();j++){
                var f=front.get(i);var h=front.get(j);if(f.lane==h.lane||f.horizontal!=h.horizontal)continue;
                Node a=f.n,b=h.n;int across=Math.abs(f.horizontal?b.v-a.v:b.u-a.u),lateral=Math.abs(f.horizontal?b.u-a.u:b.v-a.v);
                if(across<19||across>82||lateral>8)continue;
                int mu=(a.u+b.u)/2,mv=(a.v+b.v)/2;
                int r=(int)radial(mu,mv);
                if(r<15||r>77||!clearClose(a,b,f.horizontal))continue;
                int near=Math.min(distance(a),distance(b));
                pairs.add(new Match(a,b,f.horizontal,Math.abs(near-24)+Math.abs(across-32)/2+lateral*2,mix(seed^key(mu,mv))));
            }
            pairs.sort(Comparator.comparingInt(Match::score).thenComparingLong(Match::tie));
            int n=0;
            for(var p:pairs){
                if(n>=(compactFabric?2:9))break;
                if(!clearClose(p.a,p.b,p.horizontal))continue;
                if(!closedWay(p.a,p.b,List.of(),0,CRAFT).isEmpty())n++;
            }
        }
        boolean clearClose(Node a,Node b,boolean horizontal){
            for(int i=1;i<=5;i++){
                int u=a.u+(b.u-a.u)*i/6,v=a.v+(b.v-a.v)*i/6;
                for(int w:new int[]{-1,0,1}){
                    int su=u+(horizontal?w:0),sv=v+(horizontal?0:w);
                    if(roadAt(su,sv)!=null || reserved(X(su,sv),Z(su,sv)) || local(su,sv).wet())return false;
                }
            }
            return true;
        }
        // In the built-up quarter, a pair of facing working houses is a
        // spatial UNIT. Try the two actual lots; if the second cannot be
        // reached and graded, undo the first. The city's road shoulders are
        // not a random sequence of one-sided garden cottages.
        boolean pairing;
        record PairFront(Node n,Lane lane,int room,long tie){}
        int pairRoom(Node n,Lane l,int side){
            int score=0;
            for(int far:new int[]{l.width+5,l.width+9,l.width+13})for(int cross:new int[]{-3,0,3}){
                int u=n.u+(l.horizontal?cross:side*far),v=n.v+(l.horizontal?side*far:cross);
                int px=X(u,v),pz=Z(u,v);Surface g=local(u,v);
                if(within(px,pz)&&!onRampart(px,pz)&&!g.wet()&&Math.abs(g.ground-n.y)<=4 && roadAt(u,v)==null&&!reserved(px,pz))score++;
            }
            return score;
        }
        void pairedFronts(int max){
            if(fortified())return;
            List<PairFront> fronts=new ArrayList<>();int placed=0;
            for(Lane lane:List.copyOf(lanes))for(int j=4;j<lane.nodes.size()-3;j+=3){
                Node n=lane.nodes.get(j);int r=distance(n);if(r<16||r>70)continue;
                int room=Math.min(pairRoom(n,lane,1),pairRoom(n,lane,-1));
                if(room>=7)fronts.add(new PairFront(n,lane,room,mix(seed^key(n.u,n.v))));
            }
            fronts.sort(Comparator.comparingInt((PairFront f)->Math.abs(distance(f.n)-32)/6-f.room*3).thenComparingLong(PairFront::tie));
            int attempted=0;
            for(var f:fronts){
                if(placed>=max||attempted>=70)break;
                if(Math.min(pairRoom(f.n,f.lane,1),pairRoom(f.n,f.lane,-1))<7)continue;
                attempted++;var backup=new Long2ObjectLinkedOpenHashMap<>(roads);int b0=buildings.size(),h0=homes,c0=homeCapacity,i0=innerHomes,s0=secondaryHomes;
                pairing=true;int sides=0;
                for(int side:new int[]{1,-1}){
                    long v=mix(f.tie^side);int role=side==1?((f.tie&1)==0?WEAVER:BAKERY):TOWNHOUSE;
                    var candidates=new ArrayList<Lot>();var themed=wardHouse(f.n,f.lane.district,side,v);
                    if(themed!=null)candidates.add(themed);
                    candidates.add(compactLot(role,11,14,15,true,v));candidates.add(compactLot(TOWNHOUSE,9,12,14,true,v));
                    if(architectureUsage().getOrDefault("v07_16_weavers_jettied_close",0)<4){var last=named("v07_16_weavers_jettied_close",TOWNHOUSE,v);if(last!=null)candidates.add(last);}
                    boolean put=false;
                    offers:for(Lot lot:candidates)for(int off:new int[]{0,-1,1,-2,2}){
                        int u=f.n.u+(f.lane.horizontal?off:0),z=f.n.v+(f.lane.horizontal?0:off);
                        var c=roadAt(u,z);if(c==null||lot.blueprint.isEmpty()||!lot.resident)continue;
                        if(plot(new Node(u,z,c.y),f.lane.horizontal,side,f.lane.width,lot,true)){put=true;sides++;break offers;}
                    }
                    if(!put)break;
                }
                pairing=false;
                if(sides==2){placed++;continue;}
                roads.clear();roads.putAll(backup);while(buildings.size()>b0)buildings.removeLast();homes=h0;homeCapacity=c0;innerHomes=i0;secondaryHomes=s0;
            }
        }
        // Group complementary working households along one street section.
        // Stable block-scale geography, not a fresh choice of profession for
        // every candidate door. Hard limits prevent any single model taking over.
        Lot wardHouse(Node n,int district,int side,long h){
            boolean central=isInner(n);
            if(!central || distance(n)>58 || Math.floorMod(h>>>17,100)>=62)return null;
            int ward=Math.floorMod(mix(seed^key(Math.floorDiv(n.u,27),Math.floorDiv(n.v,27))^district),4);
            int[] roles=district==CRAFT || district==QUIET && ward<2?
                new int[]{WEAVER,BAKERY,CARPENTER}:new int[]{MERCHANT,INN,TOWNHOUSE};
            var used=reviewedUsage();int offset=Math.floorMod(ward+side+(int)(h>>>30),roles.length);
            for(int j=0;j<roles.length;j++){
                int role=roles[(offset+j)%roles.length];if(countRole(role)>=roleLimit(role))continue;
                var redrawn=localResidential.stream().filter(bp->bp.role(role)&&bp.contextPenalty(context(),role)<1000&&Arrays.asList(bp.contexts).contains(context())).sorted(
                    Comparator.comparingInt((BlueprintCatalog.Blueprint bp)->used.getOrDefault(bp.id,0)).thenComparingLong(bp->mix(h^bp.id.hashCode()))).toList();
                for(var bp:redrawn)if(used.getOrDefault(bp.id,0)<3){var shop=named(bp.id,role,h);if(shop!=null)return shop;}
            }
            return null;
        }
        void alpineLandmarks(){
            // One exceptional complete footprint at most. Keep the lowland
            // farm out of snowy villages. Choice tied to start, not each plot.
            int roll=Math.floorMod(regionalIdentity^0x15c902L,16);
            if(roll>= (tier==2?4:2))return;
            String id=switch(roll){
                case 0 -> "v19_trek_explorer_cabin";
                case 1 -> "v19_trek_plains_cottage";
                default -> "v19_trek_wooden_manor";
            };
            var bp=BlueprintCatalog.byId(id);
            if(!alpineApproved(bp))return;
            // Never fabricate a bed, change the authored room's purpose,
            // or use an unlisted role. Maintainer supplies these exact uses.
            for(int role:bp.roles){
                if(bp.contextPenalty(context(),role)>=1000||residential(role)&&bp.beds==0)continue;
                if(landmark(id,role,tier==1?33:51,tier==1?52:74))return;
            }
        }
        void publicLots(int y) {
            if (legacyArchitecture) { civicSquare(y);return; }
            if(alpine!=AlpineSiting.Profile.NONE&&tier>=1){
                // A regional church is a proper named commission, rather
                // than a substitution for a workshop or giant cathedral.
                landmark("v19_trek_church",CHAPEL,tier==1?21:25,tier==1?39:47);
            }
            if(exactPrior()){priorPublicLots(y);return;}
            if (tier==0) return;
            if (tier==1) {
                if (kind==SettlementKind.FISHING) {
                    if(!landmark("v07_10_port_rorbu",FISHERY,28,47))landmark("place_fishing_coop",FISHERY,28,47);
                    landmark("nl_harbor_saloon",INN,15,34);
                } else {
                    landmark("place_windmill",MILL,31,45);
                    if ((seed&1)==0) placeLandmark(GRANARY,9,10,24,16,34);
                }
                if ((seed&3)==0 && kind!=SettlementKind.FISHING && (alpine==AlpineSiting.Profile.NONE||countRole(CHAPEL)==0)) placeLandmark(CHAPEL,13,16,19,10,32);
                return;
            }
            if (tier==3) {
                if (countRole(CASTLE)==0 && (fortified() || kind==SettlementKind.CAPITAL && Math.floorMod(seed,3)==0 ||
                    (palette==Palette.HIGHLAND || palette==Palette.ALPINE) && Math.floorMod(seed,4)==0))
                    landmark("v07_10_castle_hill_keep",CASTLE,fortified()?35:47,fortified()?60:76);
                // Reserve the largest buildings before a shallow storefront
                // can take their only viable site. Rotate civic priorities.
                boolean cathedral=countRole(CHAPEL)>0 || landmark("v07_10_civic_cathedral",CHAPEL,19,66);
                if(!cathedral)landmark("civic_cathedral",CHAPEL,25,64);
                boolean hall=countRole(GUILDHALL)>0 || landmark("v07_10_civic_rathaus",GUILDHALL,17,68);
                if(!hall)landmark("civic_town_hall",GUILDHALL,18,57);
                if(!landmark("v07_10_civic_courthouse",COURT,36,73))
                    landmark("civic_courthouse",COURT,34,85);
                if (kind==SettlementKind.CAPITAL)
                    landmark("civic_parliament",PARLIAMENT,27,65);
                if (kind!=SettlementKind.CAPITAL && (seed&1)!=0)
                    landmark("civic_parliament",PARLIAMENT,47,75);
            } else {
                if ((seed&1)==0) landmark("civic_town_hall",GUILDHALL,17,40);
                else if(alpine==AlpineSiting.Profile.NONE||countRole(CHAPEL)==0) placeLandmark(CHAPEL,13,16,20,12,39);
            }
            // A town's exchange belongs on the actual waterside or trade
            // street. Never force a quay narrative onto an inland hamlet.
            if (!landmark("place_covered_market",MARKET,21,tier==3?62:42) && civic==0)
                placeLandmark(MARKET,13,11,24,12,43);
            if(countRole(FOUNTAIN)==0)landmark("place_fountain_square",FOUNTAIN,22,tier==3?75:43);
            landmark("place_promenade_park",PARK,tier==3?45:31,tier==3?71:51);
            if (tier==3 && kind==SettlementKind.CAPITAL)
                landmark("place_promenade_park",PARK,59,80);
            if (shoreSide!=0) {
                if(tier<3 || !landmark("v07_10_port_rorbu",FISHERY,32,75))landmark("place_fishing_coop",FISHERY,34,75);
                if(tier==3 && !landmark("v17_map_quay_chart_hall",WAREHOUSE,41,82))landmark("v07_10_port_brygge",WAREHOUSE,36,82);
            }
            else if (!fortified()) landmark("place_windmill",MILL,tier==3?72:46,tier==3?91:65);
            if(tier>=2 && (business()||(!fortified()&&(seed&3)==1)))landmark("v17_fantasy_posting_inn",INN,46,tier==3?77:56);
            if(tier==3)landmark("v17_fantasy_forge_court",SMITHY,43,73);
            if(tier>=2 && (business()||tier==3&&(seed&3)==0))landmark("v17_fantasy_cloth_exchange",WEAVER,32,63);
            if(tier>=2 && shoreSide!=0)landmark("v17_mpc_sailmakers_row",MERCHANT,42,82);
            if(city()){
                if(business())landmark("v07_10_arcade_row",TOWNHOUSE,27,56);
                landmark("v07_10_bakehouse",BAKERY,39,66);
                landmark("v07_10_cooper",CARPENTER,44,71);
                if(!fortified())landmark("v07_10_homestead",EDGE_COTTAGE,79,92);
            }
            landmark("nl_harbor_saloon",INN,30,tier==3?66:45);
            if (business() || tier==3) {
                if(!city()||!landmark("v07_10_house_canal_corner_row",TOWNHOUSE,30,68))
                    landmark("nl_keizersgracht_row",TOWNHOUSE,29,69);
                landmark("nl_canal_pair",TOWNHOUSE,38,66);
                landmark("nl_spice_exchange",MERCHANT,34,65);
            }
        }

        void priorPublicLots(int y) {
            if (tier==0) return;
            if (tier==1) {
                if (kind==SettlementKind.FISHING) {
                    landmark("place_fishing_coop",FISHERY,28,47);
                    landmark("nl_harbor_saloon",INN,15,34);
                } else {
                    landmark("place_windmill",MILL,31,45);
                    if ((seed&1)==0) placeLandmark(GRANARY,9,10,24,16,34);
                }
                if ((seed&3)==0 && kind!=SettlementKind.FISHING && (alpine==AlpineSiting.Profile.NONE||countRole(CHAPEL)==0)) placeLandmark(CHAPEL,13,16,19,10,32);
                return;
            }
            if (tier==3) {
                // Reserve the largest buildings before a shallow storefront
                // can take their only viable site. Rotate civic priorities.
                if (kind==SettlementKind.CAPITAL)
                    landmark("civic_parliament",PARLIAMENT,21,54);
                landmark("civic_town_hall",GUILDHALL,18,57);
                landmark("civic_cathedral",CHAPEL,25,64);
                landmark("civic_courthouse",COURT,34,65);
                if (kind!=SettlementKind.CAPITAL && (seed&1)!=0)
                    landmark("civic_parliament",PARLIAMENT,47,75);
            } else {
                if ((seed&1)==0) landmark("civic_town_hall",GUILDHALL,17,40);
                else if(alpine==AlpineSiting.Profile.NONE||countRole(CHAPEL)==0) placeLandmark(CHAPEL,13,16,20,12,39);
            }
            if (!landmark("place_covered_market",MARKET,21,tier==3?62:42) && civic==0)
                placeLandmark(MARKET,13,11,24,12,43);
            landmark("place_fountain_square",FOUNTAIN,22,tier==3?60:43);
            landmark("place_promenade_park",PARK,tier==3?45:31,tier==3?71:51);
            if (tier==3 && kind==SettlementKind.CAPITAL)
                landmark("place_promenade_park",PARK,59,80);
            if (shoreSide!=0) landmark("place_fishing_coop",FISHERY,34,75);
            else if (!fortified()) landmark("place_windmill",MILL,tier==3?72:46,tier==3?91:65);
            landmark("nl_harbor_saloon",INN,30,tier==3?66:45);
            if (business() || tier==3) {
                landmark("nl_keizersgracht_row",TOWNHOUSE,29,69);
                landmark("nl_canal_pair",TOWNHOUSE,38,66);
                landmark("nl_spice_exchange",MERCHANT,34,65);
            }
        }

        // Fixtures do not count as homes, do not consume lot budgets, and
        // are never used as targets for trimming pedestrian routes.
        final List<SettlementPiece> fixtures = new ArrayList<>();
        BlueprintCatalog.Blueprint fixtureBlueprint(String name) {
            if(name.startsWith("v07_22_")||name.startsWith("v07_23_")||name.startsWith("v07_25_fort_"))return BlueprintCatalog.byId(name);
            String suffix=switch(name) { case "wall"->"curtain";case "gate"->"gatehouse";case "bastion"->"round_bastion";default->""; };
            var bp=suffix.isEmpty()?null:BlueprintCatalog.byId("v07_10_castle_"+suffix);
            return bp==null?BlueprintCatalog.byId(PREFIX+"street_"+name):bp;
        }
        SettlementPiece fixture(String name,int role,int px,int py,int pz,int rot) {
            var bp=fixtureBlueprint(name);
            return SettlementPiece.blueprintBuilding(role,palette,px,py,pz,bp.w,bp.d,rot,
                    mix(seed^key(px,pz)),false,null,bp.id);
        }
        FortressSurvey fortSurvey;
        FortressSurvey circuit(){
            if(fortSurvey==null)fortSurvey=new FortressSurvey(this::local,regionalIdentity,history());
            return fortSurvey;
        }
        int gateRadius(int turn){return circuit().radius[turn&3];}
        record FortLevel(FortressSurvey.Part piece,int low,int high,int prefer) {}
        FortLevel fortLevel(FortressSurvey.Part part,Set<Long> taken){
            var bp=fixtureBlueprint(part.name());if(bp==null)return null;
            int px=X(part.u(),part.v()),pz=Z(part.u(),part.v()),rot=(axis+part.turn())&3;
            int lo=10000,hi=-10000,bore=0;
            for(int[] f:bp.floor_mask){
                int xx=px+rx(f[0],f[1],rot),zz=pz+rz(f[0],f[1],rot);long k=key(xx,zz);
                Surface g=at(xx,zz);
                if(g.wet()||roads.containsKey(k)||reserved(xx,zz)||!within(xx,zz)||!taken.add(k))return null;
                if(TerrainFit.borePoint(xx,zz)){bore++;if(!terrain.bearing(xx,zz))return null;}
                lo=Math.min(lo,g.ground);hi=Math.max(hi,g.ground);
            }
            if(bore==0){int[] f=bp.floor_mask[bp.floor_mask.length/2];
                if(!terrain.bearing(px+rx(f[0],f[1],rot),pz+rz(f[0],f[1],rot)))return null;}
            int lower=hi-1,upper=Math.min(lo+2,terrain.maxY()-bp.height-1);
            if(part.publicMouth()){
                int half=circuit().entries[part.turn()]==FortressSurvey.Entry.MARKET?2:1;
                // Both outer and inner landings and the FULL lane through the arch;
                // no gate terminating above water or ending against a hillside.
                for(int j=-2;j<=9;j++)for(int a=-half;a<=half;a++){
                    var c=roads.get(key(px+rx(a,j,rot),pz+rz(a,j,rot)));
                    if(c==null||c.style>=TerrainWorks.BRIDGE)return null;
                    lower=Math.max(lower,c.y-1);upper=Math.min(upper,c.y+1);
                }
            }
            return lower>upper?null:new FortLevel(part,lower,upper,Math.clamp((hi+lo)/2,lower,upper));
        }
        boolean ring(){
            if(countRole(CASTLE)==0)return false;
            var parts=circuit().parts;var lev=new FortLevel[parts.size()];
            var used=new HashSet<Long>();
            for(int i=0;i<lev.length;i++){lev[i]=fortLevel(parts.get(i),used);if(lev[i]==null)return false;}
            // Solve the CLOSED loop jointly. No free-floating pair of wall ends:
            // adjacent walk decks can differ by at most one block, never two.
            int[] floors=null;int best=Integer.MAX_VALUE,N=lev.length;
            for(int first=lev[0].low;first<=lev[0].high;first++){
                int[][] cost=new int[N][4],come=new int[N][4];for(int[] a:cost)Arrays.fill(a,10000000);
                cost[0][first-lev[0].low]=Math.abs(first-lev[0].prefer);
                for(int i=1;i<N;i++)for(int f=lev[i].low;f<=lev[i].high;f++){
                    int j=f-lev[i].low;
                    for(int prev=Math.max(f-1,lev[i-1].low);prev<=Math.min(f+1,lev[i-1].high);prev++){
                        int price=cost[i-1][prev-lev[i-1].low]+3*Math.abs(f-lev[i].prefer)+Math.abs(prev-f);
                        if(price<cost[i][j]){cost[i][j]=price;come[i][j]=prev;}
                    }
                }
                for(int last=Math.max(first-1,lev[N-1].low);last<=Math.min(first+1,lev[N-1].high);last++){
                    int price=cost[N-1][last-lev[N-1].low]+Math.abs(first-last);
                    if(price>=best||price>=10000000)continue;
                    best=price;floors=new int[N];floors[N-1]=last;
                    for(int i=N-1;i>0;i--)floors[i-1]=come[i][floors[i]-lev[i].low];
                }
            }
            if(floors==null)return false;
            for(int i=0;i<N;i++){
                var a=parts.get(i);var bp=fixtureBlueprint(a.name());int xx=X(a.u(),a.v()),zz=Z(a.u(),a.v());
                // Non-null empty skirt selects bounded shallow footing without
                // manufacturing a rectangular grading platform under the wall.
                fixtures.add(SettlementPiece.blueprintBuilding(a.role(),palette,xx,floors[i],zz,bp.w,bp.d,(axis+a.turn())&3,
                    mix(seed^key(xx,zz)),false,new int[0],bp.id));
            }
            return true;
        }
        boolean onRampart(int wx,int wz){
            return fortified()&&circuit().unavailable(rx(wx-x,wz-z,-axis),rz(wx-x,wz-z,-axis));
        }
        // A bench faces an existing street. Check the whole crown, including
        // its corners, so it cannot cover a door, a lamp or the fortification.
        void streetTrees() {
            if (legacyArchitecture || tier<2) return;
            var trees=new ArrayList<SettlementPiece>();
            Set<Long> lights=new HashSet<>();
            for(var p:fixtures)if(p.role==LAMP)lights.add(key(p.x,p.z));
            int spacing=metropolitan?10:city()?14:15;
            int treeLimit=metropolitan?68:city()?Math.clamp(buildings.size()/4,5,25):7;
            for(Lane lane:lanes) {
                for(int side:new int[]{-1,1}) {
                    int rot=(axis+(lane.horizontal?(side>0?0:2):(side>0?3:1)))&3;
                    for(int i=1;i<lane.nodes.size();i+=3) {
                        if(trees.size()>=treeLimit)break;
                        Node n=lane.nodes.get(i);
                        if(city() && (distance(n)<18 || (lane.width==0&&distance(n)<37)))continue;
                        int px=X(n.u,n.v)+rx(0,lane.width+1,rot);
                        int pz=Z(n.u,n.v)+rz(0,lane.width+1,rot);
                        int cx=px+rx(0,2,rot),cz=pz+rz(0,2,rot);
                        var edge=roads.get(key(px-rx(0,1,rot),pz-rz(0,1,rot)));
                        if(edge==null || edge.style>=TerrainWorks.BRIDGE || edge.y+8>terrain.maxY())continue;
                        boolean clear=true;
                        for(var t:trees) {
                            if(Math.hypot(t.x+rx(0,2,t.r)-cx,t.z+rz(0,2,t.r)-cz)<spacing) {
                                clear=false;break;
                            }
                        }
                        for(int dx=-2;clear&&dx<=2;dx++)for(int dz=-2;dz<=2;dz++) {
                            int wx=cx+dx,wz=cz+dz;
                            long k=key(wx,wz);
                            if(!within(wx,wz)||onRampart(wx,wz)||roads.containsKey(k)||
                                    fields.containsKey(k)||lights.contains(k)||reserved(wx,wz)){
                                clear=false;break;
                            }
                            Surface g=at(wx,wz);
                            if(g.wet()||Math.abs(g.ground-edge.y)>1) {clear=false;break;}
                        }
                        if(clear) {
                            boolean stall=city() && !trees.isEmpty() && (lane.district==TRADE||distance(n)<62) && trees.size()%3!=0;
                            String decoration=stall?"v07_22_stall_"+Math.floorMod(mix(seed^key(px,pz)),4):"tree";
                            if(metropolitan && zone(n)>=79)
                                decoration="v07_23_orchard_"+Math.floorMod(mix(seed^key(px,pz)),2);
                            trees.add(fixture(decoration,STREET_TREE,px,edge.y,pz,rot));
                            i+=spacing-3;
                        }
                    }
                }
            }
            fixtures.addAll(trees);
        }
        void streetLights() {
            if(tier==0)return;
            int spacing=city()?22:tier==2?16:18;
            int lightLimit=metropolitan?56:city()?Math.clamp(buildings.size()/3,5,34):Integer.MAX_VALUE;
            // Mark true intersections of distinct public streets. A change in
            // the verge or a driveway should not trigger a fresh lamppost.
            Map<Long,Integer> axes=new HashMap<>();
            if(city())for(Lane l:lanes)for(Node n:l.nodes)axes.merge(key(n.u,n.v),l.horizontal?1:2,(a,b)->a|b);
            var junctions=new ArrayList<Node>();
            if(city())for(var entry:axes.entrySet())if(entry.getValue()==3){long k=entry.getKey();junctions.add(new Node((int)(k>>32),(int)k,0));}
            List<SettlementPiece> lights=new ArrayList<>();
            for(Lane lane:lanes) {
                int side=(mix(seed^lane.nodes.getFirst().u^lane.nodes.getLast().v)&1)==0?1:-1;
                for(int i=4;i<lane.nodes.size();i+=spacing) {
                    side=-side;
                    search: for(int j=i;j<Math.min(i+5,lane.nodes.size());j++) {
                        Node n=lane.nodes.get(j);
                        Cell c=roadAt(n.u,n.v);
                        if(lights.size()>=lightLimit)break;
                        if(c==null || c.style>=TerrainWorks.BRIDGE || distance(n)<radius+2)continue;
                        if(city()&&!lights.isEmpty()&&distance(n)>19 && junctions.stream().noneMatch(h->Math.abs(h.u-n.u)+Math.abs(h.v-n.v)<=9) &&
                            buildings.stream().noneMatch(b->(b.role==GUILDHALL||b.role==CHAPEL||b.role==DOCK||b.role==MARKET)&&
                                Math.abs(b.x-X(n.u,n.v))+Math.abs(b.z-Z(n.u,n.v))<=12))continue;
                        for(int sign:new int[]{side,-side}) {
                            int du=lane.horizontal?0:sign,dv=lane.horizontal?sign:0;
                            int u=n.u+du*(lane.width+1),v=n.v+dv*(lane.width+1);
                            int px=X(u,v),pz=Z(u,v);
                            Cell edge=roadAt(u-du,v-dv);
                            if(edge==null || edge.style>=TerrainWorks.BRIDGE ||
                                !within(px,pz) || onRampart(px,pz) || roads.containsKey(key(px,pz)) ||
                                fields.containsKey(key(px,pz)) || reserved(px,pz))continue;
                            Surface g=at(px,pz);
                            if(g.wet() || Math.abs(edge.y-g.ground)>1 || edge.y+5>terrain.maxY())continue;
                            boolean close=false;
                            for(var l:lights) if(Math.hypot(l.x-px,l.z-pz)<(city()?16:10)){close=true;break;}
                            if(close)continue;
                            lights.add(fixture("lamp",LAMP,px,edge.y,pz,0));
                            break search;
                        }
                    }
                }
            }
            // Short streets or crowded, stepped lots may miss every regular
            // station. A single lamp beside a real dry edge is better than a
            // blind pole blocking the axis of a market, doorway or gate.
            if(lights.size()<(tier>=2?2:1)){
                var edges=new ArrayList<>(roads.values());
                edges.sort(Comparator.comparingInt((Cell c)->Math.abs(Math.abs(c.x-x)+Math.abs(c.z-z)-radius-4))
                    .thenComparingLong(c->mix(seed^key(c.x,c.z))));
                for(Cell edge:edges){
                    if(edge.style>=TerrainWorks.BRIDGE)continue;
                    for(int[] d:CARDINAL){
                        int px=edge.x+d[0],pz=edge.z+d[1];long k=key(px,pz);
                        if(!within(px,pz)||onRampart(px,pz)||roads.containsKey(k)||fields.containsKey(k)||reserved(px,pz)||
                           fixtures.stream().anyMatch(f->f.getBoundingBox().intersects(px,pz,px,pz)))continue;
                        var ground=at(px,pz);if(ground.wet()||Math.abs(ground.ground-edge.y)>1||ground.ground+5>terrain.maxY()||
                            lights.stream().anyMatch(l->Math.abs(l.x-px)+Math.abs(l.z-pz)<14))continue;
                        lights.add(fixture("lamp",LAMP,px,ground.ground,pz,0));break;
                    }
                    if(lights.size()>=(tier>=2?2:1))break;
                }
            }
            fixtures.addAll(lights);
        }

        int coreRadius(){if(dispersedSeat)return 89;if(metropolitan)return 102;if(city()&&!conservative)return fortified()?60:business()?46:44; if(city())return fortified()?52:business()?66:59; return new int[]{20,30,39,45}[tier];}
        int reachRadius(){return new int[]{48,64,84,99}[tier];}
        double radial(int u,int v){return Math.hypot(u,v);}
        TerrainCatchment wardLand;
        TerrainCatchment outline(){
            if(wardLand==null)wardLand=terrain instanceof Catchments c?c.get(x,z,tier,axis,regionalIdentity):
                new TerrainCatchment(terrain,x,z,tier,axis,regionalIdentity);
            return wardLand;
        }
        // Keep the 8 chunk search envelope as a technical cap, never the town silhouette.
        boolean referenceBounds(int wx,int wz){int dx=wx-x,dz=wz-z;return dx>=-westBudget&&dx<=eastBudget&&dz>=-northBudget&&dz<=southBudget;}
        boolean growable(int wx,int wz){return referenceBounds(wx,wz)&&outline().allows(wx-x,wz-z,134);}
        boolean within(int wx,int wz){
            if(!referenceBounds(wx,wz))return false;
            if(fortified()){
                // The actual surveyed rampart is a polygon. Its own course must
                // remain eligible or a valid gate may disappear halfway around it.
                return Math.abs(wx-x)<=101 && Math.abs(wz-z)<=101;
            }
            int budget=tier==3?(metropolitan||growingPlain||extendedPlain?134:109):reachRadius()+3;
            return outline().allows(wx-x,wz-z,budget);
        }
        // Preserve the dry bank. A road may touch standing water at its own
        // elevation, but must never become a lower channel that fills with it.
        int bankTop(int wx,int wz){
            int top=Integer.MIN_VALUE;
            for(int[] d:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){Surface q=at(wx+d[0],wz+d[1]);if(q.wet())top=Math.max(top,q.top);}
            return top;
        }
        // A certified row has no side protrusions or side grade cells. Its
        // engine BB has a generic two-block skirt for NBT/save clipping, NOT
        // an occupied city parcel. Keep street/rear material & access margins.
        boolean protectedCell(SettlementPiece b,int wx,int wz){
            if(quarterPacking&&partyShell(b.blueprint)){
                int u=rx(wx-b.x,wz-b.z,-b.r),v=rz(wx-b.x,wz-b.z,-b.r);
                return Math.abs(u)<=b.w/2&&v>=-3&&v<=b.d+1;
            }
            var bb=b.getBoundingBox();
            return wx>=bb.minX()&&wx<=bb.maxX()&&wz>=bb.minZ()&&wz<=bb.maxZ();
        }
        boolean reserved(int wx,int wz){
            if(densePacking&&denseLand!=null)return denseLand.blocked(wx,wz);
            for(var b:buildings)if(protectedCell(b,wx,wz))return true;
            return false;
        }
        boolean roadCell(int u,int v,int y,int style,int clearance){
            int wx=X(u,v),wz=Z(u,v);Surface g=at(wx,wz);
            if(!within(wx,wz)||g.wet()||g.ground<y-clearance||g.ground>y+clearance||bankTop(wx,wz)>y)return false;
            Cell prior=roads.get(key(wx,wz));
            if(prior!=null)return Math.abs(prior.y-y)<=1;
            if(reserved(wx,wz) || fields.containsKey(key(wx,wz)) || !fixtures.isEmpty() && onRampart(wx,wz))return false;
            roads.put(key(wx,wz),new Cell(wx,y,wz,style));return true;
        }
        // Validate an entire street cross section before committing its blocks.
        // Stepped centerline plus bounded cuts/fills; intersections must meet at
        // a walkable level. Never tunnel through the hill or dam water.
        boolean canSlice(int u,int v,int dx,int dz,int y,int width){
            for(int d=-width;d<=width;d++){
                int a=u+dz*d,b=v-dx*d;
                Surface g=local(a,b);Cell old=roadAt(a,b);
                if(fortified()&&old==null&&!circuit().mouth(a,b)&&onRampart(X(a,b),Z(a,b)))return false;
                if(!within(X(a,b),Z(a,b))||g.wet()||Math.abs(g.ground-y)>3||bankTop(X(a,b),Z(a,b))>y||
                    old!=null&&Math.abs(old.y-y)>1||old==null&&(reserved(X(a,b),Z(a,b)) || fields.containsKey(key(X(a,b),Z(a,b))) || !fixtures.isEmpty() && onRampart(X(a,b),Z(a,b))))return false;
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
            return trace(u0,v0,dx,dz,len,width,bend,district,curvature,true);
        }
        List<Node> trace(int u0,int v0,int dx,int dz,int len,int width,int bend,int district,int curvature,boolean allowBridge) {
            Cell start=roadAt(u0,v0);
            if(start==null)return List.of();
            int u=u0,v=v0,last=start.y(),deviation=0;
            int style=tier>=2?1:0;
            long shape=mix(seed^key(X(u0,v0),Z(u0,v0))^dx^((long)dz<<32));
            double sway=curvature==0?0:(conservative?Math.min(4,Math.abs(curvature)/2.0):Math.min(city()?8:4,Math.abs(curvature)*.75))*(((shape>>>12)&1)==0?1:-1);
            List<Node> path=new ArrayList<>();path.add(new Node(u,v,last));
            for(int i=1;i<=len;i++) {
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
                    if(city()&&!conservative&&dx!=0){
                        if(shoreSide!=0 && bend==12 && district==TRADE)
                            q+=Math.abs(bankDistance(nu,nv)-6)*3.6;
                        if(palette==Palette.ALPINE||palette==Palette.HIGHLAND||palette==Palette.SNOW)
                            q+=Math.abs(local(nu+dx*5,nv).ground-last)*1.8+Math.abs(y-last)*1.7;
                    }
                    if(q<best){best=q;bestSide=side;bestY=y;bestTurnY=turnY;}
                }
                if(bestSide==99){
                    if(!allowBridge)break;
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
        // Fit a bridge to BOTH shores before creating any cells. Rise from each
        // bank to an open three-column ferry lane, rather than a level plank
        // across the water at boat-head height. No change to a riverbed.
        List<Node> bridge(int u,int v,int dx,int dz,int nearBank,int width,int style){
            // Single-file roads can grow a three-wide footbridge: rails beside
            // the traveller, not replacing the only walkable centre cell.
            int half=Math.max(1,width);Surface first=local(u+dx,v+dz);
            if(!first.wet())return List.of();int water=first.top,span=0;
            for(int j=1;j<=19;j++){
                int a=u+dx*j,b=v+dz*j;if(!local(a,b).wet()){span=j-1;break;}
                for(int d=-half;d<=half;d++){
                    int qu=a+dz*d,qv=b-dx*d,wx=X(qu,qv),wz=Z(qu,qv);Surface f=at(wx,wz);
                    if(!referenceBounds(wx,wz)||!f.wet()||f.top!=water||water-f.ground>6||roadAt(qu,qv)!=null||
                       reserved(wx,wz)||fields.containsKey(key(wx,wz))||fortified()&&onRampart(wx,wz))return List.of();
                }
            }
            if(span<3||span>18)return List.of();int a=u+dx*(span+1),b=v+dz*(span+1);
            Surface far=local(a,b);Cell old=roadAt(a,b);int bank=old==null?Math.max(far.ground,bankTop(X(a,b),Z(a,b))):old.y;
            if(Math.abs(bank-far.ground)>1||Math.min(nearBank,bank)<water||Math.max(nearBank,bank)>water+4||!canSlice(a,b,dx,dz,bank,width))return List.of();
            int peak=Math.max(water+3,Math.max(nearBank,bank));int[] ys=new int[span];int boat=0,run=0;
            for(int j=1;j<=span;j++){
                int deck=ys[j-1]=Math.min(peak,Math.min(nearBank+j,bank+span+1-j));
                if(deck<=water||deck+4>terrain.maxY()||j==1&&Math.abs(deck-nearBank)>1||j==span&&Math.abs(deck-bank)>1)return List.of();
                if(deck>=water+3){run++;boat=Math.max(boat,run);}else run=0;
            }
            if(boat<3)return List.of();
            var nodes=new ArrayList<Node>();
            for(int j=1;j<=span;j++){
                int qu=u+dx*j,qv=v+dz*j,deck=ys[j-1];nodes.add(new Node(qu,qv,deck));
                for(int d=-half;d<=half;d++){
                    int wx=X(qu+dz*d,qv-dx*d),wz=Z(qu+dz*d,qv-dx*d);
                    roads.put(key(wx,wz),new Cell(wx,deck,wz,Math.abs(d)==half?TerrainWorks.RAIL:TerrainWorks.BRIDGE));
                }
            }
            slice(a,b,dx,dz,bank,width,style);nodes.add(new Node(a,b,bank));return nodes;
        }
        // A block connector is accepted atomically only if it reaches its
        // second existing street. This makes actual closed blocks where terrain
        // permits rather than creating streets that just aim at them.
        boolean link(Node a,Node b,int width) {
            if(a.u!=b.u&&a.v!=b.v)return false;
            var backup=new Long2ObjectLinkedOpenHashMap<>(roads);int previousLanes=lanes.size();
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
            int target=city()&&!fortified()&&!conservative?7:new int[]{4,5,7,9}[tier];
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
            if(y-min>4||max-y>1||y+36>terrain.maxY()||!bearing(bx,bz,rot,w,d,null))return null;
            return new Pad(y,min,max);
        }
        /** Final, late-stage bore test on the load-bearing pattern, after road/collision checks.
         * The fallback for a narrow or irregular footprint is on the building itself. */
        boolean bearing(int bx,int bz,int rot,int w,int d,BlueprintCatalog.Blueprint bp){
            int best=Integer.MAX_VALUE,px=0,pz=0,a=w/2,found=0;
            // Include the actual authored porch and other supports OUTSIDE nominal w by d.
            int count=bp!=null?bp.floor_mask.length:w*d;
            for(int i=0;i<count;i++){
                int u=bp!=null?bp.floor_mask[i][0]:i%w-a;
                int v=bp!=null?bp.floor_mask[i][1]:i/w;
                int wx=bx+rx(u,v,rot),wz=bz+rz(u,v,rot);
                if(TerrainFit.borePoint(wx,wz)){
                    if(!terrain.bearing(wx,wz))return false;
                    found++;
                }
                int dist=Math.abs(u)+Math.abs(v-d/2);
                if(dist<best){best=dist;px=wx;pz=wz;}
            }
            return found>0||best!=Integer.MAX_VALUE&&terrain.bearing(px,pz);
        }
        GradePad gradePad(int bx,int bz,int rot,int w,int d,int step,int junctionY,int climb,BlueprintCatalog.Blueprint bp) {
            int a=w/2,min=Integer.MAX_VALUE,max=Integer.MIN_VALUE,required=Integer.MIN_VALUE;
            TerrainFit survey=step==1?new TerrainFit(junctionY,w,d):null;
            for(int v=-3;v<=d+1;v+=step)for(int u=-a-2;u<=a+2;u+=step){
                int wx=bx+rx(u,v,rot),wz=bz+rz(u,v,rot);
                if(!within(wx,wz))return null;
                int dist=bp==null?-1:bp.distanceToFloor(u,v);
                boolean source=bp!=null&&bp.columns.containsKey(BlueprintCatalog.key(u,v));
                if(bp!=null&&(dist>2&&!source||densePacking&&partyShell(bp.id)&&(Math.abs(u)>a||v< -1)&&!source&&!bp.floor(u,v)&&!(Math.abs(u)<=1&&v>=-3&&v<=0)))continue;
                if(densePacking&&bp!=null&&!source&&!bp.floor(u,v)&&denseLand.groundBlocked(wx,wz)&&!(Math.abs(u)<=1&&v>=-3&&v<=0))continue;
                Surface g=at(wx,wz);if(g.wet())return null;
                min=Math.min(min,g.ground);max=Math.max(max,g.ground);
                boolean body=bp!=null?dist==0:Math.abs(u)<=a&&v>=0&&v<d;
                boolean rim=bp!=null?dist>=2:Math.abs(u)==a+2||v==d+1;
                boolean door=Math.abs(u)<=1&&v<=0&&v>=-3;
                // Overhanging eaves beyond the apron may NOT excavate the hillside.
                int allowed=door||v<0?1:source&&dist>2?0:body?1:rim?3:2;
                required=Math.max(required,g.ground-allowed);
                if(!rim)required=Math.max(required,bankTop(wx,wz));
                if(max-min>TerrainFit.MAX_RISE || survey!=null&&!survey.sample(g.ground,body,door,!rim))return null;
            }
            if(min>max)return null;
            int low=Math.max(junctionY-climb,required),high=Math.min(junctionY+climb,min+5);
            if(low>high)return null;
            // Do not reject an odd-shaped home on a sampled volume estimate:
            // the coarse pass only applies hard extrema; EVERY accepted lot gets the exact pass.
            int floor=step==1?survey.floor(low,high,junctionY):Math.clamp(junctionY,low,high);
            if(floor==TerrainFit.NO_FLOOR||floor+(bp==null?36:Math.max(36,bp.height))>terrain.maxY())return null;
            var skirt=new ArrayList<Integer>();
            if(step==1)for(int v=-3;v<=d+1;v++)for(int u=-a-2;u<=a+2;u++){
                if(bp!=null&&partyShell(bp.id)&&(Math.abs(u)>a||v< -1))continue;
                int distance=bp==null?-1:bp.distanceToFloor(u,v);
                if(bp==null&&Math.abs(u)<=a&&v>=0&&v<d||bp!=null&&(distance==0||distance>2))continue;
                int original=at(bx+rx(u,v,rot),bz+rz(u,v,rot)).ground;
                int kind=bp!=null?distance:Math.abs(u)==a+2||v==d+1?2:1;
                if(v<0&&Math.abs(u)<=1)continue;
                skirt.add(u);skirt.add(v);skirt.add(original-floor);skirt.add(kind);
            }
            return new GradePad(floor,min,max,skirt.stream().mapToInt(Integer::intValue).toArray());
        }
        boolean collides(SettlementPiece piece) {
            var bb=piece.getBoundingBox();
            if(piece.role==DOCK){
                if(!referenceBounds(bb.minX(),bb.minZ())||!referenceBounds(bb.maxX(),bb.maxZ()))return true;
            }else if(!within(bb.minX(),bb.minZ())||!within(bb.minX(),bb.maxZ())||!within(bb.maxX(),bb.minZ())||!within(bb.maxX(),bb.maxZ()))return true;
            for(SettlementPiece other:buildings){
                var ob=other.getBoundingBox();
                // Reserve horizontal land use, not merely intersecting y-ranges:
                // a high cottage may not float above a lower building.
                if(bb.intersects(ob.minX(),ob.minZ(),ob.maxX(),ob.maxZ()) &&
                    !adjoining(piece.blueprint,piece.x,piece.z,piece.r,piece.w,other))return true;
            }
            return false;
        }
        int distance(Node n){return (int)Math.round(radial(n.u,n.v));}
        boolean isInner(Node n){return distance(n)<=coreRadius();}
        String context(){return new String[]{"hamlet","village","town","city"}[tier];}
        Map<String,Integer> reviewedUsage(){
            var last=buildings.isEmpty()?null:buildings.getLast();
            if(lastCounted!=last||countedSize!=buildings.size()){
                reviewUseCache.clear();
                for(var b:buildings){var bp=BlueprintCatalog.byId(b.blueprint);if(bp!=null&&(bp.approved()||bp.id.startsWith("v22_")))reviewUseCache.merge(bp.id,1,Integer::sum);}
                lastCounted=last;countedSize=buildings.size();
            }
            return reviewUseCache;
        }
        record Offer(BlueprintCatalog.Blueprint bp,int role,int score,long tie){}
        // Keep the candidate's actual use. A fallback cottage is a cottage,
        // never a mislabeled blacksmith without forge or a shop without a counter.
        int offerRole(BlueprintCatalog.Blueprint bp,int want,boolean residence,Node n){
            if(bp.role(want)&&bp.contextPenalty(context(),want)<1000)return want;
            if(!residence)return -1;
            // When there is no corresponding accepted specialist, place another
            // real household rather than an unreviewed workshop skin on this lot.
            int[] interests=tier<=1||!isInner(n)?new int[]{EDGE_COTTAGE,TOWNHOUSE}:new int[]{TOWNHOUSE,EDGE_COTTAGE};
            for(int r:interests)if(bp.role(r)&&bp.contextPenalty(context(),r)<1000)return r;
            for(int r:bp.roles)if(residential(r)&&bp.contextPenalty(context(),r)<1000&&countRole(r)<roleLimit(r))return r;
            return -1;
        }
        boolean commissionSite(BlueprintCatalog.Blueprint bp,int want,Node n,Map<String,Integer> used){
            if(AlpineSiting.author(bp.id))return alpineCommission(bp,want,n,used);
            int copies=used.getOrDefault(bp.id,0);
            if(bp.supplementaryCoastalHouse()&&(palette==Palette.COAST||palette==Palette.ATLANTIC)) {
                if(tier<2 || want==FISHERY || want==WAREHOUSE)return false;
                for(int d:new int[]{4,8})for(int sign:new int[]{-1,1})
                    if(local(n.u+d*sign,n.v).wet()||local(n.u,n.v+d*sign).wet())return false;
            }
            return switch(bp.id) {
                case "v17_mpc_sailmakers_row" -> copies==0 && want==MERCHANT && tier>=2 && shoreSide!=0 && nearWater(n);
                case "v17_map_quay_chart_hall" -> copies==0 && want==WAREHOUSE && tier>=2 && shoreSide!=0 && nearWater(n);
                case "v17_fantasy_posting_inn","v17_fantasy_posting_inn_lime38" -> copies==0 && want==INN && tier>=2 && distance(n)>radius+6;
                case "v17_map_windmill" -> copies==0 && want==MILL && tier>=1 && (tier==1?kind==SettlementKind.FARM&&distance(n)>=23:distance(n)>=42) && !nearWater(n);
                case "v17_fantasy_forge_court" -> copies==0 && want==SMITHY && tier==3;
                case "v17_fantasy_cloth_exchange" -> copies==0 && (want==WEAVER||want==MERCHANT) && tier>=2;
                case "v17_rural_village_forge" -> copies==0 && tier<=1;
                default -> true;
            };
        }
        boolean placeLot(Node n,boolean horizontal,int side,int roadWidth,Lot lot,boolean secondary){
            for(int extension=0;extension<=3;extension++)if(plotAt(n,horizontal,side,roadWidth,lot,secondary,extension))return true;
            return false;
        }
        // One material family per city, with seed-stable preferences across layout retries.
        String vernacular(){
            if(palette==Palette.DESERT||palette==Palette.BADLANDS)return "sun";
            if(palette==Palette.JUNGLE||palette==Palette.MARSH||palette==Palette.SAVANNA)return "lagoon";
            if(palette==Palette.ALPINE||palette==Palette.SNOW||palette==Palette.HIGHLAND)return "crest";
            if(shoreSide!=0||palette==Palette.COAST||palette==Palette.ATLANTIC)return "quay";
            if(palette==Palette.TAIGA||palette==Palette.DARKWOOD||palette==Palette.MUSHROOM)return "pine";
            return "guild";
        }
        // In selected neighbourhoods a party wall can meet the next gable.
        // Never relax the side clearance of a free-standing or transverse house.
        boolean bigCity(){
            return city()&&(kind==SettlementKind.CAPITAL||fortified()||business()&&(Math.floorMod(regionalIdentity,3)!=1||
                // Size of a regional market seat is separate from permission
                // to call it a capital. Preserve its older housing budget.
                SettlementKind.choose(tier,mix(regionalIdentity^0x9c5a052dL),shoreSide!=0,palette)==SettlementKind.CAPITAL));
        }
        boolean terrace(Node n){
            if(growingPlain)return zone(n)<116;
            int r=distance(n);
            if(!oldLayout()&&city()&&!metropolitan){
                var h=history();var ward=h.wardAt(n.u,n.v);
                if(ward==SettlementHistory.Ward.CROFT && r>coreRadius())return false;
                if(ward==SettlementHistory.Ward.EXCHANGE && r<81 && h.exchange().distance(n.u,n.v)<33)return true;
            }
            if(dispersedSeat){
                // Later croft/yard streets cannot inherit the formal forum's
                // continuous rows. Distance from either historical nucleus
                // and the land-use charter both constrain attached massing.
                var h=history();var ward=h.wardAt(n.u,n.v);
                return r<57 || r<94 && ward!=SettlementHistory.Ward.CROFT ||
                    r<99&&ward==SettlementHistory.Ward.EXCHANGE&&h.exchange().distance(n.u,n.v)<35;
            }
            if(metropolitan)return zone(n)<104 || zone(n)<113 && Math.floorMod(mix(regionalIdentity^key(n.u/28,n.v/28)),4)!=0;
            return r<45 || bigCity() && r<82 && Math.floorMod(mix(regionalIdentity ^
                key(Math.floorDiv(n.u,32),Math.floorDiv(n.v,32))),4)!=0;
        }
        // Only these four original blind party walls and the existing clipped row
        // catalogue can abut. The source stamp AND its persisted grading skirt
        // stay in the corresponding x interval; a projecting free house cannot
        // gain a smaller collision halo by calling itself a townhouse.
        static final List<String> CLOSE_HOUSES=List.of(MerchantFrontages.CLOTH,MerchantFrontages.BAKER,MerchantFrontages.CHART,MerchantFrontages.PRINTER);
        static boolean partyShell(String id){return id.startsWith("v38_deep_close_")||id.startsWith("v37_close_")||id.startsWith("v22_row_")||id.startsWith("v28_row_")||id.startsWith("v26_")&&MerchantFrontages.owns(id);}
        boolean quarterPacking;
        boolean adjoining(String id,int fx,int fz,int rot,int width,SettlementPiece other){
            // This phase supplies an actually surveyed, previously unoccupied final roof/body mask before plotAt.
            if(densePacking&&(id.startsWith("v28_row_")||id.startsWith("v37_close_")||id.startsWith("v38_deep_close_")))return true;
            if(densePacking&&curateJetty&&id.equals("city_narrow_jetty_rowhouse")){var b=BlueprintCatalog.byId(id);return b!=null&&denseLand.fits(fx,fz,rot,b);}
            if(!partyShell(id)||!partyShell(other.blueprint))return false;
            if(quarterPacking){
                var bp=BlueprintCatalog.byId(id);
                int y0=rz(other.x-fx,other.z-fz,-rot),x0=rx(other.x-fx,other.z-fz,-rot);
                int r=(other.r-rot)&3,lo=Integer.MAX_VALUE,hi=Integer.MIN_VALUE,front=lo,back=hi;
                int frontOther=MerchantFrontages.owns(other.blueprint)?-1:-3;
                for(int u:new int[]{-other.w/2,other.w/2})for(int v:new int[]{frontOther,other.d+1}){
                    int X=x0+rx(u,v,r),Z=y0+rz(u,v,r);lo=Math.min(lo,X);hi=Math.max(hi,X);front=Math.min(front,Z);back=Math.max(back,Z);
                }
                int frontNew=MerchantFrontages.owns(id)?-1:-3;
                if(hi< -width/2||lo>width/2||back<frontNew||front>bp.d+1)return true;
            }
            if(rot!=other.r)return false;
            int along=Math.abs(rx(fx-other.x,fz-other.z,-rot));
            int setback=Math.abs(rz(fx-other.x,fz-other.z,-rot));
            return along>=1+width/2+other.w/2 && setback<=4;
        }
        BlueprintCatalog.Blueprint[] streetSeries,rowSeries;
        void indexStreetDesigns(){
            if(streetSeries==null){
                String prefix="v22_"+vernacular()+"_";
                streetSeries=new BlueprintCatalog.Blueprint[28];
                rowSeries=new BlueprintCatalog.Blueprint[28];
                for(int j=0;j<streetSeries.length;j++){
                    String suffix=(j<10?"0":"")+j;
                    streetSeries[j]=Objects.requireNonNull(BlueprintCatalog.byId(prefix+suffix));
                    rowSeries[j]=BlueprintCatalog.byId("v22_row_"+vernacular()+"_"+suffix);
                }
            }
        }
        // Profile three samples from the front roof and three from the back.
        // Mirrored or differently painted but identically massed houses still register.
        // Per-planner memoization: no global mutable cache or parallel-world leakage.
        final Map<String,Long> massSignatures=new HashMap<>();
        long signature(BlueprintCatalog.Blueprint bp){
            return massSignatures.computeIfAbsent(bp.id,k->{
                long mass=(((long)bp.w)<<9)+bp.d;
                for(int v:new int[]{2,Math.max(3,bp.d-3)}){
                    int left=0,right=0,mid=0;
                    for(int u=-bp.w/2;u<=bp.w/2;u++){
                        int[] range=bp.columns.get(BlueprintCatalog.key(u,v));
                        if(range==null)continue;int top=range[1];
                        if(u< -bp.w/4)left=Math.max(left,top);else if(u>bp.w/4)right=Math.max(right,top);else mid=Math.max(mid,top);
                    }
                    mass=mass*31+Math.min(left,right)/2;mass=mass*31+mid/2;mass=mass*31+Math.max(left,right)/2;
                }
                return mass;
            });
        }
        // A 17–19-block craft parcel needs its address reserved while a road still has a choice of two sides.
        // Trying a large shop only in the leftovers after pairedFronts made every test city miss every model.
        void reserveHeritageAddresses(){
            if(legacyArchitecture || tier<1)return;
            record Address(Node node,Lane lane,int side,boolean wet,boolean hillside,long key){}
            ArrayList<Address> candidates=new ArrayList<>();
            for(Lane lane:lanes){
                if(lane.nodes.size()<5)continue;
                int start=2+Math.floorMod(mix(seed^key(lane.nodes.getFirst().u,lane.nodes.getFirst().v)),4);
                for(int i=start;i+2<lane.nodes.size();i+=4){
                    Node n=lane.nodes.get(i);if(distance(n)<14)continue;
                    boolean wet=shoreSide!=0 && nearWater(n);int lo=n.y,hi=n.y;
                    for(int[] dir:CARDINAL){var g=local(n.u+dir[0]*9,n.v+dir[1]*9);if(!g.wet()){lo=Math.min(lo,g.ground);hi=Math.max(hi,g.ground);}}
                    for(int side:new int[]{1,-1})candidates.add(new Address(n,lane,side,wet,hi-lo>=3&&hi-lo<=12,mix(seed^key(n.u,n.v)^(side*0x76a1bd19L))));
                }
            }
            candidates.sort(Comparator.comparingLong(Address::key));
            for(String id:HeritageResidences.IDS){
                var b=BlueprintCatalog.byId(id);
                if(b==null || !b.approved() || !b.exactFamily(palette) || b.beds==0 || reviewedUsage().containsKey(id))continue;
                int role=id.equals(HeritageResidences.WATCH)?EDGE_COTTAGE:WEAVER;
                if(b.contextPenalty(context(),role)>=1000)continue;
                int attempts=0;
                for(var a:candidates){
                    if(!HeritageResidences.site(id,tier,a.wet(),a.hillside(),isInner(a.node()),kind,a.lane().width,a.lane().district!=TRADE,a.key()))continue;
                    if(placeLot(a.node(),a.lane().horizontal,a.side(),a.lane().width,new Lot(role,b.w,b.d,b.w+3,true,id),a.lane().district!=TRADE))break;
                    if(++attempts>=80)break;
                }
            }
        }
        // Preserve the completed ceremonial forum grammar on the rare
        // surveyed flat site. New undulating seats use the diversified choices
        // below; do not make a classic forum lose its whole monumental district.
        boolean streetHouse(Node n,boolean horizontal,int side,int width,Lot wanted,boolean secondary){
            if(metropolitan&&!dispersedSeat)return ceremonialStreetHouse(n,horizontal,side,width,wanted,secondary);
            int dist=distance(n);
            boolean dock=shoreSide!=0 && nearWater(n);
            boolean central=dist<=coreRadius();
            boolean market=central && (width>=2||dist<=radius+12);
            indexStreetDesigns();
            var offers=new ArrayList<Offer>();var used=reviewedUsage();
            long placement=mix(regionalIdentity^key(n.u,n.v)^side);
            boolean row=terrace(n);
            int target=row?7:market?9:dist>=65?7:secondary?7:9;
            int wx=X(n.u,n.v),wz=Z(n.u,n.v);
            int[] counts=new int[EDGE_COTTAGE+1];
            var historical=oldLayout()?null:history();
            var ward=historical==null?null:historical.wardAt(n.u,n.v);
            // Compare the few actual neighbours once per candidate address.
            // Across-street twins are especially obvious at player height.
            var neighbourShapes=new HashMap<Long,Integer>();
            var totalShapes=new HashMap<Long,Integer>();
            var physicalUse=new HashMap<String,Integer>();
            int front=(axis+(horizontal?(side>0?0:2):(side>0?3:1)))&3;
            for(var b:buildings){
                if(b.role>=0&&b.role<counts.length)counts[b.role]++;
                if(historical!=null&&b.resident){
                    var shape=BlueprintCatalog.byId(b.blueprint);
                    if(shape!=null){
                        long mass=signature(shape);totalShapes.merge(mass,1,Integer::sum);
                        String physicalId=shape.archetype().replace("v22_row_","v22_");
                        physicalUse.merge(physicalId,1,Integer::sum);
                        if(Math.abs(b.x-wx)+Math.abs(b.z-wz)<34)
                            neighbourShapes.merge(mass,((b.r+2)&3)==front?46:32,Integer::sum);
                    }
                }
            }
            for(int j=0;j<streetSeries.length;j++)for(int edition=0;edition<(row?2:1);edition++){
                var bp=edition==1?rowSeries[j]:streetSeries[j];
                if(bp==null)continue;
                int trade=bp.roles[0];
                if(trade==FISHERY&&!dock)continue;
                if(trade==EDGE_COTTAGE && market)continue;
                int role=trade;
                if(trade!=TOWNHOUSE&&trade!=EDGE_COTTAGE&&counts[trade]>=roleLimit(trade))role=TOWNHOUSE;
                int copies=used.getOrDefault(bp.id,0);
                if(copies>=(metropolitan&&row?10:5))continue;
                int score=copies*13+Math.abs(bp.w-target)*3;
                if(historical!=null){
                    score+=historical.useBias(ward,trade);
                    long mass=signature(bp);
                    score+=14*totalShapes.getOrDefault(mass,0);
                    score+=16*physicalUse.getOrDefault(bp.archetype().replace("v22_row_","v22_"),0);
                    score+=neighbourShapes.getOrDefault(mass,0);
                    // The oldest lane keeps a few modest, pre-charter houses;
                    // a charter quay may grow tall even away from the original market.
                    if(ward==SettlementHistory.Ward.OLD&&bp.height<=14)score-=8;
                    if(ward==SettlementHistory.Ward.EXCHANGE&&bp.height>=17)score-=7;
                }
                if(bp.w==5)score+=row?(metropolitan?-5:7):central?28:12;
                if(row&&edition==0)score+=20;
                if(dispersedSeat&&!row&&dist>=coreRadius()-24&&bp.height>=17)score+=17;
                if(trade==wanted.role)score-=12;
                if(dock&&trade==FISHERY)score-=19;
                if(market)score+=(trade==MERCHANT||trade==INN||trade==BAKERY||trade==WEAVER)?-11:7;
                if(!central)score+=trade==EDGE_COTTAGE?-10:bp.height>15?10:0;
                if(secondary&&(trade==CARPENTER||trade==SMITHY||trade==POTTERY))score-=6;
                // The family defines construction. Civic colours and a preferred
                // roof profile distinguish two towns in the same climate.
                if(Math.floorMod(j+regionalIdentity,3)==0)score-=6;
                if(Math.floorMod(j+j/3+(regionalIdentity>>>8),3)==0)score-=5;
                if(copies>0)for(var b:buildings)if(bp.id.equals(b.blueprint)&&Math.max(Math.abs(b.x-wx),Math.abs(b.z-wz))<30)score+=52;
                offers.add(new Offer(bp,role,score,mix(placement^j^(edition*51737L))));
            }
            // Genuine reviewed architecture is a different massing, not a
            // mirrored or recoloured copy of the standardized street series.
            // Keep author's terrain, frontage, context and copy constraints.
            if(!oldLayout())for(var bp:localResidential){
                if(!Arrays.asList(bp.contexts).contains(context())||!bp.approved()||
                    bp.beds==0||bp.w>19||bp.d>24||AlpineSiting.author(bp.id)||
                    used.getOrDefault(bp.id,0)>=2)continue;
                int role=offerRole(bp,wanted.role,true,n);
                if(role<0||!commissionSite(bp,role,n,used)||role==FISHERY&&!dock)continue;
                int near=neighbourShapes.getOrDefault(signature(bp),0);
                if(near>0)continue;
                int score=10+Math.abs(bp.w-target)*2+Math.abs(bp.d-12)/2+
                   62*used.getOrDefault(bp.id,0)+18*totalShapes.getOrDefault(signature(bp),0);
                if(historical!=null)score+=historical.useBias(ward,role);
                if(bp.id.equals(wanted.blueprint))score-=10;
                offers.add(new Offer(bp,role,score,mix(placement^bp.id.hashCode())));
            }
            offers.sort(Comparator.comparingInt(Offer::score).thenComparingLong(Offer::tie));
            var attempted=new HashSet<Long>();
            for(var o:offers){
                var bp=o.bp;
                // Party-wall clearance differs from detached clearance;
                // irregular authored masks do NOT share the rectangular test.
                long fit=bp.approved()?mix(bp.id.hashCode()):((long)bp.w<<32)^((long)bp.d<<1)^(bp.id.startsWith("v22_row_")?1:0);
                if(!attempted.add(fit))continue;
                var actual=new Lot(o.role,bp.w,bp.d,bp.w+5,true,bp.id);
                if(placeLot(n,horizontal,side,width,actual,secondary))return true;
                if(bp.w>=7 && central && width>0 && !pairing){
                    for(int shift:new int[]{-2,2}){
                        int u=n.u+(horizontal?shift:0),v=n.v+(horizontal?0:shift);
                        Cell link=roadAt(u,v);
                        if(link!=null && link.style<3 && Math.abs(link.y-n.y)<=1 &&
                           placeLot(new Node(u,v,link.y),horizontal,side,width,actual,secondary))return true;
                    }
                }
            }
            return false;
        }
        boolean ceremonialStreetHouse(Node n,boolean horizontal,int side,int width,Lot wanted,boolean secondary){
            int dist=distance(n);
            boolean dock=shoreSide!=0 && nearWater(n);
            boolean central=dist<=coreRadius();
            boolean market=central && (width>=2||dist<=radius+12);
            indexStreetDesigns();
            var offers=new ArrayList<Offer>();var used=reviewedUsage();
            long placement=mix(regionalIdentity^key(n.u,n.v)^side);
            boolean row=terrace(n);
            int target=row?7:market?9:dist>=65?7:secondary?7:9;
            int wx=X(n.u,n.v),wz=Z(n.u,n.v);
            int[] counts=new int[EDGE_COTTAGE+1];
            for(var b:buildings)if(b.role>=0&&b.role<counts.length)counts[b.role]++;
            for(int j=0;j<streetSeries.length;j++){
                var bp=row&&rowSeries[j]!=null?rowSeries[j]:streetSeries[j];
                int trade=bp.roles[0];
                if(trade==FISHERY&&!dock)continue;
                if(trade==EDGE_COTTAGE && market)continue;
                int role=trade;
                if(trade!=TOWNHOUSE&&trade!=EDGE_COTTAGE&&counts[trade]>=roleLimit(trade))role=TOWNHOUSE;
                int copies=used.getOrDefault(bp.id,0);
                if(copies>=(metropolitan&&row?10:5))continue;
                int score=copies*13+Math.abs(bp.w-target)*3;
                if(bp.w==5)score+=row?(metropolitan?-5:7):central?28:12;
                if(row&&rowSeries[j]==null)score+=34;
                if(trade==wanted.role)score-=12;
                if(dock&&trade==FISHERY)score-=19;
                if(market)score+=(trade==MERCHANT||trade==INN||trade==BAKERY||trade==WEAVER)?-11:7;
                if(!central)score+=trade==EDGE_COTTAGE?-10:bp.height>15?10:0;
                if(secondary&&(trade==CARPENTER||trade==SMITHY||trade==POTTERY))score-=6;
                // The family defines construction. Civic colours and a preferred
                // roof profile distinguish two towns in the same climate.
                if(Math.floorMod(j+regionalIdentity,3)==0)score-=6;
                if(Math.floorMod(j+j/3+(regionalIdentity>>>8),3)==0)score-=5;
                if(copies>0)for(var b:buildings)if(bp.id.equals(b.blueprint)&&Math.max(Math.abs(b.x-wx),Math.abs(b.z-wz))<30)score+=52;
                offers.add(new Offer(bp,role,score,mix(placement^j)));
            }
            offers.sort(Comparator.comparingInt(Offer::score).thenComparingLong(Offer::tie));
            long attempted=0;
            for(var o:offers){
                var bp=o.bp;
                // Equal footprints share the same collision, grade and threshold tests.
                long bit=1L<<((bp.w-5)*6+bp.d-8);
                if((attempted&bit)!=0)continue;
                attempted|=bit;
                var actual=new Lot(o.role,bp.w,bp.d,bp.w+5,true,bp.id);
                if(placeLot(n,horizontal,side,width,actual,secondary))return true;
                if(bp.w>=7 && central && width>0 && !pairing){
                    for(int shift:new int[]{-2,2}){
                        int u=n.u+(horizontal?shift:0),v=n.v+(horizontal?0:shift);
                        Cell link=roadAt(u,v);
                        if(link!=null && link.style<3 && Math.abs(link.y-n.y)<=1 &&
                           placeLot(new Node(u,v,link.y),horizontal,side,width,actual,secondary))return true;
                    }
                }
            }
            return false;
        }
        boolean plot(Node n,boolean horizontal,int side,int roadWidth,Lot lot,boolean secondary){
            if(lot==null)return false;
            var raw=BlueprintCatalog.byId(lot.blueprint);
            if(raw!=null&&!raw.generates())return false;
            boolean house=lot.resident||residential(lot.role);
            var pool=house?localResidential:localPublic;
            // Do not turn the explicitly commissioned capital-scale cathedral
            // into a small chapel just because both buildings have a church role.
            if(!house && raw!=null && (raw.id.startsWith("v07_10_grand_cathedral")||raw.id.startsWith("v07_10_grand_hall")))return placeLot(n,horizontal,side,roadWidth,lot,secondary);
            if(tier==3 && lot.role==CASTLE)return placeLot(n,horizontal,side,roadWidth,lot,secondary);
            if(tier==3 && house) return streetHouse(n,horizontal,side,roadWidth,lot,secondary);
            if(pool.isEmpty())return placeLot(n,horizontal,side,roadWidth,lot,secondary);
            var offers=new ArrayList<Offer>();var used=reviewedUsage();
            long local=mix(seed^key(n.u,n.v)^side^lot.role);
            for(var bp:pool){
                // This was approved as one working waterfront, not a row of inland houses.
                int role=offerRole(bp,lot.role,house,n);if(role<0)continue;
                if(!commissionSite(bp,AlpineSiting.author(bp.id)?role:lot.role,n,used))continue;
                // Don't repurpose the first indispensable bank-side fishing
                // works as inland housing when no approved fishery is regionally available.
                if(lot.role==FISHERY&&kind==SettlementKind.FISHING&&countRole(FISHERY)==0&&role!=FISHERY)continue;
                int repeat=used.getOrDefault(bp.id,0);
                if(house && !curatedDistrict && !AlpineSiting.author(bp.id) && repeat>=(tier>=2?4:2))continue;
                // Two unrelated cottages can't turn a market into forty copies of a
                // well-liked weaver. A declined lot can be retried elsewhere on the street.
                if(house && curatedDistrict && !AlpineSiting.author(bp.id) && repeat>=2 && repeat*2>=homes+2)continue;
                if(tier<=1 && bp.id.equals("v07_16_weavers_jettied_close") && repeat>=1)continue;
                // An "edge" permission means the edge, not the inner marketplace.
                if(tier>=2 && isInner(n) && !Arrays.asList(bp.contexts).contains(context()))continue;
                int score=repeat*13+(role==lot.role?0:8)
                    +Math.abs(bp.w-lot.w)+Math.abs(bp.d-lot.d)/2;
                if(!oldLayout())score+=history().useBias(history().wardAt(n.u,n.v),role)/2;
                if(AlpineSiting.author(bp.id))score-=75;
                if(raw==bp && repeat<2)score-=3;
                // No adjacent clones when other footprints work. Physical fit
                // and door grade are still tested individually on the actual site.
                for(var b:buildings)if(bp.id.equals(b.blueprint)&&Math.max(Math.abs(b.x-X(n.u,n.v)),Math.abs(b.z-Z(n.u,n.v)))<25){score+=12;break;}
                offers.add(new Offer(bp,role,score,mix(local^bp.id.hashCode())));
            }
            offers.sort(Comparator.comparingInt(Offer::score).thenComparingLong(Offer::tie));
            for(var o:offers){
                var bp=o.bp;var actual=new Lot(o.role,bp.w,bp.d,bp.w+5,house&&bp.beds>0,bp.id);
                if(placeLot(n,horizontal,side,roadWidth,actual,secondary))return true;
                // Test a few neighbouring road *cells* before replacing a whole
                // broad house with the narrowest doorway in the pool. Re-use the
                // exact terrain, floodplain, collision and porch tests for each one.
                if(used.getOrDefault(bp.id,0)<=2 || bp.w>=13){
                    int flip=(int)((local>>>3)&1)==0?1:-1;
                    for(int delta:new int[]{flip,-flip,flip*2,-flip*2,flip*4,-flip*4}){
                        int nu=n.u+(horizontal?delta:0),nv=n.v+(horizontal?0:delta);var lane=roadAt(nu,nv);
                        if(lane!=null && lane.style<TerrainWorks.BRIDGE && Math.abs(lane.y-n.y)<=1 && 
                           placeLot(new Node(nu,nv,lane.y),horizontal,side,roadWidth,actual,secondary))return true;
                    }
                }
            }
            // Reserve every residential frontage for judged models in supported
            // contexts. Don't silently revert to an old city when a new roof is too wide.
            if(house && curatedDistrict && !(lot.role==FISHERY && kind==SettlementKind.FISHING && countRole(FISHERY)==0 && offers.isEmpty()))return false;
            return raw!=null&&raw.approved()?false:placeLot(n,horizontal,side,roadWidth,lot,secondary);
        }
        boolean plotAt(Node n,boolean horizontal,int side,int roadWidth,Lot lot,boolean secondary,int extension) {
            Cell junction=roadAt(n.u,n.v);
            if(junction==null||junction.style>=TerrainWorks.BRIDGE)return false;
            BlueprintCatalog.Blueprint bp=BlueprintCatalog.byId(lot.blueprint);
            boolean author=AlpineSiting.author(lot.blueprint);
            if(author&&(bp==null||!alpineCommission(bp,lot.role,n,reviewedUsage())))return false;
            boolean canTight=bp!=null&&!author&&(isInner(n)||pairing)&&tier>=2&&(bp.w<=11||!conservative&&city()&&bp.w<=27);
            boolean tight=canTight&&extension==0;
            int dist=distance(n);
            int setback=!quarterPacking && !conservative && city() && (metropolitan?zone(n)>99:dist>=74)?Math.floorMod(mix(seed^key(n.u/12,n.v/12)),3):0;
            boolean terraceLot=partyShell(lot.blueprint);
            // On a growing street, a short run of two or three holdings shares
            // an inherited frontage. The next group can have an inn yard,
            // drying yard or a little front garden. Canal rows and the
            // ceremonial core intentionally keep their continuous street wall.
            if(quarterPacking&&!densePacking&&city()&&!metropolitan&&!fortified()&&dist>=34&&shoreSide==0&&!author){
                var ward=history().wardAt(n.u,n.v);
                if(ward!=SettlementHistory.Ward.EXCHANGE){
                    int along=horizontal?n.u:n.v,cross=horizontal?n.v:n.u;
                    int strip=Math.floorDiv(along+Math.floorMod(regionalIdentity,11),19+Math.floorMod(regionalIdentity,9));
                    long group=mix(regionalIdentity^key(strip,Math.floorDiv(cross,12))^(side*307L));
                    if((group&3)!=0) setback=Math.max(setback,ward==SettlementHistory.Ward.CROFT?2+(int)((group>>>8)&1):1+(int)((group>>>6)&1));
                }
            }
            int gap=roadWidth+(closeThresholds&&MerchantFrontages.owns(lot.blueprint)?1:terraceLot?2:canTight?3:4)+extension+setback;
            if(terraceLot)tight=true;
            int rot=(axis+(horizontal?(side>0?0:2):(side>0?3:1)))&3;
            int offsetU=horizontal?0:side,offsetV=horizontal?side:0;
            int fx=X(n.u+offsetU*gap,n.v+offsetV*gap),fz=Z(n.u+offsetU*gap,n.v+offsetV*gap);
            boolean rural=dispersedSeat&&lot.resident&&history().wardAt(n.u+offsetU*(gap+lot.d/2),n.v+offsetV*(gap+lot.d/2))==SettlementHistory.Ward.CROFT;
            // Detached crofts are favoured by terrace() and the genuine
            // crop reservation. Don't forbid an existing hamlet row where
            // there is enough dry frontage outside the fields.
            int xa=Integer.MAX_VALUE,za=Integer.MAX_VALUE,xb=Integer.MIN_VALUE,zb=Integer.MIN_VALUE,half0=lot.w/2+2;
            for(int u:new int[]{-half0,half0})for(int v:new int[]{-3,lot.d+1}){
                int xx=fx+rx(u,v,rot),zz=fz+rz(u,v,rot);if(!within(xx,zz) || onRampart(xx,zz))return false;
                xa=Math.min(xa,xx);xb=Math.max(xb,xx);za=Math.min(za,zz);zb=Math.max(zb,zz);
            }
            for(var other:buildings){
                var ob=other.getBoundingBox();
                if(adjoining(lot.blueprint,fx,fz,rot,lot.w,other))continue;
                if(ob.intersects(xa,za,xb,zb))return false;
                if(rural&&other.resident&&!terraceLot&&ob.intersects(xa-1,za-1,xb+1,zb+1))return false;
                if(bp!=null && bp.approved() && bp.id.equals(other.blueprint) && Math.hypot(fx-other.x,fz-other.z)<(author?(tier<=1?25:22):(tier<=1?32:17)))return false;
                // The authored site retains its garden/view corridor, even
                // on a neighbouring bend where generic plots can sit tightly.
                if((author||AlpineSiting.author(other.blueprint))&&ob.intersects(xa-2,za-2,xb+2,zb+2))return false;
                // Enforce actual separation at the fringe even during infill.
                // A failed sparse lot must not be retried at every other node.
                if(!growingPlain && !quarterPacking && !pairing && !conservative && city() && (metropolitan?zone(n)>106:dist>(bigCity()?87:68)) && (lot.resident || lot.role==BARN || lot.role==STABLE)) {
                    int space=Math.min(6,2+(dist-68)/7);
                    if(ob.intersects(xa-space,za-space,xb+space,zb+space))return false;
                }
            }
            if(!fields.isEmpty())for(int wx=xa;wx<=xb;wx++)for(int wz=za;wz<=zb;wz++)
                if(fields.containsKey(key(wx,wz)))return false;
            int roadMargin=quarterPacking&&terraceLot?0:2;
            for(int v=0;v<=lot.d+1;v++)for(int u=-lot.w/2-roadMargin;u<=lot.w/2+roadMargin;u++)if((!densePacking||bp==null||bp.floor(u,v)||bp.lowOccupancy.contains(BlueprintCatalog.key(u,v)))&&roads.containsKey(key(fx+rx(u,v,rot),fz+rz(u,v,rot))))return false;
            GradePad base=gradePad(fx,fz,rot,lot.w,lot.d,2,junction.y,1+extension,bp);
            if(base==null)return false;
            base=gradePad(fx,fz,rot,lot.w,lot.d,1,junction.y,1+extension,bp);
            if(base==null || author&&!authorGrade(bp,fx,fz,rot,base.y)||burgage38&&gap==1&&base.y!=junction.y)return false;
            if(densePacking&&base.skirt!=null){int[] old=base.skirt,keep=new int[old.length];int count=0;
                for(int j=0;j<old.length;j+=4){int wx=fx+rx(old[j],old[j+1],rot),wz=fz+rz(old[j],old[j+1],rot);
                    // A wall/door/field, another foundation or a public street is never cut by
                    // a new rear apron. An optional spare shoulder may simply remain natural.
                    if(denseLand.groundBlocked(wx,wz)||fields.containsKey(key(wx,wz))||roads.containsKey(key(wx,wz)))continue;
                    System.arraycopy(old,j,keep,count,4);count+=4;}if(count!=old.length)base=new GradePad(base.y,base.min,base.max,Arrays.copyOf(keep,count));}
            long pseed=mix(seed^key(fx,fz)^lot.role);
            var piece=bp==null?SettlementPiece.gradedBuilding(lot.role,palette,fx,base.y,fz,lot.w,lot.d,rot,pseed,lot.resident,base.skirt):SettlementPiece.blueprintBuilding(lot.role,palette,fx,base.y,fz,lot.w,lot.d,rot,pseed,lot.resident,base.skirt,bp.id);
            if(collides(piece))return false;
            if(bp!=null)for(var foot:bp.floor_mask){
                int u=foot[0],v=foot[1];
                if(v>=0&&Math.abs(u)<=half0)continue; // already proved there is no street inside the ground parcel
                var street=roads.get(key(fx+rx(u,v,rot),fz+rz(u,v,rot)));
                if(street!=null&&base.y!=street.y)return false;
            }
            // Even detached porches can overhang the public lane. Reserve headroom
            // for two walking blocks before we commit a lot, including small villages.
            if(bp!=null)for(var e:bp.columns.entrySet()){
                int u=(int)(e.getKey()>>32),v=(int)(long)e.getKey();
                if(v>=0&&!densePacking)continue;
                Cell under=roads.get(key(fx+rx(u,v,rot),fz+rz(u,v,rot)));
                if(under==null)continue;
                if(bp.lowOccupancy.contains(e.getKey()))return false;
                // A hanging lamp three blocks above the chapel foundation
                // can still be at head height over a rising approach.
                if((tight||metropolitan||lot.role==CHAPEL||bp.id.startsWith("v22_"))&&base.y+e.getValue()[0]-under.y<3)return false;
            }
            // Do not put foundations over an existing street or alley; eaves
            // and the apron may occupy its frontage, never the main building.
            int half=lot.w/2;
            for(int v=0;v<=lot.d+1;v++)for(int u=-half-roadMargin;u<=half+roadMargin;u++)
                if((!densePacking||bp==null||bp.floor(u,v)||bp.lowOccupancy.contains(BlueprintCatalog.key(u,v)))&&roads.containsKey(key(fx+rx(u,v,rot),fz+rz(u,v,rot))))return false;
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
                    if(fields.containsKey(key(X(ru,rv),Z(ru,rv)))||g.wet()||Math.abs(g.ground-by)>3||bankTop(X(ru,rv),Z(ru,rv))>by||old!=null&&(Math.abs(old.y-by)>1||(i>=gap-3&&old.y!=base.y)))return false;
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
                    if(densePacking){if(denseLand.groundBlocked(wx,wz))return false;}else for(SettlementPiece b:buildings)if(quarterPacking?protectedCell(b,wx,wz):b.getBoundingBox().isInside(new net.minecraft.core.BlockPos(wx,by,wz)))return false;
                    path.add(new Cell(wx,by,wz,tier>=2?1:0));
                }
                prev=by;
            }
            if(Math.abs(base.y-prev)>1 || !bearing(fx,fz,rot,lot.w,lot.d,bp))return false;
            for(var c:path)roads.putIfAbsent(key(c.x,c.z),c);
            buildings.add(piece);
            if(lot.resident){homes++;homeCapacity+=bp==null?1:Math.max(1,bp.beds);if(isInner(n))innerHomes++;if(secondary)secondaryHomes++;}
            if(lot.role==HALL||lot.role==GUILDHALL||lot.role==MARKET||lot.role==CHAPEL||lot.role==COURT||lot.role==PARLIAMENT)civic++;
            return true;
        }
        Map<String,Integer> architectureUsage(){
            var used=new HashMap<String,Integer>();
            for(var b:buildings){var bp=BlueprintCatalog.byId(b.blueprint);if(bp!=null)used.merge(bp.archetype(),1,Integer::sum);}
            return used;
        }
        Lot lot(int role,int w,int d,int spacing,boolean resident){return lot(role,w,d,spacing,resident,mix(seed^role^((long)w<<32)^d));}
        Lot lot(int role,int w,int d,int spacing,boolean resident,long variant){
            var usage=architectureUsage();
            var bp=legacyArchitecture?BlueprintCatalog.selectLegacy(role,palette,w,d,variant,context()):exactPrior()?BlueprintCatalog.selectV09(role,palette,w,d,variant,context(),resident,usage):BlueprintCatalog.select(role,palette,w,d,variant,context(),resident,usage);
            if(!legacyArchitecture&&bp==null&&resident&&role!=EDGE_COTTAGE&&role!=TOWNHOUSE){
                bp=exactPrior()?BlueprintCatalog.selectV09(role,palette,w,d,variant,context(),false,usage):BlueprintCatalog.select(role,palette,w,d,variant,context(),false,usage);
            }
            if(bp==null)return new Lot(role,w,d,spacing,resident,"");
            int step=bp.w+5+Math.max(0,spacing-w-5);
            return new Lot(role,bp.w,bp.d,step,resident&&bp.beds>0,bp.id);
        }
        Lot compactLot(int role,int w,int d,int spacing,boolean resident,long variant){
            var bp=legacyArchitecture?BlueprintCatalog.compactLegacy(role,palette,w,d,resident,variant,context()):exactPrior()?BlueprintCatalog.compactV09(role,palette,w,d,resident,variant,context(),architectureUsage()):BlueprintCatalog.compact(role,palette,w,d,resident,variant,context(),architectureUsage());
            if(bp==null)return new Lot(role,w,d,spacing,resident,"");
            return new Lot(role,bp.w,bp.d,bp.w+5,resident&&bp.beds>0,bp.id);
        }
        boolean nearWater(Node n){
            for(int d:new int[]{8,16,24})for(int sign:new int[]{-1,1})
                if(Math.abs(n.u+d*sign)<=OUTER+12&&local(n.u+d*sign,n.v).wet()||
                   Math.abs(n.v+d*sign)<=OUTER+12&&local(n.u,n.v+d*sign).wet())return true;
            return false;
        }
        int countRole(int role){return (int)buildings.stream().filter(b->b.role==role).count();}
        int roleLimit(int role){
            // A wool district may support a handful of real weavers; this is
            // not permission to tag arbitrary sleeping houses as workstations.
            int bonus=!oldLayout()&&(!metropolitan||dispersedSeat)&&tier>0&&role==history().studioRole()?tier:0;
            return bonus+switch(role){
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
        Lot choose(Node n, int district, int side, int serial){
            if(!oldLayout())district=history().district(n.u,n.v,district);
            int dist=distance(n);long h=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^(side*0x9E3779B97F4A7C15L));
            boolean central=tier>=2&&isInner(n);
            int which=Math.floorMod((int)h+serial,8);
            int extra=(int)((h>>>19)&1)*2;
            boolean dockside=shoreSide!=0&&nearWater(n);
            if (!legacyArchitecture && dockside && countRole(FISHERY)<(city()?5:3) && (serial&1)==0) {
                var fish=!exactPrior()&&(city()||tier==1)?named("v07_10_port_rorbu",FISHERY,h):null;
                if(fish==null)fish=named("place_fishing_coop",FISHERY,h);
                if(fish!=null && countRole(FISHERY)==0)return fish;
                return lot(FISHERY,9,11+extra,15,true,h);
            }
            if(city()&&!conservative){var working=wardHouse(n,district,side,h);if(working!=null)return working;}
            if (!legacyArchitecture && (central || city() && dist<=coreRadius()+17) &&
                    Math.floorMod(h>>>11,100)<(business()?68:fortified()?32:46)) {
                int style=Math.floorMod(h>>>22,7);
                // New 0.10 originals compete by use and regional fit with the
                // existing author houses; do not make every frontage a Dutch row.
                if(city()&&!exactPrior()&&Math.floorMod(h>>>35,100)<55){
                    int role=style==2?WEAVER:style==3?MERCHANT:style==1?APOTHECARY:TOWNHOUSE;
                    var lot=lot(role,style==3?11:9,14,14,true,h);
                    if(lot.blueprint.startsWith("v07_10_house_") && countRole(role)<roleLimit(role))return lot;
                }
                String name=switch(style) {
                    case 0,1 -> "nl_bell_gable";
                    case 2 -> "nl_weavers_house";
                    case 3 -> "nl_spice_exchange";
                    case 4 -> "nl_keizersgracht_row";
                    default -> "nl_canal_pair";
                };
                int r=style==2?WEAVER:style==3?MERCHANT:TOWNHOUSE;
                var dutch=named(name,r,h);
                if(dutch!=null && countRole(r)<roleLimit(r))return dutch;
            }
            if(dockside&&!central&&((serial&3)==0)&&countRole(FISHERY)<roleLimit(FISHERY))return lot(FISHERY,9,11+extra,15,true,h);
            if(dockside&&district!=TRADE&&(serial&3)==1&&countRole(WAREHOUSE)<roleLimit(WAREHOUSE)){
                var wharf=city()&&!exactPrior()?named("v07_10_port_brygge",WAREHOUSE,h):null;
                return wharf==null?lot(WAREHOUSE,11,14+extra,17,false,h):wharf;
            }
            if(central){
                int[] trade={TOWNHOUSE,MERCHANT,BAKERY,TOWNHOUSE,INN,TOWNHOUSE,WEAVER,APOTHECARY};
                int[] craft={SMITHY,TOWNHOUSE,CARPENTER,BAKERY,POTTERY,TOWNHOUSE,WEAVER,TOWNHOUSE};
                int role=selectRole(district==CRAFT?craft:trade,which);
                int w=role==INN||role==MERCHANT?13:11;
                return lot(role,w,14+extra,w+5,true,h);
            }
            if(tier<=2&&!oldLayout()&&countRole(history().studioRole())<roleLimit(history().studioRole())){
                var history=history();var here=history.wardAt(n.u,n.v);
                if(here==SettlementHistory.Ward.YARD&&history.workyard().distance(n.u,n.v)<23&&
                   (history.studioRole()!=FISHERY||dockside)&&(serial&1)==0){
                    int use=history.studioRole();return lot(use,9,11+extra,14,residential(use),h);
                }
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
                    if(!inner&&dist>(bigCity()?81:coreRadius()+(conservative?7:5)) && (city()&&!conservative||!business())){
                        long density=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^side);
                        int q=Math.floorMod((int)density,100);
                        int keep=city()&&!conservative?Math.clamp(91-(dist-coreRadius())*2,26,85):Math.clamp(78-(dist-coreRadius())*2,24,75);
                        if(!oldLayout()){
                            var ward=history().wardAt(n.u,n.v);
                            keep=Math.clamp(keep+(ward==SettlementHistory.Ward.YARD||ward==SettlementHistory.Ward.EXCHANGE?18:ward==SettlementHistory.Ward.CROFT?-14:0),16,95);
                        }
                        if(q>=keep){i+=3;continue;}
                    }
                    // Don't stack fronts at multiple near-identical bend nodes.
                    if(lastAccepted!=null&&Math.abs(n.u-lastAccepted.u)+Math.abs(n.v-lastAccepted.v)<(city()&&terrace(n)?5:9)){i++;continue;}
                    Lot wanted=choose(n,lane.district,side,serial);boolean placed=false;
                    boolean secondary=lane.district!=TRADE;
                    // Exhaust the larger plot along several frontage positions
                    // before shortening its depth; avoid needless tiny houses.
                    List<Lot> options=new ArrayList<>();options.add(wanted);
                    long variant=mix(seed^key(X(n.u,n.v),Z(n.u,n.v))^side^serial);
                    // streetHouse already tries every size in the local series.
                    if(tier!=3 || !(wanted.resident||residential(wanted.role))){
                        var alternative=legacyArchitecture?BlueprintCatalog.smallerOriginalLegacy(wanted.role,palette,wanted.w,wanted.d,wanted.blueprint,variant,context()):exactPrior()?BlueprintCatalog.smallerV09(wanted.role,palette,wanted.w,wanted.d,wanted.blueprint,variant,context(),architectureUsage()):BlueprintCatalog.smallerOriginal(wanted.role,palette,wanted.w,wanted.d,wanted.blueprint,variant,context(),architectureUsage());
                        if(alternative!=null)options.add(new Lot(wanted.role,alternative.w,alternative.d,alternative.w+5,wanted.resident&&alternative.beds>0,alternative.id));
                        if(wanted.d>13)options.add(compactLot(wanted.role,wanted.w,13,wanted.step,wanted.resident,variant));
                        if(wanted.w>9||wanted.d>12)options.add(compactLot(wanted.role,9,12,14,wanted.resident,variant));
                        if(wanted.blueprint.startsWith("v07_")){
                            var old=BlueprintCatalog.compactLegacy(wanted.role,palette,wanted.w,wanted.d,wanted.resident,variant,context());
                            if(old!=null)options.add(new Lot(wanted.role,old.w,old.d,old.w+5,wanted.resident&&old.beds>0,old.id));
                        }
                        // A commercial district still needs occupied houses.
                        // Failed full-size storefronts may yield to a real compact
                        // dwelling, not leave every otherwise buildable lot empty.
                        if(tier>=2&&inner&&(conservative?innerHomes<(tier==3?8:4):city()||innerHomes<4||homes<11))options.add(compactLot(TOWNHOUSE,11,12,16,true,variant));
                        else if(!inner&&(!conservative&&city()&&dist<coreRadius()+17||homes<(tier==3?18:tier==2?10:4)))options.add(compactLot(EDGE_COTTAGE,9,12,14,true,variant));
                    }
                    tries: for(Lot candidate:options)for(int shift=0;shift<=4&&i+shift<path.size()-1;shift++){
                        Node q=path.get(i+shift);
                        if(isInner(q)!=inner)continue;
                        if(plot(q,horizontal,side,lane.width,candidate,secondary)){wanted=candidate;i+=shift;lastAccepted=q;placed=true;break tries;}
                    }
                    if(placed){serial++;failures=0;
                        int jitter=Math.floorMod((int)mix(variant^serial),inner?4:7);
                        if(city() && buildings.getLast().blueprint.startsWith("v22_row_")){
                            i+=buildings.getLast().w/2+3;continue;
                        }
                        if(city() && inner && buildings.getLast().blueprint.startsWith("v22_")){
                            i+=buildings.getLast().w+5;continue;
                        }
                        if(city() && (inner||conservative&&business()||!conservative&&dist<69)) {
                            i+=Math.max(9,conservative?wanted.w+3+(business()?0:jitter):wanted.w+4+(dist>36?jitter:0));
                            continue;
                        }
                        i+=Math.max(9,wanted.step+(inner?jitter-1:4+jitter+Math.max(0,(dist-coreRadius())/(city()&&!conservative?5:7))));
                    }
                    else {failures++;i+=city()&&!conservative?3:4;if(failures>5&&lastAccepted!=null&&(conservative||!city()))break;}
                }
            }
        }
        // Exhaust a handful of *actual* remaining work/residence frontages
        // within walking distance of the square before releasing mid-ring
        // parcels. Sorting by the projected building centre (not merely the
        // door distance) makes this meaningful on a curved/offset street.
        void squareNeighbours(int limit){
            record F(Node n,Lane l,int s,double r,long salt){}
            var options=new ArrayList<F>();
            for(Lane l:lanes)for(int i=2;i<l.nodes.size()-2;i+=2){
                Node n=l.nodes.get(i);
                for(int side:new int[]{1,-1}){
                    int u=n.u+(l.horizontal?0:side*10),v=n.v+(l.horizontal?side*10:0);
                    double r=radial(u,v);if(r<12||r>36)continue;
                    options.add(new F(n,l,side,r,mix(seed^key(u,v))));
                }
            }
            options.sort(Comparator.comparingDouble(F::r).thenComparingLong(F::salt));
            int placed=0;
            for(var f:options){
                int u=f.n.u+(f.l.horizontal?0:f.s*10),v=f.n.v+(f.l.horizontal?f.s*10:0);
                if(reserved(X(u,v),Z(u,v)))continue;
                var kit=wardHouse(f.n,f.l.district,f.s,f.salt);
                if(kit!=null&&plot(f.n,f.l.horizontal,f.s,f.l.width,kit,true)){if(++placed==limit)return;continue;}
                var narrow=named("v07_16_weavers_jettied_close",TOWNHOUSE,f.salt);
                if(narrow==null||architectureUsage().getOrDefault("v07_16_weavers_jettied_close",0)>=3)
                    narrow=compactLot(TOWNHOUSE,9,12,13,true,f.salt);
                if(!narrow.blueprint.isEmpty()&&plot(f.n,f.l.horizontal,f.s,f.l.width,narrow,true)&&++placed==limit)return;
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
            int initial=buildings.size(),attempt=0,target=inner?cap:Math.min(cap,initial+(tier==3?conservative?5:4:tier==2?4:3));
            for(var f:fronts){
                if(buildings.size()>=target||++attempt>360)break;
                if(!inner&&!bigCity()&&distance(f.node)>coreRadius()+17&&Math.floorMod(f.tie,3)!=0)continue;
                boolean core=tier>=2&&inner;
                int role=core?TOWNHOUSE:EDGE_COTTAGE;
                if(tier==3){streetHouse(f.node,f.lane.horizontal,f.side,f.lane.width,new Lot(role,7,8,12,true,""),f.lane.district!=TRADE);continue;}
                if(core&&countRole(MERCHANT)<roleLimit(MERCHANT)&&Math.floorMod(f.tie,6)==0)role=MERCHANT;
                if(core && !legacyArchitecture && Math.floorMod(f.tie,3)!=0) {
                    if(conservative){var small=named("nl_bell_gable",TOWNHOUSE,f.tie);
                        if(small!=null&&plot(f.node,f.lane.horizontal,f.side,f.lane.width,small,true))continue;
                    }else{var small=compactLot(role,11,15,14,true,f.tie);
                        if(small.blueprint.startsWith("v07_10_house_") && plot(f.node,f.lane.horizontal,f.side,f.lane.width,small,true))continue;}

                }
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
            int grown=0,tried=0,target=Math.min(cap,new int[]{7,16,30,conservative?46:76}[tier]);
            for(var g:options){
                if(buildings.size()>=target||grown>=(tier==3?conservative?6:10:tier==2?3:2)||++tried>(city()&&!conservative?96:65))break;
                int du=g.lane.horizontal?0:g.side,dv=g.lane.horizontal?g.side:0;
                var roadBackup=new Long2ObjectLinkedOpenHashMap<>(roads);int laneBefore=lanes.size(),buildingBefore=buildings.size();
                int h0=homes,c0=homeCapacity,i0=innerHomes,s0=secondaryHomes,civic0=civic;
                int length=(tier==1?14:city()&&!conservative?26:22)+Math.floorMod((int)g.tie,11);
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
        int signedCurve(long id,int magnitude){return (mix(seed^id^layoutSalt)&1)==0?magnitude:-magnitude;}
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
            var backup=new Long2ObjectLinkedOpenHashMap<>(roads);int before=lanes.size();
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
        // Stitch a real street mouth to an uncovered activity centre. A narrow
        // alley from an existing lane joins a workyard or later market; stop at
        // occupied or unsafe ground. Nothing creates a free-floating patch.
        void historicalMouth(SettlementHistory.Anchor focus,int district,int span) {
            Node foot=null;Lane from=null;int best=Integer.MAX_VALUE;
            for(Lane lane:lanes)for(int j=2;j<lane.nodes.size()-2;j+=2){
                Node n=lane.nodes.get(j);int du=focus.u()-n.u,dv=focus.v()-n.v;
                if(Math.abs(du)+Math.abs(dv)<8)return; // existing street already serves it
                int normal=lane.horizontal?Math.abs(dv):Math.abs(du),along=lane.horizontal?Math.abs(du):Math.abs(dv);
                if(normal<8||normal>span+6||along>normal/2||distance(n)<radius+2)continue;
                int cost=normal+2*along;
                if(cost<best){best=cost;foot=n;from=lane;}
            }
            if(foot==null)return;
            int dx=from.horizontal?0:Integer.signum(focus.u()-foot.u);
            int dz=from.horizontal?Integer.signum(focus.v()-foot.v):0;
            int length=Math.min(span,Math.max(Math.abs(focus.u()-foot.u),Math.abs(focus.v()-foot.v))+4);
            var prior=new Long2ObjectLinkedOpenHashMap<>(roads);int count=lanes.size();
            int bend=Math.clamp((focus.u()-foot.u)*dz-(focus.v()-foot.v)*dx,-3,3);
            var alley=trace(foot.u,foot.v,dx,dz,length,1,Math.abs(bend),district,bend);
            if(alley.size()<8||roads.size()-prior.size()<12){
                roads.clear();roads.putAll(prior);while(lanes.size()>count)lanes.removeLast();
            }
        }
        // A three-wide passage opens on one side at the public weighhouse
        // or cart bay, then narrows again at the next doorway. This is a local
        // six-block pocket, not a square plaza stamped into the hillside.
        void marketApron(SettlementHistory.Anchor focus){
            Node best=null;Lane from=null;int idx=0,cost=Integer.MAX_VALUE;
            for(var lane:lanes)if(lane.width==1)for(int j=4;j<lane.nodes.size()-4;j+=2){
                Node n=lane.nodes.get(j);int score=focus.distance(n.u,n.v);
                if(distance(n)<radius+7||Math.abs(n.y-lane.nodes.get(j-3).y)>1||
                   Math.abs(n.y-lane.nodes.get(j+3).y)>1||score>=cost)continue;
                best=n;from=lane;idx=j;cost=score;
            }
            if(best==null||cost>32)return;
            int sign=from.horizontal?Integer.signum(focus.v()-best.v):Integer.signum(focus.u()-best.u);
            if(sign==0)sign=(regionalIdentity&1)==0?1:-1;
            var prior=new Long2ObjectLinkedOpenHashMap<>(roads);
            for(int j=-3;j<=3;j++){
                Node n=from.nodes.get(idx+j);
                int extra=3-Math.abs(j)*2/3;
                for(int w=2;w<2+extra;w++){
                    int u=n.u+(from.horizontal?0:w*sign),v=n.v+(from.horizontal?w*sign:0);
                    var g=local(u,v);
                    if(g.wet()||Math.abs(g.ground-n.y)>1||!roadCell(u,v,n.y,1,1)){
                        roads.clear();roads.putAll(prior);return;
                    }
                }
            }
        }
        // A cart court belongs to an actual mill, inn or craftsman's front,
        // not every Nth block of road. It flares on the trading side only
        // and never steals an occupied building/garden, waterway or gate.
        void tradeYards(){
            if(tier<1||lanes.isEmpty())return;
            int cap=tier==3?4:tier==2?2:1,added=0;
            record Bay(Lane lane,int at,int side,int role,SettlementPiece owner,int merit,long tie){}
            var bids=new ArrayList<Bay>();
            for(var owner:buildings){
                int role=owner.role;
                if(role!=MILL&&role!=GRANARY&&role!=INN&&role!=MARKET&&role!=WEAVER&&role!=SMITHY&&role!=WAREHOUSE)continue;
                int doorX=owner.x+rx(0,-1,owner.r),doorZ=owner.z+rz(0,-1,owner.r);
                for(var lane:lanes){
                    if(lane.nodes.size()<10||lane.width>2)continue;
                    for(int j=4;j<lane.nodes.size()-4;j+=3){
                        Node node=lane.nodes.get(j);int px=X(node.u,node.v),pz=Z(node.u,node.v);
                        int dx=doorX-px,dz=doorZ-pz,range=Math.abs(dx)+Math.abs(dz);
                        if(range<3||range>17||Math.abs(node.y-owner.y)>2)continue;
                        int du=rx(dx,dz,-axis),dv=rz(dx,dz,-axis);
                        int norm=lane.horizontal?dv:du,along=lane.horizontal?du:dv;
                        if(norm==0||Math.abs(norm)>9||Math.abs(along)<2)continue;
                        // Shift towards the neighbouring frontage, not across the entrance itself.
                        int side=Integer.signum(norm),dist=distance(node);
                        if(dist<radius+3||dist>105)continue;
                        long tie=mix(regionalIdentity^key(px,pz)^key(owner.x,owner.z));
                        int merit=Math.abs(Math.abs(along)-6)+Math.abs(Math.abs(norm)-4)+2*Math.abs(node.y-owner.y);
                        bids.add(new Bay(lane,j,side,role,owner,merit,tie));
                    }
                }
            }
            bids.sort(Comparator.comparingInt(Bay::merit).thenComparingLong(Bay::tie));
            var used=Collections.newSetFromMap(new IdentityHashMap<SettlementPiece,Boolean>());
            var mouths=new ArrayList<Node>();int tried=0;
            for(var b:bids){
                if(added>=cap||tried>=48)break;
                if(used.contains(b.owner))continue;
                Lane lane=b.lane;Node mid=lane.nodes.get(b.at);
                if(mouths.stream().anyMatch(a->Math.abs(a.u-mid.u)+Math.abs(a.v-mid.v)<26))continue;
                tried++;var appended=new ArrayList<Long>();boolean joined=false;
                int shoulder=(b.role==MILL||b.role==WAREHOUSE||b.role==GRANARY)?4:3;
                for(int pos=-3;pos<=3;pos++){
                    Node n=lane.nodes.get(b.at+pos);
                    if(Math.abs(n.y-mid.y)>1)continue;
                    // The lens widens toward the loading door; at either end the original lane is uninterrupted.
                    int depth=Math.max(1,shoulder-(Math.abs(pos)+1)/2);
                    for(int d=1;d<=depth;d++){
                        int offset=(lane.width+d)*b.side;
                        int u=n.u+(lane.horizontal?0:offset),v=n.v+(lane.horizontal?offset:0);
                        int wx=X(u,v),wz=Z(u,v);long k=key(wx,wz);
                        var already=roads.get(k);
                        // Never overwrite an existing stair, bridge, paving or ramp.
                        if(already!=null){if(already.style<0||already.style>2||Math.abs(already.y-n.y)>1)break;continue;}
                        var ground=at(wx,wz);if(ground.wet()||Math.abs(ground.ground-n.y)>1||onRampart(wx,wz))break;
                        int backU=u-(lane.horizontal?0:b.side),backV=v-(lane.horizontal?b.side:0);
                        var prev=roadAt(backU,backV);if(prev==null||Math.abs(prev.y-n.y)>1)break;
                        if(!roadCell(u,v,n.y,(b.role==MILL||b.role==GRANARY)?0:1,1))break;
                        appended.add(k);joined=true;
                    }
                }
                if(!joined||appended.size()<7){for(long k:appended)roads.remove(k);continue;}
                used.add(b.owner);mouths.add(mid);added++;
            }
            if(Boolean.getBoolean("terra.plan.debug")&&added>0)System.err.printf("city trade yards: %d real loading/market fronts%n",added);
        }
        void historicalStreets(){
            if(oldLayout()||fortified()||tier==0)return;
            var h=history();
            if(h.stages()>=2)historicalMouth(h.workyard(),CRAFT,tier==1?14:23);
            if(h.stages()>=3){historicalMouth(h.exchange(),TRADE,tier==2?22:30);marketApron(h.exchange());}
            if(h.stages()>=5)historicalMouth(h.crofts(),EDGE,21);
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
        boolean placeLandmark(int role,int w,int d,int preferred,int minimum,int maximum){
            record Front(Node n,Lane lane){}
            var sites=new ArrayList<Front>();
            for(Lane lane:lanes)for(int i=1;i<lane.nodes.size()-1;i+=2){
                Node n=lane.nodes.get(i);if(distance(n)>=minimum&&distance(n)<=maximum)sites.add(new Front(n,lane));
            }
            sites.sort(Comparator.comparingInt(a->Math.abs(distance(a.n)-preferred)));
            for(var a:sites){for(int side:new int[]{1,-1})if(plot(a.n,a.lane.horizontal,side,a.lane.width,lot(role,w,d,w+5,false),false))return true;}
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
            var b=SettlementPiece.building(LIGHTHOUSE,palette,x0,p.y,z0,7,7,rot,mix(seed^key(x0,z0)),false);
            if(collides(b))return false;
            // A lighthouse is a coastal satellite; it must sit beside the
            // landing and not occupy a lane.
            for(int v=0;v<=7;v++)for(int u=-4;u<=4;u++)
                if(roads.containsKey(key(x0+rx(u,v,rot),z0+rz(u,v,rot))))return false;
            buildings.add(b);return true;
        }
        // The mouths are independent *actual* landings, including old authored wharves.
        // Joining their dry approaches before allocating frontage makes a waterfront district,
        // instead of three fingers of decking separated by uninhabited inland dead ends.
        Node harbourMouth(SettlementPiece dock){
            for(int inward:new int[]{5,6,4,7,8,3,9})for(int lateral:new int[]{0,-1,1}){
                int wx=dock.x+rx(lateral,-inward,dock.r),wz=dock.z+rz(lateral,-inward,dock.r);
                var c=roads.get(key(wx,wz));if(c==null||c.style<0||c.style>2||Math.abs(c.y-dock.y)>3)continue;
                int u=rx(wx-x,wz-z,-axis),v=rz(wx-x,wz-z,-axis);return new Node(u,v,c.y);
            }return null;
        }
        void harbourEsplanade(){
            if(!city()||shoreSide==0||fortified()||countRole(DOCK)<2)return;
            var landings=buildings.stream().filter(b->b.role==DOCK).toList();
            record Pair(SettlementPiece a,SettlementPiece b,int span){}
            var bay=new ArrayList<Pair>();
            for(int i=0;i<landings.size();i++)for(int j=i+1;j<landings.size();j++){
                var a=landings.get(i);var b=landings.get(j);if(a.r!=b.r||Math.abs(a.y-b.y)>1)continue;
                int span=rx(b.x-a.x,b.z-a.z,-a.r);if(Math.abs(span)<16||Math.abs(span)>96)continue;
                bay.add(span>0?new Pair(a,b,span):new Pair(b,a,-span));
            }
            bay.sort(Comparator.comparingInt(Pair::span));var connectedHeads=new int[landings.size()];for(int i=0;i<connectedHeads.length;i++)connectedHeads[i]=i;
            for(Pair p:bay){
                int ia=landings.indexOf(p.a),ib=landings.indexOf(p.b);if(connectedHeads[ia]==connectedHeads[ib])continue;
                Node a=harbourMouth(p.a),b=harbourMouth(p.b);if(a==null||b==null)continue;
                int rot=p.a.r,relative=(rot-axis)&3,du=rx(1,0,relative),dv=rz(1,0,relative),sea=p.a.y-1;
                int ax=X(a.u,a.v)-p.a.x,az=Z(a.u,a.v)-p.a.z,bx=X(b.u,b.v)-p.a.x,bz=Z(b.u,b.v)-p.a.z;
                var aa=new HarbourWalk.Point(rx(ax,az,-rot),rz(ax,az,-rot),a.y);var bb=new HarbourWalk.Point(rx(bx,bz,-rot),rz(bx,bz,-rot),b.y);
                var route=HarbourWalk.follow(aa,bb,(along,toward)->{
                    int wx=p.a.x+rx(along,toward,rot),wz=p.a.z+rz(along,toward,rot),u=rx(wx-x,wz-z,-axis),v=rz(wx-x,wz-z,-axis);
                    if(!referenceBounds(wx,wz))return null;
                    var g=at(wx,wz);var existing=roadAt(u,v);if(g.wet()||existing!=null&&(existing.style<0||existing.style>2))return null;
                    int y=existing==null?Math.max(g.ground,bankTop(wx,wz)):existing.y;if(Math.abs(y-sea)>4||Math.abs(y-g.ground)>1)return null;
                    int shore=0;for(int k=1;k<=12;k++){
                        int sx=wx+rx(0,k,rot),sz=wz+rz(0,k,rot);if(!referenceBounds(sx,sz))break;var q=at(sx,sz);
                        if(q.wet()){if(Math.abs(q.top-sea)<=1)shore=k;break;}
                    }
                    if(shore<2||!canSlice(u,v,du,dv,y,1))return null;
                    // Full surface/habitat checks include both edges, not just the centreline.
                    for(int e:new int[]{-1,1})if(Math.abs(local(u+dv*e,v-du*e).ground-y)>1)return null;
                    return new HarbourWalk.Cell(y,shore,existing!=null);
                });
                if(route.isEmpty())continue;int before=roads.size();var nodes=new ArrayList<Node>();
                for(var w:route){int wx=p.a.x+rx(w.x(),w.z(),rot),wz=p.a.z+rz(w.x(),w.z(),rot);int u=rx(wx-x,wz-z,-axis),v=rz(wx-x,wz-z,-axis);
                    slice(u,v,du,dv,w.y(),1,1);nodes.add(new Node(u,v,w.y()));}
                var lane=new Lane(List.copyOf(nodes),du!=0,1,TRADE);lanes.add(lane);
                int was=connectedHeads[ib],now=connectedHeads[ia];for(int h=0;h<connectedHeads.length;h++)if(connectedHeads[h]==was)connectedHeads[h]=now;
                // The door of the godown / fishmonger belongs on the shore street,
                // on the LAND side; never force a model over water or an existing plot.
                int inland=du!=0?-rz(0,1,relative):-rx(0,1,relative);
                for(int role:new int[]{WAREHOUSE,FISHERY}){
                    if(countRole(role)>0)continue;String id=role==WAREHOUSE?"v07_10_port_brygge":"place_fishing_coop";
                    var spec=named(id,role,mix(seed^key(p.a.x,p.b.z)^role));if(spec==null)continue;
                    for(double frac:new double[]{.5,.30,.70,.18,.82}){
                        Node n=nodes.get((int)((nodes.size()-1)*frac));if(plot(n,lane.horizontal,inland,1,spec,false))break;
                    }
                }
                if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("working quay between docks: centreline=%d paved=%d tilt=%d%n",nodes.size(),roads.size()-before,Math.abs(a.y-b.y));
            }
        }
        void shore(){shore(false);}
        void inheritedLanding(){
            if(!city()||fortified())return;
            if(countRole(DOCK)!=0){harbourEsplanade();return;}
            // Do not lay out a port where a town happened to be founded inland.
            // A district that subsequently reached a real bank may earn one small landing.
            shore(true);
        }
        void shore(boolean late) {
            if(exactPrior()&&!late){priorShore();return;}
            if(tier==0)return;
            var entries = new ArrayList<>(roads.values());
            // Prefer a waterfront route already associated with the settlement.
            entries.sort(Comparator.comparingInt(c->Math.abs(c.x-x)+Math.abs(c.z-z)));
            if(late){
                entries.removeIf(q->{if(q.style>2||Math.abs(q.x-x)+Math.abs(q.z-z)<35)return true;
                    for(int[] d:CARDINAL)for(int r:new int[]{4,8}){int wx=q.x+d[0]*r,wz=q.z+d[1]*r;
                        if(referenceBounds(wx,wz)&&at(wx,wz).wet())return false;}
                    return true;});
                if(entries.isEmpty())return;
            }
            int checked=0;
            int samples=shoreSide==0?40:135;
            for(int a=0;a<entries.size();a+=Math.max(1,entries.size()/samples)){
                Cell c=entries.get(a);if(++checked>samples+2)break;
                for(int rot=0;rot<4;rot++){
                    int gx=rx(0,1,rot),gz=rz(0,1,rot);
                    int distance=1,water=-1000;boolean safe=true;
                    for(;distance<=24;distance++){
                        if(!referenceBounds(c.x+gx*distance,c.z+gz*distance)){safe=false;break;}
                        Surface cur=at(c.x+gx*distance,c.z+gz*distance);
                        if(cur.wet()){water=cur.top;break;}
                        if(Math.abs(cur.ground-c.y)>7){safe=false;break;}
                    }
                    if(!safe||distance<2||distance>24||Math.abs(c.y-water)>Math.min(7,distance-1))continue;
                    int px=c.x+gx*(distance-1),pz=c.z+gz*(distance-1);
                    // Prefer a purpose-built cargo wharf in a trading port,
                    // otherwise a narrow fishing pier. Check EVERY projected
                    // deck column against real water stage and pile depth.
                    // On an unsuitable shore keep trying the compact pier.
                    var choice=new ArrayList<BlueprintCatalog.Blueprint>();
                    if(!late&&tier>=2&&business()&&countRole(DOCK)%2==0)choice.add(BlueprintCatalog.byId("v07_10_port_trade_quay"));
                    if(late||tier==1||countRole(DOCK)>0)choice.add(BlueprintCatalog.byId("v07_10_port_fishing_jetty"));
                    if(!late&&tier>=2&&business())choice.add(BlueprintCatalog.byId("v07_10_port_trade_wharf"));
                    choice.add(BlueprintCatalog.byId("v07_10_port_fishing_pier"));
                    choice.add(BlueprintCatalog.byId("v07_10_port_landing"));
                    choice.add(null); // old recipe as compatibility fallback
                    boolean close=false;
                    for(var b:buildings)if(b.role==DOCK&&Math.hypot(b.x-px,b.z-pz)<24)close=true;
                    if(close)continue;
                    SettlementPiece dock=null;
                    for(var bp:choice){
                        int w=bp==null?5:bp.w,d=bp==null?13:bp.d;
                        boolean valid=true;
                        for(int e=2;e<d&&valid;e++)for(int u=-w/2;u<=w/2;u++) {
                            int wx=px+rx(u,e,rot),wz=pz+rz(u,e,rot);
                            if(!referenceBounds(wx,wz)){valid=false;break;}
                            Surface wet=at(wx,wz);
                            if(!referenceBounds(wx,wz)||!wet.wet()||wet.top!=water||wet.top-wet.ground>12){valid=false;break;}
                        }
                        if(bp!=null){
                            if(water+bp.height+2>terrain.maxY())continue;
                            // Include projections, ladders and outboard pilings.
                            for(long k:bp.columns.keySet()){
                                int u=(int)(k>>32),v=(int)k;
                                if(v<1)continue;
                                int wx=px+rx(u,v,rot),wz=pz+rz(u,v,rot);
                                Surface g=at(wx,wz);
                                if(!referenceBounds(wx,wz)||roads.containsKey(key(wx,wz))||!g.wet()||g.top!=water||g.top-g.ground>12){valid=false;break;}
                            }
                        }
                        if(!valid)continue;
                        var candidate=bp==null?SettlementPiece.building(DOCK,palette,px,water+1,pz,w,d,rot,mix(seed^key(px,pz)),false):
                            SettlementPiece.blueprintBuilding(DOCK,palette,px,water+1,pz,w,d,rot,mix(seed^key(px,pz)),false,null,bp.id);
                        if(!collides(candidate)){dock=candidate;break;}
                    }
                    if(dock==null)continue;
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
                        int mx=px+gx*j,mz=pz+gz*j;if(!referenceBounds(mx,mz))break;var m=at(mx,mz);
                        if(!m.wet()||m.top!=water)break;
                        if(terrain.marine(mx,water,mz)){marine=true;break;}
                    }
                    if(!late&&marine && countRole(LIGHTHOUSE)==0)for(int side:new int[]{1,-1})if(tryLighthouse(px+rx(side*8,-7,rot),water+1,pz+rz(side*8,-7,rot),rot))break;
                    if (late||!business() || countRole(DOCK)>=(tier==3?3:2))return;
                    break;
                }
            }
        }
        void priorShore() {
            if(tier==0)return;
            var entries = new ArrayList<>(roads.values());
            // Prefer a waterfront route already associated with the settlement.
            entries.sort(Comparator.comparingInt(c->Math.abs(c.x-x)+Math.abs(c.z-z)));
            int checked=0;
            int samples=shoreSide==0?40:135;
            for(int a=0;a<entries.size();a+=Math.max(1,entries.size()/samples)){
                Cell c=entries.get(a);if(++checked>samples+2)break;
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
                    boolean close=false;
                    for(var b:buildings)if(b.role==DOCK && Math.hypot(b.x-px,b.z-pz)<24)close=true;
                    if(close)continue;
                    var dock=SettlementPiece.building(DOCK,palette,px,water+1,pz,5,13,rot,mix(seed^key(px,pz)),false);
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
                    if(marine && countRole(LIGHTHOUSE)==0)for(int side:new int[]{1,-1})if(tryLighthouse(px+rx(side*8,-7,rot),water+1,pz+rz(side*8,-7,rot),rot))break;
                    if (!business() || countRole(DOCK)>=(tier==3?3:2))return;
                    break;
                }
            }
        }
        boolean fieldFree(int wx,int wz){
            if(!within(wx,wz)||onRampart(wx,wz)||roads.containsKey(key(wx,wz))||fields.containsKey(key(wx,wz)))return false;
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
            int wanted=kind==SettlementKind.FARM?7:kind==SettlementKind.FISHING?1:new int[]{2,4,3,2}[tier],count=0,serial=0;
            // At least one approach field on the fringe; use the open ends of
            // the rural lanes rather than inserting squares inside city blocks.
            var attempts=new ArrayList<Map.Entry<Node,Lane>>();
            for(Lane lane:lanes)for(int i=5;i<lane.nodes.size()-2;i+=5){Node n=lane.nodes.get(i);if(distance(n)>=Math.max(radius+8,coreRadius()-4))attempts.add(Map.entry(n,lane));}
            var rural=oldLayout()?null:history().crofts();
            attempts.sort(Comparator.comparingInt((Map.Entry<Node,Lane> a)->
                (rural==null?0:rural.distance(a.getKey().u,a.getKey().v))-distance(a.getKey())));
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
            Cell start=roadAt(0,0);if(start==null&&metropolitan)start=roadAt(7,0);if(start==null)return false;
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
            for(var route:wardRoutes)for(Node n:List.of(route.getFirst(),route.getLast()))targets.add(key(X(n.u,n.v),Z(n.u,n.v)));
            // A real crossing is a destination, even when the future opposite
            // bank has no house yet. Never trim away half of a bridge.
            for(var c:roads.values())if(c.style==TerrainWorks.BRIDGE||c.style==TerrainWorks.RAIL)targets.add(key(c.x,c.z));
            for(var k:targets)if(predecessor.containsKey(k)){long a=k;while(keep.add(a)&&a!=root)a=predecessor.get(a);}
            for(var route:wardRoutes)for(var n:route)keep.add(key(X(n.u,n.v),Z(n.u,n.v)));
            // Preserve street width and bridges attached to retained travel.
            Set<Long> wide=new HashSet<>(keep);
            for(long k:keep){int wx=(int)(k>>32),wz=(int)k;for(int u=-2;u<=2;u++)for(int v=-2;v<=2;v++){
                long n=key(wx+u,wz+v);if(roads.containsKey(n))wide.add(n);
            }}
            var backup=new Long2ObjectLinkedOpenHashMap<>(roads);roads.keySet().removeIf(k->!wide.contains(k));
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
        void upgradePriorLots(){
            if(!upgradedConservative)return;
            var used=architectureUsage();
            for(int i=0;i<buildings.size();i++){
                var old=buildings.get(i);
                if(old.blueprint.startsWith("v22_")||!old.resident||old.grade==null||old.blueprint.isEmpty()||BlueprintCatalog.byId(old.blueprint).approved())continue;
                var oldModel=BlueprintCatalog.byId(old.blueprint);
                var options=BlueprintCatalog.choices().stream().filter(bp->bp.id.startsWith("v07_10_")&&
                        bp.role(old.role)&&bp.familyPenalty(palette)<1000&&bp.contextPenalty(context(),old.role)<1000&&
                        bp.beds>=oldModel.beds&&bp.w<=old.w&&bp.d<=old.d&&bp.w*bp.d>=old.w*old.d*.78)
                    .sorted(Comparator.comparingInt((BlueprintCatalog.Blueprint bp)->used.getOrDefault(bp.archetype(),0)*12+old.w-bp.w+old.d-bp.d)
                        .thenComparingLong(bp->mix(old.seed^bp.id.hashCode()))).toList();
                // A retrofit must preserve the exact foundation elevation,
                // complete entrance lane and the original reservation box.
                // This never chooses a larger house or changes city geometry.
                for(var bp:options)if(refit(i,old,bp)) {used.merge(bp.archetype(),1,Integer::sum);break;}
            }
        }
        boolean refit(int slot,SettlementPiece old,BlueprintCatalog.Blueprint bp){
            if(!bp.generates()||BlueprintCatalog.byId(old.blueprint)!=null&&BlueprintCatalog.byId(old.blueprint).approved()&&!bp.approved()||bp.w>old.w||bp.d>old.d||!bp.role(old.role))return false;
            var base=gradePad(old.x,old.z,old.r,bp.w,bp.d,1,old.y,0,bp);
            if(base==null||base.y!=old.y||!bearing(old.x,old.z,old.r,bp.w,bp.d,bp))return false;
            for(var k:bp.lowOccupancy){int u=(int)(k>>32),v=(int)(long)k;
                if(roads.containsKey(key(old.x+rx(u,v,old.r),old.z+rz(u,v,old.r))))return false;}
            for(var f:bp.floor_mask){long k=key(old.x+rx(f[0],f[1],old.r),old.z+rz(f[0],f[1],old.r));
                if(roads.containsKey(k)||fields.containsKey(k))return false;}
            for(int j=0;j<base.skirt.length;j+=4){long k=key(old.x+rx(base.skirt[j],base.skirt[j+1],old.r),old.z+rz(base.skirt[j],base.skirt[j+1],old.r));
                if(roads.containsKey(k)||fields.containsKey(k))return false;}
            buildings.set(slot,SettlementPiece.blueprintBuilding(old.role,palette,old.x,old.y,old.z,bp.w,bp.d,old.r,old.seed,true,base.skirt,bp.id));
            return true;
        }
        // Keep a settlement's proven doors, foundations and capacity on a
        // difficult site. A small compatible building can change, its road and
        // parcel cannot; a village gets a croft, never an urban double front.
        void workyardReuse(){
            if(legacyArchitecture)return;
            int placed=0,limit=tier==0?1:tier==1?2:city()?6:4;
            var used=architectureUsage();
            for(int i=0;i<buildings.size();i++){
                var old=buildings.get(i); var former=BlueprintCatalog.byId(old.blueprint);
                if(old.blueprint.startsWith("v22_")||!old.resident||former==null||former.approved()||former.requiresWard()||old.grade==null)continue;
                var options=BlueprintCatalog.choices().stream().filter(bp->bp.id.startsWith("v07_16_")&&bp.requiresWard()&&bp.role(old.role)&&bp.familyPenalty(palette)<1000&&
                    bp.contextPenalty(context(),old.role)<1000&&bp.beds>=former.beds&&bp.w<=old.w&&bp.d<=old.d&&bp.w*bp.d>=old.w*old.d*.76&&
                    used.getOrDefault(bp.archetype(),0)<2&&(!bp.id.contains("quayside")||shoreSide!=0)&&
                    // Productive rural houses take village/edge parcels only.
                    (!bp.id.contains("bakecroft")||tier<=1||Math.hypot(old.x-x,old.z-z)>54)&&
                    (tier>1||bp.id.contains("bakecroft")||tier==1&&old.role==WEAVER))
                    .sorted(Comparator.comparingInt((BlueprintCatalog.Blueprint bp)->used.getOrDefault(bp.archetype(),0)*14+old.w-bp.w+old.d-bp.d)
                        .thenComparingLong(bp->mix(old.seed^bp.id.hashCode()))).toList();
                for(var bp:options)if(refit(i,old,bp)){used.merge(bp.archetype(),1,Integer::sum);if(++placed>=limit)return;break;}
            }
        }
        // Continuous shop aprons, instead of a strip of lawn and a separate
        // little driveway for each seller. Extend paving only from connected
        // level road, in the verified 3-block frontage of the same graded lot.
        // Keep doors, porches, foundations, bridge banks and neighbours intact.
        /** On the source Fantasy Town map the chapel approach swells from four
         * to six blocks within eight steps. Open a comparable little forecourt
         * only opposite a known PUBLIC threshold and actual, retained lane.
         * Sacrifice the flare, not the shore, farm, porch, wall or slope. */
        void publicForecourts(){
            if(tier<1||legacyArchitecture)return;
            var centres=new HashMap<Long,Lane>();
            for(var lane:lanes)for(var n:lane.nodes){long k=key(X(n.u,n.v),Z(n.u,n.v));
                if(roads.containsKey(k))centres.merge(k,lane,(a,b)->a.width>=b.width?a:b);}
            var courts=new ArrayList<Long>();
            for(var b:buildings){
                if(!StreetWorks.publicDoor(b.role))continue;
                int dx=rx(0,-1,b.r),dz=rz(0,-1,b.r),tx=-dz,tz=dx;
                for(int j=2;j<=14;j++){
                    int cx=b.x+j*dx,cz=b.z+j*dz;long k=key(cx,cz);Lane lane=centres.get(k);Cell spine=roads.get(k);
                    if(lane==null||spine==null||spine.style>=TerrainWorks.BRIDGE||Math.abs(spine.y-b.y)>2)continue;
                    boolean sameAxis=rx(lane.horizontal?1:0,lane.horizontal?0:1,axis)!=0;
                    if(sameAxis!=(tx!=0))continue;
                    boolean nearby=false;for(long c:courts)if(Math.abs((int)(c>>32)-cx)+Math.abs((int)c-cz)<18){nearby=true;break;}
                    if(nearby)break;
                    int charged=0;
                    for(int side:new int[]{1,-1})for(int stripe=1;stripe<=(lane.width>=2?2:1);stripe++){
                        for(int t=-4+stripe;t<=4-stripe;t++){
                            int px=cx+t*tx+side*(lane.width+stripe)*dx,pz=cz+t*tz+side*(lane.width+stripe)*dz;long pk=key(px,pz);
                            if(roads.containsKey(pk)||fields.containsKey(pk)||!within(px,pz)||onRampart(px,pz)||reserved(px,pz)||fixtures.stream().anyMatch(f->f.getBoundingBox().intersects(px,pz,px,pz)))continue;
                            Cell edge=roads.get(key(px-side*dx,pz-side*dz));if(edge==null||edge.style>=TerrainWorks.BRIDGE)continue;
                            Surface g=at(px,pz);if(g.wet()||Math.abs(g.ground-edge.y)>1||bankTop(px,pz)>edge.y||edge.y+4>terrain.maxY())continue;
                            roads.put(pk,new Cell(px,edge.y,pz,2));charged++;
                        }
                    }
                    if(charged>0)courts.add(k);break;
                }
                if(courts.size()>=(tier==1?2:tier==2?4:9))break;
            }
        }
        boolean neighbourFloor(SettlementPiece own,int wx,int wz){
            for(var h:buildings){if(h==own||!h.getBoundingBox().intersects(wx,wz,wx,wz))continue;
                var bp=BlueprintCatalog.byId(h.blueprint);if(bp==null)return true;int u=rx(wx-h.x,wz-h.z,-h.r),v=rz(wx-h.x,wz-h.z,-h.r);var col=bp.columns.get(BlueprintCatalog.key(u,v));
                if(bp.floor(u,v)||col!=null&&h.y+col[0]<=own.y+3)return true;}return false;
        }
        void pavedFrontages(){
            publicForecourts();
            if(!city() || conservative)return;
            for(int i=0;i<buildings.size();i++){
                var b=buildings.get(i);var bp=BlueprintCatalog.byId(b.blueprint);
                if(bp==null || b.grade==null || Math.hypot(b.x-x,b.z-z)>52 ||
                    !(b.role==TOWNHOUSE||b.role==MERCHANT||b.role==BAKERY||b.role==WEAVER||b.role==INN||b.role==APOTHECARY||b.role==GUILDHALL))continue;
                var added=new HashSet<Long>();
                for(int pass=0;pass<=bp.w/2+1;pass++){
                    int prior=added.size();
                    for(int v=-3;v<0;v++)for(int u=-bp.w/2;u<=bp.w/2;u++){
                        long local=BlueprintCatalog.key(u,v);int[] column=bp.columns.get(local);
                        if(bp.floor(u,v)||column!=null&&column[0]<=4)continue;
                        int wx=b.x+rx(u,v,b.r),wz=b.z+rz(u,v,b.r);long k=key(wx,wz);
                        if(roads.containsKey(k)||fields.containsKey(k)||onRampart(wx,wz)||compactFabric&&neighbourFloor(b,wx,wz))continue;
                        Surface g=at(wx,wz);if(g.wet()||Math.abs(g.ground-b.y)>1||bankTop(wx,wz)>b.y)continue;
                        boolean linked=false;
                        for(int[] d:CARDINAL){Cell c=roads.get(key(wx+d[0],wz+d[1]));if(c!=null&&c.y==b.y&&c.style<TerrainWorks.BRIDGE){linked=true;break;}}
                        if(linked){roads.put(k,new Cell(wx,b.y,wz,2));added.add(local);}
                    }
                    if(added.size()==prior)break;
                }
                if(added.isEmpty())continue;
                int[] skirt=new int[b.grade.length];int count=0;
                for(int j=0;j<b.grade.length;j+=4)if(!added.contains(BlueprintCatalog.key(b.grade[j],b.grade[j+1]))){System.arraycopy(b.grade,j,skirt,count,4);count+=4;}
                buildings.set(i,SettlementPiece.blueprintBuilding(b.role,palette,b.x,b.y,b.z,b.w,b.d,b.r,b.seed,b.resident,Arrays.copyOf(skirt,count),bp.id));
            }
        }
        // An extra plan on the existing city start. Use town identity, not
        // per-retry randomness. Eligibility stays unchanged on axis retries.
        boolean metropolitan,dispersedSeat;
        static final int OUTER=132, FORUM=32;
        boolean broadPlain(){
            if(!city() || conservative || seed!=regionalIdentity || layoutSalt!=0 ||
                palette!=Palette.VALLEY || shoreSide!=0 || Math.floorMod(mix(regionalIdentity^0x7a51d36bL),8)!=0)return false;
            // With spacing 33 and separation 12, candidate chunk offsets are
            // 0..20. Leave the first and last two to normal settlements.
            int gx=Math.floorMod(x>>4,33),gz=Math.floorMod(z>>4,33);
            if(gx<2||gx>18||gz<2||gz>18)return false;
            return at(x,z).ground+86<=terrain.maxY() && TerrainFit.connectedPlain(terrain,x,z);
        }
        boolean districtLot(String name,int role,Node n,boolean horizontal,int side,int width){
            var requested=BlueprintCatalog.byId(name);
            // plotAt performs its site, pad, entrance and collision checks before committing a
            // building or its approach. Try the old footprint here, not on the next city seed.
            for(String candidate:CivicEnsemble.sameLot(name)) {
                var b=BlueprintCatalog.byId(candidate);
                if(b==null||!b.generates()||!b.role(role)||requested!=null&&(b.w!=requested.w||b.d!=requested.d))continue;
                if(placeLot(n,horizontal,side,width,new Lot(role,b.w,b.d,b.w+5,role==EDGE_COTTAGE,b.id),true))return true;
            }
            return false;
        }
        /** Optional civic variant; ids are resolved before any blocks are placed. */
        String civicDesign(String base){return CivicEnsemble.blueprint(base,regionalIdentity,history().charter());}
        boolean civicSquare(){
            int y=at(x,z).ground;
            radius=FORUM;
            // Beside the fountain four kiosks have their own foundation.
            // Paving goes around them and never clears their posts.
            for(int u=-FORUM;u<=FORUM;u++)for(int v=-FORUM;v<=FORUM;v++){
                var s=local(u,v);if(s.wet()||Math.abs(s.ground-y)>3)return false;
                int a=Math.abs(u),b=Math.abs(v);
                if(a<=5&&b<=5||Math.abs(a-21)<=2&&Math.abs(b-21)<=2)continue;
                int paving=a==b||a+b==23||a+b==24||Math.max(a,b)==10||Math.max(a,b)==28||Math.min(a,b)==4?1:2;
                if(!roadCell(u,v,y,paving,3))return false;
            }
            buildings.add(fixture("v07_23_fountain",FOUNTAIN,X(0,-5),y,Z(0,-5),axis));
            for(int su:new int[]{-1,1})for(int sv:new int[]{-1,1}){
                int i=(su>0?1:0)+(sv>0?2:0);
                fixtures.add(fixture("v07_22_stall_"+i,STREET_TREE,X(21*su,19*sv),y,Z(21*su,19*sv),(axis+(sv>0?0:2))&3));
            }
            return districtLot(civicDesign("v07_24_cathedral"),CHAPEL,new Node(-FORUM,0,y),false,-1,0)
                && districtLot(civicDesign("v07_24_palace"),PARLIAMENT,new Node(0,-FORUM,y),true,-1,0)
                && districtLot(civicDesign("v07_24_court"),COURT,new Node(FORUM,0,y),false,1,0)
                && districtLot(civicDesign("v07_24_exchange"),GUILDHALL,new Node(0,FORUM,y),true,1,0);
        }
        boolean capitalRoads(){
            // A pair of exits at each side keeps vistas into the square open.
            // Local arms may bend on the far side of the public buildings.
            var spines=new ArrayList<List<Node>>();
            int exits=0,sectors=0;
            for(int turn=0;turn<4;turn++){
                boolean open=false;
                for(int side:new int[]{-1,1}){
                    int ux=rx(0,-1,turn),vz=rz(0,-1,turn),k=turn*2+(side>0?1:0);
                    int u=rx(side*FORUM,-FORUM,turn),v=rz(side*FORUM,-FORUM,turn);
                    int bend=signedCurve(415+k,3+Math.abs(offset(942+k,4)));
                    var spine=trace(u,v,ux,vz,65+offset(612+k,14),side>0?2:1,Math.abs(bend),side>0?TRADE:CRAFT,bend);
                    spines.add(spine);
                    if(spine.size()<25)continue;
                    Node a=spine.getLast();exits++;open=true;
                    trace(a.u,a.v,ux,vz,26+offset(420+k,8),1,5,EDGE,signedCurve(402+k,6));
                }
                if(open)sectors++;
            }
            // The ceremonial square itself is intentionally rectilinear. Its urban
            // envelope is not: stagger the market streets and follow separate viable
            // frontages on each bank of every road, including shortened hill roads.
            if(exits<4||sectors<3)return false;
            // Do not subdivide a public garden into several impossible fragments.
            landmark("place_promenade_park",PARK,72,109);
            for(int k=0;k<8;k++){
                var spine=spines.get(k);if(spine.size()<20)continue;
                int t=k/2,s=(k&1)==0?-1:1,du=rx(1,0,t),dv=rz(1,0,t);
                int[] mouths={14+offset(108+k,4),33+offset(208+k,6),54+offset(308+k,7)};
                for(int j=0;j<mouths.length;j++){
                    int m=mouths[j];if(m>spine.size()-4)continue;var n=spine.get(m);
                    int len=31+Math.floorMod(mix(regionalIdentity^k*301+j*19),40);
                    int bend=signedCurve(940+k*13+j,4+Math.abs(offset(803+k*7+j,4)));
                    trace(n.u,n.v,du*s,dv*s,len,1,Math.abs(bend),j==0?TRADE:j==1?CRAFT:QUIET,bend);
                    if(s<0 && (j==1||j==2&&(k&2)==0))
                        trace(n.u,n.v,du,dv,61+offset(780+k,10),1,2,j==2?QUIET:CRAFT,signedCurve(788+k,2));
                }
            }
            return true;
        }
        int zone(Node n){
            if(!metropolitan)return Math.max(Math.abs(n.u),Math.abs(n.v));
            // Density bands follow travel to the forum rather than square rings.
            return Math.min(256,(outline().cost4(X(n.u,n.v)-x,Z(n.u,n.v)-z)+2)/4);
        }
        void outskirts(){
            // Reserve clusters of farmhouses along real exit roads, then farm
            // the adjacent open plots. Every croft has its own bed and entry.
            int serial=0;
            for(var lane:lanes)if(lane.district==EDGE){
                if(fields.size()>=850&&countRole(EDGE_COTTAGE)>=6)break;
                int k=serial++;int s=(mix(seed^k)&1)==0?1:-1;
                for(int i=lane.nodes.size()-3;i>=0;i-=2){
                    Node n=lane.nodes.get(i);if(zone(n)<88)continue;
                    String id="v07_23_croft_"+(k%8);
                    if(districtLot(id,EDGE_COTTAGE,n,lane.horizontal,s,lane.width))break;
                }
                for(int i=lane.nodes.size()-10;i>=0;i-=3){
                    Node n=lane.nodes.get(i);if(zone(n)<84)continue;
                    if(fields.size()>=850||field(n,lane,-s,serial+15))break;
                }
            }
            for(var lane:lanes)if(lane.district==QUIET||lane.district==CRAFT){
                if(fields.size()>=850&&countRole(EDGE_COTTAGE)>=6)break;
                for(int i=lane.nodes.size()-5;i>6;i-=4){
                    var n=lane.nodes.get(i);
                    if(fields.size()>=850&&countRole(EDGE_COTTAGE)>=6)break;
                    if(zone(n)<91)continue;
                    int side=lane.horizontal?Integer.signum(n.v):Integer.signum(n.u);
                    if(side==0)continue;
                    if(districtLot("v07_23_croft_"+(serial%8),EDGE_COTTAGE,n,lane.horizontal,side,lane.width)){
                        serial++;i-=16;
                        if(i>3&&fields.size()<850)field(lane.nodes.get(i),lane,side,serial+45);
                    }
                }
            }
        }
        // Add short inhabited extensions to streets that actually reach connected
        // lowlands. Keep the original inner plan and its checks completely intact.
        boolean growingPlain,extendedPlain;
        // A side passage is useful only when the old walking route is
        // substantially longer. Try the far half of the new street first.
        void linkOutskirts(PlainGrowth survey,int first){
            int links=0;
            for(int i=first;i<lanes.size()&&links<4;i++){
                var route=survey.passage(terrain,lanes.get(i),roads,buildings,fixtures);
                if(route.isEmpty())continue;
                Node a=route.getFirst(),b=route.getLast();
                if(quickWalk(a,b.u,b.v,route.size()+18))continue;
                Ledger before=ledger();
                boolean safe=true;
                for(int j=1;j<route.size()-1;j++){
                    Node n=route.get(j);
                    if(!roadCell(n.u,n.v,n.y,1,1)){safe=false;break;}
                }
                if(safe){wardRoutes.add(List.copyOf(route));links++;}
                else undo(before);
            }
        }
        boolean quickWalk(Node a,int u,int v,int limit){
            var visited=new HashSet<Long>();var queue=new ArrayDeque<Cell>();
            queue.add(roadAt(a.u,a.v));visited.add(key(X(a.u,a.v),Z(a.u,a.v)));
            for(int level=0;level<=limit&&!queue.isEmpty();level++){
                for(int left=queue.size();left>0;left--){
                    var c=queue.remove();
                    if(c.x==X(u,v)&&c.z==Z(u,v))return true;
                    for(int[] d:CARDINAL){
                        long k=key(c.x+d[0],c.z+d[1]);var b=roads.get(k);
                        if(b!=null&&Math.abs(b.y-c.y)<=1&&visited.add(k))queue.add(b);
                    }
                }
            }
            return false;
        }
        void growPlain(){
            if(!city()||fortified())return;
            // The per-edge margins admit the long direction on a region boundary.
            var survey=new PlainGrowth(terrain,x,z,axis,this::growable);
            var choices=new ArrayList<>(survey.rank(lanes,roads.values(),fields.values(),buildings,fixtures,regionalIdentity));
            if(compactFabric&&!mustKeep.isEmpty()){
                int minX=0,maxX=0,minZ=0,maxZ=0,ox0=0,ox1=0,oz0=0,oz1=0;
                for(var b:buildings)if(b.resident){minX=Math.min(minX,b.x-x);maxX=Math.max(maxX,b.x-x);minZ=Math.min(minZ,b.z-z);maxZ=Math.max(maxZ,b.z-z);}
                for(var b:mustKeep)if(b.resident){ox0=Math.min(ox0,b.x-x);ox1=Math.max(ox1,b.x-x);oz0=Math.min(oz0,b.z-z);oz1=Math.max(oz1,b.z-z);}
                final int loX=minX,hiX=maxX,loZ=minZ,hiZ=maxZ,target0=ox0,target1=ox1,target2=oz0,target3=oz1;
                choices.sort(Comparator.comparingInt((PlainGrowth.Run r)->{int a=rx(r.endU(),r.endV(),axis),b=rz(r.endU(),r.endV(),axis);
                    int gain=Math.min(Math.max(0,loX-target0),Math.max(0,loX-a))+Math.min(Math.max(0,target1-hiX),Math.max(0,a-hiX))+
                        Math.min(Math.max(0,loZ-target2),Math.max(0,loZ-b))+Math.min(Math.max(0,target3-hiZ),Math.max(0,b-hiZ));return r.score()+gain*3;}).reversed().thenComparingLong(PlainGrowth.Run::tie));
            }
            int accepted=0,extra=0,attempts=0;
            var start=ledger();
            growingPlain=true;
            try{
                for(var run:choices){
                    if(accepted>=(compactFabric?9:7)||extra>=(compactFabric?66:54)||attempts++>=(compactFabric?24:18))break;
                    var prior=ledger();
                    var lane=trace(run.u(),run.v(),run.du(),run.dv(),run.length(),1,
                            Math.abs(run.bend())+2,QUIET,run.bend(),false);
                    if(lane.size()<19||roads.size()-prior.road()<42){undo(prior);continue;}
                    int far=0;
                    for(int side:new int[]{-1,1}){
                        int i=lane.size()-4;
                        while(i>=5){
                            Node n=lane.get(i);
                            if(zone(n)<54)break;
                            if(streetHouse(n,run.du()!=0,side,1,new Lot(TOWNHOUSE,7,9,10,true,""),true)){
                                far=Math.max(far,i);
                                i-=buildings.getLast().w+1;
                            }else i-=3;
                        }
                    }
                    int added=homes-prior.home();
                    if(added<3||far<lane.size()-14||added*15<lane.size()){undo(prior);continue;}
                    accepted++;extra+=added;
                }
                if(accepted>0){
                    if(!connected())undo(start);
                    else {
                        extendedPlain=true;
                        linkOutskirts(survey,start.lane());
                    }
                }
            }finally{growingPlain=false;}
        }
        // Founding site, working court, public archive. Commit the entire
        // route or none of it. Never place a book advertising a missing stop.
        boolean historicalWalk(){
            var state=ledger();
            var selected=new ArrayList<Node>(3);
            var h=history();
            long identity=mix(regionalIdentity^key(x,z)^0x69ed81c9L);
            for(int step=0;step<3;step++){
                String id=Chronicle.id(h,vernacular(),step);
                var bp=BlueprintCatalog.byId(id);
                if(bp==null)throw new IllegalStateException("Absent city archive "+id);
                var lot=new Lot(MARKET,bp.w,bp.d,bp.w+2,false,id);
                int budget=410;
                var options=Chronicle.addresses(lanes,h,step,selected,identity,metropolitan||extendedPlain?126:96);
                for(var slot:options){
                    var n=slot.n();
                    if(roadAt(n.u,n.v)==null||!freeFront(n,slot.horizontal(),slot.side(),slot.width()))continue;
                    if(--budget<0)break;
                    if(placeLot(n,slot.horizontal(),slot.side(),slot.width(),lot,false)){
                        var b=buildings.getLast();
                        selected.add(new Node(rx(b.x-x,b.z-z,-axis),rz(b.x-x,b.z-z,-axis),b.y));
                        break;
                    }
                }
                if(selected.size()!=step+1){undo(state);return false;}
            }
            if(!connected()){undo(state);return false;}
            int edition=Chronicle.edition(h,mix(identity^vernacular().hashCode()^h.charter().ordinal()*0x2a667L));
            for(int j=0;j<3;j++){
                var b=buildings.get(state.bld()+j);
                var next=buildings.get(state.bld()+(j+1)%3);
                long address=Chronicle.stamp(b.seed,edition,Chronicle.bearing(next.x-b.x,next.z-b.z));
                buildings.set(state.bld()+j,SettlementPiece.blueprintBuilding(b.role,b.p,b.x,b.y,b.z,
                        b.w,b.d,b.r,address,false,b.grade,b.blueprint));
            }
            return true;
        }

        // Fill short strips of five- and seven-block frontage in the new
        // district. Require a real street, intact grade and blind party wall.
        boolean burgage(Node n,boolean horizontal,int side,int width,int salt){
            var h=history();var ward=h.wardAt(n.u,n.v);
            long random=mix(regionalIdentity^key(n.u,n.v)^side*0x51e62bL^salt);
            indexStreetDesigns();
            boolean wet=nearWater(n);
            int best=Integer.MAX_VALUE;BlueprintCatalog.Blueprint picked=null;
            for(int j=0;j<rowSeries.length;j++){
                var b=rowSeries[j];
                if(b==null||b.roles[0]==FISHERY&&!wet)continue;
                int score=Math.floorMod(mix(random^j*0x2f2c51L),44)+h.useBias(ward,b.roles[0]);
                if(b.roles[0]==h.studioRole())score-=10;
                if((salt&3)==0&&b.w==7)score-=13;
                else if(b.w==5)score-=6;
                if(score>=best)continue;
                int repeats=0;
                for(int k=buildings.size()-1;k>=0;k--){
                    var other=buildings.get(k);
                    if(!b.id.equals(other.blueprint))continue;
                    if(Math.abs(other.x-X(n.u,n.v))+Math.abs(other.z-Z(n.u,n.v))<24){repeats+=120;break;}
                    repeats+=3;
                }
                if(score+repeats<best){best=score+repeats;picked=b;}
            }
            if(picked==null)return false;
            for(int pass=0;pass<2;pass++){
                var b=picked;
                if(pass==1){
                    if(picked.w==5)return false;
                    int j=16+Math.floorMod(random,8);
                    b=rowSeries[j]!=null?rowSeries[j]:rowSeries[19];
                }
                if(b==null)continue;
                int role=b.roles[0];if(role!=TOWNHOUSE&&role!=EDGE_COTTAGE&&countRole(role)>=roleLimit(role))role=TOWNHOUSE;
                var lot=new Lot(role,b.w,b.d,b.w+1,true,b.id);
                if(plotAt(n,horizontal,side,width,lot,true,0)||plotAt(n,horizontal,side,width,lot,true,1))return true;
            }
            return false;
        }
        void longFronts(Lane street,int limit,int salt){
            for(int s:new int[]{-1,1}){
                int j=street.nodes.size()-3;
                while(j>=3&&homes<limit){
                    var n=street.nodes.get(j);
                    if(zone(n)<23||roadAt(n.u,n.v)==null||!freeFront(n,street.horizontal,s,street.width)){j-=2;continue;}
                    if(burgage(n,street.horizontal,s,street.width,salt+j)){
                        int span=buildings.getLast().w;
                        j-=Math.max(4,span-1);
                    }else j-=2;
                }
            }
        }
        // The middle of a potential parcel must be empty, regardless of
        // the neighbouring eaves. Always check the full plot at placement.
        boolean freeFront(Node n,boolean horizontal,int side,int width){
            int off=side*(width+6);
            int u=n.u+(horizontal?0:off),v=n.v+(horizontal?off:0);
            int wx=X(u,v),wz=Z(u,v);
            return within(wx,wz)&&!roads.containsKey(key(wx,wz))&&!fields.containsKey(key(wx,wz))&&!reserved(wx,wz);
        }
        void closeGaps(int limit){
            int attempts=0;
            for(var lane:lanes){
                for(int s:new int[]{-1,1}){
                    for(int j=2;j<lane.nodes.size()-2;j+=3){
                        if(homes>=limit||attempts>=350)return;
                        var n=lane.nodes.get(j);
                        if(zone(n)<18||roadAt(n.u,n.v)==null||!freeFront(n,lane.horizontal,s,lane.width))continue;
                        attempts++;
                        if(burgage(n,lane.horizontal,s,lane.width,attempts+j))j+=3;
                    }
                }
            }
        }
        void expandDistricts(boolean early){
            if(!city())return;
            if(!fortified()){
                var h=history();
                int growth=metropolitan?120:84+Math.floorMod(mix(regionalIdentity^vernacular().hashCode()),25);
                int limit=homes+(early?48:growth+(h.stages()-4)*16+Math.floorMod(mix(regionalIdentity),36));
                boolean packing=quarterPacking;
                var begin=ledger();int count=0;
                growingPlain=true;quarterPacking=true;
                try{
                    int passes=early?1:metropolitan||h.stages()==5?3:2;
                    for(int wave=0;wave<passes&&homes<limit;wave++){
                        var survey=new PlainGrowth(terrain,x,z,axis,this::growable);
                        var bids=survey.districts(lanes,roads.values(),fields.values(),buildings,fixtures,regionalIdentity+wave,h);
                        int tried=0,landed=0;
                        for(var bid:bids){
                            if(early&&(Math.max(Math.abs(bid.endU()),Math.abs(bid.endV()))<97||bid.length()<33))continue;
                            if(homes>=limit||tried++>=24||landed>=(early?4:6))break;
                            var hold=ledger();
                            int district=h.district(bid.endU(),bid.endV(),QUIET);
                            var path=trace(bid.u(),bid.v(),bid.du(),bid.dv(),bid.length(),1,Math.abs(bid.bend())+1,district,bid.bend(),false);
                            if(path.size()<16||roads.size()-hold.road()<35){undo(hold);continue;}
                            var lane=lanes.getLast();
                            longFronts(lane,limit,count*17+tried);
                            int gained=homes-hold.home;
                            if(gained<3||gained*13<path.size()){undo(hold);continue;}
                            landed++;count++;
                        }
                        if(landed==0)break;
                    }
                    if(!early)closeGaps(limit);
                    if(!connected()){undo(begin);count=0;}
                    if(homes>begin.home)extendedPlain=true;
                    if(count>0){
                        var links=new PlainGrowth(terrain,x,z,axis,this::growable);
                        links.rank(lanes,roads.values(),fields.values(),buildings,fixtures,regionalIdentity);
                        linkOutskirts(links,begin.lane());
                    }
                }finally{quarterPacking=packing;growingPlain=false;}
            }
            if(!early&&buildings.stream().noneMatch(b->b.blueprint.startsWith(Chronicle.PREFIX)))historicalWalk();
        }
        void fillCapital(int start){
            // Fill contiguous merchant fronts before the detached outer rows.
            for(int band=0;band<2;band++)for(Lane lane:lanes)for(int side:new int[]{-1,1}){
                int i=start;
                while(i<lane.nodes.size()-1&&homes<256){
                    Node n=lane.nodes.get(i);
                    int r=zone(n);
                    if(r>110||r<34||(band==0)!=(r<85)){i++;continue;}
                    int role=lane.district==TRADE?MERCHANT:lane.district==CRAFT?WEAVER:TOWNHOUSE;
                    if(streetHouse(n,lane.horizontal,side,lane.width,new Lot(role,7,9,10,true,""),lane.district!=TRADE)){
                        var b=buildings.getLast();
                        i+=b.blueprint.startsWith("v22_row_")?b.w/2+2:b.w+4;
                    }else i+=2;
                }
            }
        }
        // A stepped market capital has no need for one 65×65 flat slab.
        // Find an actual street address for each institution. Do not shrink,
        // crop or level its blueprint to make a site pass. At least one major
        // monument, a second public institution, work, farms AND inhabited
        // neighbourhoods must survive before the city can be returned.
        boolean dispersedCommission(String id,int role,SettlementHistory.Anchor target,int budget) {
            var bp=BlueprintCatalog.byId(id);
            if(bp==null||!bp.generates()||!bp.role(role))return false;
            record Address(Node n,Lane lane,int side,int cost){}
            var addresses=new ArrayList<Address>();
            var h=history();
            for(var lane:lanes)for(int j=2;j<lane.nodes.size()-2;j+=3){
                Node n=lane.nodes.get(j);int d=zone(n);
                if(d<9||d>105||roadAt(n.u,n.v)==null)continue;
                for(int s:new int[]{1,-1}){
                    // Score the actual building's body location, not only its
                    // entrance on the road. A large nave must not displace
                    // the agricultural ward just because its door is nearby.
                    int setback=lane.width+4+bp.d/2;
                    int u=n.u+(lane.horizontal?0:s*setback),v=n.v+(lane.horizontal?s*setback:0);
                    if(h.wardAt(u,v)==SettlementHistory.Ward.CROFT)continue;
                    int cost=target.distance(u,v)*2+target.distance(n.u,n.v);
                    for(var b:buildings)if(!b.resident&&b.cells==null){
                        int near=Math.max(Math.abs(b.x-X(u,v)),Math.abs(b.z-Z(u,v)));
                        cost+=Math.max(0,29-near)*3;
                    }
                    addresses.add(new Address(n,lane,s,cost));
                }
            }
            addresses.sort(Comparator.comparingInt(Address::cost));
            int tried=0;
            for(var a:addresses){
                Node n=a.n;Lane l=a.lane;
                if(districtLot(id,role,n,l.horizontal,a.side,l.width))return true;
                if(++tried>=budget*3)break;
            }
            return false;
        }

        record WardFront(Node n,Lane lane,int side,int free,long tie){}
        // Reserve actual working land and access in the historic rural ward.
        // Never manufacture a field or erase an existing road to do this.
        void croftGround(){
            var h=history();var fronts=new ArrayList<WardFront>();
            for(var lane:List.copyOf(lanes))for(int j=4;j<lane.nodes.size()-4;j+=4){
                Node n=lane.nodes.get(j);
                for(int side:new int[]{1,-1}){
                    int u=n.u+(lane.horizontal?0:side*13),v=n.v+(lane.horizontal?side*13:0);
                    if(h.wardAt(u,v)!=SettlementHistory.Ward.CROFT)continue;
                    fronts.add(new WardFront(n,lane,side,h.crofts().distance(u,v),mix(seed^key(u,v)^side)));
                }
            }
            fronts.sort(Comparator.comparingInt(WardFront::free).thenComparingLong(WardFront::tie));
            int grown=0,tried=0;
            for(var e:fronts){
                if(++tried>45||grown>=2)break;
                if(field(e.n,e.lane,e.side,5990+tried))grown++;
            }
        }
        // Tangible housing land use, not a change to the roof-density metric.
        // An old street first acquires compact runs, then a short access close
        // is admitted in a deep residual lot ONLY if occupied houses can face it.
        final List<BlueprintCatalog.Blueprint> burgages=new ArrayList<>();
        List<BlueprintCatalog.Blueprint> burgageStock(){
            if(burgages.isEmpty()){
                for(String id:CLOSE_HOUSES){
                    var bp=BlueprintCatalog.byId(id);
                    if(bp!=null&&bp.generates()&&bp.exactFamily(palette)&&bp.beds>0)burgages.add(bp);
                }
                for(int i=0;i<28;i++){
                    var bp=BlueprintCatalog.byId("v22_row_"+vernacular()+"_"+(i<10?"0":"")+i);
                    if(bp!=null&&bp.beds>0)burgages.add(bp);
                    // A detached corner shop punctuates some ends of the row.
                    // It retains all of its original eave and apron clearance.
                    var end=BlueprintCatalog.byId("v22_"+vernacular()+"_"+(i<10?"0":"")+i);
                    if(end!=null&&end.beds>0&&end.w>=9)burgages.add(end);
                }
            }
            return burgages;
        }
        boolean oldLand(int u,int v){
            // Bound this walkable neighbourhood inside the settled region.
            // Neither the award of an old ward nor admissible slopes are changed.
            return Math.max(Math.abs(u),Math.abs(v))<=97&&history().wardAt(u,v)==SettlementHistory.Ward.OLD;
        }
        boolean freeQuarterPoint(int u,int v){
            var g=local(u,v);int wx=X(u,v),wz=Z(u,v);
            return !g.wet()&&!reserved(wx,wz)&&roadAt(u,v)==null&&!fields.containsKey(key(wx,wz));
        }
        boolean burgageAt(Node n,boolean horizontal,int side,int width,boolean throughHouse){
            int du=horizontal?0:side,dv=horizontal?side:0;
            int mid=width+7,u=n.u+du*mid,v=n.v+dv*mid;
            if(!oldLand(u,v)||distance(n)<=radius||!freeQuarterPoint(u,v))return false;
            var land=local(u,v);if(Math.abs(land.ground-n.y)>4)return false;
            int wx=X(n.u+du*(width+2),n.v+dv*(width+2)),wz=Z(n.u+du*(width+2),n.v+dv*(width+2));
            long address=mix(seed^key(wx,wz));
            var use=new HashMap<String,Integer>();var near=new HashSet<String>();
            var adjacent=new HashSet<Long>();var masses=new HashMap<Long,Integer>();
            for(var b:buildings){
                if(!b.resident)continue;var id=b.blueprint;var bp=BlueprintCatalog.byId(id);if(bp==null)continue;
                use.merge(id,1,Integer::sum);
                long mass=signature(bp);masses.merge(mass,1,Integer::sum);
                int distance=Math.max(Math.abs(b.x-wx),Math.abs(b.z-wz));
                if(distance<24)near.add(id);
                if(distance<17)adjacent.add(mass);
            }
            record Choice(BlueprintCatalog.Blueprint bp,int role,int cost,long tie){}
            var possible=new ArrayList<Choice>();
            for(var bp:burgageStock()){
                int role=bp.roles[0],nr=use.getOrDefault(bp.id,0);
                if(near.contains(bp.id)||role==FISHERY&&!nearWater(n))continue;
                if(!bp.role(TOWNHOUSE)&&role!=TOWNHOUSE&&countRole(role)>=roleLimit(role))continue;
                if(role!=TOWNHOUSE&&countRole(role)>=roleLimit(role))role=TOWNHOUSE;
                if(!bp.role(role)||!residential(role))continue;
                boolean signatureHome=CLOSE_HOUSES.contains(bp.id);
                if(throughHouse&&!signatureHome)continue;
                if(nr>=(signatureHome?4:3))continue;
                long shape=signature(bp);
                int cost=6*nr+7*masses.getOrDefault(shape,0)+(adjacent.contains(shape)?42:0)
                        +(signatureHome?-32:0)+(bp.w<7?12:0);
                possible.add(new Choice(bp,role,cost,mix(address^bp.id.hashCode())));
            }
            possible.sort(Comparator.comparingInt(Choice::cost).thenComparingLong(Choice::tie));
            for(var offer:possible){
                var bp=offer.bp;
                // Identical nominal envelopes are not assumed to have identical
                // terrain masks or porch clearance: try models independently.
                if(!oldLand(n.u+du*(width+2+bp.d-1),n.v+dv*(width+2+bp.d-1)))continue;
                var lot=new Lot(offer.role,bp.w,bp.d,bp.w,true,bp.id);
                // The small variance accommodates a real threshold at a bend;
                // no broad bank or road elevation is rebuilt for the house.
                for(int e=0;e<=3;e++)
                    if(plotAt(n,horizontal,side,width,lot,true,e))return true;
            }
            return false;
        }
        void lineQuarterStreet(Lane lane,int limit){
            int hstart=homes;
            List<Node> nodes=lane.nodes;if(nodes.size()<8)return;
            var first=nodes.getFirst();long k=mix(seed^key(first.u,first.v)^nodes.size());
            for(boolean anchor:new boolean[]{true,false})for(int s=0;s<2;s++){
                int side=((s+(int)(k&1))&1)==0?1:-1;int run=0,threshold=2+Math.floorMod(k^side,3);
                for(int i=2;i<nodes.size()-1&&homes-hstart<limit;i++){
                    Node n=nodes.get(i);
                    if(burgageAt(n,lane.horizontal,side,lane.width,anchor)){
                        i+=Math.max(1,buildings.getLast().w/2);
                        // A block edge or service gap after several attached lots
                        // breaks a continuous ribbon. Natural road turns can do it earlier.
                        if(++run==threshold){i+=3;run=0;threshold=2+Math.floorMod(mix(k^key(n.u,n.v)),3);}
                    }
                }
            }
        }
        record Ledger(int road,int lane,int bld,int home,int capacity,int inner,int secondary,int publicCount){}
        Ledger ledger(){return new Ledger(roads.size(),lanes.size(),buildings.size(),homes,homeCapacity,innerHomes,secondaryHomes,civic);}
        // trace and plotAt are append-only until a candidate commits. Restore
        // independently after each failed alternative; no half-born lanes/houses.
        void undo(Ledger a){
            while(roads.size()>a.road)roads.removeLast();
            while(lanes.size()>a.lane)lanes.removeLast();
            while(buildings.size()>a.bld)buildings.removeLast();
            homes=a.home;homeCapacity=a.capacity;innerHomes=a.inner;secondaryHomes=a.secondary;civic=a.publicCount;
        }
        record MerchantStart(Node n,Lane lane,int side,int run,int quality,long salt){}
        int rowProbeBudget; int merchantGroups;
        int localAlong(int u,int v,boolean horizontal){return horizontal?u:v;}
        Node wayAt(int along,int normal,boolean horizontal){
            int u=horizontal?along:normal,v=horizontal?normal:along;
            var c=roadAt(u,v);
            return c==null||c.style>=TerrainWorks.BRIDGE?null:new Node(u,v,c.y);
        }
        // Exactly adjacent gables or none: no uninspected collision relaxation.
        // On a bend the junction may step a block while walls hold their line.
        boolean matchStreet(Lane lane,int side,int run,int along,int intendedFace,int previousHalf,int level,
                            int remaining,int used,long salt){
            if(remaining==0)return true;
            if(rowProbeBudget<=0)return false;
            boolean horizontal=lane.horizontal;int w=lane.width;
            for(int i=0;i<CLOSE_HOUSES.size();i++){
                int k=(i+Math.floorMod(salt,4))%4;
                if((used&(1<<k))!=0)continue;
                var bp=BlueprintCatalog.byId(CLOSE_HOUSES.get(k));
                if(bp==null||!bp.generates()||!bp.exactFamily(palette)||bp.beds<=0)continue;
                int next=previousHalf<0?along:along+run*(previousHalf+bp.w/2+1);
                int depth=bp.d;
                boolean twin=false;
                for(var b:buildings)
                    if(b.blueprint.equals(bp.id)){
                        int u=horizontal?next:intendedFace,v=horizontal?intendedFace:next;
                        if(Math.max(Math.abs(X(u,v)-b.x),Math.abs(Z(u,v)-b.z))<27){twin=true;break;}
                    }
                if(twin)continue;
                for(int faceShift:new int[]{0,-1,1}){
                    int face=intendedFace+faceShift;
                    int mid=face+side*(depth/2),back=face+side*(depth-1);
                    if(!(horizontal?oldLand(next,mid)&&oldLand(next,back)&&freeQuarterPoint(next,mid):
                        oldLand(mid,next)&&oldLand(back,next)&&freeQuarterPoint(mid,next)))continue;
                    for(int extension=0;extension<=3;extension++){
                        Node n=wayAt(next,face-side*(w+2+extension),horizontal);if(n==null)continue;
                        // Do not jump to some other street merely because its
                        // coordinate matches an extension of this lane.
                        boolean belongs=false;
                        for(var q:lane.nodes)if(horizontal?Math.abs(q.u-n.u)<=1&&Math.abs(q.v-n.v)<=w:
                                                    Math.abs(q.v-n.v)<=1&&Math.abs(q.u-n.u)<=w){belongs=true;break;}
                        if(!belongs||previousHalf>=0&&Math.abs(level-n.y)>2)continue;
                        if(--rowProbeBudget<0)return false;
                        var saved=ledger();int role=bp.roles[0];
                        if(countRole(role)>=roleLimit(role))role=TOWNHOUSE;
                        if(!plotAt(n,horizontal,side,w,new Lot(role,bp.w,bp.d,bp.w,true,bp.id),true,extension))continue;
                        var lot=buildings.getLast();
                        if((previousHalf<0||Math.abs(lot.y-level)<=2)&&
                            matchStreet(lane,side,run,next,face,bp.w/2,lot.y,remaining-1,used|(1<<k),mix(salt^k)))return true;
                        undo(saved);
                    }
                }
            }
            return false;
        }
        ArrayList<MerchantStart> merchantStarts(List<Lane> available){
            var choices=new ArrayList<MerchantStart>();var seen=new HashSet<String>();
            for(var lane:available){
                if(lane.nodes.size()<21)continue;
                boolean hx=lane.horizontal;
                for(int j=2;j<lane.nodes.size()-2;j+=2){
                    var n=lane.nodes.get(j);int along=localAlong(n.u,n.v,hx),normal=localAlong(n.u,n.v,!hx);
                    for(int side:new int[]{-1,1})for(int run:new int[]{-1,1}){
                        // Survey along this street: not just the first empty
                        // doormat, but the body and rear thirds of four plots.
                        int quality=0;boolean viable=true;int sampleY=Integer.MIN_VALUE;
                        for(int span:new int[]{0,8,16,24}){
                            int a=along+span*run,free=0;int min=10000,max=-10000;
                            boolean touched=false;
                            for(int off=-1;off<=1;off++)if(wayAt(a,normal+off,hx)!=null)touched=true;
                            for(int back:new int[]{5,9,13,16})for(int half:new int[]{-2,2}){
                                int u=hx?a+half:normal+side*back,v=hx?normal+side*back:a+half;
                                if(oldLand(u,v)&&freeQuarterPoint(u,v)){int y=local(u,v).ground;min=Math.min(min,y);max=Math.max(max,y);free++;}
                            }
                            if(span==0&&(free<5||!touched)){viable=false;break;}
                            if(free>=5&&touched&&max-min<=4){
                                quality+=5+free-(max-min);int center=(min+max)/2;
                                if(sampleY!=Integer.MIN_VALUE)quality-=Math.abs(center-sampleY);sampleY=center;
                            }
                        }
                        if(!viable||quality<23||!seen.add(n.u+":"+n.v+":"+hx+":"+side+":"+run))continue;
                        long tie=mix(seed^key(n.u,n.v)^side*7129^run*31);
                        int centre=along+run*12,mid=normal+side*9;
                        int d=history().oldTown().distance(hx?centre:mid,hx?mid:centre);
                        choices.add(new MerchantStart(n,lane,side,run,quality*2-d,tie));
                    }
                }
            }
            choices.sort(Comparator.comparingInt(MerchantStart::quality).reversed().thenComparingLong(MerchantStart::salt));
            return choices;
        }
        boolean merchantRun(List<Lane> available,int required,int budget){
            var choices=merchantStarts(available);
            rowProbeBudget=budget;
            for(var c:choices){
                var n=c.n;boolean hx=c.lane.horizontal;int along=localAlong(n.u,n.v,hx);
                int face=localAlong(n.u,n.v,!hx)+c.side*(c.lane.width+2);
                if(matchStreet(c.lane,c.side,c.run,along,face,-1,n.y,required,0,c.salt)){
                    merchantGroups++;
                    if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("leased row %d × %d near %d %d%n",merchantGroups,required,X(n.u,n.v),Z(n.u,n.v));
                    return true;
                }
                if(rowProbeBudget<=0)break;
            }
            return false;
        }
        // A truly exposed end receives windows/courtwork from the same
        // original model. Townhouses joined across their optical side never
        // receive a window into another house. Do not pierce a buried side.
        boolean knownFurniture(SettlementPiece b){
            return (b.role==LAMP||b.role==STREET_TREE)&&BlueprintCatalog.byId(b.blueprint)!=null;
        }
        boolean furnitureAtOpening(int wx,int wy,int wz){
            for(var group:List.of(buildings,fixtures))for(var obj:group){
                if(!knownFurniture(obj))continue;var bb=obj.getBoundingBox();
                if(wx<bb.minX()||wx>bb.maxX()||wz<bb.minZ()||wz>bb.maxZ())continue;
                int u=rx(wx-obj.x,wz-obj.z,-obj.r),v=rz(wx-obj.x,wz-obj.z,-obj.r),h=wy-obj.y;
                var bp=BlueprintCatalog.byId(obj.blueprint);
                if(h<=0&&bp.floor(u,v))return true;
                var col=bp.columns.get(BlueprintCatalog.key(u,v));
                if(col==null||h<col[0]||h>col[1])continue;
                for(int j=0;j<bp.blocks.length;j+=4)
                    if(bp.blocks[j]==u&&bp.blocks[j+1]==h&&bp.blocks[j+2]==v){
                        String nm=bp.palette[bp.blocks[j+3]].Name();
                        if(!nm.equals("minecraft:air")&&!nm.equals("minecraft:structure_void"))return true;
                    }
            }
            return false;
        }
        boolean openGable(SettlementPiece b,int side){
            var end=BlueprintCatalog.byId(MerchantFrontages.end(b.blueprint,side<0,side>0));
            if(end==null)return false;
            for(int v=1;v<b.d-1;v++)for(int dist=1;dist<=2;dist++){
                int u=side*(b.w/2+dist);
                int wx=b.x+rx(u,v,b.r),wz=b.z+rz(u,v,b.r);
                for(var o:buildings)if(b!=o&&!knownFurniture(o)&&protectedCell(o,wx,wz))return false;
                for(var o:fixtures)if(!knownFurniture(o)&&protectedCell(o,wx,wz))return false;
            }
            // Only inspect locations where the proposed treatment actually
            // puts a window or a door. A downhill view need not be flattened.
            for(int i=0;i<end.blocks.length;i+=4){
                int u=end.blocks[i],v=end.blocks[i+2],h=end.blocks[i+1];
                if(u!=side*(b.w/2))continue;
                String name=end.palette[end.blocks[i+3]].Name();
                boolean passage=name.endsWith("_door")||name.endsWith("_fence_gate");
                if(!passage&&!name.contains("glass"))continue;
                for(int d=1;d<=2;d++){
                    int wx=b.x+rx(u+side*d,v,b.r),wz=b.z+rz(u+side*d,v,b.r);var g=at(wx,wz);
                    Cell road=roads.get(key(wx,wz));int level=road==null?g.ground:road.y;
                    if(level>=b.y+h||passage&&h<=2&&(g.wet()||Math.abs(level-b.y)>1)
                            ||furnitureAtOpening(wx,b.y+h,wz)||passage&&h==1&&furnitureAtOpening(wx,b.y+2,wz))return false;
                }
            }
            return true;
        }
        // A high window can look over a lower wing or a bank, but never into
        // a neighbouring wall. Use the actual occupied source-column top, not
        // an entire 36-high piece box. Unknown geometry stays conservative.
        int upperObstruction(SettlementPiece own,int wx,int wz){
            int top=at(wx,wz).top;var street=roads.get(key(wx,wz));
            if(street!=null)top=Math.max(top,street.y);
            for(var group:List.of(buildings,fixtures))for(var other:group){
                if(other==own)continue;
                var bb=other.getBoundingBox();
                if(wx<bb.minX()||wx>bb.maxX()||wz<bb.minZ()||wz>bb.maxZ())continue;
                var bp=BlueprintCatalog.byId(other.blueprint);
                if(bp==null){top=Math.max(top,bb.maxY());continue;}
                int u=rx(wx-other.x,wz-other.z,-other.r),v=rz(wx-other.x,wz-other.z,-other.r);
                int[] col=bp.columns.get(BlueprintCatalog.key(u,v));
                if(col!=null)top=Math.max(top,other.y+col[1]);
                if(bp.floor(u,v))top=Math.max(top,other.y);
                // An apron may fill above the original surface, but never
                // above its owning threshold. Avoid punching glass into it.
                if(other.grade!=null)for(int j=0;j<other.grade.length;j+=4)
                    if(other.grade[j]==u&&other.grade[j+1]==v){top=Math.max(top,other.y);break;}
            }
            return top;
        }
        boolean upperGable(SettlementPiece b,int side){
            String marked=MerchantFrontages.end(b.blueprint,side<0?MerchantFrontages.UPPER:MerchantFrontages.CLOSED,side>0?MerchantFrontages.UPPER:MerchantFrontages.CLOSED);
            if(marked.equals(b.blueprint))return false;
            var bp=BlueprintCatalog.byId(marked);if(bp==null)return false;
            var cells=new ArrayList<int[]>();var skyline=new HashMap<Long,Integer>();
            java.util.function.IntBinaryOperator obstruction=(wx,wz)->skyline.computeIfAbsent(key(wx,wz),k->upperObstruction(b,wx,wz));
            for(int j=0;j<bp.blocks.length;j+=4){
                int u=bp.blocks[j],h=bp.blocks[j+1],v=bp.blocks[j+2];
                if(u!=side*(b.w/2)||!bp.palette[bp.blocks[j+3]].Name().contains("glass"))continue;
                if(h<5)return false; // this is a high-only alternative, no lower opening
                for(int d=1;d<=2;d++){
                    int wx=b.x+rx(u+d*side,v,b.r),wz=b.z+rz(u+d*side,v,b.r);
                    if(obstruction.applyAsInt(wx,wz)>=b.y+h)return false;
                }
                cells.add(new int[]{u,h,v});
            }
            // Require at least one unobstructed view from a street eye, not
            // merely unoccupied air between two parallel blind high walls.
            for(var p:cells)for(int depth=2;depth<=11;depth++)for(int across=-5;across<=5;across++){
                int u=p[0]+side*depth,v=p[2]+across;
                int wx=b.x+rx(u,v,b.r),wz=b.z+rz(u,v,b.r);
                Cell road=roads.get(key(wx,wz));if(road==null)continue;
                int steps=2*Math.max(depth,Math.abs(across));boolean free=true;
                for(int i=1;i<steps;i++){
                    double t=i/(double)steps;
                    int lu=(int)Math.round(p[0]+t*side*depth),lv=(int)Math.round(p[2]+t*across);
                    if(lu==p[0])continue;
                    int x=b.x+rx(lu,lv,b.r),z=b.z+rz(lu,lv,b.r);
                    double eye=(b.y+p[1]+.5)*(1-t)+(road.y+2.62)*t;
                    if(obstruction.applyAsInt(x,z)+1>eye){free=false;break;}
                }
                if(free)return true;
            }
            return false;
        }
        void finishMerchantEnds(){
            quarterPacking=true;
            try{
                for(int i=0;i<buildings.size();i++){
                    var b=buildings.get(i);if(!CLOSE_HOUSES.contains(b.blueprint))continue;
                    int west=openGable(b,-1)?MerchantFrontages.OPEN:upperGable(b,-1)?MerchantFrontages.UPPER:MerchantFrontages.CLOSED;
                    int east=openGable(b,1)?MerchantFrontages.OPEN:upperGable(b,1)?MerchantFrontages.UPPER:MerchantFrontages.CLOSED;
                    String id=MerchantFrontages.end(b.blueprint,west,east);
                    if(id.equals(b.blueprint)||BlueprintCatalog.byId(id)==null)continue;
                    buildings.set(i,SettlementPiece.blueprintBuilding(b.role,palette,b.x,b.y,b.z,b.w,b.d,b.r,b.seed,b.resident,b.grade,id));
                }
            }finally{quarterPacking=false;}
        }
        record BlockBid(Node from,int du,int dv,int stem,int xu,int xv,int score,long salt){}
        boolean closeThresholds;
        // A two-bank merchant close is tendered as a single piece of urban
        // design: four protected originals and two civic-culture supporting
        // trades, with the six independent homes sharing only boundaries.
        boolean compoundStreet(List<Lane> origin){
            if(CLOSE_HOUSES.stream().map(BlueprintCatalog::byId).anyMatch(b->b==null||!b.generates()||!b.exactFamily(palette)))return false;
            var bids=new ArrayList<BlockBid>();var seen=new HashSet<String>();
            for(var lane:origin)for(int j=2;j<lane.nodes.size()-2;j+=3){
                Node n=lane.nodes.get(j);
                for(int sign:new int[]{1,-1}){
                    int du=lane.horizontal?0:sign,dv=lane.horizontal?sign:0;
                    for(int stem:new int[]{0,7,13,19,25})for(int turn:new int[]{1,-1}){
                        if(stem==0&&turn<0)continue;
                        int xu=stem==0?du:dv*turn,xv=stem==0?dv:du*turn;
                        int startU=n.u+du*stem,startV=n.v+dv*stem;
                        if(!seen.add(startU+":"+startV+":"+xu+":"+xv))continue;
                        int midU=startU+xu*15,midV=startV+xv*15;
                        if(!oldLand(midU,midV))continue;
                        int score=0,fit=0;
                        for(int span:new int[]{5,13,21})for(int side:new int[]{-1,1}){
                            int a=startU+xu*span,b=startV+xv*span,lo=10000,hi=-10000,free=0;
                            for(int depth:new int[]{3,8,13})for(int cross:new int[]{-3,3}){
                                int u=a+xv*side*depth+xu*cross,v=b+xu*side*depth+xv*cross;
                                if(oldLand(u,v)&&freeQuarterPoint(u,v)){int g=local(u,v).ground;lo=Math.min(lo,g);hi=Math.max(hi,g);free++;}
                            }
                            if(free==6&&hi-lo<5){fit++;score+=4-(hi-lo);}
                        }
                        if(fit<5)continue;
                        long tie=mix(seed^key(midU,midV)^sign);
                        bids.add(new BlockBid(n,du,dv,stem,xu,xv,fit*25+score*2-stem-history().oldTown().distance(midU,midV)/2,tie));
                    }
                }
            }
            bids.sort(Comparator.comparingInt(BlockBid::score).reversed().thenComparingLong(BlockBid::salt));
            closeThresholds=true;
            try{
                int attempts=0;
                for(var bid:bids){
                    if(++attempts>72)break;
                    var base=ledger();var lead=bid.from;
                    if(bid.stem>0){
                        var stem=trace(lead.u,lead.v,bid.du,bid.dv,bid.stem,1,1,QUIET,0,false);
                        if(stem.size()<bid.stem){undo(base);continue;}lead=stem.getLast();
                    }
                    var spine=trace(lead.u,lead.v,bid.xu,bid.xv,30,1,0,CRAFT,0,false);
                    if(spine.size()<25||roads.size()<base.road+20){undo(base);continue;}
                    var lane=lanes.getLast();boolean horizontal=lane.horizontal;int along=localAlong(lead.u,lead.v,horizontal);
                    int normal=localAlong(lead.u,lead.v,!horizontal),run=bid.xu+bid.xv;
                    var street=ledger();
                    for(int variant=0;variant<8;variant++){
                        int shift=Math.floorMod(bid.salt+variant,4),flip=(variant<4?1:-1)*((bid.salt&4)==0?1:-1);
                        int main=0,counter=0;boolean[] originals=new boolean[4];
                        for(int bank=0;bank<2;bank++){
                            int side=bank==0?flip:-flip,next=along+run*(4+(variant%3));
                            for(int serial=0;serial<3;serial++){
                                int num=(shift+serial)%4;
                                String id=bank==0?CLOSE_HOUSES.get(num):serial==1?CLOSE_HOUSES.get((shift+3)%4):
                                    "v22_row_"+vernacular()+(serial==0?"_11":"_24");
                                var bp=BlueprintCatalog.byId(id);if(bp==null)break;
                                next+=run*(bp.w/2);
                                Node at=wayAt(next,normal,horizontal);boolean ok=false;
                                if(at!=null){
                                    int role=bp.roles[0];if(countRole(role)>=roleLimit(role))role=TOWNHOUSE;
                                    var lot=new Lot(role,bp.w,bp.d,bp.w,true,id);
                                    for(int e=0;e<=1;e++)if(plotAt(at,horizontal,side,1,lot,true,e)){ok=true;break;}
                                }
                                if(ok){
                                    if(bank==0)main++;else counter++;
                                    if(CLOSE_HOUSES.contains(id))originals[CLOSE_HOUSES.indexOf(id)]=true;
                                }
                                next+=run*(bp.w/2+1);
                            }
                        }
                        if(main==3&&counter>=2&&originals[0]&&originals[1]&&originals[2]&&originals[3]){
                            merchantGroups++;
                            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("two-bank medieval close %d+%d at %d %d%n",main,counter,X(lead.u,lead.v),Z(lead.u,lead.v));
                            return true;
                        }
                        undo(street);
                    }
                    undo(base);
                }
            }finally{closeThresholds=false;}
            return false;
        }
        record CloseMouth(Node n,Lane lane,int du,int dv,int run,int score,long tie){}
        void medievalQuarter(){
            var original=List.copyOf(lanes);
            var candidates=new ArrayList<CloseMouth>();var seen=new HashSet<Long>();
            for(var lane:original){
                for(int i=3;i<lane.nodes.size()-2;i+=4){
                    var n=lane.nodes.get(i);
                    for(int sign:new int[]{1,-1}){
                        int du=lane.horizontal?0:sign,dv=lane.horizontal?sign:0;
                        if(!seen.add(key(4*n.u+du,4*n.v+dv)))continue;
                        int good=0,reach=0,frontage=0;
                        for(int j=5;j<=53;j+=4){
                            int u=n.u+j*du,v=n.v+j*dv;
                            if(!oldLand(u,v))break;
                            if(!freeQuarterPoint(u,v)){if(j>12&&roadAt(u,v)!=null)reach=j;break;}
                            var g=local(u,v);if(Math.abs(g.ground-n.y)>2+j/3)break;
                            reach=j;
                            if(j<9)continue;
                            for(int flank:new int[]{-1,1}){
                                int fu=u+dv*flank*8,fv=v+du*flank*8;
                                if(!oldLand(fu,fv)||!freeQuarterPoint(fu,fv))continue;
                                var f=local(fu,fv);
                                if(Math.abs(f.ground-g.ground)<=2){good++;if(Math.abs(f.ground-g.ground)<=1)frontage++;}
                            }
                        }
                        if(reach>=17&&good>=3){
                            long tie=mix(seed^key(n.u+du*7,n.v+dv*7));
                            int distance=history().oldTown().distance(n.u,n.v);
                            candidates.add(new CloseMouth(n,lane,du,dv,reach,good*4+frontage-Math.min(115,distance),tie));
                        }
                    }
                }
            }
            candidates.sort(Comparator.comparingInt(CloseMouth::score).reversed().thenComparingLong(CloseMouth::tie));
            var mouths=new ArrayList<Node>();int tries=0,success=0,before=homes;
            quarterPacking=true;
            try{
                compoundStreet(original);
                if(!merchantRun(original,4,2300))merchantRun(original,3,1100);
                // Reserve access across the block before dwellings consume
                // all its frontage. Failed probes do not leave a yard paved.
                for(var proposal:candidates){
                    if(mouths.size()>=12||tries>=54)break;
                    Node n=proposal.n;
                    if(mouths.stream().anyMatch(a->Math.abs(a.u-n.u)+Math.abs(a.v-n.v)<17))continue;
                    if(!freeQuarterPoint(n.u+proposal.du*6,n.v+proposal.dv*6))continue;
                    tries++;
                    var oldRoads=new Long2ObjectLinkedOpenHashMap<>(roads);int b=buildings.size(),l=lanes.size();
                    int h=homes,cap=homeCapacity,inner=innerHomes,sec=secondaryHomes,c=civic,groupsBefore=merchantGroups;
                    int run=Math.min(proposal.run,23+Math.floorMod(proposal.tie,29));
                    var street=trace(n.u,n.v,proposal.du,proposal.dv,run,1,2,QUIET,
                            (int)Math.floorMod(proposal.tie,5)-2,false);
                    if(street.size()>=12){
                        var lane=lanes.getLast();
                        if(merchantGroups<3&&!merchantRun(List.of(lane),4,480))merchantRun(List.of(lane),3,220);
                        lineQuarterStreet(lane,10);
                        if(homes>=h+2&&roads.size()>=oldRoads.size()+15){
                            mouths.add(n);success+=homes-h;continue;
                        }
                    }
                    roads.clear();roads.putAll(oldRoads);
                    while(buildings.size()>b)buildings.removeLast();
                    while(lanes.size()>l)lanes.removeLast();
                    homes=h;homeCapacity=cap;innerHomes=inner;secondaryHomes=sec;civic=c;merchantGroups=groupsBefore;
                }
                // Actually develop the remaining front faces rather than
                // leaving the old precinct as a few houses beside long roads.
                var ordered=new ArrayList<>(original);
                ordered.sort(Comparator.comparingInt(lane->{
                    int d=999;for(var n:lane.nodes)if(oldLand(n.u,n.v))d=Math.min(d,history().oldTown().distance(n.u,n.v));return d;
                }));
                for(var lane:ordered)lineQuarterStreet(lane,22);
            }finally{quarterPacking=false;}
            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("old precinct: %d connected closes / %d close / %d total new homes%n",mouths.size(),success,homes-before);
        }
        // Open a close in historically old territory only when the exact
        // native parcel/grade solver finds at least two inhabited thresholds.
        void oldCloseGrowth(){
            var h=history();var fronts=new ArrayList<WardFront>();
            var surveyed=new HashSet<Long>();
            for(var lane:List.copyOf(lanes))for(int j=3;j<lane.nodes.size()-3;j+=2){
                Node n=lane.nodes.get(j);if(distance(n)<radius+3)continue;
                for(int side:new int[]{1,-1}){
                    int du=lane.horizontal?0:side,dv=lane.horizontal?side:0;
                    int u=n.u+du*12,v=n.v+dv*12;
                    if(h.wardAt(u,v)!=SettlementHistory.Ward.OLD||h.oldTown().distance(u,v)>60)continue;
                    if(!surveyed.add(key(n.u*2+(lane.horizontal?0:1),n.v*2+(side==1?0:1))))continue;
                    int free=0;
                    for(int run:new int[]{5,10,16,22})for(int cross:new int[]{-5,0,5}){
                        int a=n.u+du*run+(lane.horizontal?cross:0),b=n.v+dv*run+(lane.horizontal?0:cross);
                        if(h.wardAt(a,b)!=SettlementHistory.Ward.OLD)continue;
                        int wx=X(a,b),wz=Z(a,b);var col=local(a,b);
                        if(within(wx,wz)&&!col.wet()&&Math.abs(col.ground-n.y)<=Math.max(3,run/3)&&
                           !reserved(wx,wz)&&roadAt(a,b)==null&&!fields.containsKey(key(wx,wz)))free++;
                    }
                    if(free>=7)fronts.add(new WardFront(n,lane,side,free,mix(seed^key(n.u,n.v)^side)));
                }
            }
            fronts.sort(Comparator.comparingInt((WardFront f)->h.oldTown().distance(f.n.u,f.n.v)-f.free*3)
                .thenComparingLong(WardFront::tie));
            int added=0,tried=0,laneCount=0;
            var mouths=new ArrayList<Node>();
            for(var f:fronts){
                if(added>=12||laneCount>=4||++tried>36)break;
                if(mouths.stream().anyMatch(n->Math.abs(n.u-f.n.u)+Math.abs(n.v-f.n.v)<11))continue;
                int du=f.lane.horizontal?0:f.side,dv=f.lane.horizontal?f.side:0;
                var roadBackup=new Long2ObjectLinkedOpenHashMap<>(roads);int laneBefore=lanes.size(),buildingBefore=buildings.size();
                int h0=homes,c0=homeCapacity,i0=innerHomes,s0=secondaryHomes,civic0=civic;
                int len=20+Math.floorMod(f.tie,9);
                var way=trace(f.n.u,f.n.v,du,dv,len,1,4,QUIET,signedCurve(f.tie,3));
                if(way.size()>=10)for(int side:new int[]{1,-1})for(int j=4;j<way.size()-2;j+=3){
                    Node n=way.get(j);int u=n.u+(du!=0?0:side*9),v=n.v+(du!=0?side*9:0);
                    if(h.wardAt(u,v)!=SettlementHistory.Ward.OLD||h.oldTown().distance(u,v)>60)continue;
                    if(streetHouse(n,du!=0,side,1,new Lot(TOWNHOUSE,7,9,10,true,""),true))j+=3;
                }
                if(homes-h0>=2 && roads.size()-roadBackup.size()>=8){
                    added+=homes-h0;laneCount++;mouths.add(f.n);continue;
                }
                roads.clear();roads.putAll(roadBackup);while(lanes.size()>laneBefore)lanes.removeLast();while(buildings.size()>buildingBefore)buildings.removeLast();
                homes=h0;homeCapacity=c0;innerHomes=i0;secondaryHomes=s0;civic=civic0;
            }
            if(Boolean.getBoolean("terra.plan.debug"))System.err.println("historical close "+laneCount+" lanes, "+added+" households");
        }
        boolean publicSeats(){
            landmark("place_covered_market",MARKET,29,79);
            if(!landmark("place_promenade_park",PARK,64,108))return false;
            return landmark("place_fountain_square",FOUNTAIN,22,93);
        }
        Optional<Result> dispersedCapitalPlan(){
            // "Metropolitan" controls radius and lot density, not the public
            // claim of 350+ residences. Under that threshold this is a seat.
            metropolitan=true;dispersedSeat=true;kind=SettlementKind.CAPITAL;
            var heritage=history();int y=at(x,z).ground;
            if(!createSquare(y))return Optional.empty();
            var east=cityArm(0,112,2,TRADE,5131,6);
            var west=cityArm(2,106,2,TRADE,5132,4);
            var north=feeder(heritage.exchange().u()>0?east:west,-1,5133);
            var south=feeder(heritage.exchange().u()>0?west:east,1,5134);
            if(east.size()+west.size()+north.size()+south.size()<167)return Optional.empty();
            // The church or old close anchors the settlement. A council seat
            // and exchange belong to a different ledge or accessible road.
            boolean abbey=dispersedCommission(civicDesign("v07_24_cathedral"),CHAPEL,heritage.oldTown(),85);
            boolean courtly=heritage.charter()==SettlementHistory.Charter.CROWN||heritage.charter()==SettlementHistory.Charter.MARCH;
            int institution=courtly?PARLIAMENT:GUILDHALL;
            boolean body=dispersedCommission(civicDesign(courtly?"v07_24_palace":"v07_24_exchange"),institution,heritage.exchange(),85);
            if(!abbey&&!body)return Optional.empty();
            if(!abbey&&!landmark("v07_10_grand_cathedral",CHAPEL,30,87)&&
                !landmark("v07_10_civic_cathedral",CHAPEL,30,87))return Optional.empty();
            if(!body&&!landmark("civic_town_hall",GUILDHALL,34,85))return Optional.empty();
            if(!dispersedCommission(civicDesign("v07_24_court"),COURT,heritage.exchange(),40))
                landmark("civic_courthouse",COURT,42,99);
            // Give the fourth commission its own street-facing site. An extra
            // royal palace has no claim on a bog or an occupied trading lane.
            if(courtly)dispersedCommission(civicDesign("v07_24_exchange"),GUILDHALL,heritage.workyard(),40);
            else dispersedCommission(civicDesign("v07_24_palace"),PARLIAMENT,heritage.oldTown(),40);
            if(countRole(GUILDHALL)==0)landmark("civic_town_hall",GUILDHALL,33,90);
            boolean merchantCity=CLOSE_HOUSES.stream().map(BlueprintCatalog::byId)
                    .allMatch(p->p!=null&&p.generates()&&p.exactFamily(palette));
            if(merchantCity){
                if(!publicSeats())return Optional.empty();
                medievalQuarter();
            }
            for(int q=0;q<4;q++){
                int sx=q%2==0?1:-1,sv=q<2?1:-1,salt=5200+q*61;
                var avenue=sx>0?east:west;var branch=sv>0?south:north;
                var a=nearCoordinate(avenue,true,sx*(59+offset(salt,9)));
                if(a!=null)trace(a.u,a.v,0,sv,69+offset(salt+1,11),1,4,CRAFT,signedCurve(salt,4));
                var b=nearCoordinate(branch,false,sv*(46+offset(salt+2,9)));
                if(b!=null)trace(b.u,b.v,sx,0,77+offset(salt+3,11),1,5,QUIET,signedCurve(salt+3,4));
                if(!avenue.isEmpty()&&!branch.isEmpty())ward(avenue,branch,sx,sv,47+offset(salt+6,7),39+offset(salt+4,7),salt+9,false);
            }
            historicalStreets();outerBoroughs();
            if(!merchantCity&&!publicSeats())return Optional.empty();
            croftGround();outskirts();farmland();
            if(fields.size()<120){if(Boolean.getBoolean("terra.plan.debug"))System.err.println("dispersed farmland="+fields.size());return Optional.empty();}
            historicalWalk();
            int original=homes;
            expandDistricts(true);
            int annexed=homes-original;
            marketFronts();marketTrades();pairedFronts(4);
            int cap=211+annexed;
            // Reserve actual middle-band street fronts before the later
            // metro streets. Wider plot selection needn't sacrifice a whole
            // inhabited nursery of households to speculative infill.
            squareNeighbours(6);
            if(!merchantCity)oldCloseGrowth();
            for(var lane:List.copyOf(lanes))frontage(lane,true,cap);
            infill(Math.min(cap,buildings.size()+8),true);
            for(var lane:List.copyOf(lanes))frontage(lane,false,cap);
            infill(cap,false);
            if(Boolean.getBoolean("terra.plan.debug"))System.err.println("dispersed precheck "+homes+" households; "+innerHomes+" inner; court="+countRole(COURT)+" guild="+countRole(GUILDHALL)+" fields="+fields.size());
            if(homes<85||innerHomes<35||countRole(COURT)==0||countRole(GUILDHALL)==0)return Optional.empty();
            var residentSectors=new HashSet<Integer>();
            for(var b:buildings)if(b.resident&&Math.abs(b.x-x)+Math.abs(b.z-z)>60)
                residentSectors.add((b.x>=x?1:0)+(b.z>=z?2:0));
            if(residentSectors.size()<3)return Optional.empty();
            growPlain();
            expandDistricts(false);
            trimUnusedTips();inheritedLanding();tradeYards();pavedFrontages();streetLights();streetTrees();finishMerchantEnds();
            if(!connected()||fixtures.stream().noneMatch(b->b.role==LAMP))return Optional.empty();
            return finishPlan(y);
        }
        boolean report(boolean ok,String what){if(!ok&&Boolean.getBoolean("terra.plan.debug"))System.err.println("capital rejected: "+what+"; homes="+homes+" fields="+fields.size());return ok;}
        Optional<Result> capitalPlan(){
            metropolitan=true;kind=SettlementKind.CAPITAL;
            if(!report(civicSquare(),"forum")||!report(capitalRoads(),"exits"))return Optional.empty();
            // Public gardens and a roofed weekly market on the cross streets.
            if(!report(countRole(PARK)>0||landmark("place_promenade_park",PARK,78,112),"park"))return Optional.empty();
            reserveHeritageAddresses();
            landmark("place_covered_market",MARKET,69,104);
            outskirts();
            if(!report(countRole(EDGE_COTTAGE)>=6&&fields.size()>=300,"croft "+countRole(EDGE_COTTAGE)))return Optional.empty();
            historicalWalk();
            fillCapital(1);
            // Try the other parity along the same streets before fallback.
            if(homes<202)fillCapital(2);
            // Populate the retained streets before comparing a walled council
            // town with the 175-home monumental category. Do not grant the
            // category to a half-empty cross just because it has monuments.
            if(homes<202){
                var surveyed=new ArrayList<>(lanes);
                surveyed.sort(Comparator.comparingInt(l->zone(l.nodes.get(l.nodes.size()/2))));
                int serial=0;
                boolean priorPacking=quarterPacking;
                try{
                    quarterPacking=true;
                    for(var lane:surveyed)if(lane.district!=EDGE&&lane.nodes.size()>8)longFronts(lane,235,serial++*197);
                    if(homes<202)closeGaps(218);
                }finally{quarterPacking=priorPacking;}
            }
            if(homes<175)expandDistricts(true);
            expandDistricts(false);
            if(!report(homes>=175&&innerHomes>=40,"housing "+innerHomes))return Optional.empty();
            inheritedLanding();tradeYards();pavedFrontages();streetLights();streetTrees();
            if(!connected()||fixtures.stream().noneMatch(b->b.role==LAMP))return Optional.empty();
            return finishPlan(at(x,z).ground);
        }
        Optional<Result> build() {
            if(initialCharterKind==null)initialCharterKind=kind;
            if(broadPlain()){
                // Keep a failed site atomic. Reuse only the terrain cache.
                var special=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shoreSide,false);
                special.regionalIdentity=regionalIdentity;special.charter=history();
                var candidate=special.capitalPlan();
                if(candidate.isPresent())return candidate;
                // The distributed seat gets a clean graph; a failed ceremonial
                // forum never donates a half-paved plaza or a sunken foundation.
                var stepped=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shoreSide,false);
                stepped.regionalIdentity=regionalIdentity;stepped.charter=history();
                var dispersed=stepped.dispersedCapitalPlan();
                if(dispersed.isPresent())return dispersed;
                // The broad geography is rotation-independent. One institution
                // can fit lengthways along a ledge when it cannot face the first
                // survey axis. Do this before falling through to an ordinary town.
                int other=1-axis,wetPlus=0,wetMinus=0;
                for(int d:new int[]{16,24,36,48})for(int u:new int[]{-18,0,18}){
                    if(at(x+rx(u,d,other),z+rz(u,d,other)).wet())wetPlus++;
                    if(at(x+rx(u,-d,other),z+rz(u,-d,other)).wet())wetMinus++;
                }
                if(Math.max(wetPlus,wetMinus)<3){
                    var across=new Planner(terrain,x,z,tier,other,heights,palette,seed,0,false);
                    across.regionalIdentity=regionalIdentity;
                    var turned=across.dispersedCapitalPlan();
                    if(turned.isPresent())return turned;
                }
            }
            int y=at(x,z).ground;
            if(!createSquare(y))return Optional.empty();
            if (city()) {
                cityStreets();
                if (fortified() && !ring()) {
                    if(Boolean.getBoolean("terra.plan.debug")) System.err.println("fort decline "+seed+" castle="+countRole(CASTLE)+" completed_sections="+fixtures.size());
                    // A difficult bank/ridge may accommodate the entirely
                    // self-contained courtyard and keep without accommodating
                    // a 500-block curtain. Keep that real street-front nucleus
                    // and let the settlement grow outside it. Never place
                    // isolated wall pieces or level the shore to close a loop.
                    boolean castleWard=countRole(CASTLE)>0&&circuit().setting!=FortressSurvey.Setting.INLAND;
                    kind=shoreSide==0?SettlementKind.TRADE_CITY:SettlementKind.HARBOUR;
                    if(!castleWard){
                        fixtures.clear(); roads.clear(); lanes.clear(); wardRoutes.clear(); buildings.clear();
                        homes=homeCapacity=innerHomes=secondaryHomes=civic=0;
                        if(!createSquare(y))return Optional.empty();
                        cityStreets();
                    }
                }
            } else organicStreets();
            historicalStreets();
            // Reserve a viable waterfront before residential lots occupy the shore.
            waterside();
            if(!fortified())shore();
            // Reserve real inhabited openings on the market's perimeter first.
            // A long chapel/cloth hall may take the next block, not the whole square.
            reserveHeritageAddresses();
            if(city() && curatedDistrict) squareNeighbours(4);
            publicLots(y);
            if(bigCity()&&!fortified())outerBoroughs();
            reserveFields();
            if(city())historicalWalk();
            if(compactFabric){inheritedLandmarks();firstBurgages();}
            if(city()&&!conservative){throughCloses();pairedFronts(7);squareNeighbours(4);}
            // Start the compact old town at actual central frontages after
            // reserving civic buildings. Subsequent residential lanes grow
            // outward rather than letting an outer avenue use the whole budget.
            if(city()&&!conservative)infill(Math.min(kind.budget(tier,mix(seed^0x8531L))-16,buildings.size()+9),true);
            // Dense central frontages are filled first; side streets receive
            // trades and residential courts; the outer districts remain sparse.
            int cap=(bigCity()?145:kind.budget(tier,mix(seed^0x8531L)))+firstBurgageHomes;
            if(city()&&buildings.stream().anyMatch(b->b.blueprint.startsWith(Chronicle.PREFIX)))cap+=3;
            for(Lane lane:List.copyOf(lanes))frontage(lane,true,tier>=2?cap-(tier==3?12:7):cap);
            infill(tier>=2?Math.min(cap-(tier==3?10:5),buildings.size()+10):Math.min(cap,buildings.size()+4),true);
            for(Lane lane:List.copyOf(lanes))frontage(lane,false,cap);
            infill(cap,false);
            if(!city() || conservative)expandDistricts(cap);
            else if(fortified() || buildings.size()<43 || homes<20 || innerHomes<8){
                // On a tight site, open a little inhabited court rather than
                // discard the ward for an unrelated grid. expandDistricts
                // only keeps a lane if it serves at least two NEW households.
                expandDistricts(Math.min(cap,buildings.size()+(fortified()?15:10)));
            }
            if(tier>=2){
                infill(Math.min(cap,buildings.size()+(tier==3?5:3)),true);
                if(tier==3)infill(Math.min(cap,buildings.size()+3),false);
            }
            // A city on a narrow bank used to be rejected BEFORE its surveyed
            // frontage infill ever ran. Use its already-built streets first.
            // No new platform/street and no weaker foundation/door rules.
            if(city()&&!fortified()&&(homes<30||buildings.size()<42)){
                int before=homes,limit=Math.min(48,homes+17),i=0;
                var near=new ArrayList<>(lanes);
                near.removeIf(l->l.district==EDGE||l.nodes.size()<8);
                near.sort(Comparator.comparingInt(l->zone(l.nodes.get(l.nodes.size()/2))));
                boolean packing=quarterPacking;
                try{
                    quarterPacking=true;
                    for(var lane:near){if(++i>9||homes>=limit)break;longFronts(lane,limit,i*41);}
                    if(homes<limit)closeGaps(limit);
                }finally{quarterPacking=packing;}
                if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("bank frontage existing streets: %d → %d households%n",before,homes);
            }
            int minimum=new int[]{2,4,8,14}[tier],capacity=new int[]{2,5,10,19}[tier];
            if(!oldLayout() && homes<minimum+3 && tier>=2){
                // Complete a inhabited neighbourhood on a constrained site
                // before considering any additional ornamental plots.
                infill(Math.min(cap,buildings.size()+minimum+3-homes),true);
                if(homes<minimum+1)infill(Math.min(cap,buildings.size()+minimum+3-homes),false);
            }
            if(homes<minimum||homeCapacity<capacity||tier>=2&&(innerHomes<(tier==3?6:3)||secondaryHomes<(tier==3?5:3)||civic==0)){
                if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("tier%d reject homes%d cap%d inner%d secondary%d civic%d buildings%d%n",tier,homes,homeCapacity,innerHomes,secondaryHomes,civic,buildings.size());
                return Optional.empty();
            }
            if(tier==3){
                long inner50=buildings.stream().filter(b->b.resident&&Math.max(Math.abs(b.x-x),Math.abs(b.z-z))<=CORE).count();
                if(inner50<5){if(Boolean.getBoolean("terra.plan.debug"))System.err.println("city rejects inner50="+inner50);return Optional.empty();}
                if(city()){
                    // Do not discard an entire inhabited hill town because a
                    // 15x17 formal garden or a courthouse could not fit. The
                    // monumental capital still requires all four institutions.
                    int publicCount=0;for(int role:new int[]{GUILDHALL,CHAPEL,COURT,PARK,FOUNTAIN,CASTLE})
                        if(countRole(role)>0)publicCount++;
                    if(publicCount<3||countRole(GUILDHALL)+countRole(CHAPEL)+countRole(CASTLE)==0)return Optional.empty();
                }
            }
            if(tier==3&&buildings.size()<(city()?(shoreSide!=0?conservative?32:29:fortified()?conservative?32:27:38):(shoreSide!=0?24:27))){if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("tier3 city size reject B%d H%d%n",buildings.size(),homes);return Optional.empty();}
            if(tier>=2){
                double[] density=density();
                // A plaza or a park leaves open ground at the centre. Check
                // both central bands together against the outskirts.
                if(!legacyArchitecture ? density[0]<.16 || density[1]<.14 || density[0]+density[1]<density[2]*(conservative?(city()?1.45:2.35):city()?1.65:2.15)
                    : density[0]<density[1]*(shoreSide!=0?.87:.93)||density[1]<density[2]*1.12||density[0]<density[2]*1.35){
                    if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("tier%d density reject %s homes%d buildings%d%n",tier,Arrays.toString(density),homes,buildings.size());
                    return Optional.empty();
                }
            }
            if(alpine!=AlpineSiting.Profile.NONE&&tier>=1)alpineLandmarks();
            farmland();
            growPlain();
            expandDistricts(false);
            if (!fortified()) trimUnusedTips();
            if(!connected())return Optional.empty();
            upgradePriorLots();
            workyardReuse();
            inheritedLanding();
            tradeYards();
            pavedFrontages();
            streetLights();
            streetTrees();
            if(city()&&(fixtures.stream().noneMatch(f->f.role==LAMP)||fixtures.stream().noneMatch(f->f.role==STREET_TREE)))return Optional.empty();
            return finishPlan(y);
        }
        /** The road and the building cannot both cut the same spare apron
         * column. On normal seed 12345 the town hall shaved off the top of
         * a two-cell lane: its actual blueprint has no block at either spot.
         * Hand the empty apron to the pavement; never clip an authored block. */
        void protectPublicPavement(){
            for(int i=0;i<buildings.size();i++){
                var b=buildings.get(i);if(b.grade==null||b.grade.length==0||b.blueprint.isEmpty())continue;
                var bp=BlueprintCatalog.byId(b.blueprint);if(bp==null)continue;int n=0;int[] keep=null;
                for(int j=0;j<b.grade.length;j+=4){
                    int u=b.grade[j],v=b.grade[j+1];Cell c=roads.get(key(b.x+rx(u,v,b.r),b.z+rz(u,v,b.r)));
                    // A wall, protruding step or porch deck, even below an
                    // awning, remains the building's own responsibility.
                    int[] col=bp.columns.get(BlueprintCatalog.key(u,v));
                    if(c!=null&&c.style<TerrainWorks.BRIDGE&&!bp.floor(u,v)&&
                       (col==null||b.y+col[0]>c.y+3)){
                        if(keep==null){keep=Arrays.copyOf(b.grade,b.grade.length);n=j;}continue;
                    }
                    if(keep!=null){System.arraycopy(b.grade,j,keep,n,4);n+=4;}
                }
                if(keep!=null){var rep=SettlementPiece.blueprintBuilding(b.role,palette,b.x,b.y,b.z,b.w,b.d,b.r,b.seed,b.resident,Arrays.copyOf(keep,n),bp.id);rep.roofFinish=b.roofFinish;buildings.set(i,rep);}
            }
        }
        // A different chimney height must not change the neighbourhood chosen
        // by the massing/spacing optimiser. Keep the 0.27 parcel and entry, then
        // select its 28 edition before pavement, lamp and garden surveys. An
        // existing saved start still resolves its original, immutable ID.
        // Bound to the selected city only: failed and alternate plans are never densified.
        BoroughParcels denseLand; boolean densePacking,burgage38,edition38,curateJetty;int denseAttempts;
        boolean denseAddress(int u,int v){
            // Radius here is a target for HOUSE INFILL, never the outer boundary of a town.
            int r=u*u+v*v;if(r>82*82||r<Math.max(4,radius-3)*Math.max(4,radius-3))return false;
            if(metropolitan&&zone(new Node(u,v,0))>102)return false;
            return r<60*60||history().wardAt(u,v)!=SettlementHistory.Ward.CROFT;
        }
        List<BlueprintCatalog.Blueprint> smallFronts;
        List<BlueprintCatalog.Blueprint> denseStock(){
            if(smallFronts==null){var pool=new ArrayList<BlueprintCatalog.Blueprint>();
                for(int j=0;j<28;j++){var b=BlueprintCatalog.byId("v28_row_"+vernacular()+"_"+(j<10?"0":"")+j);
                    if(b!=null&&b.generates()&&b.beds>0&&b.w>=5&&b.w<=9&&b.d>=7&&b.d<=13&&residential(b.roles[0]))pool.add(b);}
                if(edition38)for(int num=0;num<8;num++){var longHouse=BlueprintCatalog.byId("v38_deep_close_"+vernacular()+"_"+num);if(longHouse!=null&&longHouse.generates()&&longHouse.beds>0)pool.add(longHouse);}
                for(int num=0;num<8;num++){var small=BlueprintCatalog.byId("v37_close_"+vernacular()+"_"+num);if(small!=null&&small.generates()&&small.beds>0)pool.add(small);}
                smallFronts=List.copyOf(pool);
            }return smallFronts;
        }
        BlueprintCatalog.Blueprint ballot(List<BlueprintCatalog.Blueprint> list,int k,long salt){
            int index=Math.floorMod(k+(int)salt,list.size()),offset=list.size()-8;
            // Do not always give the first shallow shape the first refusal when all
            // deeper forms fail. 8 town-local addresses share one palette but turn
            // over their plan, ridgeline and front independently, with an odd permutation.
            if(index>=offset&&offset>=0){long draw=mix(salt^0x726f6f66735fL);
                index=offset+(int)(((index-offset)*(1+2*((draw>>>9)&3))+(draw>>>24))&7);}
            return list.get(index);
        }
        final HashSet<Long> lostBids=new HashSet<>();
        boolean denseDoor(Node street,boolean hx,int side,int gap,BlueprintCatalog.Blueprint bp){
            if(denseAttempts>=11000||!denseAddress(street.u,street.v))return false;
            int fu=street.u+(hx?0:side*gap),fv=street.v+(hx?side*gap:0),fx=X(fu,fv),fz=Z(fu,fv);
            int rot=(axis+(hx?(side>0?0:2):(side>0?3:1)))&3;
            if(!denseLand.fits(fx,fz,rot,bp)||roadAt(street.u,street.v)==null)return false;
            if(bp.roles[0]==FISHERY&&!nearWater(street))return false;
            int near=0;for(var h:buildings)if(Math.abs(h.x-fx)+Math.abs(h.z-fz)<29&&h.blueprint.equals(bp.id)){
                if(Math.abs(h.x-fx)+Math.abs(h.z-fz)<12||++near>=2)return false;}
            for(int t=1;t<gap;t++){int u=street.u+(hx?0:side*t),v=street.v+(hx?side*t:0);if(denseLand.groundBlocked(X(u,v),Z(u,v)))return false;}
            long loc=(fu+160L)|((fv+160L)<<9)|((long)rot<<18)|((long)gap<<20)|((long)(bp.id.hashCode())<<24);
            if(!lostBids.add(loc))return false;
            denseAttempts++;
            int role=bp.roles[0];if(role!=TOWNHOUSE&&role!=EDGE_COTTAGE&&countRole(role)>=roleLimit(role))
                role=bp.role(TOWNHOUSE)?TOWNHOUSE:offerRole(bp,TOWNHOUSE,true,street);
            if(role<0)return false;
            var lot=new Lot(role,bp.w,bp.d,bp.w+1,true,bp.id);
            if(!plotAt(street,hx,side,gap-2,lot,true,0))return false;
            var built=buildings.getLast();denseLand.claim(built);return true;
        }
        // Start on a real gable end. Offer a compatible house two doors along the
        // same frontage, not 'the nearest blank cell'; run turns and setbacks can be interrupted.
        boolean tightenEnd(SettlementPiece own,int side,long salt){
            int rot=own.r,relative=(rot-axis)&3;boolean hx=(relative&1)==0;int outward=hx?rz(0,1,relative):rx(0,1,relative);
            var stock=denseStock();if(stock.isEmpty())return false;// Narrow and wide addresses alternate; identical neighbouring forms are discouraged.
            for(int k=0;k<stock.size();k++){
                var bp=ballot(stock,k,salt);if(bp.id.equals(own.blueprint))continue;
                for(int interval:new int[]{0,1,2})for(int setback:new int[]{0,1,-1,2,-2}){
                    int sp=own.w/2+bp.w/2+1+interval,fx=own.x+rx(side*sp,setback,rot),fz=own.z+rz(side*sp,setback,rot);
                    if(!denseLand.fits(fx,fz,rot,bp))continue;
                    for(int t:burgage38?new int[]{1,2,3,4,5,6}:new int[]{2,3,4,5,6}){
                        int sx=fx+rx(0,-t,rot),sz=fz+rz(0,-t,rot);Cell c=roads.get(key(sx,sz));
                        if(c==null||c.style<0||c.style>2||Math.abs(c.y-own.y)>2)continue;
                        Node n=new Node(rx(sx-x,sz-z,-axis),rz(sx-x,sz-z,-axis),c.y);
                        if(denseDoor(n,hx,outward,t,bp))return true;
                    }
                }
            }return false;
        }
        record InfillBid(Node n,boolean horizontal,int side,int score,long salt){}
        // A lane in the final road mask can have no surviving parent Lane (an inherited
        // alley, or a joined-out trace). Look at the actual outside of every developed street.
        List<InfillBid> innerFronts(int depth){
            var r=new ArrayList<InfillBid>();int[] du0={1,0,-1,0},dv0={0,1,0,-1};
            for(var c:roads.values()){
                if(c.style<0||c.style>2)continue;
                int u0=rx(c.x-x,c.z-z,-axis),v0=rz(c.x-x,c.z-z,-axis);
                if(!denseAddress(u0,v0))continue;
                for(int d0=0;d0<4;d0++){
                    int du=du0[d0],dv=dv0[d0];if(roadAt(u0+du,v0+dv)!=null)continue;
                    int score=0,st=0,lo=Integer.MAX_VALUE,hi=Integer.MIN_VALUE,inside=0;
                    for(int t=1;t<=depth;t++){
                        int u=u0+du*t,v=v0+dv*t,wx=X(u,v),wz=Z(u,v);var h=local(u,v);
                        if(h.wet()||fields.containsKey(key(wx,wz))||denseLand.blocked(wx,wz)||roadAt(u,v)!=null)break;
                        lo=Math.min(lo,h.ground);hi=Math.max(hi,h.ground);if(hi-lo>4)break;st=t;
                        if(depth>12&&t>=5&&(t%5)==0){
                            for(int side:new int[]{-1,1}){
                                boolean ok=true;
                                for(int j:new int[]{2,5,8,11})for(int a:new int[]{-2,0,2}){
                                    int U=u+dv*side*j+du*a,V=v+du*side*j+dv*a;int X=X(U,V),Z=Z(U,V);
                                    if(denseLand.blocked(X,Z)||roadAt(U,V)!=null||local(U,V).wet()||fields.containsKey(key(X,Z)))ok=false;
                                }if(ok)inside++;
                            }
                        }
                    }
                    if(st<depth-2)continue;
                    Node n=new Node(u0,v0,c.y);int dist=distance(n);if(depth>12&&inside<2)continue;
                    boolean near=false;for(int lateral=3;lateral<=11&&!near;lateral+=2)for(int hs:new int[]{-1,1}){
                       int U=u0+du*5+dv*hs*lateral,V=v0+dv*5+du*hs*lateral;if(denseLand.lived(X(U,V),Z(U,V))){near=true;break;}}
                    score=(depth>12?inside*32:0)+(near?12:0)+10-Math.abs(40-dist)/3-(hi-lo)*3;
                    long salt=mix(seed^key(u0*4+du,v0*4+dv));r.add(new InfillBid(n,du==0,du+dv,score,salt));
                }
            }
            r.sort(Comparator.comparingInt(InfillBid::score).reversed().thenComparingLong(InfillBid::salt));return r;
        }
        boolean offerCompact(Node n,boolean hx,int side,long salt){
            var stock=denseStock();var ordered=new ArrayList<BlueprintCatalog.Blueprint>();
            if(edition38){ordered.addAll(stock);ordered.sort(Comparator.comparingInt((BlueprintCatalog.Blueprint bp)->bp.floor_mask.length*3+(int)(mix(salt^bp.id.hashCode())&63)).reversed());}
            else for(int k=0;k<stock.size();k++)ordered.add(ballot(stock,k,salt));
            for(var bp:ordered){if(burgage38&&denseDoor(n,hx,side,1,bp))return true;if(denseDoor(n,hx,side,2,bp))return true;
                if(denseDoor(n,hx,side,3,bp))return true;
            }return false;
        }
        /** Build FROM a viable cluster, then find its connection to the street.
         * A narrow mouth, bend or nondescript rear wall should not prevent a deep urban
         * parcel from being inhabited. This map never poses as a substitute for the final
         * exact floor, roof, support, terrain & door survey. */
        final class Weave {
            static final int E=177,O=88;
            final boolean[] free=new boolean[E*E],walk=new boolean[E*E];
            final int[] ys=new int[E*E],parent=new int[E*E],distance=new int[E*E],pref=new int[(E+1)*(E+1)];
            int at(int u,int v){return u+O+(v+O)*E;}
            int sum(int a,int b,int c,int d){int u=a+O,v=b+O,U=c+O+1,V=d+O+1;
                return pref[V*(E+1)+U]-pref[v*(E+1)+U]-pref[V*(E+1)+u]+pref[v*(E+1)+u];}
            boolean site(int cu,int cv,boolean hx,int side,int width,int depth){
                int du=hx?0:side,dv=hx?side:0;
                int gap=burgage38?1:2;int a=cu+du*gap,b=cv+dv*gap,c=a+du*(depth-1),d=b+dv*(depth-1),h=width/2;
                return sum(Math.min(a,c)-(hx?h:0),Math.min(b,d)-(hx?0:h),Math.max(a,c)+(hx?h:0),Math.max(b,d)+(hx?0:h))==0;
            }
            Weave(){
                Arrays.fill(distance,1000);Arrays.fill(parent,-1);int[] queue=new int[E*E];int tail=0,head=0;
                for(int v=-O;v<=O;v++)for(int u=-O;u<=O;u++){
                    int k=at(u,v),wx=X(u,v),wz=Z(u,v);Cell old=roadAt(u,v);
                    boolean bound=u*u+v*v<=82*82&&within(wx,wz)&&!onRampart(wx,wz)&&!fields.containsKey(key(wx,wz))&&!denseLand.blocked(wx,wz);
                    Surface t=bound&&old==null?local(u,v):null;free[k]=t!=null&&!t.wet();
                    ys[k]=old!=null?old.y:t==null?0:t.ground;walk[k]=free[k]||(old!=null&&old.style>=0&&old.style<=2);
                    if(walk[k]&&old!=null){queue[tail++]=k;distance[k]=0;}
                    int i=(v+O+1)*(E+1)+u+O+1;pref[i]=(free[k]?0:1)+pref[i-1]+pref[i-E-1]-pref[i-E-2];
                }
                int[] ds={-1,1,-E,E};
                while(head<tail){
                    int k=queue[head++];if(distance[k]>=22)continue;
                    for(int delta:ds){int w=k+delta;if(w<0||w>=walk.length||!walk[w]||distance[w]<=distance[k]+1||Math.abs(ys[w]-ys[k])>1)continue;
                        distance[w]=distance[k]+1;parent[w]=k;queue[tail++]=w;}
                }
            }
            record Close(int u,int v,boolean hx,int half,int score,long salt){}
            List<Close> options(){
                var rr=new ArrayList<Close>();
                for(int v=-70;v<=70;v+=2)for(int u=-70;u<=70;u+=2){
                    int k=at(u,v),dist=distance[k];if(dist>=21||dist<1||!denseAddress(u,v))continue;
                    for(boolean hx:new boolean[]{false,true})for(int half:burgage38?new int[]{5,8,11}:new int[]{8}){
                        int quality=0,alt=0,side1=0,side2=0,lane=0,lo=ys[k],hi=lo;
                        for(int i=-half;i<=half;i++){int a=u+(hx?i:0),b=v+(hx?0:i),t=at(a,b);
                            if(!walk[t]||i!= -half&&Math.abs(ys[t]-ys[t-(hx?1:E)])>1)break;lo=Math.min(lo,ys[t]);hi=Math.max(hi,ys[t]);lane++;}
                        if(lane<half*2+1||hi-lo>4)continue;
                        for(int d:half==5?new int[]{-3,3}:half==8?new int[]{-6,0,6}:new int[]{-8,-2,4,10})for(int sign:new int[]{-1,1}){
                            int a=u+(hx?d:0),b=v+(hx?0:d);
                            if(site(a,b,hx,sign,5,5)){
                                if(sign==1)side1++;else side2++;quality++;
                                if(site(a,b,hx,sign,7,8))alt++;
                            }}
                        if(quality<(burgage38?3:2)||burgage38&&(side1==0||side2==0))continue;
                        int centre=(int)Math.sqrt(u*u+v*v),score=quality*7+Math.min(side1,side2)*5+alt*2-Math.abs(centre-34)/6-(hi-lo)*2-dist/4;
                        rr.add(new Close(u,v,hx,half,score,mix(seed^key(u+(hx?500:0),v))));
                    }
                }
                rr.sort(Comparator.comparingInt(Close::score).reversed().thenComparingLong(Close::salt));return rr;
            }
            // Choose the least costly entrance among the two ends of the passage and its middle.
            // Leave no spurs if fewer than two actual dwellings work on exact terrain.
            boolean build(Close c,int max){
                int du=c.hx?1:0,dv=c.hx?0:1,root=-1,best=999;
                for(int a:burgage38?new int[]{-c.half,c.half,-c.half+2,c.half-2,0}:new int[]{-8,8,0,-5,5}){
                    int k=at(c.u+du*a,c.v+dv*a);
                    if(distance[k]<best){best=distance[k];root=k;}}
                if(root<0||best>21)return false;
                for(int k=root;distance[k]>0;k=parent[k]){
                    if(k<0)return false;int u=k%E-O,v=k/E-O;Cell old=roadAt(u,v);
                    if(old==null&&!roadCell(u,v,ys[k],1,2)||old!=null&&Math.abs(ys[k]-old.y)>1)return false;}
                var road=new ArrayList<Node>();
                for(int t=-c.half;t<=c.half;t++){int u=c.u+du*t,v=c.v+dv*t,k=at(u,v);Cell old=roadAt(u,v);
                    if(old==null&&!roadCell(u,v,ys[k],1,2)||old!=null&&Math.abs(ys[k]-old.y)>1)return false;
                    road.add(new Node(u,v,roadAt(u,v).y));}
                lanes.add(new Lane(List.copyOf(road),c.hx,0,QUIET));int start=homes;int sides=0;
                for(int sign:new int[]{-1,1}){
                    int beforeSide=homes;
                    for(int j:c.half==5?new int[]{-3,3,0,-5,5}:c.half==8?new int[]{0,-6,6,-3,3,-8,8}:new int[]{-8,-2,4,10,-11,11,0,6,-5}){
                        if(homes>=max)continue;
                        int u=c.u+du*j,v=c.v+dv*j;Node n=new Node(u,v,roadAt(u,v).y);
                        if(offerCompact(n,c.hx,sign,c.salt+j*31L+sign)){var anchor=buildings.getLast();
                            for(int flank:new int[]{-1,1})if(homes<max)tightenEnd(anchor,flank,c.salt^j*97L^flank);
                        }
                    }
                    if(homes>beforeSide)sides++;
                }
                return burgage38?homes>=start+(c.half==5?3:4)&&sides==2:homes>=start+2;
            }
        }
        int weaveCourts(int max,List<SettlementPiece> gardens){
            int result=0;
            for(int round=0;round<2&&homes<max-1;round++){
                Weave chart=new Weave();var bids=chart.options();int examined=0;var mouths=new ArrayList<Node>();
                for(var b:bids){
                    if(result>=12||examined>=52||homes>=max-1)break;
                    if(mouths.stream().anyMatch(m->Math.abs(m.u-b.u)+Math.abs(m.v-b.v)<14))continue;
                    mouths.add(new Node(b.u,b.v,0));var check=ledger();examined++;
                    if(chart.build(b,max)){result++;continue;}
                    undo(check);lostBids.clear();denseLand=new BoroughParcels(x,z,buildings,fixtures,gardens);
                }
                if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("Weave37 round %d bids %d examined %d successes %d%n",round,bids.size(),examined,result);
                if(examined==0)break;
            }return result;
        }
        record SpareClose(boolean hx,int along,int cross,int len,int width,int side,int offset,int score,long salt) {}
        /** Consolidate genuinely surplus interior shortcuts. The important public routes and
         * every real door, field, civic landing, quay, courtyard and fixture keep their access.
         * A street may change only when actual buildings occupy its precise old dry strip,
         * and its two junctions still have a short walkable alternative. */
        int repurposeCloses(int limit,List<SettlementPiece> gardens){
            var preserve=new HashSet<Long>();for(var b:buildings){
                for(int v= -1;v>= -5;v--)for(int u=-2;u<=2;u++)preserve.add(key(b.x+rx(u,v,b.r),b.z+rz(u,v,b.r)));
            }for(var f:fields.values())for(var d:CARDINAL)preserve.add(key(f.x+d[0],f.z+d[1]));for(var g:gardens)if(g.cells!=null)for(int i=0;i<g.cells.length;i+=4)for(var d:CARDINAL)preserve.add(key(g.cells[i]+d[0],g.cells[i+2]+d[1]));
            for(var lane:lanes)if(lane.width>=2||lane.district==TRADE)for(var n:lane.nodes)preserve.add(key(X(n.u,n.v),Z(n.u,n.v)));
            for(var pt:fixtures){for(int a=-3;a<=3;a++)for(int b=-3;b<=3;b++)preserve.add(key(pt.x+a,pt.z+b));}
            var offers=new ArrayList<SpareClose>();var seen=new HashSet<Long>();
            for(var c:roads.values()){
                if(c.style!=1)continue;int u=rx(c.x-x,c.z-z,-axis),v=rz(c.x-x,c.z-z,-axis);
                if(!denseAddress(u,v)||Math.abs(u)+Math.abs(v)<radius+7)continue;
                for(boolean hx:new boolean[]{false,true}){
                    int a=hx?u:v,cross=hx?v:u;
                    // Every point of this narrow run has exactly two pavement neighbours,
                    // in the same direction. If there is a door, lane crossing, lamp,
                    // bridge, protected main axis or existing work apron, it cannot be taken.
                    int[] segment={a,a};for(int dir:new int[]{-1,1})for(int j=0;j<=42;j++){
                        int A=a+dir*j,U=hx?A:cross,V=hx?cross:A,wx=X(U,V),wz=Z(U,V);var b=roadAt(U,V);
                        if(b==null||b.style!=1||preserve.contains(key(wx,wz))||denseLand.groundBlocked(wx,wz)||
                            roadAt(U+(hx?0:1),V+(hx?1:0))!=null||roadAt(U-(hx?0:1),V-(hx?1:0))!=null||!denseAddress(U,V))break;
                        segment[dir<0?0:1]=A;}
                    int lo=segment[0],hi=segment[1],len=hi-lo+1;if(len<9||len>43)continue;
                    long key=key((hx?500:0)+lo,cross);if(!seen.add(key))continue;
                    for(int sign:new int[]{-1,1})for(int off=3;off<=12;off++){
                        int between=0,front=0;
                        for(int A=lo;A<=hi;A++){
                            int q=cross+off*sign,U=hx?A:q,V=hx?q:A;
                            var b=roadAt(U,V);if(b==null||b.style<0||b.style>2)continue;
                            front++;boolean clean=true;for(int d=2;d<=off-1;d++){
                               int n=cross+d*sign,uu=hx?A:n,vv=hx?n:A;
                               if(roadAt(uu,vv)!=null||denseLand.blocked(X(uu,vv),Z(uu,vv))){clean=false;break;}}
                            if(clean)between++;}
                        if(front<6||between<5)continue;
                        int score=between*3-Math.abs(7-off)-Math.abs((int)Math.hypot((lo+hi)/2,cross)-40)/5;
                        offers.add(new SpareClose(hx,lo,cross,len,0,sign,off,score,mix(seed^key^off^sign)));
                    }
                }
            }
            offers.sort(Comparator.comparingInt(SpareClose::score).reversed().thenComparingLong(SpareClose::salt));int changed=0,tried=0;
            for(var b:offers){if(tried>=22||changed>=5||homes>=limit-1)break;int end=b.along+b.len-1;
                var consumed=new LinkedHashMap<Long,Cell>();boolean eligible=true;
                for(int a=b.along;a<=end;a++){int u=b.hx?a:b.cross,v=b.hx?b.cross:a;long k=key(X(u,v),Z(u,v));var old=roads.get(k);
                    if(old==null||old.style!=1||preserve.contains(k)||denseLand.blocked(X(u,v),Z(u,v))||roadAt(u+(b.hx?0:1),v+(b.hx?1:0))!=null||roadAt(u-(b.hx?0:1),v-(b.hx?1:0))!=null){eligible=false;break;}consumed.put(k,old);}
                if(!eligible)continue;
                int u0=b.hx?b.along-1:b.cross,v0=b.hx?b.cross:b.along-1,u1=b.hx?end+1:b.cross,v1=b.hx?b.cross:end+1;
                var ca=roadAt(u0,v0);if(ca==null||roadAt(u1,v1)==null)continue;tried++;
                for(var ent:consumed.keySet())roads.remove(ent);
                if(!quickWalk(new Node(u0,v0,ca.y),u1,v1,b.len+42)||!connected()){roads.putAll(consumed);continue;}
                var at=ledger();int cross=b.cross+b.side*b.offset;
                int hits=0;for(int off=2;off<b.len-1&&homes<limit;off++){
                    int a=b.along+off,u=b.hx?a:cross,v=b.hx?cross:a;var way=roadAt(u,v);if(way==null||way.style<0||way.style>2)continue;
                    if(offerCompact(new Node(u,v,way.y),b.hx,-b.side,b.salt^a)){
                        var h=buildings.getLast();var bp=BlueprintCatalog.byId(h.blueprint);boolean overlaps=false;
                        for(int[] f:bp.floor_mask){long k=key(h.x+rx(f[0],f[1],h.r),h.z+rz(f[0],f[1],h.r));if(consumed.containsKey(k)){overlaps=true;break;}}
                        if(overlaps)hits++;off+=h.w/2;
                    }}
                if(hits>=2&&homes-at.home>=2){changed++;continue;}
                undo(at);roads.putAll(consumed);lostBids.clear();denseLand=new BoroughParcels(x,z,buildings,fixtures,gardens);
            }
            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("Borough replot surplus %d offers, %d tried, %d redeveloped%n",offers.size(),tried,changed);return changed;
        }
        /** Reconnect genuine house lots before the small intersections divide them.
         * The exact roof/foundation/window mask of the selected blueprint remains mandatory. */
        final class BurgageSites {
            static final int E=177,O=88;final int[] hard=new int[(E+1)*(E+1)],little=new int[hard.length],housing=new int[hard.length];
            final Set<Long> preserve=new HashSet<>();
            record Bid(Node n,boolean horizontal,int side,int gap,BlueprintCatalog.Blueprint bp,int score,long salt){}
            final List<SettlementPiece> gardens;
            BurgageSites(List<SettlementPiece> gardens){this.gardens=gardens;preserve();
                for(int v=-O;v<=O;v++)for(int u=-O;u<=O;u++){
                    int wx=X(u,v),wz=Z(u,v),i=(v+O+1)*(E+1)+u+O+1;Cell c=roadAt(u,v);
                    boolean off=!within(wx,wz)||onRampart(wx,wz)||!denseAddress(u,v)||fields.containsKey(key(wx,wz))||denseLand.blocked(wx,wz)||local(u,v).wet();boolean take=c!=null&&removable(c);
                    hard[i]=(off||c!=null&&!take?1:0)+hard[i-1]+hard[i-E-1]-hard[i-E-2];
                    little[i]=(take?1:0)+little[i-1]+little[i-E-1]-little[i-E-2];housing[i]=(denseLand.lived(wx,wz)?1:0)+housing[i-1]+housing[i-E-1]-housing[i-E-2];}}
            void mark(int wx,int wz){if(roads.containsKey(key(wx,wz)))preserve.add(key(wx,wz));}
            void preserve(){preserve.clear();for(var b:buildings)for(int v=-1;v>=-7;v--)for(int u=-2;u<=2;u++)mark(b.x+rx(u,v,b.r),b.z+rz(u,v,b.r));
                for(var f:fields.values())for(var q:CARDINAL)mark(f.x+q[0],f.z+q[1]);for(var g:gardens)if(g.cells!=null)for(int i=0;i<g.cells.length;i+=4)for(var q:CARDINAL)mark(g.cells[i]+q[0],g.cells[i+2]+q[1]);
                for(var lane:lanes)if(lane.width>=2||lane.district==TRADE){int width=Math.max(0,lane.width);for(var n:lane.nodes)for(int i=-width;i<=width;i++)mark(X(n.u+(lane.horizontal?0:i),n.v+(lane.horizontal?i:0)),Z(n.u+(lane.horizontal?0:i),n.v+(lane.horizontal?i:0)));}
                for(var route:wardRoutes)for(var n:route)mark(X(n.u,n.v),Z(n.u,n.v));for(var f:fixtures)for(int a=-3;a<=3;a++)for(int b=-3;b<=3;b++)mark(f.x+a,f.z+b);}
            boolean removable(Cell c){return c.style==1&&!preserve.contains(key(c.x,c.z))&&!denseLand.blocked(c.x,c.z)&&Math.hypot(c.x-x,c.z-z)>radius+9&&Math.hypot(c.x-x,c.z-z)<=78;}
            int sum(int[] m,int a,int b,int c,int d){if(a< -O||b< -O||c>O||d>O)return m==hard?1000000:0;int u=a+O,v=b+O,U=c+O+1,V=d+O+1;return m[V*(E+1)+U]-m[v*(E+1)+U]-m[V*(E+1)+u]+m[v*(E+1)+u];}
            List<Bid> offers(){var out=new ArrayList<Bid>();var stock=denseStock();for(var street:roads.values()){
                if(street.style<0||street.style>2)continue;int u=rx(street.x-x,street.z-z,-axis),v=rz(street.x-x,street.z-z,-axis),r2=u*u+v*v;
                if(r2>72*72||r2<(radius+4)*(radius+4)||!denseAddress(u,v))continue;Node n=new Node(u,v,street.y);
                for(int d0=0;d0<4;d0++){boolean hx=(d0&1)==0;int side=d0<2?1:-1,du=hx?0:side,dv=hx?side:0;if(roadAt(u+du,v+dv)!=null)continue;Bid first=null,second=null;long salt=mix(seed^key(u*4+d0,v));
                    for(int gap:new int[]{1,2,3})for(int j=0;j<stock.size();j++){
                        var bp=ballot(stock,j,salt);int h=bp.w/2,a=u+du*gap,b=v+dv*gap,c=a+du*(bp.d-1),d=b+dv*(bp.d-1);
                        int x0=Math.min(a,c)-(hx?h:0),x1=Math.max(a,c)+(hx?h:0),z0=Math.min(b,d)-(hx?0:h),z1=Math.max(b,d)+(hx?0:h);
                        if(sum(hard,x0,z0,x1,z1)>0)continue;int neighbor=sum(housing,x0-6,z0-6,x1+6,z1+6),attached=sum(housing,x0-2,z0-2,x1+2,z1+2);
                        if(neighbor<22||attached<3&&neighbor<62)continue;int surplus=sum(little,x0,z0,x1,z1),rot=(axis+(hx?(side>0?0:2):(side>0?3:1)))&3,fx=X(a,b),fz=Z(a,b);
                        if(!denseLand.fits(fx,fz,rot,bp)||burgageRepeated(bp.id,fx,fz))continue;
                        int score=bp.floor_mask.length*4+Math.min(attached,24)*4+Math.min(neighbor,90)+Math.min(surplus,15)*3-2*(int)Math.sqrt(r2)-(gap-1)*11;
                        Bid q=new Bid(n,hx,side,gap,bp,score,mix(salt^bp.id.hashCode()^gap));if(first==null||q.score>first.score||q.score==first.score&&q.salt<first.salt){second=first;first=q;}else if(second==null||q.score>second.score||q.score==second.score&&q.salt<second.salt)second=q;}
                    if(first!=null)out.add(first);if(second!=null&&!second.bp.id.equals(first.bp.id))out.add(second);}}
                out.sort(Comparator.comparingInt(Bid::score).reversed().thenComparingLong(Bid::salt));return out;}
            boolean take(Bid q){int a=q.n.u+(q.horizontal?0:q.side*q.gap),b=q.n.v+(q.horizontal?q.side*q.gap:0),fx=X(a,b),fz=Z(a,b),rot=(axis+(q.horizontal?(q.side>0?0:2):(q.side>0?3:1)))&3;
                if(roadAt(q.n.u,q.n.v)==null||!denseLand.fits(fx,fz,rot,q.bp)||burgageRepeated(q.bp.id,fx,fz))return false;
                preserve();var consumed=new LinkedHashMap<Long,Cell>();for(var f:q.bp.floor_mask){long k=key(fx+rx(f[0],f[1],rot),fz+rz(f[0],f[1],rot));Cell c=roads.get(k);if(c!=null){if(!removable(c))return false;consumed.put(k,c);}}
                for(long f:q.bp.lowOccupancy){int u=(int)(f>>32),v=(int)f;long k=key(fx+rx(u,v,rot),fz+rz(u,v,rot));Cell c=roads.get(k);if(c!=null){if(!removable(c))return false;consumed.put(k,c);}}
                if(consumed.size()>30||consumed.containsKey(key(X(q.n.u,q.n.v),Z(q.n.u,q.n.v))))return false;var boundary=new LinkedHashMap<Long,Cell>();for(var c:consumed.values())for(var dir:CARDINAL){long k=key(c.x+dir[0],c.z+dir[1]);Cell old=roads.get(k);if(old!=null&&!consumed.containsKey(k)&&Math.abs(c.y-old.y)<=1)boundary.put(k,old);}
                for(long k:consumed.keySet())roads.remove(k);if(!consumed.isEmpty()){boolean safe=connected();Cell first=boundary.isEmpty()?null:boundary.values().iterator().next();if(safe&&first!=null){var n=new Node(rx(first.x-x,first.z-z,-axis),rz(first.x-x,first.z-z,-axis),first.y);for(var c:boundary.values())if(!quickWalk(n,rx(c.x-x,c.z-z,-axis),rz(c.x-x,c.z-z,-axis),42+consumed.size())){safe=false;break;}}
                    if(!safe){roads.putAll(consumed);return false;}}
                if(!denseDoor(q.n,q.horizontal,q.side,q.gap,q.bp)){roads.putAll(consumed);return false;}return true;}
        }
        boolean burgageRepeated(String id,int fx,int fz){int count=0;for(var h:buildings)if(id.equals(h.blueprint)&&Math.abs(h.x-fx)+Math.abs(h.z-fz)<=36){if(Math.abs(h.x-fx)+Math.abs(h.z-fz)<=11||++count>=2)return true;}return false;}
        int closeBurgages(List<SettlementPiece> gardens,int cap){if(fortified()||metropolitan&&!dispersedSeat)return 0;int begin=homes;burgage38=true;denseAttempts=0;lostBids.clear();
            try{for(int round=0;round<3&&homes<begin+cap;round++){var chart=new BurgageSites(gardens);var candidates=chart.offers();int before=homes,attempts=0;
                for(var q:candidates){if(homes>=begin+cap||denseAttempts>=1600||attempts++>=650)break;if(!chart.take(q))continue;var own=buildings.getLast();for(int side:new int[]{-1,1})if(homes<begin+cap)tightenEnd(own,side,q.salt^side);}
                if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("Burgage38 pass=%d proposals=%d homes+%d attempts=%d exactBids=%d%n",round,candidates.size(),homes-before,attempts,denseAttempts);if(before==homes)break;}}
            finally{burgage38=false;}return homes-begin;}
        int firstBurgageHomes;
        void inheritedLandmarks(){for(var h:mustKeep){if(h.resident||h.cells!=null||h.blueprint.startsWith(Chronicle.PREFIX)||h.blueprint.isBlank()||h.role==DOCK||h.role!=CASTLE&&h.role!=CHAPEL&&h.role!=GUILDHALL&&h.role!=PARK&&h.role!=FOUNTAIN&&h.role!=MARKET&&h.role!=COURT&&h.role!=PARLIAMENT&&h.role!=TOWER)continue;
            var bp=BlueprintCatalog.byId(h.blueprint);if(bp==null)continue;int required=bp.floor_mask.length+bp.height*2;boolean present=false;for(var q:buildings)if(q.role==h.role&&!q.resident){var b=BlueprintCatalog.byId(q.blueprint);if(b!=null&&b.floor_mask.length+b.height*2>=required*.88){present=true;break;}}
            if(!present)siteLandmark(new Lot(h.role,bp.w,bp.d,bp.w+5,false,bp.id),bp.id,h.role,(int)Math.clamp(Math.hypot(h.x-x,h.z-z),20,80),98);}}
        void firstBurgages(){int start=homes;boolean before=quarterPacking;densePacking=true;quarterPacking=true;edition38=true;burgage38=true;denseLand=new BoroughParcels(x,z,buildings,fixtures,List.of());
            try{weaveCourts(homes+34,List.of());closeBurgages(List.of(),Math.max(14,48-(homes-start)));burgage38=true;if(homes-start<36)weaveCourts(homes+15,List.of());}
            finally{burgage38=false;quarterPacking=before;densePacking=false;denseLand=null;denseAttempts=0;lostBids.clear();}firstBurgageHomes=homes-start;
            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("Burgage38 FIRST BLOCKS households=%d%n",firstBurgageHomes);}
        final class FabricSnapshot {final Ledger ledger=ledger();final List<SettlementPiece> houses=List.copyOf(buildings);final List<Cell> pavement=List.copyOf(roads.values());final List<Lane> avenues=List.copyOf(lanes);
            void restore(){buildings.clear();buildings.addAll(houses);roads.clear();for(var c:pavement)roads.put(key(c.x,c.z),c);lanes.clear();lanes.addAll(avenues);homes=ledger.home;homeCapacity=ledger.capacity;innerHomes=ledger.inner;secondaryHomes=ledger.secondary;civic=ledger.publicCount;denseAttempts=0;lostBids.clear();smallFronts=null;countedSize=-1;burgage38=false;denseLand=null;}}
        record Mass(long inner,long middle,int count,int minX,int maxX,int minZ,int maxZ){}
        Mass mass(Result r){long inner=0,middle=0;int n=0,ll=0,rr=0,tt=0,bb=0;for(var p:r.pieces)if(p.resident){n++;ll=Math.min(ll,p.x-x);rr=Math.max(rr,p.x-x);tt=Math.min(tt,p.z-z);bb=Math.max(bb,p.z-z);var bp=BlueprintCatalog.byId(p.blueprint);if(bp==null)continue;
            for(var f:bp.floor_mask){int px=p.x-x+rx(f[0],f[1],p.r),pz=p.z-z+rz(f[0],f[1],p.r),d=px*px+pz*pz;if(d<=72*72)inner++;if(d<=42*42)middle++;}}return new Mass(inner,middle,n,ll,rr,tt,bb);}
        boolean safeHousingFloors(){var occupied=new HashSet<Long>();for(var h:buildings)if(h.resident){var bp=BlueprintCatalog.byId(h.blueprint);if(bp==null)return false;
            Cell door=roads.get(key(h.x+rx(0,-1,h.r),h.z+rz(0,-1,h.r)));if(door==null||Math.abs(door.y-h.y)>1)return false;
            for(var f:bp.floor_mask){long k=key(h.x+rx(f[0],f[1],h.r),h.z+rz(f[0],f[1],h.r));Cell c=roads.get(k);if(!occupied.add(k)||fields.containsKey(k)||c!=null&&(f[1]>=0||c.y!=h.y))return false;}}return connected();}
        /** The owner's especially chosen tall jettied house is a street landmark,
         * not a forced replacement in a tiny parcel. Search only existing surveyed
         * streets for an unoccupied same-culture site; reject any unsupported roof,
         * window, foundation, existing household, or public road. */
        int favoriteJetty(List<SettlementPiece> gardens){
            if(tier<2)return 0;var bp=BlueprintCatalog.byId("city_narrow_jetty_rowhouse");if(bp==null||!bp.generates()||bp.beds==0||!bp.exactFamily(palette)||bp.contextPenalty(context(),TOWNHOUSE)>=1000)return 0;
            int have=countBlueprint(bp.id);if(have>=2)return 0;
            record Front(Node n,boolean hx,int side,int extend,int score,long salt){}var bids=new ArrayList<Front>();
            for(var c:roads.values()){
                if(c.style<0||c.style>2)continue;int u=rx(c.x-x,c.z-z,-axis),v=rz(c.x-x,c.z-z,-axis);var n=new Node(u,v,c.y);
                int dist=distance(n);if(dist<radius+7||dist>89)continue;
                for(int d0=0;d0<4;d0++){boolean hx=(d0&1)==0;int side=d0<2?1:-1,du=hx?0:side,dv=hx?side:0;if(roadAt(u+du,v+dv)!=null)continue;int rot=(axis+(hx?(side>0?0:2):(side>0?3:1)))&3;
                    for(int extension=0;extension<=3;extension++){
                        int gap=(isInner(n)?3:4)+extension,fx=X(u+du*gap,v+dv*gap),fz=Z(u+du*gap,v+dv*gap);
                        if(!denseLand.fits(fx,fz,rot,bp))continue;
                        int near=0;for(var h:buildings)if(h.resident&&Math.abs(h.x-fx)+Math.abs(h.z-fz)<=24)near++;
                        if(near==0)continue;boolean repeated=buildings.stream().anyMatch(h->h.blueprint.equals(bp.id)&&Math.abs(h.x-fx)+Math.abs(h.z-fz)<32);if(repeated)continue;
                        boolean lit=true;for(int f=0;f<bp.blocks.length;f+=4){int a=bp.blocks[f],b=bp.blocks[f+2];if(Math.abs(a)==bp.w/2&&bp.palette[bp.blocks[f+3]].Name().contains("glass")&&denseLand.groundBlocked(fx+rx(a+Integer.signum(a),b,rot),fz+rz(a+Integer.signum(a),b,rot))){lit=false;break;}}
                        if(lit)bids.add(new Front(n,hx,side,extension,Math.min(near,4)*10-Math.abs(dist-56)-extension*4,mix(regionalIdentity^key(u*4+d0,v)^extension)));
                    }
                }
            }
            bids.sort(Comparator.comparingInt(Front::score).reversed().thenComparingLong(Front::salt));int added=0,attempt=0;curateJetty=true;
            try{for(var front:bids){if(added+have>=2||attempt++>=110)break;Node n=front.n;int gap=(isInner(n)?3:4)+front.extend,fx=X(n.u+(front.hx?0:front.side*gap),n.v+(front.hx?front.side*gap:0));
                int fz=Z(n.u+(front.hx?0:front.side*gap),n.v+(front.hx?front.side*gap:0)),rot=(axis+(front.hx?(front.side>0?0:2):(front.side>0?3:1)))&3;
                if(!denseLand.fits(fx,fz,rot,bp)||buildings.stream().anyMatch(h->h.blueprint.equals(bp.id)&&Math.abs(h.x-fx)+Math.abs(h.z-fz)<32))continue;
                if(plotAt(n,front.hx,front.side,0,new Lot(TOWNHOUSE,bp.w,bp.d,bp.w+3,true,bp.id),true,front.extend)){var q=buildings.getLast();denseLand.claim(q);added++;}}
            }finally{curateJetty=false;}
            return added;
        }
        /** The actual licensed, owner-selected manor is reserved only on a dry and
         * sufficiently wealthy mountain-town bench. Its 29x48 envelope is never
         * resized, relocated to a hot biome, or forced through a steep slope. A short
         * approach is retained only when the exact original estate passes all tests. */
        int favoriteManor(){
            if(tier!=2||alpine==AlpineSiting.Profile.NONE||history().stages()<2||countBlueprint("v19_trek_wooden_manor")>0)return 0;
            var bp=BlueprintCatalog.byId("v19_trek_wooden_manor");if(!alpineApproved(bp)||!bp.role(HALL)||bp.contextPenalty(context(),HALL)>=1000)return 0;
            for(var h:buildings){var q=BlueprintCatalog.byId(h.blueprint);if(q!=null&&AlpineSiting.author(q.id)&&AlpineSiting.large(q.w,q.d,q.height))return 0;}
            var wanted=new Lot(HALL,bp.w,bp.d,bp.w+5,false,bp.id);
            boolean dense=densePacking,quarter=quarterPacking;densePacking=false;quarterPacking=false;
            try{
                if(siteLandmark(wanted,bp.id,HALL,56,74))return 1;
                record Mouth(Node n,Lane lane,int side,long salt){}var mouths=new ArrayList<Mouth>();
                for(var lane:lanes)if(lane.nodes.size()>=8)for(int i=4;i<lane.nodes.size()-2;i+=5){Node n=lane.nodes.get(i);if(distance(n)<31||distance(n)>57)continue;for(int side:new int[]{-1,1})mouths.add(new Mouth(n,lane,side,mix(regionalIdentity^key(n.u,n.v)^side)));}
                mouths.sort(Comparator.comparingInt((Mouth b)->Math.abs(distance(b.n)-46)).thenComparingLong(Mouth::salt));int examined=0;
                for(var m:mouths){if(++examined>12)break;var mark=ledger();int du=m.lane.horizontal?0:m.side,dv=m.lane.horizontal?m.side:0;
                    var approach=trace(m.n.u,m.n.v,du,dv,18,1,2,QUIET,(int)Math.floorMod(m.salt,3)-1,false);
                    if(approach.size()>=9){boolean hx=du!=0;for(int i=approach.size()-2;i>=4;i-=3){Node n=approach.get(i);for(int side:new int[]{1,-1})if(alpineCommission(bp,HALL,n,reviewedUsage())&&placeLot(n,hx,side,1,wanted,true))return 1;}}
                    undo(mark);
                }
            }finally{densePacking=dense;quarterPacking=quarter;}
            return 0;
        }
        int countBlueprint(String id){return (int)buildings.stream().filter(h->h.blueprint.equals(id)).count();}
        /** Apply the owner's exact house taste ONLY to a selected, already usable city.
         * Never force a changed street/civic/terrain trial to win because the facade is attractive.
         * Retain the same dwelling count, doorstep, floor level, actual use, bed count and at
         * least as much covered floor. A favorite that cannot safely fit this parcel is passed over. */
        Result refineFavorites(Result base){
            if(legacyArchitecture)return base;
            var original=List.copyOf(buildings);var index=new IdentityHashMap<SettlementPiece,Integer>();
            for(int i=0;i<original.size();i++)index.put(original.get(i),i);
            var gardens=base.pieces.stream().filter(p->p.role==GardenPlots.ROLE).toList();
            var choices=new HashMap<Integer,List<BlueprintCatalog.Blueprint>>();
            var series=java.util.regex.Pattern.compile("v(21|22|28)_(row_)?"+vernacular()+"_[0-9][0-9](_lime38)?");
            if(tier>=2)for(var bp:BlueprintCatalog.all()){
                if(bp.mirror||!bp.generates()||bp.beds==0||FavoriteArchitecture.preference(bp.id)==0||AlpineSiting.author(bp.id)||HeritageResidences.owns(bp.id)||bp.id.startsWith("v17_fantasy_posting_inn"))continue;
                boolean street=series.matcher(bp.id).matches();
                if(!street&&!bp.exactFamily(palette))continue;
                if(bp.id.equals("v21_guild_03")&&BlueprintCatalog.byId("v21_guild_03_lime38")!=null)continue;
                for(int role:bp.roles)if(residential(role)&&(street||bp.contextPenalty(context(),role)<1000))choices.computeIfAbsent(role,k->new ArrayList<>()).add(bp);
            }
            // Apply the three exact requested material-only editions to compatible
            // originals already placed on their normal authorised addresses.
            int material=0,replaced=0,hero=0,manor=0;List<SettlementPiece> materialOnly=original;Ledger appended=null;boolean packing=quarterPacking;densePacking=true;quarterPacking=true;
            try{
                for(int i=0;i<buildings.size();i++){
                    var h=buildings.get(i);String id=FavoriteArchitecture.newAddress(h.blueprint);if(id.equals(h.blueprint))continue;
                    var before=BlueprintCatalog.byId(h.blueprint);var bp=BlueprintCatalog.byId(id);
                    if(before==null||bp==null||before.w!=bp.w||before.d!=bp.d||before.beds!=bp.beds||!before.floor.equals(bp.floor)||!Arrays.equals(before.roles,bp.roles)||!Arrays.equals(before.blocks,bp.blocks))continue;
                    var q=SettlementPiece.blueprintBuilding(h.role,h.p,h.x,h.y,h.z,h.w,h.d,h.r,h.seed,h.resident,h.grade,bp.id);q.roofFinish=h.roofFinish;buildings.set(i,q);material++;
                }
                materialOnly=List.copyOf(buildings);
                // Visit the core first, choosing a small number of repeated historical
                // forms with varied heights, not a random mixture of incompatible palettes.
                var order=new ArrayList<Integer>();for(int i=0;i<buildings.size();i++)if(buildings.get(i).resident)order.add(i);
                order.sort(Comparator.comparingInt((Integer i)->(int)(Math.hypot(buildings.get(i).x-x,buildings.get(i).z-z)/12)).thenComparingLong(i->mix(buildings.get(i).seed)));
                int limit=Math.min(80,Math.max(3,homes/2));
                for(int i:order){if(replaced>=limit)break;var h=buildings.get(i);var before=BlueprintCatalog.byId(h.blueprint);if(before==null||AlpineSiting.author(h.blueprint)||HeritageResidences.owns(h.blueprint)||h.blueprint.startsWith("v17_"))continue;
                    int current=FavoriteArchitecture.preference(h.blueprint);if(current>=20)continue;var options=choices.get(h.role);if(options==null)continue;
                    var ranked=new ArrayList<BlueprintCatalog.Blueprint>();for(var bp:options){if(bp.id.equals(h.blueprint)||bp.beds<before.beds||bp.floor_mask.length<before.floor_mask.length||bp.w>h.w+2||bp.w<h.w-2||bp.d>h.d+6||bp.d<h.d-3||FavoriteArchitecture.preference(bp.id)<=current)continue;
                        int copies=0;boolean near=false;for(var q:buildings)if(q.blueprint.equals(bp.id)){copies++;if(Math.abs(q.x-h.x)+Math.abs(q.z-h.z)<(bp.id.equals("city_narrow_jetty_rowhouse")?28:12))near=true;}if(near||copies>=(bp.id.equals("city_narrow_jetty_rowhouse")?2:4))continue;ranked.add(bp);}
                    ranked.sort(Comparator.comparingInt((BlueprintCatalog.Blueprint bp)->FavoriteArchitecture.preference(bp.id)*2-3*Math.abs(bp.w-h.w)-2*Math.abs(bp.d-h.d)).reversed().thenComparingLong(bp->mix(h.seed^bp.id.hashCode())));
                    if(ranked.isEmpty())continue;var rest=new ArrayList<>(buildings);rest.remove(i);denseLand=new BoroughParcels(x,z,rest,fixtures,gardens);
                    int attempts=0;for(var bp:ranked){if(++attempts>9)break;if(!denseLand.fits(h.x,h.z,h.r,bp))continue;
                        Node door=new Node(rx(h.x-x,h.z-z,-axis),rz(h.x-x,h.z-z,-axis),h.y);
                        if(bp.approved()&&!commissionSite(bp,h.role,door,reviewedUsage()))continue;
                        boolean safe=true;
                        for(var f:bp.floor_mask){int wx=h.x+rx(f[0],f[1],h.r),wz=h.z+rz(f[0],f[1],h.r);Cell c=roads.get(key(wx,wz));
                            if(!within(wx,wz)||onRampart(wx,wz)||fields.containsKey(key(wx,wz))||c!=null&&(f[1]>=0||c.y!=h.y)){safe=false;break;}}
                        if(!safe)continue;
                        for(var e:bp.columns.entrySet()){long k=e.getKey();int u=(int)(k>>32),v=(int)k,wx=h.x+rx(u,v,h.r),wz=h.z+rz(u,v,h.r);Cell c=roads.get(key(wx,wz));
                            if(!within(wx,wz)||onRampart(wx,wz)||fields.containsKey(key(wx,wz))||c!=null&&(bp.lowOccupancy.contains(k)||h.y+e.getValue()[0]-c.y<3)){safe=false;break;}}
                        if(!safe)continue;
                        if(!partyShell(bp.id))for(int b=0;b<bp.blocks.length;b+=4){int u=bp.blocks[b],v=bp.blocks[b+2];if(Math.abs(u)==bp.w/2&&bp.palette[bp.blocks[b+3]].Name().contains("glass")&&
                            denseLand.groundBlocked(h.x+rx(u+Integer.signum(u),v,h.r),h.z+rz(u+Integer.signum(u),v,h.r))){safe=false;break;}}
                        if(!safe)continue;
                        var pad=gradePad(h.x,h.z,h.r,bp.w,bp.d,1,h.y,0,bp);if(pad==null||pad.y!=h.y||!bearing(h.x,h.z,h.r,bp.w,bp.d,bp))continue;
                        int[] skirt=new int[pad.skirt.length];int m=0;for(int a=0;a<pad.skirt.length;a+=4){int wx=h.x+rx(pad.skirt[a],pad.skirt[a+1],h.r),wz=h.z+rz(pad.skirt[a],pad.skirt[a+1],h.r);if(denseLand.groundBlocked(wx,wz)||roads.containsKey(key(wx,wz))||fields.containsKey(key(wx,wz)))continue;System.arraycopy(pad.skirt,a,skirt,m,4);m+=4;}
                        var q=SettlementPiece.blueprintBuilding(h.role,h.p,h.x,h.y,h.z,bp.w,bp.d,h.r,h.seed,true,Arrays.copyOf(skirt,m),bp.id);q.roofFinish=VernacularRoof.choose(vernacular(),regionalIdentity,h.x-x,h.z-z,bp.id);buildings.set(i,q);replaced++;countedSize=-1;break;
                    }
                }
                denseLand=new BoroughParcels(x,z,buildings,fixtures,gardens);appended=ledger();hero=favoriteJetty(gardens);manor=favoriteManor();
            }finally{densePacking=false;quarterPacking=packing;denseLand=null;}
            if(city()&&!safeHousingFloors()){if(appended!=null)undo(appended);hero=0;manor=0;buildings.clear();buildings.addAll(materialOnly);replaced=0;}
            if(replaced==0&&material==0&&hero==0&&manor==0)return base;
            var pieces=new ArrayList<SettlementPiece>();if(hero+manor>0){protectPublicPavement();var ways=StreetWorks.survey(roads,lanes,buildings,x,z,axis,tier,radius,metropolitan,shoreSide,palette,terrain);if(city())Chronicle.inlay(roads,buildings,ways,x,z);pieces.addAll(SettlementPiece.roads(palette,roads.values(),seed,ways));}
            for(var h:base.pieces){if(hero+manor>0&&h.role==ROAD)continue;var slot=index.get(h);pieces.add(slot==null?h:buildings.get(slot));}
            if(hero+manor>0)pieces.addAll(buildings.subList(original.size(),buildings.size()));
            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("FAVORITE38 %s %d approved compatible new houses, %d exact material derivatives, %d jettied houses, %d manor estates, %d households retained%n",vernacular(),replaced,material,hero,manor,homes);
            return new Result(x,base.y,z,List.copyOf(pieces),base.form);
        }
        Result alternateBlocks(Result origin,Result previous){if(compactFabric||conservative||metropolitan||fortified()||legacyArchitecture)return null;
            var alt=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shoreSide,legacyArchitecture);alt.regionalIdentity=regionalIdentity;alt.layoutSalt=layoutSalt;alt.kind=initialCharterKind==null?kind:initialCharterKind;alt.charter=history();alt.compactFabric=true;alt.edition38=true;alt.mustKeep=previous.pieces;
            var trial=alt.build();if(trial.isEmpty()||trial.get().pending!=alt)return null;var made=alt.inhabit(trial.get());Mass p=mass(previous),a=mass(made);
            var publicBefore=new TreeSet<String>();var publicAfter=new TreeSet<String>();var sizesBefore=new TreeMap<Integer,Integer>();var sizesAfter=new TreeMap<Integer,Integer>();var numBefore=new TreeMap<Integer,Integer>();var numAfter=new TreeMap<Integer,Integer>();
            for(var entry:List.of(previous,made)){var roles=entry==previous?publicBefore:publicAfter;var sizes=entry==previous?sizesBefore:sizesAfter;var numbers=entry==previous?numBefore:numAfter;
                for(var h:entry.pieces)if(!h.resident&&h.cells==null&&(h.role==DOCK||h.role==CHAPEL||h.role==GUILDHALL||h.role==CASTLE||h.role==COURT||h.role==PARLIAMENT||h.role==PARK||h.role==FOUNTAIN||h.role==TOWER||h.role==MARKET||h.blueprint.startsWith(Chronicle.PREFIX))){roles.add(h.blueprint.startsWith(Chronicle.PREFIX)?h.role+":"+h.blueprint:Integer.toString(h.role));var bp=BlueprintCatalog.byId(h.blueprint);int m=bp==null?h.w*h.d:bp.floor_mask.length+bp.height*2;sizes.merge(h.role,m,Math::max);numbers.merge(h.role,1,Integer::sum);}}
            boolean civic=publicAfter.containsAll(publicBefore)&&sizesBefore.entrySet().stream().allMatch(e->sizesAfter.getOrDefault(e.getKey(),0)>=e.getValue()*.88)&&List.of(DOCK,CASTLE,PARK,CHAPEL,GUILDHALL,COURT,PARLIAMENT).stream().allMatch(role->numAfter.getOrDefault(role,0)>=numBefore.getOrDefault(role,0));
            boolean pass=alt.safeHousingFloors()&&made.form==origin.form&&a.count>=p.count&&a.inner>p.inner*1.06&&a.middle>=p.middle&&a.maxX-a.minX>=.9*(p.maxX-p.minX)&&a.maxZ-a.minZ>=.9*(p.maxZ-p.minZ)&&(long)(a.maxX-a.minX)*(a.maxZ-a.minZ)>=.96*(long)(p.maxX-p.minX)*(p.maxZ-p.minZ)&&civic;
            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("Burgage38 avenue-competition area=%d/%d houses=%d/%d civic=%s scale=%dx%d/%dx%d pass=%s%n",p.inner,a.inner,p.count,a.count,civic,p.maxX-p.minX,p.maxZ-p.minZ,a.maxX-a.minX,a.maxZ-a.minZ,pass);return pass?alt.refineFavorites(made):null;}
        Result intensified(Result base){if(!city())return refineFavorites(base);if(fortified()||metropolitan&&!dispersedSeat)return refineFavorites(inhabit(base));var original=new FabricSnapshot();edition38=false;Result prior=inhabit(base);var keep=new FabricSnapshot();Mass old=mass(prior);Result alt=alternateBlocks(base,prior);if(alt!=null&&mass(alt).inner>=old.inner*1.15)return alt;
            original.restore();edition38=true;Result next=inhabit(base);Mass now=mass(next);boolean improvement=now.inner>=old.inner*1.04&&now.middle>=old.middle*.98&&now.count>=old.count&&now.minX<=old.minX+2&&now.maxX>=old.maxX-2&&now.minZ<=old.minZ+2&&now.maxZ>=old.maxZ-2&&safeHousingFloors();
            if(alt!=null&&(!improvement||mass(alt).inner>=now.inner*1.03))return alt;if(improvement)return refineFavorites(next);keep.restore();return refineFavorites(prior);}
        Result inhabit(Result base){
            if(!city()||buildings.size()<12)return base;
            var ledger=ledger();var originals=List.copyOf(buildings);int addedRows=0,addedCourts=0;
            var storedGardens=base.pieces.stream().filter(p->p.role==GardenPlots.ROLE).toList();
            denseLand=new BoroughParcels(x,z,buildings,fixtures,storedGardens);densePacking=true;boolean beforePacking=quarterPacking;quarterPacking=true;
            int limit=Math.min(115,Math.max(30,homes*2/3));var anchors=new ArrayList<SettlementPiece>();
            for(var b:originals)if(b.resident&&b.cells==null&&b.blueprint.startsWith("v28_")&&
                denseAddress(rx(b.x-x,b.z-z,-axis),rz(b.x-x,b.z-z,-axis)))anchors.add(b);
            // Existing houses, jobs, gardens and the whole wall/road plan are retained, including in the capital.
            anchors.sort(Comparator.comparingInt((SettlementPiece b)->Math.abs(46-(int)Math.hypot(b.x-x,b.z-z))/7).thenComparingLong(b->mix(seed^b.seed)));
            try{
                int firstBlocks38=edition38?closeBurgages(storedGardens,Math.min(28,Math.max(14,ledger.home/3))):0;
                if(edition38){burgage38=true;int old=homes;weaveCourts(homes+22,storedGardens);burgage38=false;firstBlocks38+=homes-old;}
                denseAttempts=0;lostBids.clear();int target=ledger.home+limit+firstBlocks38/2;addedCourts=repurposeCloses(target,storedGardens)+weaveCourts(target,storedGardens);
                for(var b:anchors){if(homes-ledger.home>=limit||denseAttempts>=1650)break;
                    int dir=(mix(seed^b.seed)&1)==0?1:-1;
                    for(int side:new int[]{dir,-dir}){var end=b;int run=2+Math.floorMod(b.seed^side,3);
                        for(int j=0;j<run&&homes-ledger.home<limit;j++)if(tightenEnd(end,side,mix(b.seed^side*131L^j))){end=buildings.getLast();addedRows++;}else break;}}
                // A short service close with a shared entrance may develop a deep inner parcel.
                // Reject the whole lane if it cannot support two separately inhabited fronts.
                int attempts=0;var mouths=new ArrayList<Node>();
                for(var bid:innerFronts(20)){
                    if(attempts>=38||addedCourts>=12||homes-ledger.home>=limit-2||denseAttempts>=5100)break;
                    Node n=bid.n;int du=bid.horizontal?0:bid.side,dv=bid.horizontal?bid.side:0;
                    if(mouths.stream().anyMatch(m->Math.abs(m.u-n.u)+Math.abs(m.v-n.v)<19))continue;
                    var at=ledger();attempts++;var path=trace(n.u,n.v,du,dv,18+Math.floorMod(bid.salt,9),0,1,QUIET,(int)Math.floorMod(bid.salt,3)-1,false);
                    if(path.size()>=12){boolean h=du!=0;var sides=new HashSet<Integer>();
                        for(int idx=5;idx<path.size()-1&&homes-at.home<6;idx+=3){var m=path.get(idx);
                            for(int flank:new int[]{-1,1})if(offerCompact(m,h,flank,bid.salt+idx*149+flank))sides.add(flank);}
                        if(homes-at.home>=3&&sides.size()==2){addedCourts++;mouths.add(n);continue;}
                    }
                    undo(at);lostBids.clear();denseLand=new BoroughParcels(x,z,buildings,fixtures,storedGardens);
                }
                // Compact shops take residual connected addresses; no removal of a park, alley, front steps or crops.
                int attempts2=0;
                for(var b:innerFronts(10)){
                    if(homes-ledger.home>=limit||denseAttempts>=11000||attempts2++>750)break;
                    if(offerCompact(b.n,b.horizontal,b.side,b.salt)){var first=buildings.getLast();for(int k:new int[]{-1,1})if(tightenEnd(first,k,b.salt^k))addedRows++;}
                }
                if(edition38)closeBurgages(storedGardens,Math.min(45,Math.max(14,ledger.home/2)));
            }finally{quarterPacking=beforePacking;densePacking=false;denseLand=null;}
            if(homes==ledger.home||!connected()){if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("BOROUGH37 retained=%d initial densification rejected new=%d%n",ledger.home,homes-ledger.home);undo(ledger);return base;}
            // Streets must be serialized anew because they received honest thresholds and possibly new courts.
            // Everything else, including deliberate open space, historical archives and gardens, comes from the chosen original.
            for(int i=ledger.bld;i<buildings.size();i++){var b=buildings.get(i);if(b.resident)b.roofFinish=VernacularRoof.choose(vernacular(),regionalIdentity,b.x-x,b.z-z,b.blueprint);}
            protectPublicPavement();var ways=StreetWorks.survey(roads,lanes,buildings,x,z,axis,tier,radius,metropolitan,shoreSide,palette,terrain);
            Chronicle.inlay(roads,buildings,ways,x,z);var result=new ArrayList<SettlementPiece>();
            result.addAll(SettlementPiece.roads(palette,roads.values(),seed,ways));
            var preserved=new IdentityHashMap<SettlementPiece,Integer>();for(int i=0;i<originals.size();i++)preserved.put(originals.get(i),i);
            for(var piece:base.pieces)if(piece.role!=ROAD){var slot=preserved.get(piece);result.add(slot==null?piece:buildings.get(slot));}
            result.addAll(buildings.subList(ledger.bld,buildings.size()));
            if(Boolean.getBoolean("terra.plan.debug"))System.err.printf("BOROUGH37 retained=%d added=%d continuous=%d courts=%d exactBids=%d%n",ledger.home,homes-ledger.home,addedRows,addedCourts,denseAttempts);
            return new Result(x,base.y,z,List.copyOf(result),base.form);
        }

        void finishStreetHouses(){
            for(int i=0;i<buildings.size();i++){
                var lot=buildings.get(i);
                if(!lot.blueprint.startsWith("v22_"))continue;
                var before=BlueprintCatalog.byId(lot.blueprint);
                var after=BlueprintCatalog.byId("v28_"+lot.blueprint.substring(4));
                if(after==null||before==null||after.w!=lot.w||after.d!=lot.d||
                   !Arrays.equals(before.roles,after.roles)||before.beds!=after.beds||
                   !Arrays.equals(before.spawn,after.spawn)||!before.floor.equals(after.floor))
                    throw new IllegalStateException("Mismatched street parcel "+lot.blueprint);
                if(lot.y+after.height+1>terrain.maxY())continue;
                boolean safe=true;
                for(var entry:after.columns.entrySet()){
                    long local=entry.getKey();
                    int u=(int)(local>>32),v=(int)local;
                    if(after.floor(u,v))continue;
                    int wx=lot.x+rx(u,v,lot.r),wz=lot.z+rz(u,v,lot.r);
                    int bottom=lot.y+entry.getValue()[0];
                    Cell street=roads.get(key(wx,wz));
                    if(street!=null&&bottom<street.y+3){safe=false;break;}
                    // The frontage may now have a longer overhang. Sample the
                    // new airspace, not a neighbouring chunk or the live world.
                    if(at(wx,wz).wet()||upperObstruction(lot,wx,wz)>=bottom){safe=false;break;}
                }
                if(safe)buildings.set(i,SettlementPiece.blueprintBuilding(lot.role,lot.p,
                        lot.x,lot.y,lot.z,lot.w,lot.d,lot.r,lot.seed,lot.resident,lot.grade,after.id));
            }
        }
        Optional<Result> finishPlan(int y){
            if(tier==3){
                String prefix="v07_21_"+vernacular()+"_";
                for(var group:List.of(buildings,fixtures))for(int i=0;i<group.size();i++){
                    var old=group.get(i);
                    if(old.resident||!old.blueprint.startsWith("v07_"))continue;
                    var finish=BlueprintCatalog.byId(prefix+old.blueprint);
                    if(finish!=null)group.set(i,SettlementPiece.blueprintBuilding(old.role,palette,
                        old.x,old.y,old.z,old.w,old.d,old.r,old.seed,false,old.grade,finish.id));
                }
            }
            if(!metropolitan)buildings.add(SettlementPiece.building(COURTYARD,palette,x,y,z,5,5,axis,seed,false));
            if(!legacyArchitecture)finishStreetHouses();
            protectPublicPavement();
            // Select a material, not a different-shaped model. Do this after all replacements:
            // the start's scores, doors, street-wall neighbours and variant-specific loot stay exact.
            if(city())for(var house:buildings)if(house.resident&&(house.blueprint.startsWith("v28_")||house.blueprint.startsWith("v37_close_")||house.blueprint.startsWith("v38_deep_close_")))
                house.roofFinish=VernacularRoof.choose(vernacular(),regionalIdentity,house.x-x,house.z-z,house.blueprint);
            var ways=StreetWorks.survey(roads,lanes,buildings,x,z,axis,tier,radius,metropolitan,shoreSide,palette,terrain);
            if(city())Chronicle.inlay(roads,buildings,ways,x,z);
            var result=new ArrayList<SettlementPiece>();result.addAll(SettlementPiece.roads(palette,roads.values(),seed,ways));result.addAll(buildings);result.addAll(fixtures);result.addAll(SettlementPiece.fields(palette,fields.values(),seed));
            if(!legacyArchitecture)result.addAll(GardenPlots.plan(result,terrain,this::within,x,z,tier,seed));
            // On newly planned dispersed seats, preserve the cathedral's surveyed
            // address, geometry, roads and all neighbour decisions. Its protected
            // material-only derivative avoids natural springs being generated
            // inside an authored limestone wall. Select it only at serialization;
            // an existing saved structure keeps the exact blueprint it named.
            if(dispersedSeat)for(int i=0;i<result.size();i++){
                var old=result.get(i);
                if(old.role!=CHAPEL||!old.blueprint.equals("v07_24_atelier_cathedral"))continue;
                var dry=BlueprintCatalog.byId("v07_24_atelier_cathedral_dry");
                if(dry==null||dry.w!=old.w||dry.d!=old.d)
                    throw new IllegalStateException("Missing same-parcel dry cathedral");
                result.set(i,SettlementPiece.blueprintBuilding(old.role,old.p,
                    old.x,old.y,old.z,old.w,old.d,old.r,old.seed,old.resident,old.grade,dry.id));
            }
            // Diagnostic metadata only. Older saved pieces and their NBT
            // shape remain unchanged. Monumental silhouette alone is not the
            // 350–650-house population tier specified for an actual capital.
            if(Boolean.getBoolean("terra.plan.debug"))System.err.println("FINISH tier="+tier+" kind="+kind+" coast="+shoreSide+" fort="+fortified()+" old="+oldLayout()+" metro="+metropolitan+" dispersed="+dispersedSeat+" homes="+homes);
            Form form=!metropolitan?Form.SETTLEMENT:homes>=350?Form.CAPITAL:dispersedSeat?Form.PROVINCIAL_SEAT:Form.MONUMENTAL_SEAT;
            return Optional.of(new Result(x,y,z,List.copyOf(result),form,this));
        }
    }
    static int rx(int u,int v,int r){return switch(r&3){case 0->u;case 1->-v;case 2->-u;default->v;};}
    static int rz(int u,int v,int r){return switch(r&3){case 0->v;case 1->u;case 2->-v;default->-u;};}
    /** Native heights are exact. 16x16 pages eliminate the boxed Long(x<<32|z)
     * collisions of nearby columns and its red/black bucket lookups. A rejected
     * wet start allocates only its first page; even a full city owns just its
     * local survey and discards it afterwards. Rare guard probes outside the
     * normal envelope use a sparse primitive map, never repeat a generation call. */
    static final class NativeHeights {
        private static final int E=20,O=160;
        final int cx,cz;
        private final Surface[][] pages=new Surface[E*E][];
        private final Long2ObjectOpenHashMap<Surface> far=new Long2ObjectOpenHashMap<>();
        NativeHeights(int x,int z){cx=x;cz=z;}
        Surface get(int x,int z){
            int u=x-cx+O,v=z-cz+O;
            if(u<0||v<0||u>=E*16||v>=E*16)return far.get(key(x,z));
            Surface[] p=pages[(u>>4)+(v>>4)*E];return p==null?null:p[(u&15)+16*(v&15)];
        }
        void put(int x,int z,Surface value){
            int u=x-cx+O,v=z-cz+O;
            if(u<0||v<0||u>=E*16||v>=E*16){far.put(key(x,z),value);return;}
            int page=(u>>4)+(v>>4)*E;Surface[] p=pages[page];
            if(p==null)pages[page]=p=new Surface[256];p[(u&15)+16*(v&15)]=value;
        }
    }
    private static Surface surface(Structure.GenerationContext ctx,NativeHeights cache,int x,int z){
        Surface known=cache.get(x,z);if(known!=null)return known;
        Surface exact=new Surface(ctx.chunkGenerator().getBaseHeight(x,z,Heightmap.Types.OCEAN_FLOOR_WG,ctx.heightAccessor(),ctx.randomState())-1,
            ctx.chunkGenerator().getBaseHeight(x,z,Heightmap.Types.WORLD_SURFACE_WG,ctx.heightAccessor(),ctx.randomState())-1);
        cache.put(x,z,exact);return exact;
    }
    private static int shoreSign(Structure.GenerationContext ctx,NativeHeights heights,int x,int z,int axis){
        int plus=0,minus=0;
        for(int d:new int[]{16,24,36,48})for(int u:new int[]{-18,0,18}){
            if(surface(ctx,heights,x+rx(u,d,axis),z+rz(u,d,axis)).wet())plus++;
            if(surface(ctx,heights,x+rx(u,-d,axis),z+rz(u,-d,axis)).wet())minus++;
        }
        return Math.max(plus,minus)<3?0:plus>=minus?1:-1;
    }
    // Fixed radii independent of the longest country road. Count occupied
    // foundation cells (not just lot bounding boxes) per usable, dry cell;
    // a headland is never penalised for the sea on the other side. This is
    // evaluated only for complete city candidates, never per plot/column.
    static double coreGradient(Result r,SiteTerrain terrain){
        final int span=141;
        boolean[] paved=new boolean[span*span],occupied=new boolean[span*span];
        for(var p:r.pieces()){
            if(p.role==ROAD){for(int i=0;i<p.cells.length;i+=4){int u=p.cells[i]-r.x(),v=p.cells[i+2]-r.z();if(Math.abs(u)<=70&&Math.abs(v)<=70)paved[(v+70)*span+u+70]=true;}continue;}
            if(p.cells!=null||streetFixture(p.role)||p.role==COURTYARD||p.role==DOCK)continue;
            var bp=BlueprintCatalog.byId(p.blueprint);
            if(bp!=null){for(int[] q:bp.floor_mask)markLot(r,p,q[0],q[1],occupied);}
            else for(int u=-p.w/2;u<=p.w/2;u++)for(int v=0;v<p.d;v++)markLot(r,p,u,v,occupied);
        }
        int[] dry={0,0},built={0,0};
        for(int v=-69;v<=69;v++)for(int u=-69;u<=69;u++){
            int rr=u*u+v*v,k=(v+70)*span+u+70;if(rr>=4900||paved[k])continue;
            if(!occupied[k]&&terrain.column(r.x()+u,r.z()+v).wet())continue;
            int band=rr<1444?0:1;dry[band]++;if(occupied[k])built[band]++;
        }
        return built[0]/(double)Math.max(1,dry[0])-built[1]/(double)Math.max(1,dry[1]);
    }
    private static void markLot(Result r,SettlementPiece p,int u,int v,boolean[] occupied){
        int dx=p.x-r.x()+rx(u,v,p.r),dz=p.z-r.z()+rz(u,v,p.r);
        if(Math.abs(dx)<=70&&Math.abs(dz)<=70)occupied[(dz+70)*141+dx+70]=true;
    }
    /** If the new vernacular catalogue would make a viable old site
     * impossible (steep or unusually narrow plots), preserve its proven
     * 0.6 geometry. No safety limit is weakened. Each plan is isolated. */
    private static Optional<Result> chooseFresh(SiteTerrain terrain,int x,int z,int tier,int axis,NativeHeights heights,Palette palette,long seed,int shore,long townIdentity,SettlementHistory charter){
        var modern=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shore,false);
        var kind=SettlementKind.choose(tier,mix(townIdentity^0x9c5a052dL),shore!=0,palette);
        // Only the terrain-approved monumental branch may grant a capital.
        // The old one-in-three city-kind roll is a trading town if the broad
        // plain is unavailable. Castles remain possible without a capital.
        if(kind==SettlementKind.CAPITAL)kind=SettlementKind.TRADE_CITY;
        // The dry shoulder behind a ferry or cape can enclose a small ward.
        // May fail the full floor/road survey; retain the open harbour if so.
        if(tier==3&&shore!=0&&Math.floorMod(mix(townIdentity^0x738a2dfL),6)==0
                &&(charter.origin()==SettlementHistory.Origin.FERRY||charter.origin()==SettlementHistory.Origin.HAVEN
                    ||charter.origin()==SettlementHistory.Origin.LAKESHORE))kind=SettlementKind.FORTRESS;
        modern.kind=kind;modern.regionalIdentity=townIdentity;modern.charter=charter;
        var best=modern.build();
        // If the graded ward plan passes its full civic, residence, coverage
        // and connectivity checks, extra lots are not a reason to replace it
        // with the old axial grid. Keep the conservative fallback on hard sites.
        // An accepted multi-centre seat has independent ward and civic
        // thresholds: a central park should not disqualify it on a single
        // concentric density gradient in favour of a smaller ordinary town.
        if(best.isPresent()&&(tier<3||best.get().form()!=Form.SETTLEMENT))return best;
        double gradient=best.isPresent()?coreGradient(best.get(),terrain):Double.NEGATIVE_INFINITY;
        if(Boolean.getBoolean("terra.plan.debug")&&tier==3)System.err.println("ward candidate "+seed+" / "+modern.kind+": "+(best.isPresent()?"accepted taper="+gradient:"fallback"));
        if(best.isPresent()&&gradient>0)return best;
        // Street mouths can be re-staggered for a constrained site without
        // changing its identity, the underlying terrain, or any persisted seed.
        if(tier==3 && kind!=SettlementKind.FORTRESS){
            var shifted=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shore,false);
            shifted.kind=kind;shifted.regionalIdentity=townIdentity;shifted.charter=charter;shifted.layoutSalt=15L;
            var alternate=shifted.build();
            if(alternate.isPresent()){
                double g=coreGradient(alternate.get(),terrain);
                if(g>0)return alternate;
                if(g>gradient){best=alternate;gradient=g;}
            }
        }
        if(best.isPresent())return best;
        var priorPlanner=new Planner(terrain,x,z,tier,axis,heights,palette,seed,shore,false);
        priorPlanner.kind=kind;priorPlanner.regionalIdentity=townIdentity;priorPlanner.charter=charter;priorPlanner.conservative=true;priorPlanner.upgradedConservative=true;
        var prior=priorPlanner.build();
        return best.isPresent()?best:prior;
    }
    private static Optional<Result> preferredPlan(SiteTerrain terrain,int x,int z,int tier,int axis,NativeHeights heights,Palette palette,long seed,int shore){
        Optional<Result> fallback=Optional.empty();
        var charter=SettlementHistory.inspect(terrain,x,z,tier,axis,palette,seed);
        // Trying a different street mouth is preferable to silently reverting to
        // an old, unlit village. Trials preserve the original town's identity,
        // gates, terrain, roads, architecture ledger and physical fit constraints.
        for(int trial=0;trial<4;trial++){
            long street=trial==0?seed:mix(seed+0x9e3779b97f4a7c15L*trial);
            var fresh=chooseFresh(terrain,x,z,tier,axis,heights,palette,street,shore,seed,charter);
            if(fresh.isEmpty())continue;
            var result=fresh.get();if(fallback.isEmpty())fallback=fresh;
            if(result.form()!=Form.SETTLEMENT)return fresh;
            var roles=new HashSet<Integer>();for(var p:result.pieces())roles.add(p.role);
            if(tier>0&&!roles.contains(LAMP))continue;
            if(tier==1&&shore!=0&&(!roles.contains(DOCK)||!roles.contains(FISHERY)))continue;
            if(tier==1&&shore==0&&(!roles.contains(MILL)||palette!=Palette.DESERT&&palette!=Palette.BADLANDS&&!roles.contains(TerrainWorks.FIELDS)))continue;
            if(tier==3&&(!roles.contains(STREET_TREE)||Collections.disjoint(roles,List.of(CHAPEL,GUILDHALL,CASTLE))||coreGradient(result,terrain)<=0))continue;
            return fresh;
        }
        // Never manufacture a building, bridge or door if every safe parcel failed.
        return fallback;
    }
    private static Optional<Result> planWithFallback(SiteTerrain terrain,int x,int z,int tier,int axis,NativeHeights heights,Palette palette,long seed,int shore){
        terrain=new Catchments(terrain);
        var preferred=preferredPlan(terrain,x,z,tier,axis,heights,palette,seed,shore);
        return (preferred.isPresent()?preferred:new Planner(terrain,x,z,tier,axis,heights,palette,seed,shore,true).build()).map(Result::inhabited);
    }
    /** Use the exact same planner with a hermetic height source in tests. */
    static Optional<Result> testPlan(SiteTerrain terrain,int tier,long seed,int axis,int shoreSide,Palette palette) {
        return planWithFallback(terrain,0,0,tier,axis,new NativeHeights(0,0),palette,seed,shoreSide);
    }
    static Optional<Result> testPlanAt(SiteTerrain terrain,int x,int z,int tier,long worldSeed,int axis,int shoreSide,Palette palette) {
        return planWithFallback(terrain,x,z,tier,axis,new NativeHeights(x,z),palette,mix(worldSeed^key(x,z)^0x432510a04dc4bfa5L),shoreSide);
    }
    static Optional<Result> create(Structure.GenerationContext ctx,int tier) {
        int x=ctx.chunkPos().getMiddleBlockX(),z=ctx.chunkPos().getMiddleBlockZ();
        var heights=new NativeHeights(x,z);Surface g=surface(ctx,heights,x,z);
        var biome=ctx.biomeResolver().getNoiseBiome(QuartPos.fromBlock(x),QuartPos.fromBlock(g.ground+1),QuartPos.fromBlock(z));
        if(!ctx.validBiome().test(biome))return Optional.empty();
        String id=biome.unwrapKey().map(k->k.identifier().toString()).orElse("");
        if(g.wet()||id.contains("ocean")||id.endsWith(":river")||id.contains("lake_")||id.contains("jagged_peaks"))return Optional.empty();
        int shoreX=shoreSign(ctx,heights,x,z,0),shoreZ=shoreSign(ctx,heights,x,z,1);
        var palette=Palette.select(id,g.ground,shoreX!=0||shoreZ!=0);
        long seed=mix(ctx.seed() ^ key(x,z) ^ 0x432510a04dc4bfa5L);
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
        AlpineSiting.Terrain survey=new AlpineSiting.Terrain(){
            public int ground(int wx,int wz){return surface(ctx,heights,wx,wz).ground;}
            public int top(int wx,int wz){return surface(ctx,heights,wx,wz).top;}
        };
        var alpine=AlpineSiting.inspect(survey,x,z,tier,id,ctx.chunkGenerator().getSeaLevel());
        SiteTerrain terrain=new SiteTerrain(){
            // Per structure-start, shared by orientation/layout retries and discarded afterwards.
            final Map<Long,Boolean> borehole=new HashMap<>();
            final net.minecraft.tags.TagKey<net.minecraft.world.level.biome.Biome> plains=net.minecraft.tags.TagKey.create(
                net.minecraft.core.registries.Registries.BIOME,net.minecraft.resources.Identifier.fromNamespaceAndPath("terra_settlements","capital_plains"));
            public boolean openPlain(int wx,int y,int wz){
                return ctx.biomeResolver().getNoiseBiome(QuartPos.fromBlock(wx),QuartPos.fromBlock(y),QuartPos.fromBlock(wz)).is(plains);
            }
            public boolean bearing(int wx,int wz){
                long k=key(wx,wz);Boolean cached=borehole.get(k);if(cached!=null)return cached;
                if(borehole.size()>=TerrainFit.MAX_BORES)return false;
                // Base columns are deterministic queries, not chunk lookups. The strata
                // immediately below the surface reveal shallow cave roofs and fluid pockets.
                int y=column(wx,wz).ground;
                var base=ctx.chunkGenerator().getBaseColumn(wx,wz,ctx.heightAccessor(),ctx.randomState());
                boolean ok=y-2>=ctx.heightAccessor().getMinY();
                for(int h=y;h>=y-2&&ok;h--){
                    var state=base.getBlock(h);
                    ok=state.isSolid()&&state.getFluidState().isEmpty();
                }
                borehole.put(k,ok);return ok;
            }
            public AlpineSiting.Profile alpine(){return alpine;}
            public Surface column(int wx,int wz){return surface(ctx,heights,wx,wz);}
            public boolean marine(int wx,int y,int wz){return ctx.biomeResolver().getNoiseBiome(QuartPos.fromBlock(wx),QuartPos.fromBlock(y),QuartPos.fromBlock(wz)).is(net.minecraft.tags.BiomeTags.IS_OCEAN);}
            public int maxY(){return ctx.heightAccessor().getMaxY();}
        };
        terrain=new Catchments(terrain);
        var plan=preferredPlan(terrain,x,z,tier,axis,heights,palette,seed,axis==0?shoreX:shoreZ);
        if(plan.isEmpty())plan=preferredPlan(terrain,x,z,tier,1-axis,heights,palette,seed,axis==0?shoreZ:shoreX);
        if(plan.isEmpty())plan=new Planner(terrain,x,z,tier,axis,heights,palette,seed,axis==0?shoreX:shoreZ,true).build();
        if(plan.isEmpty())plan=new Planner(terrain,x,z,tier,1-axis,heights,palette,seed,axis==0?shoreZ:shoreX,true).build();
        return plan.map(Result::inhabited);
    }
}
