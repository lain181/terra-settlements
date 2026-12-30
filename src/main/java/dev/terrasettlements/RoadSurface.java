package dev.terrasettlements;

import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;

final class RoadSurface {
    static BlockState select(BlockState base,int style,Palette p) {
        if(style>=0 || style<RoadSteps.LANDING)return base;
        boolean landing=style==RoadSteps.LANDING;
        BlockState s;
        if(p==Palette.DESERT || p==Palette.BADLANDS || p==Palette.DARKWOOD || p==Palette.CHERRY)
            s=landing?p.slab:p.stairs;
        else if(p==Palette.MARSH || p==Palette.SAVANNA || p==Palette.ATLANTIC)
            s=(landing?Blocks.MUD_BRICK_SLAB:Blocks.MUD_BRICK_STAIRS).defaultBlockState();
        else if(p==Palette.SNOW || p==Palette.HIGHLAND || p==Palette.BIRCH)
            s=(landing?Blocks.STONE_BRICK_SLAB:Blocks.STONE_BRICK_STAIRS).defaultBlockState();
        else s=(landing?Blocks.COBBLESTONE_SLAB:Blocks.COBBLESTONE_STAIRS).defaultBlockState();
        if(landing)return s;
        Direction uphill=switch(style){
            case -1 -> Direction.EAST;
            case -2 -> Direction.SOUTH;
            case -3 -> Direction.WEST;
            default -> Direction.NORTH;
        };
        return s.setValue(BlockStateProperties.HORIZONTAL_FACING,uphill);
    }
}
