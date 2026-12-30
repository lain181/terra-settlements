package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import static dev.terrasettlements.SettlementPlan.*;

/** A survey of an already accepted public network. Keep the four-int Cell ABI;
 * these optional per-cell marks are for fresh starts, and never query a live neighbour chunk. */
final class StreetWorks {
    enum Finish { TRACK, RUT, CLOSE, LANE, SETTS, FOOTWAY, CIVIC, COURSE, QUAY, THRESHOLD }
    static final int E=0,S=1,W=2,N=3;
    static final int[] DX={1,0,-1,0},DZ={0,1,0,-1};
    static final Direction[] DIR={Direction.EAST,Direction.SOUTH,Direction.WEST,Direction.NORTH};
    static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    static int wx(int x,int u,int v,int r){return x+rx(u,v,r);}
    static int wz(int z,int u,int v,int r){return z+rz(u,v,r);}
    private static void paint(Map<Long,Cell> roads,Map<Long,Byte> marks,int x,int z,Finish f){
        long k=key(x,z);Cell c=roads.get(k);if(c==null||c.style()>2)return;
        Byte old=marks.get(k);if(old==null||(old&15)<f.ordinal())marks.put(k,(byte)f.ordinal());
    }
    static Map<Long,Byte> survey(Map<Long,Cell> roads,List<Lane> lanes,List<SettlementPiece> lots,
               int x,int z,int axis,int tier,int radius,boolean forum,int shore,Palette palette,SiteTerrain terrain){
        var out=new HashMap<Long,Byte>(2*roads.size());
        // Stone streets carry a walkable contrasting verge. A working lane remains
        // gravel/cobbles, a country track has lengthwise compacted wheel lines.
        for(Lane l:lanes){
            boolean trade=l.district()==TRADE,wheels=l.width()>0&&l.district()==EDGE;
            for(var n:l.nodes()){
                int cx=wx(x,n.u(),n.v(),axis),cz=wz(z,n.u(),n.v(),axis);
                boolean waterWalk=false;
                if(trade&&l.horizontal()&&shore!=0&&n.v()*shore>=radius&&tier>=2){
                    // Verified shore, not any road in an ocean biome. This is a
                    // masonry towpath on DRY land, not an instruction to cut a canal.
                    for(int i=1;i<=8;i+=2)if(terrain.column(wx(x,n.u(),n.v()+i*shore,axis),wz(z,n.u(),n.v()+i*shore,axis)).wet()){waterWalk=true;break;}
                }
                int ux=l.horizontal()?0:1,vz=l.horizontal()?1:0;
                for(int d=-l.width();d<=l.width();d++){
                    boolean rim=l.width()>0&&Math.abs(d)==l.width();
                    Finish f= tier<=1||wheels?(l.width()>0&&Math.abs(d)==1?Finish.RUT:Finish.TRACK):
                            l.width()==0?Finish.CLOSE:l.width()>=2?(rim?Finish.FOOTWAY:Finish.SETTS):
                            trade?(rim?Finish.LANE:Finish.SETTS):Finish.LANE;
                    if(waterWalk&&d*shore>0)f=Finish.QUAY;
                    paint(roads,out,cx+rx(d*ux,d*vz,axis),cz+rz(d*ux,d*vz,axis),f);
                }
            }
        }
        for(var c:roads.values()){
            long k=key(c.x(),c.z());if(c.style()>=3){if(c.style()<=4)out.put(k,bridgeMark(roads,c,tier,palette));continue;}
            if(c.style()==2){
                // The old forum draws real geometric bands (style 1); retain
                // them, without the old random black-and-white pixel noise.
                out.put(k,(byte)Finish.CIVIC.ordinal());
            }else if(forum&&Math.max(Math.abs(c.x()-x),Math.abs(c.z()-z))<=radius&&c.style()==1){out.put(k,(byte)Finish.COURSE.ordinal());}
            else if(!out.containsKey(k))out.put(k,(byte)(tier>=2?Finish.CLOSE:Finish.TRACK).ordinal());
        }
        for(var b:lots){
            if(b.role==COURTYARD||BuildingUse.streetFixture(b.role))continue;
            if(b.role==DOCK){
                // The actual gangway, not a fictional canal arrow: mark a dry
                // service apron only on existing road close to an observed wet
                // berth. No terrain writes or automatic land reclamation.
                for(int v=-11;v<=0;v++)for(int u=-5;u<=5;u++){
                    int px=wx(b.x,u,v,b.r),pz=wz(b.z,u,v,b.r);Cell c=roads.get(key(px,pz));
                    if(c==null||c.style()>2||Math.abs(c.y()-b.y)>1||Math.abs(u)+Math.abs(v)>12)continue;
                    boolean berth=false;
                    for(int d=1;d<=6;d++){var wet=terrain.column(wx(px,0,d,b.r),wz(pz,0,d,b.r));if(wet.wet()&&wet.top()-wet.ground()>=1){berth=true;break;}}
                    if(berth)paint(roads,out,px,pz,Finish.QUAY);
                }
            }
            if(tier<2&&b.role!=MARKET&&b.role!=BuildingUse.CHAPEL&&b.role!=DOCK)continue;
            boolean civic=publicDoor(b.role);
            for(int v=-3;v<0;v++)for(int u=civic?-2:-1;u<=(civic?2:1);u++)
                paint(roads,out,wx(b.x,u,v,b.r),wz(b.z,u,v,b.r),Finish.THRESHOLD);
        }
        return out;
    }
    static boolean publicDoor(int r){return r==MARKET||r==DOCK||r==BuildingUse.CHAPEL||r==BuildingUse.GUILDHALL||r==BuildingUse.COURT||r==BuildingUse.PARLIAMENT||r==BuildingUse.INN;}
    static boolean bridge(Cell c){return c!=null&&(c.style()==TerrainWorks.BRIDGE||c.style()==TerrainWorks.RAIL);}
    static boolean rail(Cell c){return c!=null&&c.style()==TerrainWorks.RAIL;}
    static Cell neighbor(Map<Long,Cell> grid,Cell c,int d,int n){return grid.get(key(c.x()+DX[d]*n,c.z()+DZ[d]*n));}
    /** Rail marks: low nibble = stored horizontal connections; bit 4 = bearing at shore;
     * bit 5 = stone; bit 6 = springer. Deck marks: low 3 bits = arrival ramp; bit 5 = stone. */
    static byte bridgeMark(Map<Long,Cell> grid,Cell c,int tier,Palette palette){
        // The channel opening is measured ALONG travel. From a deck cell a rail
        // pair lies across traffic; from a rail cell a deck neighbour gives that axis.
        int cross=-1;
        if(rail(c)){
            for(int d=0;d<4;d++){Cell n=neighbor(grid,c,d,1);if(n!=null&&n.style()==TerrainWorks.BRIDGE){cross=d&1;break;}}
        }else for(int d=0;d<2&&cross<0;d++){
            boolean a=false,b=false;
            for(int i=1;i<=7;i++){Cell n=neighbor(grid,c,d,i);if(!bridge(n))break;if(rail(n)){a=true;break;}}
            for(int i=1;i<=7;i++){Cell n=neighbor(grid,c,d+2,i);if(!bridge(n))break;if(rail(n)){b=true;break;}}
            if(a&&b)cross=d;
        }
        if(cross<0)return 0;int along=1-cross,l=0,r=0;
        while(l<20&&bridge(neighbor(grid,c,along,l+1)))l++;
        while(r<20&&bridge(neighbor(grid,c,along+2,r+1)))r++;
        int span=l+r+1;boolean stone=span>=8&&tier>=2&&palette!=Palette.TAIGA&&palette!=Palette.MARSH;
        int bits=stone?32:0;
        if(rail(c)){
            for(int d:new int[]{along,along+2})if(rail(neighbor(grid,c,d,1)))bits|=1<<d;
            // Paired shafts live at the shore only; the channel midspan is
            // completely untouched across its entire width, not just the centreline.
            if(Math.min(l,r)==0)bits|=16;
            if(stone&&Math.min(l,r)==1)bits|=64;
        }else{
            for(int d:new int[]{along,along+2}){Cell n=neighbor(grid,c,d,1);if(n!=null&&!rail(n)&&n.y()==c.y()-1){bits|=1+((d+2)&3);break;}}
        }
        return (byte)bits;
    }
    static BlockState facing(BlockState b,int d){return b.setValue(BlockStateProperties.HORIZONTAL_FACING,DIR[d]);}
    /** A road is maintained by household/district over contiguous runs. An
     * individual noise sample per block makes every street look like confetti. */
    static BlockState surface(int kind,int stair,Palette p,long seed,int x,int z){
        boolean dry=p==Palette.BADLANDS||p==Palette.DESERT, dark=p==Palette.DARKWOOD||p==Palette.CHERRY;
        boolean brick=p==Palette.MARSH||p==Palette.SAVANNA, slate=p==Palette.HIGHLAND||p==Palette.ATLANTIC;
        boolean patch=Math.floorMod(Math.floorDiv(x+(int)(seed&7),5)*47L+Math.floorDiv(z+(int)(seed>>>9&7),4)*17L+(seed&0xffff),23)<2;
        var f=kind<FINISHES.length?FINISHES[kind]:Finish.TRACK;
        if(stair<0){
            boolean landing=stair==RoadSteps.LANDING;
            if(dry||dark)return landing?p.slab:facing(p.stairs,-1-stair);
            Block b=brick?(landing?Blocks.MUD_BRICK_SLAB:Blocks.MUD_BRICK_STAIRS):slate?(landing?Blocks.TUFF_BRICK_SLAB:Blocks.TUFF_BRICK_STAIRS):
                   f==Finish.FOOTWAY||f==Finish.THRESHOLD||f==Finish.COURSE?(landing?Blocks.POLISHED_ANDESITE_SLAB:Blocks.POLISHED_ANDESITE_STAIRS):
                   f==Finish.CIVIC||f==Finish.SETTS||f==Finish.QUAY?(landing?Blocks.STONE_BRICK_SLAB:Blocks.STONE_BRICK_STAIRS):(landing?Blocks.COBBLESTONE_SLAB:Blocks.COBBLESTONE_STAIRS);
            return landing?b.defaultBlockState():facing(b.defaultBlockState(),-1-stair);
        }
        Block b=switch(f){
            case TRACK->dry?(p==Palette.DESERT?Blocks.SANDSTONE:Blocks.RED_SANDSTONE):patch?Blocks.ROOTED_DIRT:Blocks.COARSE_DIRT;
            case RUT->dry?(p==Palette.DESERT?Blocks.SMOOTH_SANDSTONE:Blocks.SMOOTH_RED_SANDSTONE):patch?Blocks.COARSE_DIRT:Blocks.DIRT_PATH;
            case CLOSE->dry?(p==Palette.DESERT?Blocks.SANDSTONE:Blocks.RED_SANDSTONE):patch?Blocks.GRAVEL:Blocks.PACKED_MUD;
            case LANE->dry?(p==Palette.DESERT?Blocks.SANDSTONE:Blocks.RED_SANDSTONE):brick?Blocks.PACKED_MUD:patch?Blocks.COBBLESTONE:Blocks.GRAVEL;
            case SETTS->dry?(p==Palette.DESERT?Blocks.CUT_SANDSTONE:Blocks.CUT_RED_SANDSTONE):dark?Blocks.COBBLED_DEEPSLATE:slate?Blocks.TUFF:brick?Blocks.MUD_BRICKS:patch?Blocks.ANDESITE:Blocks.COBBLESTONE;
            case FOOTWAY,COURSE,THRESHOLD->dry?(p==Palette.DESERT?Blocks.SMOOTH_SANDSTONE:Blocks.SMOOTH_RED_SANDSTONE):dark?Blocks.POLISHED_DEEPSLATE:slate?Blocks.POLISHED_TUFF:brick?Blocks.TERRACOTTA:Blocks.POLISHED_ANDESITE;
            case QUAY,CIVIC->dry?(p==Palette.DESERT?Blocks.CUT_SANDSTONE:Blocks.CUT_RED_SANDSTONE):dark?Blocks.DEEPSLATE_BRICKS:slate?Blocks.TUFF_BRICKS:brick?Blocks.MUD_BRICKS:patch?Blocks.ANDESITE:Blocks.STONE_BRICKS;
        };return b.defaultBlockState();
    }
    private static final Finish[] FINISHES=Finish.values();
}
