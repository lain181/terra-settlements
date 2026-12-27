package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructureStart;

/** Only active inside a fresh decoration call for new GradeVersion starts.
 * No chunk-load events, no server ticks, no shared worldgen-thread state. */
public final class SettlementDecoration {
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private record Context(WorldGenLevel level,List<SettlementPiece> pieces,Set<Long> treeBuffer,int minX,int minZ){}
    private static final ThreadLocal<Context> ACTIVE=new ThreadLocal<>();
    private static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    private static void buffer(Set<Long> mask,int x,int z,int minX,int minZ){
        if(x<minX-16||x>minX+31||z<minZ-16||z>minZ+31)return;
        // Small canopy clearance around actual cells, not blanket biome clearing.
        for(int dx=-4;dx<=4;dx++)for(int dz=-4;dz<=4;dz++)if(dx*dx+dz*dz<=20)mask.add(key(x+dx,z+dz));
    }
    public static void begin(WorldGenLevel level,ChunkAccess chunk,StructureManager structures){
        ACTIVE.remove();
        if(!(level instanceof WorldGenRegion))return;
        // Use only the generating chunk's existing structure references. No
        // extra chunk loads or distant queries from the decoration worker.
        if(chunk.getAllReferences().keySet().stream().noneMatch(s->s instanceof SettlementStructure))return;
        var pos=chunk.getPos();var all=new ArrayList<SettlementPiece>();
        for(StructureStart start:structures.startsForStructure(pos.x(),pos.z(),s->s instanceof SettlementStructure)){
            var pieces=start.getPieces().stream().filter(p->p instanceof SettlementPiece).map(p->(SettlementPiece)p).toList();
            // Legacy 0.3.0 saved starts intentionally receive no new work.
            if(pieces.stream().anyMatch(p->p.graded))all.addAll(pieces);
        }
        if(all.isEmpty())return;
        int minX=pos.getMinBlockX(),minZ=pos.getMinBlockZ();Set<Long> mask=new HashSet<>();
        for(var p:all){
            var b=p.getBoundingBox();
            if(b.maxX()<minX-16||b.minX()>minX+31||b.maxZ()<minZ-16||b.minZ()>minZ+31)continue;
            if(p.cells!=null&&p.graded){
                for(int i=0;i+3<p.cells.length;i+=4)buffer(mask,p.cells[i],p.cells[i+2],minX,minZ);
            }else if(p.role!=SettlementPlan.COURTYARD){
                for(int x=Math.max(b.minX(),minX-16);x<=Math.min(b.maxX(),minX+31);x++)for(int z=Math.max(b.minZ(),minZ-16);z<=Math.min(b.maxZ(),minZ+31);z++)buffer(mask,x,z,minX,minZ);
            }
        }
        ACTIVE.set(new Context(level,List.copyOf(all),mask,minX,minZ));
    }
    public static boolean rejectTree(WorldGenLevel level,BlockPos origin){
        Context c=ACTIVE.get();return c!=null&&c.level==level&&c.treeBuffer.contains(key(origin.getX(),origin.getZ()));
    }
    private static boolean tree(BlockState s){return s.is(BlockTags.LOGS)||s.is(BlockTags.LEAVES);}
    private static boolean crop(BlockState s){return s.is(Blocks.WHEAT)||s.is(Blocks.CARROTS)||s.is(Blocks.POTATOES);}
    private static boolean fixture(Context c,int x,int z){
        for(var p:c.pieces){if(p.cells!=null)continue;var b=p.getBoundingBox();if(x>=b.minX()&&x<=b.maxX()&&z>=b.minZ()&&z<=b.maxZ())return true;}
        return false;
    }
    private static void set(WorldGenLevel level,BlockPos p,BlockState s){if(!level.isOutsideBuildHeight(p))level.setBlock(p,s,FLAGS);}
    public static void finish(WorldGenLevel level,ChunkAccess chunk){
        Context c=ACTIVE.get();ACTIVE.remove();if(c==null||c.level!=level)return;
        int minX=c.minX,minZ=c.minZ,maxX=minX+15,maxZ=minZ+15;
        BoundingBox clip=new BoundingBox(minX,level.getMinY(),minZ,maxX,level.getMaxY(),maxZ);
        // Generating chunk only: do not alter an already-loaded neighbor or
        // touch block entities/intentional square fountains, balconies, rails.
        for(var p:c.pieces){
            if(!p.graded||p.cells==null)continue;
            for(int i=0;i+3<p.cells.length;i+=4){
                int x=p.cells[i],y=p.cells[i+1],z=p.cells[i+2],style=p.cells[i+3];if(x<minX||x>maxX||z<minZ||z>maxZ)continue;
                BlockPos base=new BlockPos(x,y,z);
                if(p.role==TerrainWorks.FIELDS){
                    if(style>=TerrainWorks.WHEAT&&style<=TerrainWorks.POTATO){
                        if(!level.getBlockState(base).is(Blocks.FARMLAND)||!crop(level.getBlockState(base.above())))TerrainWorks.place(level,clip,p.getBoundingBox(),p.p,p.seed,x,y,z,style);
                        // Only the occupied crop column, not its neighboring
                        // natural forest or the source of a distant canopy.
                        for(int h=2;h<=14;h++){var q=base.above(h);if(tree(level.getBlockState(q)))set(level,q,Blocks.AIR.defaultBlockState());}
                    }else if(style==TerrainWorks.IRRIGATION){
                        var s=level.getBlockState(base);if(!s.getFluidState().is(net.minecraft.world.level.material.Fluids.WATER))TerrainWorks.place(level,clip,p.getBoundingBox(),p.p,p.seed,x,y,z,style);
                    }
                }else if(p.role==SettlementPlan.ROAD&&style<TerrainWorks.BRIDGE){
                    boolean structural=fixture(c,x,z);
                    if(!structural){
                        var floor=level.getBlockState(base);
                        if(floor.isAir()||tree(floor)||floor.is(Blocks.WATER))set(level,base,p.p.foundation);
                    }
                    for(int h=1;h<=3;h++){
                        var q=base.above(h);var s=level.getBlockState(q);
                        if(s.is(BlockTags.LEAVES)||!structural&&(s.is(BlockTags.LOGS)||s.is(Blocks.WATER)))set(level,q,Blocks.AIR.defaultBlockState());
                    }
                }
            }
        }
    }
}
