package dev.terrasettlements;

import java.util.*;
import com.mojang.serialization.MapCodec;
import net.minecraft.core.*;
import net.minecraft.core.component.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.level.*;
import net.minecraft.world.level.chunk.*;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacement;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import static net.minecraft.world.level.block.Blocks.*;
import static net.minecraft.world.level.block.state.properties.BlockStateProperties.*;

/** Ruin of the eastern water gate, after the fall of the fort. The single surviving
 * impression is an actual inscribed object on its old copper matrix, not a loot-table reward.
 * The one candidate chunk is selected arithmetically. Its foundation is surveyed locally.
 * No search, generation of neighbours, global mutable state or discovery-order dependency. */
final class EasternRemnant extends StructurePiece {
    static final int SX=-1,SH=-3,SZ=5,FX=1,FH=-4,FZ=5;
    static ChunkPos address(long seed){
        return new ChunkPos(146+KenomaShelves.roll(seed,0x1b2a5fd1L,96),KenomaShelves.roll(seed,0xa671091bL,96)-48);
    }
    enum Single implements StructurePlacement{
        INSTANCE;
        static final MapCodec<Single> CODEC=MapCodec.unit(INSTANCE);
        public boolean isStructureChunk(ChunkGeneratorStructureState state,int x,int z){
            if(x<146||x>=242||z< -48||z>=48)return false;
            var p=address(state.getLevelSeed());return x==p.x()&&z==p.z();
        }
        public MapCodec<Single> codec(){return CODEC;}
    }
    static final class Ruin extends Structure{
        static final MapCodec<Ruin> CODEC=Structure.simpleCodec(Ruin::new);
        Ruin(StructureSettings s){super(s);}
        int height(GenerationContext c,int x,int z,Heightmap.Types type){
            return c.chunkGenerator().getBaseHeight(x,z,type,c.heightAccessor(),c.randomState())-1;
        }
        @Override protected Optional<GenerationStub> findGenerationPoint(GenerationContext c){
            final var cp=c.chunkPos();if(!cp.equals(address(c.seed())))return Optional.empty();
            int lo=c.heightAccessor().getMinY()+6, hi=c.heightAccessor().getMaxY()-6;
            if(lo>hi)return Optional.empty(); // a custom dimension less than 13 blocks tall cannot host a vault.
            int score=Integer.MAX_VALUE;EasternRemnant keep=null;
            for(int u:new int[]{5,10})for(int v:new int[]{4,8}){
                int x=cp.getMinBlockX()+u,z=cp.getMinBlockZ()+v;
                int[] y=new int[6];int i=0;
                for(int ofs:new int[]{-2,2})for(int d:new int[]{-1,2,6})
                    y[i++]=height(c,x+ofs,z+d,Heightmap.Types.OCEAN_FLOOR_WG);
                Arrays.sort(y);
                int solid=height(c,x,z,Heightmap.Types.OCEAN_FLOOR_WG);
                int top=height(c,x,z,Heightmap.Types.WORLD_SURFACE_WG);
                int water=Math.max(0,top-solid);
                int b=Math.clamp(Math.min(solid,(y[2]+y[3])/2),lo,hi);
                int cap=Math.clamp(Math.max(b,top+(water>1?1:0)),b,hi);
                int penalty=(y[5]-y[0])*6+water+Math.abs(solid-b)*3;
                if(penalty<score){score=penalty;keep=new EasternRemnant(x,b,z,cap);}
            }
            final var piece=keep;
            return Optional.of(new GenerationStub(piece.hatch(),list->list.addPiece(piece)));
        }
        public StructureType<?> type(){return TerraSettlements.EAST_RUIN;}
    }

