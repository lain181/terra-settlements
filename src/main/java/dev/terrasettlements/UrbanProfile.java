package dev.terrasettlements;

import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

import static dev.terrasettlements.BuildingUse.*;

/** Regional construction rules and function-specific envelopes. Material
 * variation comes from a small coherent family, not a random color per block. */
record UrbanProfile(int stories,int wall,Roof roof,Facade facade,
                    BlockState base,BlockState upper,BlockState trim,
                    BlockState stair,BlockState cap,BlockState slab,
                    boolean hearth,boolean shutter,boolean balcony) {
    enum Roof { FRONT_GABLE, SIDE_GABLE, HIP, CROSS, SALTBOX, SHED, PARAPET, TURF }
    enum Facade { HOUSE, JETTY, TRADE, OPEN_BAY, STONE, LANCET, CIVIC, TIMBER }

    static UrbanProfile choose(int role, Palette p, long draw){
        int variant=(int)(draw&7);
        boolean dry=p==Palette.DESERT||p==Palette.BADLANDS;
        boolean coast=p==Palette.COAST||p==Palette.ATLANTIC||p==Palette.MARSH;
        boolean timber=p==Palette.TAIGA||p==Palette.SNOW||p==Palette.ALPINE;
        int stories=switch(role){
            case TOWNHOUSE,MERCHANT->variant<3?3:2;
            case GUILDHALL,INN,WEAVER,APOTHECARY->2;
            case BAKERY->variant<4?2:1;
            default->1;
        };
        int wall=stories*4;
        if(role==CHAPEL)wall=6;
        if(role==WAREHOUSE||role==GRANARY)wall=5;
        Roof roof=switch(role){
            case TOWNHOUSE->variant<5?Roof.FRONT_GABLE:Roof.SIDE_GABLE;
            case MERCHANT->coast?Roof.FRONT_GABLE:variant<4?Roof.HIP:Roof.FRONT_GABLE;
            case INN->Roof.CROSS;
            case SMITHY->Roof.SHED;
            case BAKERY,APOTHECARY->Roof.SIDE_GABLE;
            case CARPENTER,WAREHOUSE->Roof.FRONT_GABLE;
            case POTTERY,BATHHOUSE->Roof.HIP;
            case FISHERY->Roof.SALTBOX;
            case STABLE,GRANARY->Roof.SIDE_GABLE;
            case CHAPEL->Roof.FRONT_GABLE;
            case GUILDHALL->Roof.CROSS;
            case WEAVER->variant<4?Roof.FRONT_GABLE:Roof.SALTBOX;
            default->variant<3?Roof.SIDE_GABLE:variant<6?Roof.FRONT_GABLE:Roof.HIP;
        };
        if(dry&&role!=CHAPEL&&role!=WAREHOUSE)roof=Roof.PARAPET;
        if(p==Palette.ATLANTIC&&(role==EDGE_COTTAGE||role==STABLE||role==BAKERY&&stories==1))roof=Roof.TURF;
        Facade f=switch(role){
            case TOWNHOUSE->variant<5&&!dry?Facade.JETTY:Facade.HOUSE;
            case MERCHANT,BAKERY,WEAVER,APOTHECARY->Facade.TRADE;
            case INN,GUILDHALL->Facade.CIVIC;
            case SMITHY,CARPENTER,FISHERY,WAREHOUSE,STABLE->Facade.OPEN_BAY;
            case POTTERY,BATHHOUSE->Facade.STONE;
            case CHAPEL->Facade.LANCET;
            default->timber?Facade.TIMBER:Facade.HOUSE;
        };
        BlockState base=p.foundation,upper=p.wall,trim=p.log, stair=p.stairs,cap=p.roof,slab=p.slab;
        if(p==Palette.HIGHLAND){
            base=Blocks.STONE_BRICKS.defaultBlockState();upper=variant<3?Blocks.CALCITE.defaultBlockState():variant<6?Blocks.POLISHED_ANDESITE.defaultBlockState():Blocks.TUFF_BRICKS.defaultBlockState();
            stair=Blocks.DEEPSLATE_TILE_STAIRS.defaultBlockState();cap=Blocks.DEEPSLATE_TILES.defaultBlockState();slab=Blocks.DEEPSLATE_TILE_SLAB.defaultBlockState();
        } else if(p==Palette.VALLEY||p==Palette.COAST){
            upper=switch(variant%4){
                case 0->Blocks.DYED_TERRACOTTA.white().defaultBlockState();
                case 1->Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();
                case 2->Blocks.DYED_TERRACOTTA.yellow().defaultBlockState();
                default->Blocks.DYED_TERRACOTTA.brown().defaultBlockState();
            };
            if(variant%3==0){stair=Blocks.BRICK_STAIRS.defaultBlockState();cap=Blocks.BRICKS.defaultBlockState();slab=Blocks.BRICK_SLAB.defaultBlockState();}
        } else if(p==Palette.SNOW||p==Palette.TAIGA){
            upper=switch(variant%4){
                case 0->Blocks.DYED_TERRACOTTA.red().defaultBlockState();
                case 1->Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();
                case 2->Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();
                default->Blocks.SPRUCE_PLANKS.defaultBlockState();
            };
        } else if(p==Palette.ALPINE&&stories>1&&variant<3){
            upper=Blocks.DYED_TERRACOTTA.white().defaultBlockState();
        }
        if(role==SMITHY){base=p==Palette.HIGHLAND?Blocks.POLISHED_ANDESITE.defaultBlockState():Blocks.COBBLED_DEEPSLATE.defaultBlockState();upper=base;trim=Blocks.POLISHED_DEEPSLATE.defaultBlockState();stair=Blocks.DEEPSLATE_BRICK_STAIRS.defaultBlockState();cap=Blocks.DEEPSLATE_BRICKS.defaultBlockState();slab=Blocks.DEEPSLATE_BRICK_SLAB.defaultBlockState();}
        if(role==POTTERY&&!dry){base=Blocks.MUD_BRICKS.defaultBlockState();upper=Blocks.DYED_TERRACOTTA.orange().defaultBlockState();}
        if(role==WAREHOUSE||role==CARPENTER||role==STABLE||role==FISHERY||role==GRANARY){upper=p.floor;}
        if(role==CHAPEL||role==GUILDHALL||role==BATHHOUSE){
            base=dry?p.foundation:p==Palette.HIGHLAND?Blocks.POLISHED_ANDESITE.defaultBlockState():Blocks.STONE_BRICKS.defaultBlockState();
            if(role!=GUILDHALL)upper=p==Palette.ATLANTIC?Blocks.TUFF_BRICKS.defaultBlockState():base;
        }
        boolean hearth=role==SMITHY||role==BAKERY||role==POTTERY||role==EDGE_COTTAGE||role==INN||role==BATHHOUSE||role==FISHERY;
        boolean shutter=!dry&&role!=CHAPEL&&role!=WAREHOUSE&&role!=STABLE&&role!=SMITHY;
        boolean balcony=stories>1&&(p==Palette.ALPINE||role==INN&&variant<3);
        return new UrbanProfile(stories,wall,roof,f,base,upper,trim,stair,cap,slab,hearth,shutter,balcony);
    }
    /** New massing family, never called for geometry serialized before v0.3. */
    static UrbanProfile detailed(int role,Palette p,long draw){
        UrbanProfile old=choose(role,p,draw);
        int n=(int)(draw&7);
        boolean dry=p==Palette.DESERT||p==Palette.BADLANDS;
        boolean alpine=p==Palette.ALPINE||p==Palette.SNOW;
        boolean bright=p==Palette.VALLEY||p==Palette.COAST||p==Palette.ALPINE||p==Palette.BIRCH;
        int stories=old.stories();
        if(role==EDGE_COTTAGE&&n<3)stories=2;
        if(role==GUILDHALL&&n<4)stories=3;
        if(role==INN&&n<3)stories=3;
        if(role==CARPENTER&&n<2)stories=2;
        int wall=stories*4;
        if(role==CHAPEL)wall=8;
        if(role==WAREHOUSE||role==GRANARY)wall=6;
        Roof roof=old.roof();
        if(!dry&&old.roof()!=Roof.TURF){
            // Snow sheds precipitation; townhouses keep individualized narrow gables.
            if(alpine&&role!=SMITHY&&role!=BATHHOUSE&&role!=STABLE&&role!=FISHERY)
                roof=role==GUILDHALL||role==INN?Roof.CROSS:n<6?Roof.FRONT_GABLE:Roof.SIDE_GABLE;
            if(role==EDGE_COTTAGE&&n>=5)roof=Roof.CROSS;
        }
        BlockState base=old.base(),upper=old.upper(),trim=old.trim(),stair=old.stair(),cap=old.cap(),slab=old.slab();
        boolean stone=p==Palette.HIGHLAND||p==Palette.ATLANTIC||p==Palette.SNOW||p==Palette.ALPINE;
        if(!dry&&role!=SMITHY&&role!=POTTERY&&role!=FISHERY&&role!=WAREHOUSE&&role!=STABLE&&role!=GRANARY){
            if(bright||p==Palette.SNOW||p==Palette.TAIGA)upper=switch(n%5){
                case 0->Blocks.CALCITE.defaultBlockState();case 1->Blocks.DYED_TERRACOTTA.lightGray().defaultBlockState();
                case 2->Blocks.DYED_TERRACOTTA.white().defaultBlockState();case 3->Blocks.DYED_TERRACOTTA.lightBlue().defaultBlockState();
                default->Blocks.DYED_TERRACOTTA.brown().defaultBlockState();};
            if(role==CHAPEL||role==BATHHOUSE)upper=base;
            if(bright&&n<5){stair=n<2?Blocks.RED_NETHER_BRICK_STAIRS.defaultBlockState():Blocks.BRICK_STAIRS.defaultBlockState();cap=n<2?Blocks.RED_NETHER_BRICKS.defaultBlockState():Blocks.BRICKS.defaultBlockState();slab=n<2?Blocks.RED_NETHER_BRICK_SLAB.defaultBlockState():Blocks.BRICK_SLAB.defaultBlockState();}
            else if(stone||p==Palette.TAIGA||n<3){stair=Blocks.DEEPSLATE_TILE_STAIRS.defaultBlockState();cap=Blocks.DEEPSLATE_TILES.defaultBlockState();slab=Blocks.DEEPSLATE_TILE_SLAB.defaultBlockState();}
        }
        if(p==Palette.HIGHLAND){upper=n<4?Blocks.CALCITE.defaultBlockState():Blocks.TUFF_BRICKS.defaultBlockState();}
        if(p==Palette.ATLANTIC&&roof==Roof.TURF)upper=Blocks.DARK_OAK_PLANKS.defaultBlockState();
        boolean balcony=!dry&&stories>1&&(role==TOWNHOUSE&&n<4||role==MERCHANT&&n<2||role==INN&&n<3||alpine&&role==EDGE_COTTAGE&&n<2);
        return new UrbanProfile(stories,wall,roof,old.facade(),base,upper,trim,stair,cap,slab,
            old.hearth()||role==TOWNHOUSE||role==MERCHANT||role==WEAVER,old.shutter(),balcony);
    }
}
