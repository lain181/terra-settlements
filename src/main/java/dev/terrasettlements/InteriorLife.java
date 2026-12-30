package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import static dev.terrasettlements.BuildingUse.*;
import static dev.terrasettlements.SettlementPlan.*;

/** New-start stock, tied to original occupied rooms and reachable workplaces.
 * A label in the planner is NOT proof that a building contains a forge.
 * Never mutate a catalogue asset, add a new chest, or inspect a neighbouring
 * chunk. Profiles are derived deterministically from the immutable blueprint.
 */
final class InteriorLife {
    record At(int u,int h,int v) {
        At add(int dx,int dy,int dz){return new At(u+dx,h+dy,v+dz);}
        int distance(At a){return Math.abs(u-a.u)+Math.abs(h-a.h)+Math.abs(v-a.v);}
    }
    enum Trade {
        HOUSE, BAKER, INN, MERCER, SMITH, WEAVER, HERBALIST, WOODWORKER, POTTER, FISHER,
        CROFTER, STORE, MARKET, NONE, MAPMAKER, PRINTER;
        String table(){return "life_"+name().toLowerCase(Locale.ROOT);}
    }
    record Room(At pos,String block) {}
    record Profile(Trade trade,List<Room> containers,int reachableBench,int bedHeads,int groundNodes) {}
    record Stock(At position,Trade trade) {}
    static String name(BlueprintCatalog.StateSpec s){return s.Name().substring("minecraft:".length());}
    private static final Set<String> STATIONS=Set.of("furnace","smoker","loom","blast_furnace","smithing_table","grindstone",
        "brewing_stand","cartography_table","lectern","crafting_table","fletching_table","stonecutter","cauldron","composter","barrel");
    private static final int[][] DELTAS={{1,0},{-1,0},{0,1},{0,-1}};
    private static final Map<BlueprintCatalog.Blueprint,Profile> PROFILES = new java.util.concurrent.ConcurrentHashMap<>();

