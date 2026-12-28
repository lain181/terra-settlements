package dev.terrasettlements;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Material districts, each with a distinct massing rule in SettlementPiece. */
enum Palette {
    VALLEY(Blocks.COBBLESTONE, Blocks.DYED_TERRACOTTA.white(), Blocks.OAK_LOG, Blocks.OAK_PLANKS, Blocks.DARK_OAK_STAIRS, Blocks.DARK_OAK_SLAB, Blocks.OAK_FENCE, Blocks.OAK_DOOR, Blocks.OAK_TRAPDOOR, Blocks.DARK_OAK_PLANKS, Blocks.BED.brown(), Blocks.COBBLESTONE_WALL),
    ALPINE(Blocks.COBBLESTONE, Blocks.SPRUCE_PLANKS, Blocks.SPRUCE_LOG, Blocks.SPRUCE_PLANKS, Blocks.SPRUCE_STAIRS, Blocks.SPRUCE_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.SPRUCE_PLANKS, Blocks.BED.red(), Blocks.COBBLESTONE_WALL),
    TAIGA(Blocks.MOSSY_COBBLESTONE, Blocks.STRIPPED_SPRUCE_LOG, Blocks.DARK_OAK_LOG, Blocks.SPRUCE_PLANKS, Blocks.DARK_OAK_STAIRS, Blocks.DARK_OAK_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.DARK_OAK_PLANKS, Blocks.BED.green(), Blocks.MOSSY_COBBLESTONE_WALL),
    HIGHLAND(Blocks.ANDESITE, Blocks.CALCITE, Blocks.STRIPPED_SPRUCE_LOG, Blocks.SPRUCE_PLANKS, Blocks.BRICK_STAIRS, Blocks.BRICK_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.BRICKS, Blocks.BED.red(), Blocks.ANDESITE_WALL),
    ATLANTIC(Blocks.TUFF, Blocks.SPRUCE_PLANKS, Blocks.STRIPPED_DARK_OAK_LOG, Blocks.SPRUCE_PLANKS, Blocks.MUD_BRICK_STAIRS, Blocks.MUD_BRICK_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.MUD_BRICKS, Blocks.BED.blue(), Blocks.TUFF_WALL),
    COAST(Blocks.COBBLESTONE, Blocks.DYED_TERRACOTTA.yellow(), Blocks.STRIPPED_SPRUCE_LOG, Blocks.SPRUCE_PLANKS, Blocks.DARK_OAK_STAIRS, Blocks.DARK_OAK_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.DARK_OAK_PLANKS, Blocks.BED.cyan(), Blocks.COBBLESTONE_WALL),
    DESERT(Blocks.SANDSTONE, Blocks.SMOOTH_SANDSTONE, Blocks.STRIPPED_JUNGLE_LOG, Blocks.CUT_SANDSTONE, Blocks.SANDSTONE_STAIRS, Blocks.SANDSTONE_SLAB, Blocks.JUNGLE_FENCE, Blocks.JUNGLE_DOOR, Blocks.JUNGLE_TRAPDOOR, Blocks.SANDSTONE, Blocks.BED.orange(), Blocks.SANDSTONE_WALL),
    SAVANNA(Blocks.TERRACOTTA, Blocks.DYED_TERRACOTTA.orange(), Blocks.ACACIA_LOG, Blocks.ACACIA_PLANKS, Blocks.ACACIA_STAIRS, Blocks.ACACIA_SLAB, Blocks.ACACIA_FENCE, Blocks.ACACIA_DOOR, Blocks.ACACIA_TRAPDOOR, Blocks.ACACIA_PLANKS, Blocks.BED.yellow(), Blocks.COBBLESTONE_WALL),
    JUNGLE(Blocks.MOSSY_COBBLESTONE, Blocks.MANGROVE_PLANKS, Blocks.MANGROVE_LOG, Blocks.JUNGLE_PLANKS, Blocks.JUNGLE_STAIRS, Blocks.JUNGLE_SLAB, Blocks.JUNGLE_FENCE, Blocks.JUNGLE_DOOR, Blocks.JUNGLE_TRAPDOOR, Blocks.JUNGLE_PLANKS, Blocks.BED.lime(), Blocks.MOSSY_COBBLESTONE_WALL),
    SNOW(Blocks.STONE_BRICKS, Blocks.SPRUCE_PLANKS, Blocks.STRIPPED_SPRUCE_LOG, Blocks.SPRUCE_PLANKS, Blocks.DARK_OAK_STAIRS, Blocks.DARK_OAK_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.DARK_OAK_PLANKS, Blocks.BED.lightBlue(), Blocks.STONE_BRICK_WALL),
    MARSH(Blocks.MOSSY_COBBLESTONE, Blocks.MUD_BRICKS, Blocks.MANGROVE_LOG, Blocks.MANGROVE_PLANKS, Blocks.MANGROVE_STAIRS, Blocks.MANGROVE_SLAB, Blocks.MANGROVE_FENCE, Blocks.MANGROVE_DOOR, Blocks.MANGROVE_TRAPDOOR, Blocks.MANGROVE_PLANKS, Blocks.BED.purple(), Blocks.MUD_BRICK_WALL),
    BADLANDS(Blocks.RED_SANDSTONE, Blocks.DYED_TERRACOTTA.white(), Blocks.STRIPPED_ACACIA_LOG, Blocks.CUT_RED_SANDSTONE, Blocks.RED_SANDSTONE_STAIRS, Blocks.RED_SANDSTONE_SLAB, Blocks.ACACIA_FENCE, Blocks.ACACIA_DOOR, Blocks.ACACIA_TRAPDOOR, Blocks.RED_SANDSTONE, Blocks.BED.orange(), Blocks.RED_SANDSTONE_WALL),
    BIRCH(Blocks.ANDESITE, Blocks.BIRCH_PLANKS, Blocks.STRIPPED_BIRCH_LOG, Blocks.BIRCH_PLANKS, Blocks.SPRUCE_STAIRS, Blocks.SPRUCE_SLAB, Blocks.BIRCH_FENCE, Blocks.BIRCH_DOOR, Blocks.BIRCH_TRAPDOOR, Blocks.SPRUCE_PLANKS, Blocks.BED.white(), Blocks.ANDESITE_WALL),
    CHERRY(Blocks.STONE_BRICKS, Blocks.DYED_TERRACOTTA.white(), Blocks.CHERRY_LOG, Blocks.CHERRY_PLANKS, Blocks.DEEPSLATE_TILE_STAIRS, Blocks.DEEPSLATE_TILE_SLAB, Blocks.CHERRY_FENCE, Blocks.CHERRY_DOOR, Blocks.CHERRY_TRAPDOOR, Blocks.DEEPSLATE_TILES, Blocks.BED.pink(), Blocks.STONE_BRICK_WALL),
    DARKWOOD(Blocks.COBBLED_DEEPSLATE, Blocks.DARK_OAK_PLANKS, Blocks.DARK_OAK_LOG, Blocks.DARK_OAK_PLANKS, Blocks.DEEPSLATE_TILE_STAIRS, Blocks.DEEPSLATE_TILE_SLAB, Blocks.DARK_OAK_FENCE, Blocks.DARK_OAK_DOOR, Blocks.DARK_OAK_TRAPDOOR, Blocks.DEEPSLATE_TILES, Blocks.BED.magenta(), Blocks.COBBLED_DEEPSLATE_WALL),
    MUSHROOM(Blocks.TUFF, Blocks.DYED_TERRACOTTA.white(), Blocks.STRIPPED_BIRCH_LOG, Blocks.BIRCH_PLANKS, Blocks.RED_NETHER_BRICK_STAIRS, Blocks.RED_NETHER_BRICK_SLAB, Blocks.BIRCH_FENCE, Blocks.BIRCH_DOOR, Blocks.BIRCH_TRAPDOOR, Blocks.RED_NETHER_BRICKS, Blocks.BED.red(), Blocks.TUFF_WALL),
    // Append only: existing saves store the ordinal.
    WHITEPORT(Blocks.STONE_BRICKS, Blocks.CALCITE, Blocks.STRIPPED_SPRUCE_LOG, Blocks.SPRUCE_PLANKS, Blocks.DEEPSLATE_TILE_STAIRS, Blocks.DEEPSLATE_TILE_SLAB, Blocks.SPRUCE_FENCE, Blocks.SPRUCE_DOOR, Blocks.SPRUCE_TRAPDOOR, Blocks.DEEPSLATE_TILES, Blocks.BED.blue(), Blocks.STONE_BRICK_WALL);

