package dev.terrasettlements;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.*;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.LecternBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;

/** Catalogue and physical provenance, edition 411/37. A grade describes information,
 * not an equal-probability loot roll. No saved global state, chunk scans or tickets. */
final class KenomaShelves {
    enum Site {
        HOME(1), PORT(1), WORKSHOP(1), MINE(1), CEMETERY(1), MARKET(1),
        ROAD(2), WAX(2), EASTERN_SEAL(3), ARCHIVE(3), UNDERCROFT(3), HIDDEN_MINE(3),
        DEEP_GALLERY(4), BLACK_DOOR(4), THRONE_NICHE(5);
        final int grade; Site(int grade){this.grade=grade;}
    }
    record Book(String id,int grade,List<Site> places){}
    record Catalog(Map<String,Book> entries,Map<Site,List<String>> pools){}
    static final Map<ResourceKey<LootTable>,Site> STOCK = stock();
    private static final Set<String> ROUTE = Set.of("begin","path0","path1","path2","path3","atlas","east","west","ink");
    private static final Set<String> ANCHORS=Set.of("agatha","life_seven_stitch","evidence_hem_gauge","evidence_choir_knots");
    private static final String[] HOLDS={"seal7","verdict","apoc","artist","epilogue"};
    static final Catalog CATALOG = load();
    static final int KEEP=0, HOSPITAL=1, SHROUD=2, FRAME=3, TALLY=4;
    private static ResourceKey<LootTable> key(String ns,String path){return ResourceKey.create(Registries.LOOT_TABLE,Identifier.fromNamespaceAndPath(ns,path));}
    private static Map<ResourceKey<LootTable>,Site> stock(){
        var m=new HashMap<ResourceKey<LootTable>,Site>();
        add(m,Site.HOME,"life_house","life_crofter","house_supplies");
        add(m,Site.PORT,"life_fisher","fishery_stock");
        add(m,Site.WORKSHOP,"life_baker","life_herbalist","life_potter","life_smith","life_woodworker","life_weaver","life_printer","apothecary_stock","baker_goods","potter_stock","smith_stock","weaver_stock","woodworker_stock");
        add(m,Site.MARKET,"life_market","life_mercer","life_mapmaker","life_store","supply_crates");
        add(m,Site.ROAD,"life_inn");
        return Map.copyOf(m);
    }
    static void add(Map<ResourceKey<LootTable>,Site> m, Site site,String... names){
        for(String name:names)m.put(key("terra_settlements","chests/"+name),site);
    }
    static Catalog load(){
        var inventory=new TreeMap<String,Book>();var lists=new EnumMap<Site,ArrayList<String>>(Site.class);
        for(var s:Site.values())lists.put(s,new ArrayList<>());
        try(var r=new BufferedReader(new InputStreamReader(Objects.requireNonNull(KenomaShelves.class.getResourceAsStream(
                "/assets/terra_settlements/kenoma-provenance-37.tsv")),StandardCharsets.UTF_8))){
            String line;
            while((line=r.readLine())!=null){
                if(line.isBlank()||line.startsWith("#"))continue;
                var fields=line.split("\t",-1);
                if(fields.length!=3)throw new IllegalArgumentException("Malformed lore provenance: "+line);
                String id=fields[0];int grade=Integer.parseInt(fields[1]);var sites=new ArrayList<Site>();
                for(String token:fields[2].split("\\|")){
                    Site s=Site.valueOf(token);
                    if(s.grade!=grade||sites.contains(s))throw new IllegalArgumentException("Invalid lore site: "+line);
                    sites.add(s);
                    // The optional old numbered route, named primary witnesses and five originals
                    // never fall out of ordinary loot. They have separate, physical addresses.
                    if(grade!=5&&!ROUTE.contains(id)&&!ANCHORS.contains(id))lists.get(s).add(id);
                }
                if(sites.isEmpty()||inventory.putIfAbsent(id,new Book(id,grade,List.copyOf(sites)))!=null)
                    throw new IllegalArgumentException("Duplicate/unsited lore id: "+id);
            }
        }catch(IOException e){throw new UncheckedIOException(e);}
        var pools=new EnumMap<Site,List<String>>(Site.class);
        lists.forEach((s,a)->{Collections.sort(a);pools.put(s,List.copyOf(a));});
        return new Catalog(Map.copyOf(inventory),Map.copyOf(pools));
    }
    static long mix(long x){x=(x^(x>>>30))*0xbf58476d1ce4e5b9L;x=(x^(x>>>27))*0x94d049bb133111ebL;return x^(x>>>31);}
    static int roll(long h,long salt,int total){return (int)Math.floorMod(mix(h^salt),total);}
    static long imprint(long world,ChunkPos start){return mix(world^mix(start.pack()+0x27bb2ee687b0b0fdL));}
    static boolean sealed(long mark){return roll(mark,0x43a35031L,32)==0;}
    static String original(long mark){return HOLDS[roll(mark,0x1916edeb2L,HOLDS.length)];}
    static int witness(int school,long mark){
        int band=roll(mark,0x9f21c4a45L,4);
        if(school==2&&band==0)return HOSPITAL;
        if(school==1&&band==1)return SHROUD;
        if(school==3&&band==2)return FRAME;
        if(school==1&&band==3)return TALLY;
        return KEEP;
    }
    static String witnessBook(int w){
        return switch(w){case HOSPITAL->"agatha";case SHROUD->"life_seven_stitch";case FRAME->"evidence_hem_gauge";
            case TALLY->"evidence_choir_knots";default->null;};
    }
    /** Co-ordinates in the vault only, never looked up on disk during play. */
    static BlockPos witnessPos(int w){return switch(w){
        case HOSPITAL->new BlockPos(-14,0,2);case SHROUD->new BlockPos(16,1,3);
        case FRAME->new BlockPos(-13,0,-2);case TALLY->new BlockPos(-13,1,4);
        default->null;};}
    static void insert(net.minecraft.world.Container c,int slot,String id){
        if(id!=null&&c.getItem(slot).isEmpty())c.setItem(slot,Leaves.make(id));
    }
    static String select(Site site,long stamp,String excluded){
        var a=CATALOG.pools.get(site);if(a==null||a.isEmpty())return null;
        int i=roll(stamp,0x78fb1d39L^site.ordinal(),a.size());
        String id=a.get(i);
        if(Objects.equals(id,excluded))return a.size()>1?a.get((i+1)%a.size()):null;
        return id;
    }
    static boolean anchored(String id){return ANCHORS.contains(id);}
    static int grade(String id){var q=CATALOG.entries.get(id);return q==null?0:q.grade();}
    static String knownAt(String id,Site place,long hash){
        if(id==null||anchored(id))return null;
        int g=grade(id);if(g<1||g==5)return null;
        if(id.startsWith("path"))return id; // optional fixed navigational letters, indexed to their one named institution
        // Height of a niche alone is not a provenance. In particular a shuttered home or a
        // family grave never hosts an L4 manuscript, and an ordinary mine is not the lower post.
        if(g>=3&&(place==null||!CATALOG.entries.get(id).places().contains(place)))return null;
        // Documents can have been sent on by the time a copy of the directions is found.
        if(g<=2)return id;
        return roll(hash,mix(id.hashCode()),g==3?3:7)==0?id:null;
    }
    /** Public endings are ordinary stock; neither uses a dungeon, trade, achievement or prior book.
     * Sets share their mundane address; the second item is always in the same outgoing bundle. */
    static String publicMate(String id){
        if(id==null)return null;
        return switch(id){
            case "evidence_open_court"->"evidence_mint_scales";case "evidence_mint_scales"->"evidence_open_court";
            case "life_planks"->"life_oyster";case "life_oyster"->"life_planks";
            case "life_chin"->"life_shield";case "life_shield"->"life_chin";
            case "boat"->"evidence_tide_ladder";case "evidence_tide_ladder"->"boat";default->null;
        };
    }
    static String publicTitle(Site site,long h){
        if(site==Site.PORT&&roll(h,0x4cc8ab3bL,4)==0)return roll(h,0x152eL,2)==0?"evidence_tide_ladder":"life_oyster";
        if(site==Site.MARKET&&roll(h,0xa3f8669L,4)==0)return roll(h,0xfedcL,2)==0?"evidence_mint_scales":"life_chin";
        return select(site,h,null);
    }
    static List<String> stockAt(Site s,long world,BlockPos p){
        long stamp=mix(world^mix(p.asLong())^s.ordinal());
        if(roll(stamp,0x11af2bL,100)>=(s==Site.MINE?52:s==Site.ROAD?55:71))return List.of();
        String first=publicTitle(s,stamp);
        if(first==null)return List.of();
        String second=publicMate(first);
        return second==null?List.of(first):List.of(first,second);
    }
    static void install(){
        Leaves.checkIndexes(CATALOG.entries.keySet());
        // Deferred, marked Terra stock is untouched until a matching original Terra container generates its normal
        // loot. Checking a registered key is constant-time; no world access to invent a location.
        LootTableEvents.MODIFY_DROPS.register((holder,context,drops)->{
            var key=holder.unwrapKey().orElse(null);if(key==null)return;
            Site s=STOCK.get(key);if(s==null)return;
            var at=context.getOptional(LootContextParams.ORIGIN);if(at==null)return;
            for(String id:stockAt(s,context.getLevel().getSeed(),BlockPos.containing(at)))drops.add(Leaves.make(id));
        });
    }
    record Shelf(int u,int h,int v,String block){}
    private static final Map<BlueprintCatalog.Blueprint,Optional<Shelf>> furniture=new ConcurrentHashMap<>();
    // Maritime piers/chapels/gatehouses are frequently not domestic "stock" profiles. Choose ONE
    // *authored* ground-floor bookstand or barrel, independent of chunk order. No exterior excavation.
    private static Optional<Shelf> furniture(BlueprintCatalog.Blueprint b){
        return furniture.computeIfAbsent(b,bp->{
            Shelf best=null;int score=Integer.MAX_VALUE;
            for(int i=0;i<bp.blocks.length;i+=4){
                int u=bp.blocks[i],h=bp.blocks[i+1],v=bp.blocks[i+2];
                if(h<1||h>3)continue;
                String n=bp.palette[bp.blocks[i+3]].Name();
                if(!n.equals("minecraft:lectern")&&!n.equals("minecraft:barrel"))continue;
                int rank=(n.endsWith("lectern")?0:1000)+h*45+Math.abs(u)*2+Math.abs(v)*3;
                if(rank<score){score=rank;best=new Shelf(u,h,v,n);}
            }
            return Optional.ofNullable(best);
        });
    }
    static void fixture(SettlementPiece piece,BlueprintCatalog.Blueprint b,WorldGenLevel w,net.minecraft.world.level.levelgen.structure.BoundingBox clip){
        Site site=switch(piece.role){
            case SettlementPlan.DOCK->Site.PORT;
            case BuildingUse.COURT,BuildingUse.PARLIAMENT,BuildingUse.GUILDHALL,SettlementPlan.HALL->Site.MARKET;
            case BuildingUse.CHAPEL->Site.CEMETERY; // parish copies of the register kept in church
            case BuildingUse.GATE,SettlementPlan.TOWER->Site.ROAD;
            default->null;
        };
        if(site==null)return;
        var a=furniture(b).orElse(null);if(a==null)return;
        var pos=new BlockPos(piece.x+SettlementPlan.rx(a.u,a.v,piece.r),piece.y+a.h,piece.z+SettlementPlan.rz(a.u,a.v,piece.r));
        if(!clip.isInside(pos)||!piece.getBoundingBox().isInside(pos)||w.isOutsideBuildHeight(pos))return;
        long stamp=mix(w.getSeed()^mix(pos.asLong())^0x27bba1L);
        if(roll(stamp,0xff12L,10)>=(site==Site.CEMETERY||site==Site.PORT?8:5))return;
        String id=publicTitle(site,stamp);if(id==null)return;
        var ent=w.getBlockEntity(pos);
        if(ent instanceof RandomizableContainer c&&c.getLootTable()==null){
            insert(c,13,id);insert(c,15,publicMate(id));
        }else if(ent instanceof LecternBlockEntity l&&!l.hasBook()){
            var state=w.getBlockState(pos);
            w.setBlock(pos,state.setValue(BlockStateProperties.HAS_BOOK,true),Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE);
            if(w.getBlockEntity(pos) instanceof LecternBlockEntity book)book.setBook(Leaves.make(id));
        }
    }
    private KenomaShelves(){}
}