    final int x,y,z,cap;
    EasternRemnant(int x,int y,int z,int cap){
        super(TerraSettlements.EAST_PIECE,0,new BoundingBox(x-3,y-5,z-2,x+3,cap+5,z+6));
        this.x=x;this.y=y;this.z=z;this.cap=cap;
    }
    EasternRemnant(StructurePieceSerializationContext ctx,CompoundTag t){
        super(TerraSettlements.EAST_PIECE,t);
        x=boundingBox.minX()+3;y=boundingBox.minY()+5;z=boundingBox.minZ()+2;cap=boundingBox.maxY()-5;
    }
    protected void addAdditionalSaveData(StructurePieceSerializationContext ctx,CompoundTag t){}
    BlockPos at(int u,int h,int v){return new BlockPos(x+u,y+h,z+v);}
    BlockPos hatch(){return new BlockPos(x,cap,z);}
    @Override public void postProcess(WorldGenLevel w,StructureManager sm,ChunkGenerator g,RandomSource r,BoundingBox clip,ChunkPos cp,BlockPos pivot){
        new Writer(w,clip).place();
    }
    final class Writer{
        final WorldGenLevel w;final BoundingBox clip;
        Writer(WorldGenLevel w,BoundingBox clip){this.w=w;this.clip=clip;}
        boolean inside(BlockPos p){return clip.isInside(p)&&boundingBox.isInside(p)&&!w.isOutsideBuildHeight(p);}
        void put(int u,int h,int v,BlockState s){var p=at(u,h,v);if(inside(p))w.setBlock(p,s,Reliquary.FLAGS);}
        void b(int u,int h,int v,Block block){put(u,h,v,block.defaultBlockState());}
        void place(){
            for(int u=-2;u<=2;u++)for(int v=-1;v<=6;v++)for(int h=-5;h<=-1;h++){
                boolean skin=u==-2||u==2||v==-1||v==6||h==-5||h==-1;
                Block m=skin?STONE_BRICKS:AIR;
                if(skin&&Math.floorMod(u*37+v*7+h*11,11)<3)m=h< -3?MOSSY_STONE_BRICKS:CRACKED_STONE_BRICKS;
                b(u,h,v,m);
            }
            // Ruined curtain and twin gate piers: not a square stone platform on a slope.
            for(int u=-2;u<=2;u++)for(int h=0;h<=(u<0?2:u>0?1:0);h++)
                b(u,h,5,h==0?MOSSY_STONE_BRICKS:CRACKED_STONE_BRICKS);
            for(int side:new int[]{-1,1}){
                int high=side<0?4:2;
                for(int h=0;h<=high;h++)for(int v=2;v<=3;v++)
                    b(2*side,h,v,h==1?CHISELED_TUFF:(h+v)%3==0?CRACKED_STONE_BRICKS:STONE_BRICKS);
                b(2*side,high+1,2,STONE_BRICK_SLAB);
                put(side,high,3,TUFF_BRICK_STAIRS.defaultBlockState().setValue(HORIZONTAL_FACING,side>0?Direction.EAST:Direction.WEST).setValue(HALF,Half.TOP));
                b(side,-4,3,CHISELED_TUFF);b(side,-3,3,TUFF_BRICKS);
                put(side,-2,3,TUFF_BRICK_STAIRS.defaultBlockState().setValue(HORIZONTAL_FACING,side>0?Direction.EAST:Direction.WEST).setValue(HALF,Half.TOP));
            }
            b(0,-1,3,CHISELED_TUFF);b(-1,-4,1,COBBLESTONE_SLAB);b(-1,-4,4,GRAVEL);b(1,-4,4,LANTERN);
            // The sealed masonry sleeve ends above the historic waterline when the gate drowned.
            // Land: a full-width dry threshold rather than an isolated ladder pointing into a hill.
            for(int h=0;h<cap-y;h++)for(int u=-1;u<=1;u++)for(int v=-1;v<=1;v++)
                if(u!=0||v!=0)b(u,h,v,h%7==0?CUT_COPPER.waxed().exposed():MOSSY_STONE_BRICKS);
            if(cap>y)for(int u=-1;u<=1;u++)for(int v=-1;v<=1;v++)if(u!=0||v!=0)b(u,cap-y,v,STONE_BRICKS);
            for(int h=-4;h<cap-y;h++){
                b(0,h,-1,h%8==3?CHISELED_STONE_BRICKS:STONE_BRICKS);
                put(0,h,0,LADDER.defaultBlockState().setValue(HORIZONTAL_FACING,Direction.SOUTH));
            }
            put(0,cap-y,0,COPPER_TRAPDOOR.waxed().exposed().defaultBlockState().setValue(HALF,Half.TOP).setValue(HORIZONTAL_FACING,Direction.SOUTH));
            b(0,cap-y+1,0,AIR);b(0,cap-y+2,0,AIR);
            b(-1,-3,6,COPPER_BLOCK.waxed().exposed());
            put(SX,SH,SZ,SPRUCE_WALL_SIGN.defaultBlockState().setValue(HORIZONTAL_FACING,Direction.NORTH));
            var sp=at(SX,SH,SZ);
            if(inside(sp)&&w.getBlockEntity(sp) instanceof SignBlockEntity sign){
                var text=SignText.EMPTY.asMutable();String[] en={"EAST GATE","Church of","Judgement Day","128"};
                for(int i=0;i<4;i++)text.setLine(i,Component.translatableWithFallback("terra_settlements.east_seal."+i,en[i]));
                sign.applyComponents(DataComponentMap.EMPTY,DataComponentPatch.builder().set(DataComponents.SIGN_TEXT_FRONT,text.asImmutable()).build());
                sign.setChanged();
            }
            b(FX,FH,FZ,BARREL);var fp=at(FX,FH,FZ);
            if(inside(fp)&&w.getBlockEntity(fp) instanceof Container c)KenomaShelves.insert(c,13,"east");
        }
    }
    static void bearing(Container c,int index,long seed){
        var item=c.getItem(index);var id=Leaves.id(item);
        if(!"pass".equals(id)&&!"west".equals(id)&&!"last".equals(id))return;
        var cp=address(seed);
        Leaves.addAddress(item,Component.translatableWithFallback("terra_settlements.seal_bearing",
                "East gate, by the old survey stones.\nX %s, Z %s.\nThe copper hatch leads to the old keystone.",
                cp.getMiddleBlockX(),cp.getMiddleBlockZ()));
    }
}
