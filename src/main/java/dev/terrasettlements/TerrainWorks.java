package dev.terrasettlements;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

/** Deterministic field/bridge cells clipped exactly like buildings. Field soil
 * follows world terrain, and bridge decks preserve the watercourse below. */
final class TerrainWorks {
    static final int BRIDGE=3, RAIL=4, WHEAT=5, CARROT=6, POTATO=7, IRRIGATION=8, FIELD_EDGE=9;
    static final int FIELDS=30;
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private static void at(WorldGenLevel level,BoundingBox clip,BoundingBox box,int x,int y,int z,BlockState s){
        var p=new BlockPos(x,y,z);
        if(clip.isInside(p)&&box.isInside(p)&&!level.isOutsideBuildHeight(p))level.setBlock(p,s,FLAGS);
    }
    static void place(WorldGenLevel level,BoundingBox clip,BoundingBox box,Palette p,long seed,int x,int y,int z,int style){
        var air=Blocks.AIR.defaultBlockState();
        if(style==BRIDGE||style==RAIL){
            // Dry deck two or more blocks above standing water; no continuous wall across the river.
            at(level,clip,box,x,y,z,p.floor);
            for(int j=1;j<=4;j++)at(level,clip,box,x,y+j,z,air);
            if(style==RAIL){
                at(level,clip,box,x,y+1,z,p.fence);
                // Occasional edge piles. Never fill the flowing channel end-to-end.
                if(Math.floorMod(x+z+(int)seed,5)==0){
                    for(int i=1;i<=6;i++){
                        var q=new BlockPos(x,y-i,z);
                        if(!clip.isInside(q)||!box.isInside(q)||level.isOutsideBuildHeight(q)||level.getBlockState(q).isSolid())break;
                        at(level,clip,box,x,y-i,z,p.log);
                    }
                }
            }
            return;
        }
        // Clear only the crop row, not trees beyond field bounds or the terrain mass.
        for(int j=1;j<=3;j++)at(level,clip,box,x,y+j,z,air);
        for(int i=1;i<=3;i++){
            var q=new BlockPos(x,y-i,z);
            if(!clip.isInside(q)||!box.isInside(q)||level.isOutsideBuildHeight(q)||level.getBlockState(q).isSolid())break;
            at(level,clip,box,x,y-i,z,Blocks.DIRT.defaultBlockState());
        }
        if(style==FIELD_EDGE){
            at(level,clip,box,x,y,z,Math.floorMod(x+z,4)==0?Blocks.COARSE_DIRT.defaultBlockState():Blocks.DIRT_PATH.defaultBlockState());
        }else if(style==IRRIGATION){
            // Slabs contain water without flooding the next downhill crop row.
            at(level,clip,box,x,y,z,p.slab.setValue(BlockStateProperties.WATERLOGGED,true));
        }else{
            at(level,clip,box,x,y,z,Blocks.FARMLAND.defaultBlockState().setValue(BlockStateProperties.MOISTURE,7));
            BlockState crop=switch(style){
                case CARROT->Blocks.CARROTS.defaultBlockState();
                case POTATO->Blocks.POTATOES.defaultBlockState();
                default->Blocks.WHEAT.defaultBlockState();
            };
            at(level,clip,box,x,y+1,z,crop.setValue(BlockStateProperties.AGE_7,7));
        }
    }
}
