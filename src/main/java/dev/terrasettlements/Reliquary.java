package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.item.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import static net.minecraft.world.level.block.Blocks.*;
import static net.minecraft.world.level.block.state.properties.BlockStateProperties.*;

/** Final, independent piece in a new settlement. Hatches occupy surveyed dry road cells only. */
final class Reliquary extends StructurePiece {
    final int kind,tier,dx,dz,dy;
    final boolean scattered;
    final long imprint;
    static int group(long seed,ChunkPos c){
        long a=seed^c.pack()^0x31aba531fcc85a69L;
        a=(a^(a>>>30))*0xbf58476d1ce4e5b9L;
        a=(a^(a>>>27))*0x94d049bb133111ebL;
        return (int)(a^(a>>>31))&3;
    }
    static Optional<Reliquary> plan(SettlementPlan.Result plan,int tier,long seed,ChunkPos c,int min){
        int kind=group(seed,c),best=Integer.MAX_VALUE;
        BlockPos found=null;
        for(var p:plan.pieces())if(p.role==SettlementPlan.ROAD&&p.cells!=null){
            for(int i=0;i<p.cells.length;i+=4){
                int x=p.cells[i],y=p.cells[i+1],z=p.cells[i+2],type=p.cells[i+3];
                if(type<0||type>2||y<min+35)continue;
                int d=Math.abs(x-plan.x())+Math.abs(z-plan.z());
                int score=Math.abs(d-12)*3+Math.abs(y-plan.y())*7;
                if(score<best&&d<=55){
                    best=score;found=new BlockPos(x,y,z);
                }
            }
        }
        if(found==null)return Optional.empty();
        // Larger road networks may have a second access, 25–62 blocks north of the first.
        int dx=0,dz=0,dy=0;
        if(tier>=2)for(var p:plan.pieces())if(p.role==SettlementPlan.ROAD&&p.cells!=null){
            for(int i=0;i<p.cells.length;i+=4){
                int u=p.cells[i]-found.getX(),h=p.cells[i+1]-found.getY(),v=p.cells[i+2]-found.getZ();
                if(p.cells[i+3]<0||p.cells[i+3]>2||Math.abs(u)>14||h>0||h< -6||v> -25||v< -62||v>=dz)continue;
                if(Math.abs(p.cells[i+2]-c.getMiddleBlockZ())>90)continue;
                dx=u;dy=h;dz=v;
            }
        }
        return Optional.of(new Reliquary(found,kind,tier,kind==3?min+14:found.getY()-24,dx,dy,dz,KenomaShelves.imprint(seed,c)));
    }
    Reliquary(BlockPos o,int k,int t,int floor,int dx,int dy,int dz,long mark){
        super(TerraSettlements.RELIQUARY,0,new BoundingBox(o.getX()-18,floor-3,o.getZ()+Math.min(-8,dz-2),o.getX()+18,o.getY(),o.getZ()+8));
        scattered=true;imprint=mark;kind=k;tier=t;this.dx=dx;this.dy=dy;this.dz=dz;
    }
    Reliquary(StructurePieceSerializationContext ctx,CompoundTag tag){
        super(TerraSettlements.RELIQUARY,tag);
        scattered=tag.contains("Shelves37");imprint=tag.getLongOr("Shelves37",0);
        dx=tag.getIntOr("PostX",0);dy=tag.getIntOr("PostY",0);dz=tag.getIntOr("PostZ",0);
        kind=tag.getIntOr("School",0)&3;tier=tag.getIntOr("Town",0)&3;
    }
    @Override protected void addAdditionalSaveData(StructurePieceSerializationContext ctx,CompoundTag tag){
        if(scattered)tag.putLong("Shelves37",imprint);
        tag.putInt("PostX",dx);tag.putInt("PostY",dy);tag.putInt("PostZ",dz);
        tag.putInt("School",kind);tag.putInt("Town",tier);
    }
    BlockPos hatch(){return new BlockPos(boundingBox.minX()+18,boundingBox.maxY(),boundingBox.maxZ()-8);}
    @Override public void postProcess(WorldGenLevel w,StructureManager sm,ChunkGenerator g,RandomSource r,BoundingBox clip,ChunkPos cp,BlockPos pivot){
        new Mason(w,clip).build();
    }
    static final Block COP=CUT_COPPER.waxed().exposed(), GREEN=CUT_COPPER.waxed().oxidized();
    static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    final class Mason {
        final WorldGenLevel w;
        final BoundingBox clip;
        final BlockPos base=hatch().atY(boundingBox.minY()+3);
        final int height=boundingBox.maxY()-base.getY();
        Mason(WorldGenLevel w,BoundingBox clip){this.w=w;this.clip=clip;}
        boolean inside(int x,int y,int z){
            return clip.isInside(base.getX()+x,base.getY()+y,base.getZ()+z);
        }
        void put(int x,int y,int z,BlockState state){
            if(inside(x,y,z))w.setBlock(base.offset(x,y,z),state,FLAGS);
        }
        void b(int x,int y,int z,Block block){put(x,y,z,block.defaultBlockState());}
        void box(int x,int y,int z,int X,int Y,int Z,Block block){
            for(int i=x;i<=X;i++)for(int j=z;j<=Z;j++)for(int h=y;h<=Y;h++)b(i,h,j,block);
        }
        void candles(int x,int y,int z,int count){
            put(x,y,z,CANDLE.defaultBlockState().setValue(CANDLES,count).setValue(LIT,true));
        }
        void cache(int x,int y,int z,String book,String extra,int gems){
            if(!inside(x,y,z))return;
            b(x,y,z,BARREL);
            if(!(w.getBlockEntity(base.offset(x,y,z)) instanceof Container c))throw new IllegalStateException("Missing Kenoma barrel");
            if(!scattered){
                c.setItem(13,Leaves.make(book));
                if(extra!=null)c.setItem(15,Leaves.make(extra));
            }else{
                long h=KenomaShelves.mix(imprint^base.offset(x,y,z).asLong());
                // Coded route markers are not themselves an L5 pass. Darker primary
                // documents have to be found in a room with the right working history.
                var archive=switch(kind){
                    case 1->x<0?KenomaShelves.Site.ARCHIVE:x>0?KenomaShelves.Site.UNDERCROFT:null;
                    case 2->x==0?null:KenomaShelves.Site.HIDDEN_MINE;
                    case 3->x<0?KenomaShelves.Site.BLACK_DOOR:x>0?KenomaShelves.Site.DEEP_GALLERY:null;
                    default->null;
                };
                var a=KenomaShelves.knownAt(book,archive,h);
                var b=KenomaShelves.knownAt(extra,archive,h);
                KenomaShelves.insert(c,13,a);KenomaShelves.insert(c,15,b);
                KenomaShelves.Site s=null;int odds=0;
                if(x==0&&z==3){s=kind==2?KenomaShelves.Site.MINE:kind==0?KenomaShelves.Site.HOME:KenomaShelves.Site.ROAD;odds=kind==0||kind==2?85:55;}
                else if(x==0&&z==-3){s=kind==1?KenomaShelves.Site.WAX:KenomaShelves.Site.ROAD;odds=tier>=2?70:36;}
                else if(x==2&&z==-10){s=KenomaShelves.Site.ROAD;odds=43;}
                else if(kind==0&&x>0){s=KenomaShelves.Site.CEMETERY;odds=82;}
                else if(kind==1){s=x<0?KenomaShelves.Site.ARCHIVE:KenomaShelves.Site.UNDERCROFT;odds=40;}
                else if(kind==2){s=KenomaShelves.Site.HIDDEN_MINE;odds=37;}
                else if(kind==3){s=x<0?KenomaShelves.Site.BLACK_DOOR:KenomaShelves.Site.DEEP_GALLERY;odds=20;}
                if(s!=null&&KenomaShelves.roll(h,0x4f29c1L,100)<odds){
                    var picked=KenomaShelves.select(s,h,a);if(!Objects.equals(picked,b))KenomaShelves.insert(c,19,picked);
                }
                for(int shelf:new int[]{13,15,19})EasternRemnant.bearing(c,shelf,w.getSeed());
            }
            if(gems>0){
                c.setItem(11,new ItemStack(Items.EMERALD,gems));
                c.setItem(4,new ItemStack(gems>4?Items.DIAMOND:Items.GOLD_INGOT,1));
                c.setItem(22,new ItemStack(Items.AMETHYST_SHARD,3));
            }else c.setItem(11,new ItemStack(Items.TORCH,8));
        }
        Block masonry(int x,int y,int z,Block rock){
            int q=Math.floorMod((x*13+y*37+z*17)^base.getX(),19);
            if(rock==STONE_BRICKS)return q<2?MOSSY_STONE_BRICKS:q==3?CRACKED_STONE_BRICKS:rock;
            return q<2?CRACKED_DEEPSLATE_BRICKS:rock;
        }
        // Barrel-vaulted rooms. Always build the shell even where a cave or aquifer intersects.
        void vault(int cx,int rx,int rz,int high,Block rock){
            for(int dx=-rx;dx<=rx;dx++)for(int z=-rz;z<=rz;z++){
                int x=cx+dx;
                if(!inside(x,0,z))continue;
                int edge=Math.min(rx-Math.abs(dx),rz-Math.abs(z));
                int top=high-Math.max(0,3-edge);
                for(int y=-2;y<=high;y++){
                    Block m=masonry(x,y,z,rock);
                    if(edge>0&&y>0&&y<top)m=AIR;
                    if(y==0&&edge==1)m=CHISELED_STONE_BRICKS;
                    b(x,y,z,m);
                }
            }
            for(int i:new int[]{-1,1})for(int j:new int[]{-1,1}){
                int x=cx+i*(rx-2),z=j*(rz-2);
                box(x,1,z,x,high-3,z,POLISHED_BASALT);
                b(x,1,z,CHISELED_DEEPSLATE);
                b(x,high-3,z,COP);
                b(x-i,1,z,kind==3?SOUL_LANTERN:LANTERN);
            }
        }
        void build(){
            vault(0,4,4,7,STONE_BRICKS);
            vault(-12,5,5,8,kind==2?DEEPSLATE_BRICKS:STONE_BRICKS);
            vault(12,6,kind==3?8:5,kind==3?14:8,DEEPSLATE_BRICKS);
            for(int side:new int[]{-1,1}) {
                for(int t=4;t<=7;t++){
                    int x=t*side;
                    for(int z=-2;z<=2;z++)for(int y=0;y<=5;y++)
                        b(x,y,z,y==0||y>=4||Math.abs(z)==2?TUFF_BRICKS:AIR);
                    if(t==5){
                        for(int z:new int[]{-1,1})box(x,1,z,x,3,z,DARK_OAK_LOG);
                        b(x,3,0,STRIPPED_DARK_OAK_LOG);
                    }
                }
                box(side<0?-9:3,1,-1,side<0?-3:9,2,1,AIR);
                for(int t=3;t<=9;t++)b(t*side,0,0,side<0?COP:GREEN);
                for(int z:new int[]{-1,1})box(5*side,1,z,5*side,3,z,DARK_OAK_LOG);
            }
            // Copper trail leads left, verdigris leads right. Low pedestals stay out of both paths.
            cache(0,1,3,"path"+kind,new String[]{"ford","scribe","shaft","post"}[kind],0);
            b(0,0,3,COP);candles(0,2,3,kind+1);
            cache(0,1,-3,new String[]{"baker","choir","agatha","verdict"}[kind],
                new String[]{"boat","fire","trial","last"}[kind],0);
            b(0,2,-3,LANTERN);
            if(kind==0)house();
            if(kind==1)chapel();
            if(kind==2)mine();
            if(kind==3)throne();
            if(dz<0)postern();
            if(scattered)privateShelves();
            // Landing, sealed ladder shaft and flush trapdoor with the same east-facing hinge.
            for(int y=6;y<height;y++){
                for(int dx=-1;dx<=1;dx++)for(int dz=-1;dz<=1;dz++)
                    if(dx!=0||dz!=0)b(dx,y,dz,y%8==0?COP:DEEPSLATE_BRICKS);
            }
            box(-1,1,0,-1,6,0,DEEPSLATE_BRICKS);
            for(int y=1;y<height;y++){
                if(y>7&&y%11==0)b(1,y,0,SEA_LANTERN);
                put(0,y,0,LADDER.defaultBlockState().setValue(HORIZONTAL_FACING,Direction.EAST));
            }
            if(scattered&&kind==2){ // public tool locker at the first rung, far above the deep workings
                long key=KenomaShelves.mix(imprint^0x96551b67L);
                var letter=KenomaShelves.publicTitle(KenomaShelves.Site.MINE,key);
                if(letter!=null)folio(1,height-1,0,letter);
            }
            put(0,height,0,COPPER_TRAPDOOR.waxed().oxidized().defaultBlockState()
                .setValue(HALF,Half.TOP).setValue(HORIZONTAL_FACING,Direction.EAST));
        }
        // Four independent primary records. Never load another chunk to complete a pair.
        // Each sits behind a different existing fixture in its own town/deposition, about
        // one in sixteen starts per witness before terrain rejection (not a quest trigger).
        void privateShelves(){
            int branch=KenomaShelves.witness(kind,imprint);
            var loc=KenomaShelves.witnessPos(branch);
            if(loc!=null){
                int x=loc.getX(),y=loc.getY(),z=loc.getZ();
                if(branch==KenomaShelves.SHROUD){ // chapel: a sacristy linen press
                    b(x-1,y,z,WOOL.brown());b(x-1,y+1,z,CARPET.white());
                }else if(branch==KenomaShelves.FRAME){ // gauge case beneath surveyor's floor
                    b(x,y+1,z,COP);
                }else if(branch==KenomaShelves.HOSPITAL){ // miner's infirmary, narrow plank bunk
                    b(x,y+1,z,SPRUCE_SLAB);b(x+1,y+1,z,SPRUCE_SLAB);
                    b(x+1,y+2,z,CARPET.white());
                }
                folio(x,y,z,KenomaShelves.witnessBook(branch));
            }
            if(kind==3&&KenomaShelves.sealed(imprint)){
                // Prior archives hand out all five at once. Here ONE original survived:
                // an intact slab between two cracked neighbours, behind a second skin.
                b(16,2,-2,CRACKED_DEEPSLATE_BRICKS);b(16,2,0,CRACKED_DEEPSLATE_BRICKS);
                b(16,2,-1,POLISHED_BLACKSTONE);b(15,2,-1,POLISHED_BLACKSTONE_BRICKS);
                folio(17,2,-1,KenomaShelves.original(imprint));
            }
            // Late optional directions used to be a merchant's repeatable national monopoly.
            // Now only manuscript copies in the correct institution can annotate a map.
            if(kind==1){
                long h=KenomaShelves.mix(imprint^0x3f417f13L);
                if(KenomaShelves.roll(h,7,4)==0)folio(-15,0,1,"west");
            }else if(kind==3&&KenomaShelves.roll(imprint,0xea51L,7)==0)folio(-13,0,3,"ink");
        }
        void folio(int x,int y,int z,String id){
            if(!inside(x,y,z))return;
            b(x,y,z,BARREL);
            if(w.getBlockEntity(base.offset(x,y,z)) instanceof Container c){KenomaShelves.insert(c,13,id);EasternRemnant.bearing(c,13,w.getSeed());}
        }
        // First cast the continuous watertight shell, then carve the bend and the gallery.
        void postern(){
            int lo=Math.min(1,dx),hi=Math.max(1,dx),top=height+dy;
            box(-1,-1,dz-2,3,4,-4,TUFF_BRICKS);
            box(lo-2,-1,dz-2,hi+2,4,dz+2,TUFF_BRICKS);
            box(dx-1,4,dz-1,dx+1,top-1,dz+1,STONE_BRICKS);
            box(0,1,dz-1,2,3,-4,AIR);
            box(1,1,-4,1,3,-3,AIR);
            box(lo-1,1,dz-1,hi+1,3,dz+1,AIR);
            for(int z=-6;z>dz+3;z-=7){
                for(int x:new int[]{0,2})box(x,1,z,x,3,z,STRIPPED_DARK_OAK_LOG);
                b(1,3,z,STRIPPED_DARK_OAK_LOG);
                b(1,0,z,GREEN);
                b(0,1,z-1,LANTERN);
            }
            for(int y=1;y<top;y++){
                b(dx,y,dz-1,y%7==0?SEA_LANTERN:STONE_BRICKS);
                put(dx,y,dz,LADDER.defaultBlockState().setValue(HORIZONTAL_FACING,Direction.SOUTH));
            }
            put(dx,top,dz,COPPER_TRAPDOOR.waxed().exposed().defaultBlockState()
                .setValue(HALF,Half.TOP).setValue(HORIZONTAL_FACING,Direction.SOUTH));
            cache(2,1,-10,"runner","pass",2);
        }
        void house(){
            for(int z:new int[]{-2,2}){
                box(-16,1,z,-15,3,z,BRICKS);b(-15,2,z,FURNACE);
                box(-16,4,z,-15,5,z,BRICKS);
                b(-12,1,z,SPRUCE_PLANKS);candles(-12,2,z,z<0?1:2);
            }
            cache(-16,1,0,"seal1","brother",3);
            b(-15,1,0,CLAY);b(-15,2,0,BRICKS);
            box(-14,1,-4,-10,2,-4,BOOKSHELF);
            for(int i=0;i<4;i++){
                int x=9+2*i;
                box(x,0,-2,x,0,0,COARSE_DIRT);
                b(x,1,-3,i==3?SMOOTH_STONE:CHISELED_STONE_BRICKS);
                candles(x,2,-3,i==3?4:1);
            }
            cache(15,-1,-1,"seal6","jetty",3);
            box(10,1,4,14,1,4,DARK_OAK_PLANKS);
            for(int i=0;i<3;i++)b(10+i*2,2,4,FLOWER_POT);
        }
        void chapel(){
            for(int x=-15;x<=-9;x+=2)for(int z:new int[]{-4,4}){
                box(x,1,z,x,4,z,BOOKSHELF);b(x,3,z,CHISELED_BOOKSHELF);
            }
            box(-16,1,-2,-16,4,2,IRON_BARS);
            cache(-16,2,0,"seal2","singer",3);
            b(-15,2,0,IRON_BARS);b(-15,1,0,COP);
            for(int z:new int[]{-2,2}){
                box(-14,1,z,-10,1,z,SPRUCE_SLAB);
                for(int x=9;x<=15;x+=2){
                    b(x,1,z,SMOOTH_STONE);candles(x,2,z,x==13?4:1);
                }
            }
            box(12,1,-1,14,1,1,DARK_OAK_PLANKS);
            box(14,2,0,14,5,0,DARK_OAK_LOG);box(12,5,0,15,5,0,DARK_OAK_LOG);
            box(12,3,0,12,4,0,IRON_CHAIN);
            cache(12,0,0,"seal4","pardon",4);
            b(12,1,0,STRIPPED_DARK_OAK_LOG);
            for(int z=-2;z<=2;z++)box(17,2,z,17,4,z,z%2==0?STAINED_GLASS.red():GLOWSTONE);
        }
        void mine(){
            for(int x=-14;x<=-10;x+=2){
                box(x,1,-3,x,4,-3,SPRUCE_LOG);box(x,1,3,x,4,3,SPRUCE_LOG);
                box(x,5,-3,x,5,3,SPRUCE_LOG);
            }
            for(int x=-16;x<=-13;x++){
                box(x,1,-4,x,5,4,DEEPSLATE);
                box(x,1,-1,x,2,1,AIR);
                b(x,1,0,BRICKS);b(x,2,0,BRICKS);
                for(int z:new int[]{-1,1})box(x,1,z,x,2,z,DEEPSLATE);
            }
            cache(-16,1,0,"seal5","mason",4);
            for(int z=-1;z<=1;z++)b(-12,1,z,FLOWER_POT);
            for(int i=0;i<3;i++){
                int z=3*i-3;
                box(15,1,z,15,4,z,GREEN);b(15,3,z,AMETHYST_BLOCK);
                box(16,1,z,16,4,z,TINTED_GLASS);
            }
            box(10,0,-1,14,0,1,CALCITE);b(12,0,0,BLUE_ICE);
            cache(12,-1,0,"seal3","drop",4);
            box(17,1,-4,17,5,4,SCULK);
        }
        void throne(){
            for(int x=-15;x<=-9;x++){
                b(x,1,-4,COP);b(x,2,-4,IRON_BARS);
                b(x,0,2,POLISHED_BLACKSTONE);
            }
            box(-16,1,-3,-16,5,3,TUFF_BRICKS);
            box(-15,1,-3,-15,5,3,STONE_BRICKS);
            b(-15,2,0,CRACKED_STONE_BRICKS);cache(-16,2,0,"apoc","door",5);
            for(int x=-15;x<=-9;x++)b(x,1,2,SOUL_LANTERN);
            // A giant hand seen past the drapery, above seven lead leaves.
            for(int z=-6;z<=6;z++)for(int x=15;x<=17;x++){
                int edge=8+Math.floorMod(z,3);
                box(x,edge,z,x,12,z,z%2==0?BLACKSTONE:POLISHED_BLACKSTONE_BRICKS);
            }
            box(10,1,-4,15,1,4,POLISHED_BLACKSTONE_BRICKS);
            box(11,2,-3,14,2,3,OBSIDIAN);
            for(int z=-3;z<=3;z++)b(11,3,z,IRON_BLOCK);
            box(14,6,-3,17,8,3,SMOOTH_BASALT);
            for(int z=-3;z<=3;z+=2){
                int tip=10+Math.abs(z)/2;
                box(tip,5,z,15,6,z,POLISHED_BASALT);
                b(tip,4,z,BONE_BLOCK);
            }
            box(12,4,4,15,5,4,SMOOTH_BASALT);
            b(14,5,0,NETHER_WART_BLOCK);b(14,4,0,STAINED_GLASS.red());
            cache(11,2,0,"seal7","artist",7);
            for(int z:new int[]{-5,5})for(int x=9;x<=15;x+=3){
                box(x,1,z,x,2,z,CHISELED_POLISHED_BLACKSTONE);
                b(x,3,z,SOUL_LANTERN);
            }
        }
    }
}