    final BlockState foundation,wall,log,floor,stairs,slab,fence,door,shutter,roof,bed,stoneWall;
    Palette(Block foundation,Block wall,Block log,Block floor,Block stairs,Block slab,Block fence,Block door,Block shutter,Block roof,Block bed,Block stoneWall) {
        this.foundation=foundation.defaultBlockState();this.wall=wall.defaultBlockState();this.log=log.defaultBlockState();
        this.floor=floor.defaultBlockState();this.stairs=stairs.defaultBlockState();this.slab=slab.defaultBlockState();
        this.fence=fence.defaultBlockState();this.door=door.defaultBlockState();this.shutter=shutter.defaultBlockState();
        this.roof=roof.defaultBlockState();this.bed=bed.defaultBlockState();this.stoneWall=stoneWall.defaultBlockState();
    }
    static Palette select(String biome,int y,boolean shore) {
        if(biome.contains("scottish"))return HIGHLAND;
        if(biome.contains("volcanic"))return ATLANTIC;
        if(biome.contains("desert"))return DESERT;
        if(biome.contains("badlands"))return BADLANDS;
        if(biome.contains("savanna"))return SAVANNA;
        if(biome.contains("swamp"))return MARSH;
        if(biome.contains("jungle"))return JUNGLE;
        if(biome.contains("cherry"))return CHERRY;
        if(biome.contains("dark_forest")||biome.contains("pale_garden"))return DARKWOOD;
        if(biome.contains("mushroom"))return MUSHROOM;
        if(biome.contains("birch"))return BIRCH;
        if(biome.contains("snow")||biome.contains("frozen")||biome.contains("ice_spikes"))return SNOW;
        if(biome.contains("meadow")||biome.contains("grove")||biome.contains("windswept")||y>=155)return ALPINE;
        if(biome.contains("taiga"))return TAIGA;
        if(shore||biome.contains("shore")||biome.contains("beach"))return COAST;
        return VALLEY;
    }
}