    static Profile inspect(BlueprintCatalog.Blueprint bp){
        return PROFILES.computeIfAbsent(bp,InteriorLife::measure);
    }
    private static Profile measure(BlueprintCatalog.Blueprint bp){
        // Bounded ground-level circulation: an actual authored stair may
        // access upper floors, but a stock claim is never based on teleporting
        // the player through a ceiling, fence or stacked barrel.
        var raw=new HashMap<At,BlueprintCatalog.StateSpec>();
        var blocks=new HashMap<At,BlockState>();
        var stands=new ArrayList<Room>();var stations=new ArrayList<Room>();
        int beds=0;boolean publicGround=false;
        for(int i=0;i<bp.blocks.length;i+=4){
            var a=new At(bp.blocks[i],bp.blocks[i+1],bp.blocks[i+2]);var spec=bp.palette[bp.blocks[i+3]];
            String n=name(spec);
            if(a.h<0)continue;
            if(n.endsWith("_bed")&&spec.Properties()!=null&&"head".equals(spec.Properties().get("part")))beds++;
            if(a.h==0&&bp.floor(a.u,a.v))publicGround=true;
            if(a.h>6||a.v<0||a.v>=bp.d||Math.abs(a.u)>bp.w/2)continue;
            raw.put(a,spec);
            // state() resolves rotation and known blocks against the Minecraft
            // registry. Use canonical family/rotation; approved assets are not retextured.
            blocks.put(a,bp.state(bp.blocks[i+3],0,Palette.VALLEY));
            if(n.equals("chest")||n.equals("barrel")){
                // Double chests have one logical inventory; avoid both halves
                // rather than put a second loot table on the same pair.
                if(n.equals("chest")&&spec.Properties()!=null&&!spec.Properties().getOrDefault("type","single").equals("single"))continue;
                stands.add(new Room(a,n));
            }
            if(STATIONS.contains(n))stations.add(new Room(a,n));
        }
        int role=bp.roles[0];
        boolean workPublic=role==WAREHOUSE||role==GRANARY||role==MARKET||role==MILL||role==FARM||role==STABLE;
        if(!publicGround||beds==0&&!workPublic&& !residential(role))
            return new Profile(Trade.NONE,List.of(),0,beds,0);
        // Probe from the actual front door. Opening a wooden door is allowed;
        // fence/bars, private closed trapdoors and partial-height holes are not
        // treated as breathable corridor cells. Not a villager AI path solver.
        var reached=new HashSet<At>();var queue=new ArrayDeque<At>();
        var door=new At(0,1,0);
        if(stand(bp,blocks,door)){reached.add(door);queue.add(door);}
        while(!queue.isEmpty()){
            var a=queue.remove();
            for(var d:DELTAS)for(int dy:new int[]{0,1,-1}){
                if(dy>0&&!clear(blocks,a.add(0,2,0)))continue;
                var next=a.add(d[0],dy,d[1]);
                if(dy<0&&!clear(blocks,next.add(0,2,0)))continue;
                if(!reached.contains(next)&&stand(bp,blocks,next)){reached.add(next);queue.add(next);}
            }
        }
        var reachable=stations.stream().filter(r->adjacent(reached,r.pos)).toList();
        var names=new HashSet<String>();for(var r:reachable)names.add(r.block);
        Trade use=switch(role){
            case BAKERY->names.contains("smoker")||names.contains("furnace")?Trade.BAKER:Trade.HOUSE;
            case INN->names.contains("smoker")||names.contains("furnace")?Trade.INN:Trade.HOUSE;
            case MERCHANT->names.contains("cartography_table")||names.contains("lectern")||names.contains("barrel")?Trade.MERCER:Trade.HOUSE;
            case SMITHY->names.contains("blast_furnace")||names.contains("smithing_table")||names.contains("grindstone")?Trade.SMITH:Trade.HOUSE;
            case WEAVER->names.contains("loom")?Trade.WEAVER:Trade.HOUSE;
            case APOTHECARY->names.contains("brewing_stand")?Trade.HERBALIST:Trade.HOUSE;
            case CARPENTER->names.contains("crafting_table")||names.contains("fletching_table")?Trade.WOODWORKER:Trade.HOUSE;
            case POTTERY->names.contains("furnace")||names.contains("cauldron")?Trade.POTTER:Trade.HOUSE;
            case FISHERY->names.contains("barrel")?Trade.FISHER:Trade.HOUSE;
            case EDGE_COTTAGE,FARM,GRANARY,MILL,STABLE->Trade.CROFTER;
            case WAREHOUSE->Trade.STORE;case MARKET->Trade.MARKET;
            default->beds>0?Trade.HOUSE:Trade.NONE;
        };
        // The printer's press and map-seller's desk have their own supplies. A
        // new catalog ID alone never creates stock without a physically reachable station.
        if(MerchantFrontages.CHART.equals(MerchantFrontages.base(bp.id)) && names.contains("cartography_table"))use=Trade.MAPMAKER;
        if(MerchantFrontages.PRINTER.equals(MerchantFrontages.base(bp.id)) && names.contains("crafting_table") && names.contains("lectern"))use=Trade.PRINTER;
        final Trade stockUse=use;
        // Choose usable storage in the same functional room. A lid trapped
        // under a beam isn't a usable chest. Barrel doors can open in cramped
        // furniture, but still need reachable neighbouring body space.
        var containers=stands.stream().filter(r->adjacent(reached,r.pos))
            .filter(r->!r.block.equals("chest")||clear(blocks,r.pos.add(0,1,0)))
            .sorted(Comparator.comparingInt((Room q)->cost(q,reachable,stockUse)).thenComparingInt(q->q.pos.u)
                .thenComparingInt(q->q.pos.h).thenComparingInt(q->q.pos.v)).toList();
        return new Profile(use,containers,reachable.size(),beds,reached.size());
    }
    // Ground-only classifier. Half-block/stair supports and authored openable
    // doors are accepted. Treat unsupported air as unsafe and don't assume
    // ladder movement or upper-floor navigation. Native QA measures all floors.
    private static boolean stand(BlueprintCatalog.Blueprint bp,Map<At,BlockState> blocks,At a){
        if(a.h<1||a.h>4||Math.abs(a.u)>bp.w/2||a.v<0||a.v>=bp.d)return false;
        if(!clear(blocks,a)||!clear(blocks,a.add(0,1,0)))return false;
        if(a.h==1&&bp.floor(a.u,a.v))return true;
        BlockState s=blocks.get(a.add(0,-1,0));
        if(s==null)return false;
        return s.getCollisionShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO).toAabbs().stream()
            .anyMatch(b->b.maxY>=.5&&b.minX<=.5&&b.maxX>=.5&&b.minZ<=.5&&b.maxZ>=.5);
    }
    private static boolean clear(Map<At,BlockState> blocks,At a){
        BlockState state=blocks.get(a);
        if(state==null||state.isAir())return true;
        if(!state.getFluidState().isEmpty())return false;
        String n=net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath();
        if(n.equals("fire")||n.equals("soul_fire")||n.equals("campfire")||n.equals("soul_campfire"))return false;
        if(n.endsWith("_door")&&!n.equals("iron_door"))return true;
        return state.getCollisionShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO).isEmpty();
    }
    private static boolean adjacent(Set<At> reached,At a){
        for(int[] d:DELTAS)for(int h:new int[]{0,-1,1})
            if(reached.contains(a.add(d[0],h,d[1])))return true;
        return false;
    }
    private static int cost(Room r,List<Room> stations,Trade use){
        int dist=1000;
        for(var s:stations)if(!s.block.equals("barrel")&&!s.block.equals("crafting_table")||use==Trade.WOODWORKER)
            dist=Math.min(dist,r.pos.distance(s.pos));
        if(dist==1000)dist=4;
        return dist*2+(r.block.equals("chest")?0:3)+r.pos.h;
    }
    /** Only this mixed-use commission has a physically verified cupboard
     * independent of the legacy centre-cell route. Its non-grid passage between
     * the back-to-back shelves is 1.375 blocks wide. Never infer a dye works
     * from a planning quota: this ID pins original geometry and the saved
     * commissioning role must be WEAVER. Archived version 0/1 is not affected. */
    static int newStockVersion(String id,int commissionedRole) {
        return id.isEmpty()?0:id.equals(HeritageResidences.DYER)&&commissionedRole==WEAVER?2:1;
    }
    static Optional<Stock> forPiece(int version,BlueprintCatalog.Blueprint bp,
                                    long seed,boolean resident,int role) {
        if(version==1)return choose(bp,seed,resident);
        if(version!=2||!resident||role!=WEAVER||!bp.id.equals(HeritageResidences.DYER))
            return Optional.empty();
        // These are pre-existing, reachable ground-floor barrels immediately
        // inside the original entrance. Leave the bedroom chests alone.
        var room=inspect(bp);
        var shelves=room.containers().stream().filter(c->c.block().equals("barrel")&&
            c.pos().h()==1 && c.pos().v()==12 && c.pos().u()>=-5 && c.pos().u()<=-3).toList();
        if(shelves.isEmpty())return Optional.empty();
        var c=shelves.get(Math.floorMod(seed^(seed>>>23),shelves.size()));
        return Optional.of(new Stock(c.pos(),Trade.WEAVER));
    }
    static Optional<Stock> choose(BlueprintCatalog.Blueprint bp,long seed,boolean resident){
        var profile=inspect(bp);
        if(profile.trade==Trade.NONE||profile.containers.isEmpty())return Optional.empty();
        // Non-inhabited domestic shells and decor are not free loot farms.
        if(!resident&&profile.trade!=Trade.MARKET&&profile.trade!=Trade.STORE&&profile.trade!=Trade.CROFTER)return Optional.empty();
        if(profile.trade==Trade.HOUSE&&Math.floorMod(seed,3L)==0)return Optional.empty();
        // First reachable store is chosen from the best few functional
        // neighbours, independently of blueprint traversal or chunk order.
        int top=Math.min(profile.containers.size(),profile.trade==Trade.HOUSE?3:2);
        Room store=profile.containers.get(Math.floorMod(seed^(seed>>>23),top));
        return Optional.of(new Stock(store.pos,profile.trade));
    }
}
