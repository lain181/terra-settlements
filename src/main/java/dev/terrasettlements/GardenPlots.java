package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import static dev.terrasettlements.BuildingUse.*;
import static dev.terrasettlements.SettlementPlan.*;

/** A garden is a real, saved parcel owned by an adjacent building. Each of its
 * cells records the surveyed ground; no fresh/loaded chunk ever reshapes a slope
 * to draw a garden. There is deliberately no plant-every-N-blocks world pass. */
final class GardenPlots {
    static final int ROLE=47, SIDE=5;
    enum Kind { KITCHEN, PHYSIC, ORCHARD, FIR, TRELLIS, WIND_BREAK, MEADOW }
    interface LandBudget {boolean allows(int x,int z);}
    private static long hash(long z){z=(z^(z>>>30))*0xbf58476d1ce4e5b9L;z=(z^(z>>>27))*0x94d049bb133111ebL;return z^(z>>>31);}
    static boolean tree(Kind k){return k==Kind.ORCHARD||k==Kind.FIR;}
    static boolean cold(Palette p){return p==Palette.ALPINE||p==Palette.SNOW||p==Palette.TAIGA;}
    static boolean dry(Palette p){return p==Palette.SAVANNA||p==Palette.DESERT||p==Palette.BADLANDS;}
    static boolean shore(Palette p){return p==Palette.ATLANTIC||p==Palette.COAST||p==Palette.HIGHLAND||p==Palette.MARSH;}
    private static boolean civic(int role){return role==CHAPEL||role==APOTHECARY||role==PARK||role==PARLIAMENT;}
    private static boolean eligible(SettlementPiece b){return b.resident||civic(b.role)||b.role==INN||b.role==GRANARY||b.role==BARN||b.role==MILL;}
    private static Kind choose(SettlementPiece b,long v,boolean sparse){
        int roll=Math.floorMod(v,12);Palette p=b.p;
        if(civic(b.role))return Kind.PHYSIC;
        if(dry(p))return roll<7?Kind.TRELLIS:Kind.WIND_BREAK;
        if(shore(p)&&sparse)return roll<8?Kind.WIND_BREAK:Kind.MEADOW;
        if(!sparse||b.role==INN||b.role==BAKERY||b.role==GRANARY)return roll<8?Kind.KITCHEN:Kind.PHYSIC;
        if(cold(p))return roll<7?Kind.FIR:roll<10?Kind.MEADOW:Kind.KITCHEN;
        return roll<6?Kind.ORCHARD:roll<8?Kind.TRELLIS:roll<10?Kind.MEADOW:Kind.KITCHEN;
    }
    /** Cheap bounded 2-D right-of-way ledger. Full building and fixture boxes
     * protect overhangs as well as floors. Roads, bridges and fields claim
     * actual cells only. Empty space is NOT cleared when this pass finishes. */
    private static final class Mask {
        final int x,z,w,d;final BitSet occupied;
        Mask(int x,int z,int w,int d){this.x=x;this.z=z;this.w=w;this.d=d;occupied=new BitSet(w*d);}
        void claim(int a,int b,int c,int e,int extra){
            int l=Math.max(0,a-x-extra),r=Math.min(w-1,c-x+extra);if(l>r)return;
            for(int j=Math.max(0,b-z-extra),t=Math.min(d-1,e-z+extra);j<=t;j++)occupied.set(j*w+l,j*w+r+1);
        }
        boolean free(int xx,int zz){xx-=x;zz-=z;return xx>=0&&xx<w&&zz>=0&&zz<d&&!occupied.get(zz*w+xx);}
    }
    static List<SettlementPiece> plan(List<SettlementPiece> pieces,SiteTerrain terrain,LandBudget land,int cx,int cz,int tier,long seed){
        var owners=new ArrayList<SettlementPiece>();int loX=cx,hiX=cx,loZ=cz,hiZ=cz;
        for(var b:pieces){var q=b.getBoundingBox();loX=Math.min(loX,q.minX());loZ=Math.min(loZ,q.minZ());hiX=Math.max(hiX,q.maxX());hiZ=Math.max(hiZ,q.maxZ());if(eligible(b))owners.add(b);}
        if(owners.isEmpty()||hiX-loX>768||hiZ-loZ>768)return List.of();
        Mask m=new Mask(loX-12,loZ-12,hiX-loX+25,hiZ-loZ+25);
        for(var b:pieces){if(b.cells==null){var q=b.getBoundingBox();m.claim(q.minX(),q.minZ(),q.maxX(),q.maxZ(),1);}else for(int i=0;i+3<b.cells.length;i+=4){int x=b.cells[i],z=b.cells[i+2];m.claim(x,z,x,z,1);}}
        owners.sort(Comparator.comparingInt((SettlementPiece b)->civic(b.role)?0:1).thenComparingLong(b->hash(b.seed^seed^0x324a79bbL)).thenComparingInt(b->b.x).thenComparingInt(b->b.z));
        var out=new ArrayList<SettlementPiece>();int goal=new int[]{2,5,11,owners.size()>150?32:21}[tier], attempts=0;
        for(var b:owners){if(out.size()>=goal||attempts++>=128)break;
            long h=hash(b.seed^seed^0x915abe33L);int sign=(h&1)==0?1:-1;
            boolean sparse=tier<=1||Math.max(Math.abs(b.x-cx),Math.abs(b.z-cz))>(tier==2?31:53);
            Kind k=choose(b,h,sparse);int shift=Math.floorMod(h>>>18,5)-2;
            int[][] slots={{shift,b.d+5,b.r},{sign*(b.w/2+6),Math.max(3,b.d*2/3),(b.r+(sign>0?3:1))&3},{-sign*(b.w/2+6),Math.max(3,b.d/2),(b.r+(sign>0?1:3))&3},{-shift,b.d+8,b.r}};
            for(int[] s:slots){int gx=b.x+rx(s[0],s[1],b.r),gz=b.z+rz(s[0],s[1],b.r);Kind use=k;
                if(tree(k)&&((gx-2)>>4!=(gx+2)>>4||(gz-2)>>4!=(gz+2)>>4))use=Kind.MEADOW; // don't anchor half a tree in another chunk
                var plot=plot(terrain,land,m,b.p,use,gx,gz,s[2],h);if(plot==null)continue;
                var q=plot.getBoundingBox();m.claim(q.minX(),q.minZ(),q.maxX(),q.maxZ(),sparse?2:1);out.add(plot);
                // Fruit trees form an orchard on a dry rural site, not a row of
                // isolated identical street fixtures. The house claims its yard
                // first; the second tree only fits on its own complete survey.
                if(use==Kind.ORCHARD&&sparse&&out.size()<goal){for(int off:new int[]{7,-7,8,-8}){
                    int ox=gx+rx(off,0,s[2]),oz=gz+rz(off,0,s[2]);if((ox-2)>>4!=(ox+2)>>4||(oz-2)>>4!=(oz+2)>>4)continue;
                    var second=plot(terrain,land,m,b.p,use,ox,oz,s[2],hash(h^0x7342));if(second==null)continue;var t=second.getBoundingBox();m.claim(t.minX(),t.minZ(),t.maxX(),t.maxZ(),2);out.add(second);break;
                }}
                break;
            }
        }
        return out;
    }
    private static SettlementPiece plot(SiteTerrain t,LandBudget land,Mask mask,Palette p,Kind k,int x,int z,int r,long seed){
        int half=k==Kind.MEADOW||k==Kind.WIND_BREAK?1:2;int len=(2*half+1)*SIDE;int[] cells=new int[len*4];int i=0;int lo=Integer.MAX_VALUE,hi=Integer.MIN_VALUE;
        for(int v=-2;v<=2;v++)for(int u=-half;u<=half;u++){
            int xx=x+rx(u,v,r),zz=z+rz(u,v,r);if(!land.allows(xx,zz)||!mask.free(xx,zz))return null;
        }
        int center=t.column(x,z).ground();for(int v=-2;v<=2;v++)for(int u=-half;u<=half;u++){
            int xx=x+rx(u,v,r),zz=z+rz(u,v,r);var c=t.column(xx,zz);int y=c.ground();
            if(c.wet()||y+8>=t.maxY())return null;lo=Math.min(lo,y);hi=Math.max(hi,y);
            if(hi-lo>(k==Kind.MEADOW||k==Kind.WIND_BREAK?2:1)||((k==Kind.KITCHEN||k==Kind.TRELLIS)&&hi!=lo))return null;
            cells[i++]=xx;cells[i++]=y;cells[i++]=zz;cells[i++]=k.ordinal();
        }
        return SettlementPiece.garden(p,k,x,center,z,r,seed,cells,lo,hi);
    }
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private static boolean soil(BlockState s){return s.is(Blocks.GRASS_BLOCK)||s.is(Blocks.DIRT)||s.is(Blocks.COARSE_DIRT)||s.is(Blocks.PODZOL)||s.is(Blocks.ROOTED_DIRT)||s.is(Blocks.MOSS_BLOCK)||s.is(Blocks.MUD)||s.is(Blocks.MYCELIUM);}
    private static boolean sand(BlockState s){return s.is(Blocks.SAND)||s.is(Blocks.RED_SAND);}
    private static boolean soft(BlockState s){return s.isAir()||s.is(Blocks.SHORT_GRASS)||s.is(Blocks.TALL_GRASS)||s.is(Blocks.FERN)||s.is(Blocks.SNOW)||s.is(Blocks.SHORT_DRY_GRASS);}
    private static BlockState st(Block b){return b.defaultBlockState();}
    private static BlockState leaves(Block b){return st(b).setValue(BlockStateProperties.PERSISTENT,true);}
    private static Block nativeHerb(Palette p,boolean accent){
        if(cold(p))return accent?Blocks.LILY_OF_THE_VALLEY:Blocks.FERN;
        if(shore(p))return accent?Blocks.OXEYE_DAISY:Blocks.FERN;
        if(p==Palette.CHERRY)return accent?Blocks.PINK_TULIP:Blocks.WHITE_TULIP;
        if(p==Palette.JUNGLE)return accent?Blocks.BLUE_ORCHID:Blocks.FERN;
        return accent?Blocks.CORNFLOWER:Blocks.OXEYE_DAISY;
    }
    static void place(SettlementPiece p,WorldGenLevel level,BoundingBox clip){
        if(p.cells==null||p.cells.length<4||p.cells[3]<0||p.cells[3]>=Kind.values().length)return;Kind k=Kind.values()[p.cells[3]];
        var box=p.getBoundingBox();var q=new BlockPos.MutableBlockPos();
        // A tree's entire crown is a single transaction on its owner chunk.
        // Existing natural timber, water or any foreign fixture is never removed.
        if(tree(k))for(int i=0;i<p.cells.length;i+=4){int x=p.cells[i],y=p.cells[i+1],z=p.cells[i+2];q.set(x,y,z);if(!clip.isInside(q))return;var ground=level.getBlockState(q);if(!soil(ground)&&!(k==Kind.FIR&&ground.is(Blocks.SNOW_BLOCK)))return;
            for(int h=y+1;h<=p.y+8;h++){q.set(x,h,z);if(!clip.isInside(q)||!soft(level.getBlockState(q)))return;}}
        for(int i=0;i<p.cells.length;i+=4){int x=p.cells[i],y=p.cells[i+1],z=p.cells[i+2];q.set(x,y,z);if(!clip.isInside(q)||!box.isInside(q))continue;
            var ground=level.getBlockState(q);boolean sandy=sand(ground),snowy=ground.is(Blocks.SNOW_BLOCK)&&cold(p.p);if(!soil(ground)&&!(snowy&&(k==Kind.FIR||k==Kind.MEADOW||k==Kind.WIND_BREAK||k==Kind.PHYSIC))&&!(sandy&&(k==Kind.TRELLIS||k==Kind.WIND_BREAK||k==Kind.PHYSIC)))continue;
            int u=rx(x-p.x,z-p.z,-p.r),v=rz(x-p.x,z-p.z,-p.r);
            var column=new Column(level,clip,box,x,y,z);if(!column.clear(1,k==Kind.TRELLIS?3:2))continue;
            int hbase=p.y-y;int side=(p.seed&1)==0?1:-1;int a=side*u;
            switch(k){
                case FIR,ORCHARD -> crown(column,k,p.p,a,v,hbase,p.seed,snowy);
                case KITCHEN -> {
                    if(u==0&&v<2)column.ground(Blocks.DIRT_PATH);
                    if(Math.abs(u)==1&&v<=1 || Math.abs(u)==2&&(v==0||v==1)){
                        if(a==-1&&v==1){column.ground(st(Blocks.OAK_SLAB).setValue(BlockStateProperties.WATERLOGGED,true));}
                        else{column.ground(st(Blocks.FARMLAND).setValue(BlockStateProperties.MOISTURE,7));column.put(1,st(a>0?Blocks.CARROTS:Blocks.POTATOES).setValue(BlockStateProperties.AGE_7,(v==0?6:7)));}}
                    if(v==2&&a==-1)column.put(1,st(Blocks.COMPOSTER).setValue(BlockStateProperties.LEVEL_COMPOSTER,3));
                    if(v==2&&a==1)column.put(1,leaves(Blocks.AZALEA_LEAVES));
                    if(Math.abs(u)==2&&v==-2)column.put(1,p.p.slab);
                }
                case PHYSIC -> {
                    if((v==-2||v==0)&&u==0&&!snowy)column.ground(sandy?Blocks.SANDSTONE:Blocks.DIRT_PATH);
                    if(Math.abs(u)==1&&Math.abs(v)<=1&&!snowy)column.put(1,sandy?st(Blocks.DEAD_BUSH):st(nativeHerb(p.p,(a>0)^(v==1))));
                    if(v==2&&u!=0)column.put(1,leaves(cold(p.p)?Blocks.SPRUCE_LEAVES:Blocks.AZALEA_LEAVES));
                    if(Math.abs(u)==2&&Math.abs(v)<=1)column.put(1,st(Blocks.STONE_BRICK_SLAB));
                    if(u==0&&v==-1&&!snowy)column.ground(sandy?Blocks.SANDSTONE:Blocks.DIRT_PATH);
                    if(v==-2&&a==2){column.put(1,p.p.stoneWall);column.put(2,st(Blocks.LANTERN));}
                }
                case TRELLIS -> {
                    if(Math.abs(u)==1){
                        if(Math.abs(v)==2){column.put(1,p.p.fence);column.put(2,p.p.fence);}
                        if(Math.abs(v)<=2)column.put(3,Math.abs(v)==2?p.p.slab:leaves(p.p==Palette.JUNGLE?Blocks.JUNGLE_LEAVES:Blocks.AZALEA_LEAVES));
                        if(v==0||v==-1&&a>0)column.put(2,leaves(Blocks.FLOWERING_AZALEA_LEAVES));
                    }else if(u==0&&v!=1)column.ground(sandy?Blocks.SANDSTONE:Blocks.DIRT_PATH);
                }
                case MEADOW,WIND_BREAK -> {
                    // A clump and a short windward hedge, not a dot in every tile.
                    if(k==Kind.WIND_BREAK&&a==-1&&v!=-2)column.put(1,leaves(cold(p.p)||shore(p.p)?Blocks.SPRUCE_LEAVES:Blocks.OAK_LEAVES));
                    else if(snowy){if(a==-1&&(v==0||v==1))column.put(1,leaves(Blocks.SPRUCE_LEAVES));}
                    else if((a==0&&v==0)||(a==1&&v==1)||(a==0&&v==2))column.put(1,sandy?st(Blocks.DEAD_BUSH):st(nativeHerb(p.p,v==0)));
                    else if(a==-1&&v==1)column.put(1,st(Blocks.SHORT_GRASS));
                }
            }
        }
    }
    /** Vanilla scatter runs after structures. Keep the actual maintained beds and
     * their aisle legible; never mow the surrounding unclaimed/wild columns. */
    static void weed(SettlementPiece p,WorldGenLevel l,BoundingBox clip){
        if(p.cells==null||p.cells.length<4)return;int kind=p.cells[3];
        if(kind!=Kind.KITCHEN.ordinal()&&kind!=Kind.PHYSIC.ordinal()&&kind!=Kind.TRELLIS.ordinal())return;
        var q=new BlockPos.MutableBlockPos();var box=p.getBoundingBox();
        for(int i=0;i+3<p.cells.length;i+=4){int x=p.cells[i],y=p.cells[i+1],z=p.cells[i+2];q.set(x,y,z);if(!clip.isInside(q))continue;
            var g=l.getBlockState(q);if(!soil(g)&&!sand(g)&&!g.is(Blocks.DIRT_PATH)&&!g.is(Blocks.FARMLAND)&&!g.is(Blocks.SNOW_BLOCK))continue;
            for(int h=1;h<=3;h++){q.set(x,y+h,z);if(!clip.isInside(q)||!box.isInside(q))continue;var s=l.getBlockState(q);
                if(s.is(Blocks.SHORT_GRASS)||s.is(Blocks.TALL_GRASS)||s.is(Blocks.SHORT_DRY_GRASS))l.setBlock(q,Blocks.AIR.defaultBlockState(),FLAGS);}
        }
    }
    /** Small crown: fine fence trunk, open diagonal undercut, tapered shoulder
     * and a single leader. No brown full-block horizontal logs on the skyline. */
    private static void crown(Column c,Kind k,Palette p,int u,int v,int base,long seed,boolean snowy){int d=Math.abs(u)+Math.abs(v);boolean fir=k==Kind.FIR;
        if(d==0)for(int y=1;y<=4+base;y++)c.put(y,st(fir?Blocks.SPRUCE_FENCE:Blocks.OAK_FENCE));
        for(int h=3;h<=(fir?8:6);h++){
            boolean on=fir?switch(h){case 3->d==1&&(u!=0||v>0);case 4->d<=2&&(d<2||Math.abs(u)==1||v>0);case 5->d<=1;case 6->d<=1&&(v!=1);default->d==0;}
                :switch(h){case 3->d==1&&(u>0||v<0);case 4->d<=2&&(d<2||Math.abs(v)==1||u>0);case 5->d<=2&&(d<2||u==-1&&v==1);default->d==0||u==-1&&v==0;};
            if(!on||h<=4&&d==0)continue;Block kind=fir?Blocks.SPRUCE_LEAVES:p==Palette.CHERRY?Blocks.CHERRY_LEAVES:((seed&4)!=0&&h==5&&u<0)?Blocks.FLOWERING_AZALEA_LEAVES:Blocks.OAK_LEAVES;c.put(h+base,leaves(kind));
        }
        if(!snowy&&d==2&&v==1&&u>0)c.put(1,st(nativeHerb(p,false)));
    }
    private record Column(WorldGenLevel l,BoundingBox clip,BoundingBox box,int x,int y,int z){
        boolean clear(int a,int b){for(int h=a;h<=b;h++){var q=new BlockPos(x,y+h,z);if(!clip.isInside(q)||!box.isInside(q)||!soft(l.getBlockState(q)))return false;}return true;}
        void ground(Block b){ground(st(b));}void ground(BlockState s){put(0,s);}
        void put(int dy,BlockState s){var q=new BlockPos(x,y+dy,z);if(clip.isInside(q)&&box.isInside(q)&&!l.isOutsideBuildHeight(q))l.setBlock(q,s,FLAGS);}
    }
}
