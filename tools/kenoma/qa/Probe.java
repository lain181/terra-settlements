package dev.terrasettlements;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.core.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.Container;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.npc.villager.*;
import java.util.*;
import net.minecraft.world.item.*;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.*;
import net.minecraft.network.chat.Component;
import com.mojang.authlib.GameProfile;
public class Probe implements ModInitializer{
 static void check(boolean b,String s){if(!b)throw new AssertionError(s);}
 public void onInitialize(){
  ServerLifecycleEvents.SERVER_STARTED.register(server->{
   try {
    var w=server.overworld(); var source=w.getChunkSource();
    System.out.println("PROBE seed "+w.getSeed()+" "+source.getGenerator());
    ServerPlayer test=new ServerPlayer(server,w,new GameProfile(UUID.randomUUID(),"KenomaTester"),ClientInformation.createDefault()){
        @Override public void sendSystemMessage(Component c){System.out.println("PROBE msg "+c.getString());}
        @Override public void sendSystemMessage(Component c,boolean overlay){}
    };
    Pilgrimage.welcome(test);Pilgrimage.welcome(test);
    check(test.getInventory().countItem(Items.WRITTEN_BOOK)==1,"unique starter");
    check(!Pilgrimage.blank(test,"begin").isEmpty(),"starter lookup");
    var compass=new ItemStack(Items.COMPASS);
    Set<String> books=new TreeSet<>();var origin=new BlockPos(0,75,0);
    for(int kind=0;kind<=4;kind++){
     int count=0;
     String route=new String[]{"begin","path0","path1","path2","atlas"}[kind];
     var job=new Pilgrimage.Search(w,origin,route);
     var addressBook=kind==0?Pilgrimage.blank(test,"begin"):Leaves.make(route);
     int pages=addressBook.get(DataComponents.WRITTEN_BOOK_CONTENT).pages().size();
     while(!job.step(test,addressBook)){
        if(job.pending!=null)server.managedBlock(job.pending::isDone);
     }
     var tag=addressBook.get(DataComponents.CUSTOM_DATA).copyTag();
     check(tag.contains("kenomaPos"),"no result");
     check(addressBook.get(DataComponents.WRITTEN_BOOK_CONTENT).pages().size()==pages+1,"page not appended");
     var dest=tag.getLongOr("kenomaPos",0);
     check(Pilgrimage.bind(test,compass,dest),"bind");
     check(!Pilgrimage.bind(test,compass,dest),"double bind");
     check(compass.get(DataComponents.LODESTONE_TRACKER).target().get().pos().asLong()==dest,"needle");

     for(var cp:Pilgrimage.candidates(w,origin,kind)){
      count++;
      var chunk=source.getChunk(cp.x(),cp.z(),ChunkStatus.STRUCTURE_STARTS,true);
      var data=Pilgrimage.inspect(chunk);if(data.isEmpty())continue;
      var site=data.get();if(kind==4&&site.tier()<2) continue;
      System.out.println("PROBE "+kind+" #"+count+" "+site);
      var pos=site.pos(); check(pos.asLong()==dest,"wrong hatch");
      var book=Leaves.make("begin");Pilgrimage.write(book,site);
      if(kind==4)break;
      var vault=(Reliquary)chunk.getAllStarts().values().stream().flatMap(st->st.getPieces().stream()).filter(p->p instanceof Reliquary).findFirst().orElseThrow();
      var ctx=StructurePieceSerializationContext.fromLevel(w);
      var copy=new Reliquary(ctx,vault.createTag(ctx));check(copy.hatch().equals(pos)&&copy.kind==kind,"NBT");
      var floor=pos.atY(copy.getBoundingBox().minY()+3);
      System.out.println("PROBE hatch="+w.getBlockState(pos));
      check(w.getBlockState(pos).getBlock()==net.minecraft.world.level.block.Blocks.COPPER_TRAPDOOR.waxed().oxidized(),"Hatch");
      for(int y=floor.getY()+1;y<pos.getY();y++)check(w.getBlockState(pos.atY(y)).getBlock()==net.minecraft.world.level.block.Blocks.LADDER,"ladder "+y);
      if(copy.dz<0){
        var back=pos.offset(copy.dx,copy.dy,copy.dz);
        check(w.getBlockState(back).getBlock()==net.minecraft.world.level.block.Blocks.COPPER_TRAPDOOR.waxed().exposed(),"postern");
        for(int y=floor.getY()+1;y<back.getY();y++)check(w.getBlockState(back.atY(y)).getBlock()==net.minecraft.world.level.block.Blocks.LADDER,"postern shaft");
        for(int z=-4;z>=copy.dz+1;z--)for(int y=1;y<=2;y++)check(w.getBlockState(floor.offset(1,y,z)).getCollisionShape(w,floor.offset(1,y,z)).isEmpty(),"postern "+z+" height "+y+" got "+w.getBlockState(floor.offset(1,y,z))+" dx="+copy.dx+" dz="+copy.dz);
        System.out.println("PROBE exit "+back);
      }
      int barrels=0;
      for(int x=-17;x<=17;x++)for(int z=-4;z<=4;z++)for(int y=-1;y<=2;y++){
       if(w.getBlockEntity(floor.offset(x,y,z)) instanceof Container c){
        for(int slot=0;slot<c.getContainerSize();slot++){String id=Leaves.id(c.getItem(slot));if(!id.isEmpty())books.add(id);}
        barrels++;
       }
      }
      System.out.println("PROBE barrels "+barrels+" "+books);check(barrels>=4,"barrel");
      for(int t=0;t<480;t+=10)Echoes.effect(w,floor,kind,t);
      origin=pos;break;
     }
     check(count>0,"No candidates");
    }
    var v=EntityTypes.VILLAGER.create(w,EntitySpawnReason.COMMAND);
    v.setVillagerData(v.getVillagerData().withProfession(w.registryAccess(),VillagerProfession.LIBRARIAN));
    Pilgrimage.trade(v);Pilgrimage.trade(v);
    check(v.getOffers().stream().filter(o->!Leaves.id(o.getResult()).isEmpty()).count()==3,"trade");
    for(int i=1;i<=7;i++)check(books.contains("seal"+i),"absent "+i);
    var c=EntityTypes.VILLAGER.create(w,EntitySpawnReason.COMMAND);
    c.setVillagerData(c.getVillagerData().withProfession(w.registryAccess(),VillagerProfession.CARTOGRAPHER));
    Pilgrimage.trade(c);Pilgrimage.trade(c);
    check(c.getOffers().stream().filter(o->!Leaves.id(o.getResult()).isEmpty()).count()==2,"map trade");
    for(int j=1;j<=6;j++)test.getInventory().add(Leaves.make("seal"+j));
    Echoes.rubbing(test);check(!test.entityTags().contains(Pilgrimage.AFTER),"early reward");
    test.getInventory().add(Leaves.make("seal7"));Echoes.rubbing(test);Echoes.rubbing(test);
    check(test.entityTags().contains(Pilgrimage.AFTER)&&test.getInventory().countItem(Items.WRITTEN_BOOK)==9,"epilogue");
    System.out.println("PROBE SUCCESS");
   }catch(Throwable ex){ex.printStackTrace();System.out.println("PROBE FAILURE");}
  });
 }
}
