package dev.terrasettlements;

import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.*;
import net.minecraft.world.level.ChunkPos;

/** Read only already loaded chunks. A hall has one acoustic clock shared by all listeners. */
final class Echoes {
    static void tick(MinecraftServer server){
        int t=server.getTickCount();
        if(t%10!=0)return;
        var w=server.overworld();
        Set<BlockPos> heard=new HashSet<>();
        var source=w.getChunkSource();
        for(var p:w.players()){
            var at=p.blockPosition();
            var here=source.getChunkNow(at.getX()>>4,at.getZ()>>4);
            if(here==null)continue;
            for(var refs:here.getAllReferences().entrySet()){
                if(!(refs.getKey() instanceof SettlementStructure))continue;
                for(long cp:refs.getValue()){
                    var chunk=source.getChunkNow(ChunkPos.getX(cp),ChunkPos.getZ(cp));
                    if(chunk==null)continue;
                    var start=chunk.getStartForStructure(refs.getKey());
                    if(start==null||!start.isValid())continue;
                    var pieces=start.getPieces();
                    if(pieces.isEmpty()||!(pieces.getLast() instanceof Reliquary r)||!r.getBoundingBox().isInside(at))continue;
                    var base=r.hatch().atY(r.getBoundingBox().minY()+3);
                    if(!r.scattered&&r.kind==3&&p.isShiftKeyDown()&&at.distSqr(base.offset(11,2,0))<=36)rubbing(p);
                    if(at.getY()>base.getY()+8||!heard.add(base))continue;
                    effect(w,base,r.kind,Math.floorMod(t,480));
                }
            }
        }
    }
    static void rubbing(net.minecraft.server.level.ServerPlayer player){
        if(player.isSpectator()||player.entityTags().contains(Pilgrimage.AFTER))return;
        int seals=0;
        var inv=player.getInventory();
        for(int i=0;i<inv.getContainerSize();i++){
            String id=Leaves.id(inv.getItem(i));
            if(id.length()==5&&id.startsWith("seal")&&id.charAt(4)>='1'&&id.charAt(4)<='7')
                seals|=1<<(id.charAt(4)-'1');
        }
        if(seals==127&&inv.add(Leaves.make("epilogue"))){
            player.addTag(Pilgrimage.AFTER);
            sound(player.level(),player.blockPosition(),SoundEvents.BOOK_PAGE_TURN,.63f);
        }
    }
    static void effect(ServerLevel w,BlockPos base,int kind,int t){
        BlockPos pos=base.offset(-15,2,0);
        if(kind==0&&t==210)sound(w,pos,SoundEvents.IRON_TRAPDOOR_CLOSE,0.55f);
        if(kind==1&&(t==0||t==220))sound(w,pos,SoundEvents.BELL_BLOCK,t==0?0.68f:0.52f);
        if(kind==2){
            if(t<320)sound(w,pos,SoundEvents.COPPER_HIT,0.65f);
            if(t==330)sound(w,pos,SoundEvents.DEEPSLATE_BREAK,0.53f);
        }
        if(kind==3){
            pos=base.offset(11,4,0);
            if(t%60==0)w.sendParticles(ParticleTypes.FALLING_OBSIDIAN_TEAR,pos.getX()+.5,pos.getY()+.75,pos.getZ()+.5,1,.03,0,.03,0);
            if(t==0||t==230)sound(w,pos,SoundEvents.CHAIN_HIT,.51f);
            if(t==240){
                sound(w,pos,SoundEvents.BOOK_PAGE_TURN,.5f);
                w.sendParticles(ParticleTypes.WHITE_ASH,pos.getX(),pos.getY(),pos.getZ(),42,2,1,3,.02);
            }
        }
    }
    static void sound(ServerLevel w,BlockPos at,SoundEvent event,float pitch){
        w.playSound(null,at,event,SoundSource.BLOCKS,0.85f,pitch);
    }
}
