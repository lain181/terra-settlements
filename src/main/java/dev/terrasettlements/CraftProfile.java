package dev.terrasettlements;

import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import static dev.terrasettlements.BuildingUse.*;
import static dev.terrasettlements.UrbanProfile.*;

/** A coherent architectural family rather than independently painted blocks.
 * Masonry, exterior structure, roof and furnishing materials have distinct jobs.
 * Inspired by historical construction typologies and observed Minecraft detail
 * palettes; all geometry in SettlementPiece is original procedural work. */
record CraftProfile(UrbanProfile shape,BlockState rough,BlockState masonry,BlockState baseStair,BlockState baseSlab,
                    BlockState post,BlockState timberStair,BlockState timberSlab,boolean framed,boolean coastal) {
    static CraftProfile choose(int role,Palette p,long seed){
        UrbanProfile old=UrbanProfile.detailed(role,p,seed);int n=(int)(seed&7);
        boolean dry=p==Palette.DESERT||p==Palette.BADLANDS;
        boolean framed=!dry&&role!=CHAPEL&&role!=BATHHOUSE&&role!=SMITHY&&p!=Palette.HIGHLAND&&p!=Palette.ATLANTIC;
        boolean coast=p==Palette.COAST||p==Palette.ATLANTIC||p==Palette.MARSH;
        BlockState rough=p.foundation,masonry=Blocks.STONE_BRICKS.defaultBlockState(),baseStair=Blocks.STONE_BRICK_STAIRS.defaultBlockState(),baseSlab=Blocks.STONE_BRICK_SLAB.defaultBlockState();
        BlockState post=p.log,upper=old.upper(),roof=old.cap(),roofStair=old.stair(),roofSlab=old.slab();
        var roofKind=old.roof();
        switch(p){
            case ALPINE,SNOW->{
                rough=Blocks.COBBLESTONE.defaultBlockState();post=Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();
                upper=n<3&&old.stories()==1?Blocks.SPRUCE_PLANKS.defaultBlockState():n<6?Blocks.CALCITE.defaultBlockState():Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();
                roof=Blocks.DEEPSLATE_TILES.defaultBlockState();roofStair=Blocks.DEEPSLATE_TILE_STAIRS.defaultBlockState();roofSlab=Blocks.DEEPSLATE_TILE_SLAB.defaultBlockState();
                if(n<2){roof=Blocks.DARK_OAK_PLANKS.defaultBlockState();roofStair=Blocks.DARK_OAK_STAIRS.defaultBlockState();roofSlab=Blocks.DARK_OAK_SLAB.defaultBlockState();}
            }
            case TAIGA,DARKWOOD->{
                rough=p==Palette.DARKWOOD?Blocks.COBBLED_DEEPSLATE.defaultBlockState():Blocks.MOSSY_COBBLESTONE.defaultBlockState();
                post=Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();upper=n<3?Blocks.SPRUCE_PLANKS.defaultBlockState():Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();
                roof=Blocks.DARK_OAK_PLANKS.defaultBlockState();roofStair=Blocks.DARK_OAK_STAIRS.defaultBlockState();roofSlab=Blocks.DARK_OAK_SLAB.defaultBlockState();
            }
            case HIGHLAND->{
                rough=Blocks.COBBLESTONE.defaultBlockState();masonry=Blocks.POLISHED_ANDESITE.defaultBlockState();baseStair=Blocks.POLISHED_ANDESITE_STAIRS.defaultBlockState();baseSlab=Blocks.POLISHED_ANDESITE_SLAB.defaultBlockState();
                upper=n<5?Blocks.CALCITE.defaultBlockState():Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();post=Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();
                roof=Blocks.DEEPSLATE_TILES.defaultBlockState();roofStair=Blocks.DEEPSLATE_TILE_STAIRS.defaultBlockState();roofSlab=Blocks.DEEPSLATE_TILE_SLAB.defaultBlockState();
            }
            case ATLANTIC->{
                rough=Blocks.TUFF.defaultBlockState();masonry=Blocks.TUFF_BRICKS.defaultBlockState();baseStair=Blocks.TUFF_BRICK_STAIRS.defaultBlockState();baseSlab=Blocks.TUFF_BRICK_SLAB.defaultBlockState();
                post=Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();upper=n<4?Blocks.DARK_OAK_PLANKS.defaultBlockState():Blocks.DYED_TERRACOTTA.gray().defaultBlockState();
                roof=Blocks.DARK_OAK_PLANKS.defaultBlockState();roofStair=Blocks.DARK_OAK_STAIRS.defaultBlockState();roofSlab=Blocks.DARK_OAK_SLAB.defaultBlockState();
                if(role==EDGE_COTTAGE||role==STABLE){roofKind=Roof.TURF;framed=false;}
            }
            case COAST->{
                post=Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();upper=switch(n%4){case 0->Blocks.CALCITE.defaultBlockState();case 1->Blocks.DYED_TERRACOTTA.lightBlue().defaultBlockState();case 2->Blocks.DYED_TERRACOTTA.red().defaultBlockState();default->Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();};
                roof=Blocks.DARK_OAK_PLANKS.defaultBlockState();roofStair=Blocks.DARK_OAK_STAIRS.defaultBlockState();roofSlab=Blocks.DARK_OAK_SLAB.defaultBlockState();
            }
            case DESERT,BADLANDS->{
                rough=p.foundation;masonry=p==Palette.DESERT?Blocks.CUT_SANDSTONE.defaultBlockState():Blocks.CUT_RED_SANDSTONE.defaultBlockState();baseStair=p.stairs;baseSlab=p.slab;
                upper=n<5?p.wall:p==Palette.DESERT?Blocks.SANDSTONE.defaultBlockState():Blocks.RED_SANDSTONE.defaultBlockState();roofKind=Roof.PARAPET;roof=p.roof;roofSlab=p.slab;roofStair=p.stairs;
            }
            case VALLEY,BIRCH,MUSHROOM->{
                post=p==Palette.BIRCH?Blocks.STRIPPED_BIRCH_LOG.defaultBlockState():Blocks.STRIPPED_OAK_LOG.defaultBlockState();
                upper=n<4?Blocks.CALCITE.defaultBlockState():n<6?Blocks.DYED_TERRACOTTA.white().defaultBlockState():Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();
                if(n<5){roof=Blocks.BRICKS.defaultBlockState();roofStair=Blocks.BRICK_STAIRS.defaultBlockState();roofSlab=Blocks.BRICK_SLAB.defaultBlockState();}
                else {roof=Blocks.DEEPSLATE_TILES.defaultBlockState();roofStair=Blocks.DEEPSLATE_TILE_STAIRS.defaultBlockState();roofSlab=Blocks.DEEPSLATE_TILE_SLAB.defaultBlockState();}
            }
            case MARSH->{rough=Blocks.MOSSY_COBBLESTONE.defaultBlockState();masonry=Blocks.MUD_BRICKS.defaultBlockState();baseStair=Blocks.MUD_BRICK_STAIRS.defaultBlockState();baseSlab=Blocks.MUD_BRICK_SLAB.defaultBlockState();upper=Blocks.MUD_BRICKS.defaultBlockState();}
            case SAVANNA,JUNGLE,CHERRY->{upper=n<4?p.wall:p.floor;}
        }
        if(role==SMITHY){rough=Blocks.COBBLED_DEEPSLATE.defaultBlockState();masonry=Blocks.DEEPSLATE_BRICKS.defaultBlockState();baseStair=Blocks.DEEPSLATE_BRICK_STAIRS.defaultBlockState();baseSlab=Blocks.DEEPSLATE_BRICK_SLAB.defaultBlockState();upper=masonry;framed=false;}
        if(role==POTTERY&&!dry){masonry=Blocks.MUD_BRICKS.defaultBlockState();baseStair=Blocks.MUD_BRICK_STAIRS.defaultBlockState();baseSlab=Blocks.MUD_BRICK_SLAB.defaultBlockState();upper=Blocks.DYED_TERRACOTTA.orange().defaultBlockState();}
        if(role==WAREHOUSE||role==STABLE||role==GRANARY||role==CARPENTER||role==FISHERY){upper=p.floor;framed=!dry;}
        if(role==CHAPEL||role==BATHHOUSE){upper=masonry;framed=false;}
        int stories=old.stories(),wall=old.wall();boolean balcony=old.balcony();
        if((p==Palette.HIGHLAND||p==Palette.ATLANTIC)&&(role==EDGE_COTTAGE||role==STABLE)){
            // Low long croft/turf cottage rather than a recolored Alpine chalet.
            stories=1;wall=4;balcony=false;
            if(p==Palette.HIGHLAND){upper=n<4?rough:masonry;roofKind=Roof.FRONT_GABLE;}
        }
        var q=new UrbanProfile(stories,wall,roofKind,old.facade(),masonry,upper,post,roofStair,roof,roofSlab,
                old.hearth()||role==APOTHECARY||role==TOWNHOUSE||role==EDGE_COTTAGE,old.shutter(),balcony);
        return new CraftProfile(q,rough,masonry,baseStair,baseSlab,post,p.stairs,p.slab,framed,coast);
    }
}
