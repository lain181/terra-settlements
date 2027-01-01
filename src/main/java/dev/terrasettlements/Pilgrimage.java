package dev.terrasettlements;

import java.util.*;
import java.util.concurrent.CompletableFuture;
import net.fabricmc.fabric.api.event.lifecycle.v1.*;
import net.fabricmc.fabric.api.event.player.*;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.minecraft.core.*;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.util.Prediction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.npc.villager.*;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.*;
import net.minecraft.world.item.trading.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;

/** One bounded lookup per reader. No structure generation inside worldgen or the login packet. */
final class Pilgrimage {
    static final String MARK="terra_kenoma_35";
    static final Map<String,Integer> routes=Map.of("begin",0,"path0",6,"path1",7,"path2",8,"path3",0,"atlas",4,"east",7,"west",9,"ink",5);
    private static final Map<UUID,Search> active=new LinkedHashMap<>();
    private static final Map<UUID,Integer> retry=new HashMap<>();
    private static final Map<Long,Optional<Site>> cache=new LinkedHashMap<>(){
        protected boolean removeEldestEntry(Map.Entry<Long,Optional<Site>> e){return size()>1024;}
    };
    // Stop competing with player/chunky terrain on login. A server may have many
    // readers, but at most one intentional distant structure query in flight.
    private static CompletableFuture<ChunkResult<ChunkAccess>> terrainQuery;
    // A runtime-only, finite ticket for one STRUCTURE_STARTS query. Vanilla's UNKNOWN ticket
    // expires after a single tick; a slow region can otherwise vanish before its starts arrive.
    private static net.minecraft.server.level.TicketType surveyTicket;
    private static final int SURVEY_RADIUS=net.minecraft.server.level.ChunkLevel.byStatus(net.minecraft.server.level.FullChunkStatus.FULL)
                                         -net.minecraft.server.level.ChunkLevel.byStatus(ChunkStatus.STRUCTURE_STARTS);
    private static Search leaseOwner;
    private static ServerLevel leaseWorld;
    private static ChunkPos leasePos;
    private static long leaseDeadline;
    private static void releaseLease(Search target){
        if(target==null || leaseOwner!=target)return;
        var level=leaseWorld;var point=leasePos;
        leaseOwner=null;leaseWorld=null;leasePos=null;
        level.getChunkSource().removeTicketWithRadius(surveyTicket,point,SURVEY_RADIUS);
    }
    private static void startLease(Search task,ServerLevel world,ChunkPos pos){
        if(leaseOwner!=null)throw new IllegalStateException("Concurrent lore structure ticket");
        world.getChunkSource().addTicketWithRadius(surveyTicket,pos,SURVEY_RADIUS);
        leaseOwner=task;leaseWorld=world;leasePos=pos;leaseDeadline=System.nanoTime()+90_000_000_000L;
    }
    private static void cancel(UUID uuid){var task=active.remove(uuid);releaseLease(task);}
    static final String AFTER="terra_kenoma_rubbing";
    static void welcome(ServerPlayer p){
        if(p.entityTags().contains(MARK))return;
        var starter=Leaves.make("begin");
        if(!p.getInventory().add(starter))p.getInventory().placeItemBackInInventory(starter,Prediction.SERVER_ONLY);
        p.addTag(MARK);
    }
    static void install(){
        surveyTicket=net.minecraft.core.Registry.register(net.minecraft.core.registries.BuiltInRegistries.TICKET_TYPE,TerraSettlements.id("kenoma_survey"),new net.minecraft.server.level.TicketType(160,net.minecraft.server.level.TicketType.FLAG_LOADING));
        ServerPlayConnectionEvents.JOIN.register((handler,sender,server)->welcome(handler.player));
        ServerPlayerEvents.COPY_FROM.register((old,p,alive)->{
            for(String mark:List.of(MARK,AFTER))if(old.entityTags().contains(mark))p.addTag(mark);
        });
        ServerPlayConnectionEvents.DISCONNECT.register((handler,server)->{
            var id=handler.player.getUUID();cancel(id);retry.remove(id);
        });
        ServerLifecycleEvents.SERVER_STOPPING.register(s->releaseLease(leaseOwner));
        ServerLifecycleEvents.SERVER_STOPPED.register(s->{active.clear();retry.clear();cache.clear();terrainQuery=null;});
        ServerTickEvents.END_SERVER_TICK.register(Pilgrimage::tick);
        UseItemCallback.EVENT.register((player,world,hand)->{
            if(player instanceof ServerPlayer p && world==p.level().getServer().overworld())
                opened(p,p.getItemInHand(hand));
            // Do not swallow use: the normal written-book screen must still open.
            return InteractionResult.PASS;
        });
        UseEntityCallback.EVENT.register((p,w,h,e,hit)->{
            if(w instanceof ServerLevel && e instanceof Villager v && !v.isBaby() && !p.isSpectator())trade(v);
            return InteractionResult.PASS;
        });
    }
    static void opened(ServerPlayer p,ItemStack book){
        String id=Leaves.id(book);
        if(!routes.containsKey(id)||!p.isAlive()||p.isSpectator()||p.level()!=p.level().getServer().overworld())return;
        if(book.get(DataComponents.CUSTOM_DATA).copyTag().contains("kenomaPos"))return;
        var uuid=p.getUUID();
        if(active.containsKey(uuid)||active.size()>=4||p.level().getServer().getTickCount()<retry.getOrDefault(uuid,0))return;
        active.put(uuid,new Search(p.level(),p.blockPosition(),id));
        p.sendSystemMessage(Leaves.tr("notice",0),true);
    }
    static void trade(Villager v){
        var prof=v.getVillagerData().profession();
        if(prof.is(VillagerProfession.LIBRARIAN)){
            sell(v,"begin",2);
        } else if(prof.is(VillagerProfession.CARTOGRAPHER)){
            sell(v,"atlas",8);
        }
    }
    private static void sell(Villager v,String id,int price){
        var list=v.getOffers();
        if(list.stream().noneMatch(o->id.equals(Leaves.id(o.getResult()))))
            list.add(new MerchantOffer(new ItemCost(Items.EMERALD,price),Leaves.make(id),6,2,0.03f));
    }
    record Site(BlockPos pos,int group,int tier,boolean archive,int primary){}
    static int school(int goal){return switch(goal){case 5,8->3;case 6,9->1;case 7->2;default->goal;};}
    static int sourceFor(int goal){return switch(goal){
        case 6->KenomaShelves.SHROUD;case 7->KenomaShelves.HOSPITAL;
        case 8->KenomaShelves.FRAME;case 9->KenomaShelves.TALLY;default->0;};}
    static boolean accepts(Site s,int goal){
        if(goal==4)return s.tier>=2;
        return s.group==school(goal)&&(goal!=5||s.archive)&&(sourceFor(goal)==0||s.primary==sourceFor(goal));
    }
    static Deque<ChunkPos> candidates(ServerLevel level,BlockPos origin,int goal){
        if(!level.structureManager().shouldGenerateStructures())return new ArrayDeque<>();
        var state=level.getChunkSource().getGeneratorState();
        var places=new HashSet<ChunkPos>();
        for(var h:state.possibleStructureSets()){
            if(!(h.value().placement() instanceof RandomSpreadStructurePlacement spread)||
                h.value().structures().stream().noneMatch(s->s.structure().value() instanceof SettlementStructure))continue;
            int n=spread.spacing();
            for(int i=-12;i<=12;i++)for(int j=-12;j<=12;j++){
                var cp=spread.getPotentialStructureChunk(level.getSeed(),(origin.getX()>>4)+i*n,(origin.getZ()>>4)+j*n);
                if(goal!=4){
                    int kind=Reliquary.group(level.getSeed(),cp);if(kind!=school(goal))continue;
                    long mark=KenomaShelves.imprint(level.getSeed(),cp);
                    if(goal==5&&!KenomaShelves.sealed(mark))continue;
                    if(sourceFor(goal)!=0&&KenomaShelves.witness(kind,mark)!=sourceFor(goal))continue;
                }
                if(!level.getWorldBorder().isWithinBounds(cp))continue;
                if(goal==4&&distance(cp,origin)<128*128)continue;
                places.add(cp);
            }
        }
        return new ArrayDeque<>(places.stream().sorted(Comparator.comparingLong(p->distance(p,origin))).limit(80).toList());
    }
    static long distance(ChunkPos c,BlockPos o){
        long x=c.getMiddleBlockX()-o.getX(),z=c.getMiddleBlockZ()-o.getZ();return x*x+z*z;
    }
    static Optional<Site> inspect(ChunkAccess chunk){
        return chunk.getAllStarts().values().stream().filter(s->s.isValid()).flatMap(s->s.getPieces().stream())
            .filter(Reliquary.class::isInstance).map(Reliquary.class::cast).map(r->new Site(r.hatch(),r.kind,r.tier,r.scattered&&KenomaShelves.sealed(r.imprint),r.scattered?KenomaShelves.witness(r.kind,r.imprint):0)).findFirst();
    }
    static final class Search {
        final String id;
        final int goal;
        final Deque<ChunkPos> todo;
        CompletableFuture<ChunkResult<ChunkAccess>> pending;
        ChunkPos next;
        Search(ServerLevel l,BlockPos origin,String id){
            this.id=id;goal=routes.get(id);todo=candidates(l,origin,goal);
        }
        boolean abort;
        boolean step(ServerPlayer p,ItemStack item){
            var world=p.level();
            if(pending!=null){
                if(!pending.isDone()){
                    if(this==leaseOwner && System.nanoTime()-leaseDeadline>=0){releaseLease(this);abort=true;}
                    if(abort){retry.put(p.getUUID(),world.getServer().getTickCount()+1200);p.sendSystemMessage(Leaves.tr("notice",1));return true;}
                    // Refreshed only by the owner while its reader is online and still holds the book.
                    if(this==leaseOwner)world.getChunkSource().addTicketWithRadius(surveyTicket,leasePos,SURVEY_RADIUS);
                    return false;
                }
                releaseLease(this);
                if(!pending.isCompletedExceptionally()){
                    var chunk=pending.join().orElse(null);
                    if(chunk!=null)cache.put(next.pack(),inspect(chunk));
                }
                pending=null;
            }
            while(next!=null||!todo.isEmpty()){
                if(next==null){
                    next=todo.removeFirst();
                    if(!cache.containsKey(next.pack())){
                        if(leaseOwner!=null || terrainQuery!=null&&!terrainQuery.isDone()){
                            todo.addFirst(next);next=null;return false;
                        }
                        ChunkPos target=next;
                        // The off-thread overload schedules its work on the chunk executor and never managedBlocks the tick.
                        var source=world.getChunkSource();
                        startLease(this,world,target);
                        try{
                            pending=terrainQuery=CompletableFuture.supplyAsync(()->source.getChunkFuture(target.x(),target.z(),ChunkStatus.STRUCTURE_STARTS,true)).thenCompose(x->x);
                        }catch(RuntimeException | Error failure){releaseLease(this);throw failure;}
                        return false;
                    }
                }
                var result=cache.getOrDefault(next.pack(),Optional.empty());next=null;
                if(result.isEmpty())continue;
                Site s=result.get();
                if(!accepts(s,goal)||!world.getWorldBorder().isWithinBounds(s.pos))continue;
                write(item,s);
                p.getInventory().setChanged();
                p.sendSystemMessage(address(s));
                return true;
            }
            retry.put(p.getUUID(),world.getServer().getTickCount()+1200);
            p.sendSystemMessage(Leaves.tr("notice",1));
            return true;
        }
    }
    static Component address(Site s){
        var pos=s.pos;
        return Component.empty().append(Leaves.tr("tiers",s.tier)).append(" · ").append(Leaves.tr("sites",s.group))
            .append("\n\nX  "+pos.getX()+"\nY  "+pos.getY()+"\nZ  "+pos.getZ()+"\n\n").append(Leaves.tr("notice",2));
    }
    static void write(ItemStack item,Site s){
        Leaves.addAddress(item,address(s));
        CustomData.update(DataComponents.CUSTOM_DATA,item,t->t.putLong("kenomaPos",s.pos.asLong()));
    }
    static ItemStack blank(ServerPlayer p,String id){
        var inv=p.getInventory();
        for(int i=0;i<inv.getContainerSize();i++){
            ItemStack stack=inv.getItem(i);
            if(id.equals(Leaves.id(stack))&&!stack.get(DataComponents.CUSTOM_DATA).copyTag().contains("kenomaPos"))return stack;
        }
        return ItemStack.EMPTY;
    }
    static boolean bind(ServerPlayer p,ItemStack compass,long destination){
        if(!compass.is(Items.COMPASS)||compass.getCount()!=1)return false;
        var old=compass.get(DataComponents.LODESTONE_TRACKER);
        if(old!=null){
            var data=compass.get(DataComponents.CUSTOM_DATA);
            if(data==null||data.copyTag().getLongOr("kenomaNeedle",~destination)==destination)return false;
            var target=old.target();
            if(old.tracked()||target.isEmpty()||!data.copyTag().contains("kenomaNeedle")||
                 target.get().pos().asLong()!=data.copyTag().getLongOr("kenomaNeedle",0))return false;
        }
        compass.set(DataComponents.LODESTONE_TRACKER,new LodestoneTracker(Optional.of(GlobalPos.of(Level.OVERWORLD,BlockPos.of(destination))),false));
        CustomData.update(DataComponents.CUSTOM_DATA,compass,t->t.putLong("kenomaNeedle",destination));
        p.getInventory().setChanged();
        return true;
    }
    private static void tick(MinecraftServer server){
        Echoes.tick(server);
        int tick=server.getTickCount();
        if(tick%5!=0)return;
        for(ServerPlayer p:server.getPlayerList().getPlayers())tickReader(p,tick);
    }
    static void tickReader(ServerPlayer p,int tick){
        var uuid=p.getUUID();
        if(p.level()!=p.level().getServer().overworld()||!p.isAlive()||p.isSpectator()){cancel(uuid);return;}
        Search task=active.get(uuid);
        if(task!=null && tick%20==0){
            // Opening the book once is enough. Finish in the backpack, but never start there.
            ItemStack candidate=blank(p,task.id);
            if(candidate.isEmpty()||task.step(p,candidate))cancel(uuid);
            else if(tick%300==0)p.sendSystemMessage(Leaves.tr("notice",4),true);
        }
        // Keep the offhand compass gesture independent of chunk generation.
        if(!p.isShiftKeyDown()||!p.getOffhandItem().is(Items.COMPASS))return;
        var held=p.getMainHandItem();
        if(!routes.containsKey(Leaves.id(held)))return;
        var tag=held.get(DataComponents.CUSTOM_DATA).copyTag();
        if(tag.contains("kenomaPos")&&bind(p,p.getOffhandItem(),tag.getLongOr("kenomaPos",0L)))
            p.sendSystemMessage(Leaves.tr("notice",3),true);
    }
}
