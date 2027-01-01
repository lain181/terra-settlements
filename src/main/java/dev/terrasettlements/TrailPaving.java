package dev.terrasettlements;

import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** The trail occupies flat pavers only. Stairs, bridges, railings and all
 * previous StreetV1 codes keep their normal material and collision shape. */
final class TrailPaving {
    static BlockState surface(int kind,int stair,Palette p,long seed,int x,int z){
        if(stair>=0&&stair<=2){
            if(kind==10)return Blocks.DYED_TERRACOTTA.red().defaultBlockState();
            if(kind==11)return Blocks.DYED_TERRACOTTA.green().defaultBlockState();
            if(kind==12)return Blocks.DYED_TERRACOTTA.blue().defaultBlockState();
        }
        return StreetWorks.surface(kind,stair,p,seed,x,z);
    }
    private TrailPaving(){}
}
