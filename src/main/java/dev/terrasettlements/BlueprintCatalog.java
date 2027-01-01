package dev.terrasettlements;

import com.google.gson.Gson;
import static dev.terrasettlements.BuildingUse.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

/** Curated immutable actual voxel blueprints. Geometry is selected before
 * terrain grading, and its identity is preserved in each structure start.
 * All assets are original or explicitly redistributable under their notice. */
final class BlueprintCatalog {
    private static final String BASE="/assets/terra_settlements/blueprints/";
    private static final Gson GSON=new Gson();
    private static final Rotation[] ROT={Rotation.NONE,Rotation.CLOCKWISE_90,Rotation.CLOCKWISE_180,Rotation.COUNTERCLOCKWISE_90};
    private static final Map<String,Blueprint> ALL=load();
    private static final List<Blueprint> CHOICES=ALL.values().stream().filter(b->!b.id.startsWith("v37_close_")&&!b.id.startsWith("v38_deep_close_")&&!b.id.startsWith("v07_24_atelier_")&&!MerchantFrontages.owns(b.id)&&!b.id.contains("_lime38")).filter(Blueprint::generates).toList();
    private static final List<Blueprint> REVIEWED=CHOICES.stream().filter(Blueprint::approved).toList();
    static List<Blueprint> reviewed(){return REVIEWED;}
    static List<Blueprint> choices(){return CHOICES;}
    /** Group only immutable eligibility. Lot size, actual site, seed, usage and
     * legacy sorting/selection remain per-call. No world/coordinate is retained.
     * The bound is four historical contexts x 41 roles x installed palettes;
     * unknown future contexts/roles still get the exact uncached result. */
    private record PoolKey(int role, Palette family, String context) {}
    private record Pools(List<Blueprint> current, List<Blueprint> v09, List<Blueprint> legacy) {}
    private static final java.util.concurrent.ConcurrentMap<PoolKey,Pools> ELIGIBLE=new java.util.concurrent.ConcurrentHashMap<>();
    private static Pools eligible(int role,Palette family,String context){
        PoolKey k=new PoolKey(role,family,context);
        if(role<0||role>BuildingUse.CASTLE||!("hamlet".equals(context)||"village".equals(context)||"town".equals(context)||"city".equals(context)))return buildPools(k);
        return ELIGIBLE.computeIfAbsent(k,BlueprintCatalog::buildPools);
    }
    private static Pools buildPools(PoolKey k){
        var current=new ArrayList<Blueprint>();var v09=new ArrayList<Blueprint>();var legacy=new ArrayList<Blueprint>();
        for(Blueprint b:CHOICES){
            if(!b.role(k.role)||b.familyPenalty(k.family)>=1000||b.contextPenalty(k.context,k.role)>=1000)continue;
            if(!b.requiresWard()){current.add(b);if(!b.id.startsWith("v07_10_"))v09.add(b);}
            if(!b.architecture07())legacy.add(b);
        }
        return new Pools(List.copyOf(current),List.copyOf(v09),List.copyOf(legacy));
    }
    record StateSpec(String Name,Map<String,String> Properties){}
    static final class Blueprint {
        String id,source;int[] roles;String[] families,contexts;int w,d,height;int[] spawn;int[][] floor_mask;StateSpec[] palette;int[] blocks;boolean mirror;
        transient Set<Long> floor;transient Map<Long,int[]> columns;transient Set<Long> floorPresent,lowOccupancy;transient EnumMap<Palette,BlockState[][]> states;transient int beds;
        boolean floor(int u,int v){return floor.contains(key(u,v));}
        transient volatile byte[] apronDistance;
        int distanceToFloor(int u,int v){
            // Exact L1 apron, capped at two. Grading rejected candidates visits
            // this immutable function many times on worldgen worker threads.
            int half=w/2+2,stride=half*2+1;
            if(u>=-half&&u<=half&&v>=-3&&v<=d+1){
                byte[] dist=apronDistance;
                if(dist==null){
                    dist=new byte[stride*(d+5)];Arrays.fill(dist,(byte)3);
                    for(int[] f:floor_mask)for(int dz=-2;dz<=2;dz++)for(int dx=-(2-Math.abs(dz));dx<=2-Math.abs(dz);dx++){
                        int i=f[0]+dx+half,j=f[1]+dz+3;
                        if(i<0||i>=stride||j<0||j>=d+5)continue;
                        int k=i+j*stride,n=Math.abs(dx)+Math.abs(dz);
                        if(dist[k]>n)dist[k]=(byte)n;
                    }
                    // Concurrent first reads can construct identical private
                    // tables. Publish only after all distances have been written.
                    apronDistance=dist;
                }
                return dist[u+half+(v+3)*stride];
            }
            if(floor(u,v))return 0;
            for(int radius=1;radius<=2;radius++)for(int dx=-radius;dx<=radius;dx++)for(int dz=-radius;dz<=radius;dz++)
                if(Math.abs(dx)+Math.abs(dz)<=radius&&floor(u+dx,v+dz))return radius;
            return 3;
        }
        int familyPenalty(Palette p){
            // Author assets are explicit terrain-ward offers, never generic legacy/fallback choices.
            if(id.startsWith("v19_trek_"))return 1000;
            if(exactFamily(p))return 0;
            // Imported MIT harbor vernacular is region-specific, not a temperate fallback.
            if(id.startsWith("v16_mit_port_")||id.startsWith("v17_")||id.startsWith("v07_17_"))return 1000;
            // Measured vernacular archetypes are climate-specific; a low Scottish
            // croft is not an alpine chalet merely because both use spruce.
            if(architecture07())return 1000;
            // Temperate originals and MIT plains designs remain geometrically
            // distinct; use local timber when a neighboring climate lacks
            // its own licensed blueprint. Never assign a desert hut to snow.
            Set<String> temperate=Set.of("VALLEY","ALPINE","TAIGA","SNOW","HIGHLAND","COAST","ATLANTIC","BIRCH","CHERRY","DARKWOOD","MUSHROOM","MARSH");
            if(temperate.contains(p.name())&&Arrays.stream(families).anyMatch(temperate::contains))return 5;
            if((p==Palette.JUNGLE||p==Palette.SAVANNA)&&Arrays.asList(families).contains("SAVANNA"))return 3;
            return 1000;
        }
        int contextPenalty(String context,int role){
            if(contexts==null||contexts.length==0)return 5;
            if(Arrays.asList(contexts).contains(context))return 0;
            boolean edge=role==BuildingUse.EDGE_COTTAGE||role==BuildingUse.GRANARY||role==BuildingUse.STABLE||role==SettlementPlan.BARN||role==BuildingUse.WAREHOUSE;
            if(edge&&(context.equals("city")||context.equals("town"))&&Arrays.asList(contexts).contains("edge"))return 1;
            return 1000;
        }
        boolean role(int role){for(int r:roles)if(r==role)return true;return false;}
        boolean approved(){return !mirror && ArchitectureReview.approved(id);}
        boolean generates(){return !ArchitectureReview.reviewedCollection(id)||approved();}
        boolean supplementaryCoastalHouse(){return id.equals("v17_lost_lane_house")||id.equals("v17_lost_guild_fletcher");}
        boolean exactFamily(Palette family){
            // The reviewer approved unchanged temperate masonry for dry residential
            // streets only in these two coastal cultures, not quays or taiga.
            return Arrays.asList(families).contains("ANY")||Arrays.asList(families).contains(family.name())
                ||supplementaryCoastalHouse()&&(family==Palette.COAST||family==Palette.ATLANTIC);
        }
        boolean original(){return source.toLowerCase(Locale.ROOT).startsWith("original");}
        // Small workshop ensembles are explicitly sited by street and use. If
        // exposed to generic fit scoring they displace the rural patch/fallback.
        boolean requiresWard(){return ArchitectureReview.reviewedCollection(id);}
        boolean architecture07(){return id.startsWith("v07_")&&original();}
        String archetype(){return id.endsWith("_mirrored")?id.substring(0,id.length()-9):id;}
        private String regionalName(String name,Palette target){
            if(original()||approved()||Arrays.asList(families).contains(target.name()))return name;
            String wood=switch(target){
                case ALPINE,TAIGA,SNOW,HIGHLAND,COAST,ATLANTIC->"spruce";
                case BIRCH->"birch";case DARKWOOD->"dark_oak";case MARSH->"mangrove";case JUNGLE->"jungle";default->"oak";
            };
            String changed=name.replace("minecraft:oak_","minecraft:"+wood+"_").replace("minecraft:stripped_oak_","minecraft:stripped_"+wood+"_");
            return BuiltInRegistries.BLOCK.containsKey(Identifier.parse(changed))?changed:name;
        }
        synchronized BlockState state(int index,int rot,Palette region){
            if(states==null)states=new EnumMap<>(Palette.class);
            BlockState[][] matrix=states.get(region);
            if(matrix==null){
                matrix=new BlockState[4][palette.length];
                for(int i=0;i<palette.length;i++){
                    StateSpec q=palette[i];var id=Identifier.parse(regionalName(q.Name(),region));
                    if(!BuiltInRegistries.BLOCK.containsKey(id))throw new IllegalStateException("Unknown block "+q.Name()+" in "+this.id);
                    BlockState s=BuiltInRegistries.BLOCK.getValue(id).defaultBlockState();
                    if(q.Properties()!=null)for(var e:q.Properties().entrySet()){
                        Property<?> p=s.getBlock().getStateDefinition().getProperty(e.getKey());
                        if(p==null)throw new IllegalStateException("Unknown property "+e+" in "+q.Name()+" / "+this.id);
                        s=with(s,p,e.getValue());
                    }
                    if(mirror)s=s.mirror(Mirror.FRONT_BACK);
                    for(int r=0;r<4;r++)matrix[r][i]=s.rotate(ROT[r]);
                }
                states.put(region,matrix);
            }
            return matrix[rot&3][index];
        }
        Blueprint mirrored(){
            Blueprint m=new Blueprint();m.id=id+"_mirrored";m.source=source;m.roles=roles;m.families=families;m.contexts=contexts;m.w=w;m.d=d;m.height=height;m.mirror=true;m.palette=palette;
            m.blocks=blocks.clone();for(int i=0;i<m.blocks.length;i+=4)m.blocks[i]=-m.blocks[i];
            m.floor_mask=Arrays.stream(floor_mask).map(f->new int[]{-f[0],f[1]}).toArray(int[][]::new);
            m.spawn=spawn==null?null:new int[]{-spawn[0],spawn[1],spawn[2]};m.validate();return m;
        }
        private void validate(){
            boolean monumental=id!=null && id.startsWith("v07_24_");
            int maxH=monumental?84:50;
            int maxW=monumental?55:"v19_trek_plains_cottage".equals(FavoriteArchitecture.base(id))?37:35;
            int maxD=monumental?60:"v19_trek_plains_cottage".equals(FavoriteArchitecture.base(id))?44:"v19_trek_wooden_manor".equals(id)?48:38;
            if(id==null||!id.matches("[a-z0-9_]+")||source==null||roles==null||families==null||w<5||w>maxW||(w&1)==0||d<5||d>maxD||height>maxH||height<3||palette==null||blocks==null||blocks.length%4!=0||floor_mask==null)throw new IllegalStateException("Invalid blueprint descriptor "+id);
            floor=new LinkedHashSet<>();columns=new LinkedHashMap<>();floorPresent=new HashSet<>();lowOccupancy=new HashSet<>();beds=0;
            for(int[] f:floor_mask){if(f.length!=2||Math.abs(f[0])>w/2+2||f[1]<-3||f[1]>d+1)throw new IllegalStateException("Bad floor mask "+id);floor.add(key(f[0],f[1]));}
            Set<String> occupied=new HashSet<>();
            for(int i=0;i<blocks.length;i+=4){
                int u=blocks[i],h=blocks[i+1],v=blocks[i+2],idx=blocks[i+3];
                if(Math.abs(u)>w/2+2||v< -3||v>d+1||h< -3||h>maxH||idx<0||idx>=palette.length)throw new IllegalStateException("Out of bounds blueprint "+id+" "+u+","+h+","+v);
                if(!occupied.add(u+":"+h+":"+v))throw new IllegalStateException("Duplicate voxel "+id+" "+u+","+h+","+v);
                String n=palette[idx].Name();
                if(n.contains("command_block")||n.endsWith(":structure_block")||n.endsWith(":jigsaw")||n.endsWith(":spawner")||n.endsWith(":tnt")||n.endsWith(":nether_portal")||n.endsWith(":end_portal"))throw new IllegalStateException("Excluded special block "+n+" in "+id);
                if(n.endsWith(":air")||n.endsWith(":structure_void"))continue;
                if(n.endsWith("_bed")&&palette[idx].Properties()!=null&&"head".equals(palette[idx].Properties().get("part")))beds++;
                long key=key(u,v);if(h==0)floorPresent.add(key);if(h==1||h==2)lowOccupancy.add(key);
                int[] range=columns.get(key);
                if(range==null)columns.put(key,new int[]{h,h});
                else {range[0]=Math.min(range[0],h);range[1]=Math.max(range[1],h);}
            }
            if(floor.isEmpty()||columns.isEmpty())throw new IllegalStateException("Empty blueprint "+id);
        }
    }
    static long key(int u,int v){return ((long)u<<32)^(v&0xffffffffL);}
    private static <T extends Comparable<T>> BlockState with(BlockState state,Property<T> property,String value){
        T parsed=property.getValue(value).orElseThrow(()->new IllegalStateException("Bad property "+property.getName()+"="+value));return state.setValue(property,parsed);
    }
    private static Map<String,Blueprint> load(){
        var all=new LinkedHashMap<String,Blueprint>();
        try(var in=BlueprintCatalog.class.getResourceAsStream(BASE+"index.json")){
            if(in==null)throw new IllegalStateException("Missing blueprint index");
            String[] ids=GSON.fromJson(new InputStreamReader(in,StandardCharsets.UTF_8),String[].class);
            for(String file:ids){
                if(!file.matches("[a-z0-9_]+\\.json"))throw new IllegalStateException("Invalid asset file "+file);
                try(var data=BlueprintCatalog.class.getResourceAsStream(BASE+file)){
                    if(data==null)throw new IllegalStateException("Missing blueprint "+file);
                    byte[] raw=data.readAllBytes(); Blueprint p=GSON.fromJson(new String(raw,StandardCharsets.UTF_8),Blueprint.class);p.validate();ArchitectureReview.validate(p.id,raw);
                    if(all.put(p.id,p)!=null)throw new IllegalStateException("Duplicate blueprint id "+p.id);
                }
            }
        }catch(IOException e){throw new IllegalStateException("Blueprint import failed",e);}
        // The wing changes side with the entire floor plan, stairs, shutter
        // hinges and roof states reflected together, not a cosmetic recolor.
        for(Blueprint p:List.copyOf(all.values()))if(p.original()){
            Blueprint m=p.mirrored();if(all.put(m.id,m)!=null)throw new IllegalStateException("Duplicate mirror "+m.id);
        }
        ArchitectureReview.validateCatalogue(all.keySet());
        return Collections.unmodifiableMap(all);
    }
    // A saved structure may refer to a regional finish. Keep those IDs separate
    // from the pool used to select lots and from existing structure starts.
    private static final Map<String,Blueprint> FINISHES=cityFinishes();
    private static Map<String,Blueprint> cityFinishes(){
        var out=new HashMap<String,Blueprint>();
        // local wood, light infill, stonework, roof stair/slab prefix, roof block, textile
        String[][] styles={
            {"quay","dark_oak","white_terracotta","bricks","deepslate_tile","deepslate_tiles","blue_wool"},
            {"crest","spruce","white_terracotta","cobblestone","dark_oak","dark_oak_planks","red_wool"},
            {"guild","dark_oak","calcite","stone_bricks","brick","bricks","green_wool"},
            {"pine","spruce","spruce_planks","stone_bricks","dark_prismarine","dark_prismarine","cyan_wool"},
            {"sun","acacia","smooth_sandstone","cut_sandstone","red_sandstone","red_sandstone","cyan_wool"},
            {"lagoon","mangrove","white_terracotta","orange_terracotta","dark_prismarine","dark_prismarine","orange_wool"}
        };
        for(Blueprint p:ALL.values()){
            if(!p.original()||!(p.id.startsWith("v07_09_")||p.id.startsWith("v07_10_")||p.id.startsWith("v07_22_")||p.id.startsWith("v07_25_fort_")))continue;
            if(!p.role(SettlementPlan.MARKET)&&!p.role(CHAPEL)&&!p.role(GUILDHALL)&&!p.role(COURT)&&
               !p.role(PARLIAMENT)&&!p.role(PARK)&&!p.role(FOUNTAIN)&&!p.role(WALL)&&!p.role(BASTION)&&
               !p.role(GATE)&&!p.role(CASTLE))continue;
            for(String[] s:styles){
                Blueprint b=new Blueprint();
                b.id="v07_21_"+s[0]+"_"+p.id;b.source=p.source;
                b.w=p.w;b.d=p.d;b.height=p.height;b.beds=p.beds;b.mirror=p.mirror;
                b.roles=p.roles;b.contexts=p.contexts;b.families=p.families;
                b.blocks=p.blocks;b.floor_mask=p.floor_mask;b.spawn=p.spawn;
                b.columns=p.columns;b.floor=p.floor;b.floorPresent=p.floorPresent;b.lowOccupancy=p.lowOccupancy;
                // Geometry is shared read-only. Each finish owns its own BlockState cache.
                b.palette=new StateSpec[p.palette.length];
                for(int i=0;i<p.palette.length;i++){
                    StateSpec q=p.palette[i];String name=q.Name().substring("minecraft:".length());
                    String to=switch(name){
                        case "calcite","white_terracotta" -> s[2];
                        case "stone_bricks" -> s[3];
                        case "deepslate_tile_slab","deepslate_brick_slab" -> s[4]+"_slab";
                        case "deepslate_tile_stairs","deepslate_brick_stairs" -> s[4]+"_stairs";
                        case "deepslate_tiles","deepslate_bricks" -> s[5];
                        case "red_wool" -> s[6];
                        case "stripped_spruce_log","stripped_dark_oak_log" -> "stripped_"+s[1]+"_log";
                        case "spruce_planks","dark_oak_planks" -> s[1]+"_planks";
                        case "spruce_door","dark_oak_door" -> s[1]+"_door";
                        case "spruce_fence","dark_oak_fence" -> s[1]+"_fence";
                        case "spruce_trapdoor","dark_oak_trapdoor" -> s[1]+"_trapdoor";
                        case "spruce_stairs","dark_oak_stairs" -> s[1]+"_stairs";
                        case "spruce_slab","dark_oak_slab" -> s[1]+"_slab";
                        default -> name;
                    };
                    b.palette[i]=to.equals(name)?q:new StateSpec("minecraft:"+to,q.Properties());
                }
                out.put(b.id,b);
            }
        }
        return Map.copyOf(out);
    }
    static Blueprint byId(String id){
        if(id==null||id.isEmpty())return null;
        return id.startsWith("v07_21_")?FINISHES.get(id):ALL.get(id);
    }
    static Collection<Blueprint> all(){return ALL.values();}
    /** Count a full reflected floor plan as the same architectural archetype.
     * Scores still account for physical lot size; novelty cannot force a too
     * large building into a tiny lot. This state belongs to this one settlement,
     * so speculative road/district rollback naturally restores usage. */
    private static Blueprint pick(List<Blueprint> candidates, Palette family,int w,int d,int role,String context,long seed,Map<String,Integer> uses,boolean preferFit){
        // A later challenger must never rescore the incumbent. Signed tie
        // order and final identifier comparison are the original comparator.
        Blueprint best=null;int bestScore=0;long bestTie=0;
        for(Blueprint p:candidates){
            int score=score(p,family,w,d,role,context,uses,preferFit);
            if(best!=null&&score>bestScore)continue;
            long h=tie(seed,p.id);
            if(best==null||score<bestScore||h<bestTie||h==bestTie&&p.id.compareTo(best.id)<0){best=p;bestScore=score;bestTie=h;}
        }
        return best;
    }
    private static long tie(long seed,String id){
        long z=seed^(long)id.hashCode()*0x9E3779B97F4A7C15L;
        z=(z^(z>>>30))*0xBF58476D1CE4E5B9L;z=(z^(z>>>27))*0x94D049BB133111EBL;return z^(z>>>31);
    }
    private static int score(Blueprint p,Palette family,int w,int d,int role,String context,Map<String,Integer> uses,boolean preferFit){
        int size=Math.abs(p.w-w)*2+Math.abs(p.d-d)+(p.w>w?2*(p.w-w):0);
        int repeated=uses.getOrDefault(p.archetype(),0);
        // Prefer exact regional architecture, then avoid cycling between the
        // mirror images of one house. Small fit penalties shouldn't overwhelm
        // the intended architectural diversity, especially on the outskirts.
        return size+p.familyPenalty(family)*3+p.contextPenalty(context,role)*2
                -(p.id.startsWith("v16_mit_port_")?29:p.id.startsWith("v07_10_")?27:p.architecture07()?21:p.original()?6:0)
                +Math.min(48,repeated*(preferFit?7:9));
    }
    static Blueprint smallerOriginalLegacy(int role,Palette family,int maxW,int maxD,String old,long seed,String context){
        var options=eligible(role,family,context).legacy().stream().filter(p->p.original()&&p.w<=maxW&&p.d<=maxD&&!p.id.equals(old)&&p.w*p.d<maxW*maxD).sorted(
            Comparator.comparingInt((Blueprint p)->-(p.w*p.d)).thenComparing(p->p.id)).toList();
        return options.isEmpty()?null:options.get(Math.floorMod((int)(seed^(seed>>>32)),Math.min(2,options.size())));
    }
    static Blueprint smallerOriginal(int role,Palette family,int maxW,int maxD,String old,long seed,String context,Map<String,Integer> uses){
        var options=eligible(role,family,context).current().stream().filter(p->p.original()&&p.w<=maxW&&p.d<=maxD&&!p.id.equals(old)&&p.w*p.d<maxW*maxD).toList();
        if(options.stream().noneMatch(Blueprint::architecture07)){
            var legacy=options.stream().sorted(Comparator.comparingInt((Blueprint q)->-(q.w*q.d)).thenComparing(q->q.id)).toList();
            return legacy.isEmpty()?null:legacy.get(Math.floorMod((int)(seed^(seed>>>32)),Math.min(2,legacy.size())));
        }
        return pick(options,family,maxW,maxD,role,context,seed,uses,true);
    }
    static Blueprint compact(int role,Palette family,int maxW,int maxD,boolean requireBed,long seed,String context,Map<String,Integer> uses){
        var options=eligible(role,family,context).current().stream().filter(p->p.w<=maxW&&p.d<=maxD&&(!requireBed||p.beds>0)).toList();
        if(options.stream().noneMatch(Blueprint::architecture07))return compactLegacy(role,family,maxW,maxD,requireBed,seed,context);
        return pick(options,family,maxW,maxD,role,context,seed,uses,true);
    }
    static Blueprint select(int role,Palette family,int wantedW,int wantedD,long seed,String context,boolean requireBed,Map<String,Integer> uses){
        var options=eligible(role,family,context).current().stream().filter(p->p.w<=wantedW+6&&p.d<=wantedD+5&&(!requireBed||p.beds>0)&&(!(role==BuildingUse.TOWNHOUSE||role==BuildingUse.EDGE_COTTAGE)||p.original()||p.height>=10||p.w*p.d>=wantedW*wantedD*.52)).toList();
        if(options.stream().noneMatch(Blueprint::architecture07))return selectLegacy(role,family,wantedW,wantedD,seed,context);
        return pick(options,family,wantedW,wantedD,role,context,seed,uses,false);
    }
    private static Blueprint pickV09(List<Blueprint> candidates, Palette family,int w,int d,int role,String context,long seed,Map<String,Integer> uses,boolean preferFit){
        // A later challenger must never rescore the incumbent. Signed tie
        // order and final identifier comparison are the original comparator.
        Blueprint best=null;int bestScore=0;long bestTie=0;
        for(Blueprint p:candidates){
            int score=scoreV09(p,family,w,d,role,context,uses,preferFit);
            if(best!=null&&score>bestScore)continue;
            long h=tie(seed,p.id);
            if(best==null||score<bestScore||h<bestTie||h==bestTie&&p.id.compareTo(best.id)<0){best=p;bestScore=score;bestTie=h;}
        }
        return best;
    }
    private static int scoreV09(Blueprint p,Palette family,int w,int d,int role,String context,Map<String,Integer> uses,boolean preferFit){
        int size=Math.abs(p.w-w)*2+Math.abs(p.d-d)+(p.w>w?2*(p.w-w):0);
        int repeated=uses.getOrDefault(p.archetype(),0);
        // Prefer exact regional architecture, then avoid cycling between the
        // mirror images of one house. Small fit penalties shouldn't overwhelm
        // the intended architectural diversity, especially on the outskirts.
        return size+p.familyPenalty(family)*3+p.contextPenalty(context,role)*2
                -(p.id.startsWith("v16_mit_port_")?29:p.architecture07()?21:p.original()?6:0)
                +Math.min(24,repeated*(preferFit?4:6));
    }
    static Blueprint smallerV09(int role,Palette family,int maxW,int maxD,String old,long seed,String context,Map<String,Integer> uses){
        var options=eligible(role,family,context).v09().stream().filter(p->p.original()&&p.w<=maxW&&p.d<=maxD&&!p.id.equals(old)&&p.w*p.d<maxW*maxD).toList();
        if(options.stream().noneMatch(Blueprint::architecture07)){
            var legacy=options.stream().sorted(Comparator.comparingInt((Blueprint q)->-(q.w*q.d)).thenComparing(q->q.id)).toList();
            return legacy.isEmpty()?null:legacy.get(Math.floorMod((int)(seed^(seed>>>32)),Math.min(2,legacy.size())));
        }
        return pickV09(options,family,maxW,maxD,role,context,seed,uses,true);
    }
    static Blueprint compactV09(int role,Palette family,int maxW,int maxD,boolean requireBed,long seed,String context,Map<String,Integer> uses){
        var options=eligible(role,family,context).v09().stream().filter(p->p.w<=maxW&&p.d<=maxD&&(!requireBed||p.beds>0)).toList();
        if(options.stream().noneMatch(Blueprint::architecture07))return compactLegacy(role,family,maxW,maxD,requireBed,seed,context);
        return pickV09(options,family,maxW,maxD,role,context,seed,uses,true);
    }
    static Blueprint selectV09(int role,Palette family,int wantedW,int wantedD,long seed,String context,boolean requireBed,Map<String,Integer> uses){
        var options=eligible(role,family,context).v09().stream().filter(p->p.w<=wantedW+6&&p.d<=wantedD+5&&(!requireBed||p.beds>0)&&(!(role==BuildingUse.TOWNHOUSE||role==BuildingUse.EDGE_COTTAGE)||p.original()||p.height>=10||p.w*p.d>=wantedW*wantedD*.52)).toList();
        if(options.stream().noneMatch(Blueprint::architecture07))return selectLegacy(role,family,wantedW,wantedD,seed,context);
        return pickV09(options,family,wantedW,wantedD,role,context,seed,uses,false);
    }
    static Blueprint compactLegacy(int role,Palette family,int maxW,int maxD,boolean requireBed,long seed,String context){
        var options=eligible(role,family,context).legacy().stream().filter(p->p.w<=maxW&&p.d<=maxD&&(!requireBed||p.beds>0)).sorted(
            Comparator.comparingInt((Blueprint p)->Math.abs(p.w-maxW)*2+Math.abs(p.d-maxD)+p.familyPenalty(family)+p.contextPenalty(context,role)*2+(p.original()?-6:0)).thenComparing(p->p.id)).toList();
        return options.isEmpty()?null:options.get(Math.floorMod((int)(seed^(seed>>>32)),Math.min(3,options.size())));
    }
    static Blueprint selectLegacy(int role,Palette family,int wantedW,int wantedD,long seed,String context){
        var options=eligible(role,family,context).legacy().stream().filter(p->p.w<=wantedW+6&&p.d<=wantedD+5&&(!(role==BuildingUse.TOWNHOUSE||role==BuildingUse.EDGE_COTTAGE)||p.original()||p.height>=10||p.w*p.d>=wantedW*wantedD*.52)).sorted(
            Comparator.comparingInt((Blueprint p)->Math.abs(p.w-wantedW)*2+Math.abs(p.d-wantedD)+p.familyPenalty(family)+p.contextPenalty(context,role)*2+(p.original()?-6:0)).thenComparing(p->p.id)).toList();
        if(options.isEmpty())return null;
        boolean hero=role==BuildingUse.TOWNHOUSE||role==BuildingUse.MERCHANT||role==BuildingUse.INN||role==BuildingUse.CHAPEL||role==BuildingUse.GUILDHALL||role==BuildingUse.BAKERY;
        var originals=options.stream().filter(Blueprint::original).toList();
        var tailored=originals.stream().filter(p->p.contextPenalty(context,role)<5).toList();
        if(!tailored.isEmpty()&&Math.floorMod(seed,5)!=0)options=tailored;
        else if(!originals.isEmpty()&&(hero&&wantedW>=11||role==BuildingUse.EDGE_COTTAGE&&Math.floorMod(seed,3)!=0))options=originals;
        return options.get(Math.floorMod((int)(seed^(seed>>>32)),Math.min(options.size(),4)));
    }
}
