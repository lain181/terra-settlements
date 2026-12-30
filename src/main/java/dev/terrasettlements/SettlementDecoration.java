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
    private record Context(WorldGenLevel level,List<SettlementPiece> pieces,CanopyMask treeBuffer,int minX,int minZ){}
    private static final ThreadLocal<Context> ACTIVE=new ThreadLocal<>();
    // One long per row, including the complete legacy halo. Same disk-shaped
    // stencil as 0.24, without allocating a boxed Long at every repeated tap.
    static final class CanopyMask {
        final int minX,minZ; final long[] rows=new long[56];
        CanopyMask(int mx,int mz){minX=mx;minZ=mz;}
        void add(int x,int z,boolean halo){int dx=x-minX+20,dz=z-minZ+20;if(dx<4||dx>51||dz<4||dz>51)return;
            if(!halo){rows[dz]|=1L<<dx;return;}
            for(int j=-4;j<=4;j++){int half=Math.abs(j)==4?2:Math.abs(j)==3?3:4;rows[dz+j]|=((1L<<(half*2+1))-1)<<(dx-half);}
        }
        boolean at(int x,int z){int dx=x-minX+20,dz=z-minZ+20;return dx>=0&&dx<56&&dz>=0&&dz<56&&(rows[dz]&(1L<<dx))!=0;}
    }
    static void protect(CanopyMask mask,SettlementPiece p,boolean newGardens){
        var b=p.getBoundingBox();int minX=mask.minX,minZ=mask.minZ;
        if(b.maxX()<minX-16||b.minX()>minX+31||b.maxZ()<minZ-16||b.minZ()>minZ+31)return;
        if(p.cells!=null&&p.graded){for(int i=0;i+3<p.cells.length;i+=4)mask.add(p.cells[i],p.cells[i+2],p.role!=GardenPlots.ROLE);return;}
        if(p.role==SettlementPlan.COURTYARD)return;
        var bp=newGardens&&!p.blueprint.isEmpty()?BlueprintCatalog.byId(p.blueprint):null;
        for(int x=Math.max(b.minX(),minX-16);x<=Math.min(b.maxX(),minX+31);x++)for(int z=Math.max(b.minZ(),minZ-16);z<=Math.min(b.maxZ(),minZ+31);z++){
            // Old saved starts keep exactly their BB protection. New starts
            // use actual authored columns + floor: the empty corners of a bent
            // roof or L-shaped back yard are no longer a clearing ordinance.
            if(bp!=null){int u=SettlementPlan.rx(x-p.x,z-p.z,-p.r),v=SettlementPlan.rz(x-p.x,z-p.z,-p.r);
                if(!bp.columns.containsKey(BlueprintCatalog.key(u,v))&&!bp.floor(u,v))continue;}
            mask.add(x,z,true);
        }
    }
    public static void begin(WorldGenLevel level,ChunkAccess chunk,StructureManager structures){
        ACTIVE.remove();
        if(!(level instanceof WorldGenRegion))return;
        // Use only the generating chunk's existing structure references. No
        // extra chunk loads or distant queries from the decoration worker.
        if(chunk.getAllReferences().keySet().stream().noneMatch(s->s instanceof SettlementStructure))return;
        var pos=chunk.getPos();var all=new ArrayList<SettlementPiece>();int minX=pos.getMinBlockX(),minZ=pos.getMinBlockZ();var mask=new CanopyMask(minX,minZ);
        for(StructureStart start:structures.startsForStructure(pos.x(),pos.z(),s->s instanceof SettlementStructure)){
            var pieces=start.getPieces().stream().filter(p->p instanceof SettlementPiece).map(p->(SettlementPiece)p).toList();
            // Legacy 0.3.0 saved starts intentionally receive no new work.
            if(pieces.stream().anyMatch(p->p.graded)){
                all.addAll(pieces);boolean newGardens=pieces.stream().anyMatch(p->p.role==GardenPlots.ROLE);
                for(var p:pieces)protect(mask,p,newGardens);
            }
        }
        if(all.isEmpty())return;
        ACTIVE.set(new Context(level,List.copyOf(all),mask,minX,minZ));
    }
    public static boolean rejectTree(WorldGenLevel level,BlockPos origin){
        Context c=ACTIVE.get();return c!=null&&c.level==level&&c.treeBuffer.at(origin.getX(),origin.getZ());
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
            if(p.role==GardenPlots.ROLE){GardenPlots.weed(p,level,clip);continue;}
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
