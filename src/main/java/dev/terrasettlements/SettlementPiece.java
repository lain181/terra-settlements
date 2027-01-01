package dev.terrasettlements;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.core.component.DataComponentPatch;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.storage.loot.LootTable;

import static dev.terrasettlements.SettlementPlan.*;
import static dev.terrasettlements.BuildingUse.*;

/** Original, deterministic construction recipes. Each write is clipped to the
 * supplied chunk box; placement order only matters within a single piece. */
final class SettlementPiece extends StructurePiece {
    private static final BlockState AIR=Blocks.AIR.defaultBlockState();
    private static final int[][] ROOF_DIRECTIONS={{1,0},{-1,0},{0,1},{0,-1}};
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private static final ResourceKey<LootTable> SUPPLIES=ResourceKey.create(Registries.LOOT_TABLE,TerraSettlements.id("chests/house_supplies"));
    final int role,x,y,z,w,d,r;
    final Palette p;
    final long seed;
    final boolean resident;
    final boolean detail;
    final boolean graded;
    final boolean contour; // Old saved starts without Contour keep their exact grade writer.
    final boolean crafted;
    final int lifeVersion;
    final boolean loreShelves; // only new starts gain local parish/dock furnishings
    int roofFinish; // immutable after planning; missing in 0.35 and older starts
    final String blueprint;
    final int[] cells,grade;
    final byte[] publicWay; // null for old serialized streets and non-street pieces

    static SettlementPiece building(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident){
        return makeBuilding(role,p,x,y,z,w,d,r,seed,resident,false,false,false,null,"");
    }
    static SettlementPiece detailedBuilding(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident){
        return makeBuilding(role,p,x,y,z,w,d,r,seed,resident,modern(role)&&w>=9&&d>=10,false,false,null,"");
    }
    static SettlementPiece gradedBuilding(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident,int[] grade){
        return makeBuilding(role,p,x,y,z,w,d,r,seed,resident,modern(role)&&w>=9&&d>=10,true,modern(role)&&w>=9&&d>=10,grade,"");
    }
    static SettlementPiece craftedBuilding(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident){
        return makeBuilding(role,p,x,y,z,w,d,r,seed,resident,modern(role)&&w>=9&&d>=10,false,modern(role)&&w>=9&&d>=10,null,"");
    }
    static SettlementPiece blueprintBuilding(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident,int[] grade,String blueprint){
        return makeBuilding(role,p,x,y,z,w,d,r,seed,resident,true,true,true,grade,blueprint);
    }
    private static SettlementPiece makeBuilding(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident,boolean detail,boolean graded,boolean crafted,int[] grade,String blueprint){
        int edge=w/2+(detail||graded||role==MILL?2:1);
        int start=detail||graded?-3:role==COURTYARD?-3:role==MILL?-3:role==LIGHTHOUSE?-1:-2;
        int end=detail||graded?d+1:role==COURTYARD?3:d;
        int minX=Integer.MAX_VALUE,minZ=minX,maxX=Integer.MIN_VALUE,maxZ=maxX;
        for(int u:new int[]{-edge,edge})for(int v:new int[]{start,end}){
            int wx=x+rx(u,v,r),wz=z+rz(u,v,r);minX=Math.min(minX,wx);minZ=Math.min(minZ,wz);maxX=Math.max(maxX,wx);maxZ=Math.max(maxZ,wz);
        }
        int height=detail && blueprint.startsWith("v07_24_")?84:detail?50:modern(role)?maxHeight(role):role==LIGHTHOUSE?23:role==TOWER?17:role==HALL?21:role==MILL?18:role==DOCK?4:role==COURTYARD?5:role==FARM?4:16;
        return new SettlementPiece(role,p,x,y,z,w,d,r,seed,resident,detail,graded,crafted,null,grade,blueprint,new BoundingBox(minX,y-13,minZ,maxX,y+height,maxZ));
    }
    static List<SettlementPiece> roads(Palette p,Collection<Cell> all,long seed) {
        return cellPieces(ROAD,p,RoadSteps.plan(all),seed,null);
    }
    static List<SettlementPiece> roads(Palette p,Collection<Cell> all,long seed,Map<Long,Byte> publicWay) {
        return cellPieces(ROAD,p,RoadSteps.plan(all),seed,publicWay);
    }
    static List<SettlementPiece> fields(Palette p,Collection<Cell> all,long seed){
        return cellPieces(30,p,all,seed,null);
    }
    /** New role: a saved, explicitly surveyed house garden. No interpretation of old IDs changes. */
    static SettlementPiece garden(Palette p,GardenPlots.Kind kind,int x,int y,int z,int rot,long seed,int[] cells,int low,int high){
        int loX=x,hiX=x,loZ=z,hiZ=z;for(int i=0;i<cells.length;i+=4){loX=Math.min(loX,cells[i]);hiX=Math.max(hiX,cells[i]);loZ=Math.min(loZ,cells[i+2]);hiZ=Math.max(hiZ,cells[i+2]);}
        return new SettlementPiece(GardenPlots.ROLE,p,x,y,z,hiX-loX+1,hiZ-loZ+1,rot,seed,false,false,true,false,cells,null,"",new BoundingBox(loX,low,loZ,hiX,high+8,hiZ));
    }
    private static List<SettlementPiece> cellPieces(int kind,Palette p,Collection<Cell> all,long seed,Map<Long,Byte> marks) {
        Map<Long,List<Cell>> chunks=new LinkedHashMap<>();
        for(Cell c:all){
            long k=((long)Math.floorDiv(c.x(),16)<<32)^(Math.floorDiv(c.z(),16)&0xffffffffL);
            chunks.computeIfAbsent(k,_k->new ArrayList<>()).add(c);
        }
        var pieces=new ArrayList<SettlementPiece>();
        for(var list:chunks.values()){
            int[] arr=new int[4*list.size()];byte[] finish=marks==null?null:new byte[list.size()];
            int k=0,minX=Integer.MAX_VALUE,minY=minX,minZ=minX,maxX=Integer.MIN_VALUE,maxY=maxX,maxZ=maxX;
            for(Cell c:list){
                if(finish!=null)finish[k/4]=marks.getOrDefault(StreetWorks.key(c.x(),c.z()),(byte)0);
                arr[k++]=c.x();arr[k++]=c.y();arr[k++]=c.z();arr[k++]=c.style();
                minX=Math.min(minX,c.x());minY=Math.min(minY,c.y());minZ=Math.min(minZ,c.z());
                maxX=Math.max(maxX,c.x());maxY=Math.max(maxY,c.y());maxZ=Math.max(maxZ,c.z());
            }
            pieces.add(new SettlementPiece(kind,p,minX,minY,minZ,0,0,0,seed,false,false,true,false,arr,null,finish,"",new BoundingBox(minX,minY-(finish!=null?11:7),minZ,maxX,maxY+4,maxZ)));
        }
        return pieces;
    }
    private SettlementPiece(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident,boolean detail,boolean graded,boolean crafted,int[] cells,int[] grade,String blueprint,BoundingBox bb){
        this(role,p,x,y,z,w,d,r,seed,resident,detail,graded,crafted,cells,grade,null,blueprint,bb);
    }
    private SettlementPiece(int role,Palette p,int x,int y,int z,int w,int d,int r,long seed,boolean resident,boolean detail,boolean graded,boolean crafted,int[] cells,int[] grade,byte[] way,String blueprint,BoundingBox bb){
        super(TerraSettlements.PIECE,0,bb);this.publicWay=way;
        this.role=role;this.p=p;this.x=x;this.y=y;this.z=z;this.w=w;this.d=d;this.r=r;this.seed=seed;this.resident=resident;this.detail=detail;this.graded=graded;this.crafted=crafted;this.cells=cells;this.grade=grade;this.blueprint=blueprint;this.contour=graded&&grade!=null;this.loreShelves=true;this.lifeVersion=InteriorLife.newStockVersion(blueprint,role);
    }
    SettlementPiece(StructurePieceSerializationContext ctx,CompoundTag n){
        super(TerraSettlements.PIECE,n);
        role=n.getIntOr("Role",COTTAGE);p=Palette.values()[Math.clamp(n.getIntOr("Palette",0),0,Palette.values().length-1)];
        x=n.getIntOr("X",boundingBox.minX());y=n.getIntOr("Y",boundingBox.minY()+13);z=n.getIntOr("Z",boundingBox.minZ());
        w=n.getIntOr("W",7);d=n.getIntOr("D",9);r=n.getIntOr("Rot",0)&3;seed=n.getLongOr("Seed",0);
        resident=n.getIntOr("Resident",0)==1;detail=n.getIntOr("Detail",0)==1;graded=n.getIntOr("GradeVersion",0)==1;crafted=n.getIntOr("CraftVersion",0)==1;cells=n.getIntArray("Cells").orElse(null);grade=n.getIntArray("GradeCells").orElse(null);blueprint=n.getStringOr("BlueprintId","");contour=n.getIntOr("Contour",0)==1;lifeVersion=n.getIntOr("LifeVersion",0);
        loreShelves=n.getBooleanOr("KenomaShelves37",false);
        roofFinish=VernacularRoof.saved(n.getIntOr("RoofFinish36",0));
        byte[] way=n.getByteArray("StreetV1").orElse(null);publicWay=way!=null&&cells!=null&&way.length==cells.length/4?way:null;
    }
    @Override protected void addAdditionalSaveData(StructurePieceSerializationContext ctx,CompoundTag n){
        if(loreShelves&&!blueprint.isEmpty())n.putBoolean("KenomaShelves37",true);
        if(roofFinish>0)n.putInt("RoofFinish36",roofFinish);
        n.putInt("Role",role);n.putInt("Palette",p.ordinal());n.putInt("X",x);n.putInt("Y",y);n.putInt("Z",z);n.putInt("W",w);n.putInt("D",d);
        n.putInt("Rot",r);n.putLong("Seed",seed);n.putInt("Resident",resident?1:0);if(detail)n.putInt("Detail",1);if(graded)n.putInt("GradeVersion",1);if(contour)n.putInt("Contour",1);if(crafted)n.putInt("CraftVersion",1);if(!blueprint.isEmpty())n.putString("BlueprintId",blueprint);if(lifeVersion!=0)n.putInt("LifeVersion",lifeVersion);if(grade!=null)n.putIntArray("GradeCells",grade);if(cells!=null)n.putIntArray("Cells",cells);if(publicWay!=null)n.putByteArray("StreetV1",publicWay);
    }
    @Override public void postProcess(WorldGenLevel level,StructureManager structures,ChunkGenerator generator,RandomSource random,BoundingBox clip,ChunkPos chunk,BlockPos pivot){
        var b=new Builder(level,clip);
        if(graded&&grade!=null)b.gradeSite();
        if(!blueprint.isEmpty()){
            var model=BlueprintCatalog.byId(blueprint);
            if(model==null)throw new IllegalStateException("Missing saved settlement blueprint "+blueprint);
            b.blueprintUrban(model);
            if(loreShelves)KenomaShelves.fixture(this,model,level,clip);return;
        }
        switch(role){
            case GardenPlots.ROLE->GardenPlots.place(this,level,clip);
            case ROAD,30->b.road();
            case FARM->b.farm();
            case MARKET->b.market();
            case COURTYARD->b.courtyard();
            case DOCK->b.dock();
            case TOWER,LIGHTHOUSE->b.tower();
            default->{if(crafted)b.craftUrban();else if(detail)b.richUrban();else if(modern(role))b.urban();else b.house();}
        }
    }

    private final class Builder{
        final WorldGenLevel level;
        final BoundingBox clip;
        final BlockPos.MutableBlockPos pos=new BlockPos.MutableBlockPos();
        Builder(WorldGenLevel level,BoundingBox clip){this.level=level;this.clip=clip;}
        BlockPos global(int u,int h,int v){return new BlockPos(x+rx(u,v,r),y+h,z+rz(u,v,r));}
        boolean contains(BlockPos q){return clip.isInside(q)&&boundingBox.isInside(q)&&!level.isOutsideBuildHeight(q);}
        Direction facing(int dx,int dz){
            int a=rx(dx,dz,r),b=rz(dx,dz,r);
            return a>0?Direction.EAST:a<0?Direction.WEST:b>0?Direction.SOUTH:Direction.NORTH;
        }
        BlockState face(BlockState s,int dx,int dz){return s.setValue(BlockStateProperties.HORIZONTAL_FACING,facing(dx,dz));}
        void at(int wx,int wy,int wz,BlockState s){
            pos.set(wx,wy,wz);
            if(contains(pos))level.setBlock(pos,s,FLAGS);
        }
        void set(int u,int h,int v,BlockState s){at(x+rx(u,v,r),y+h,z+rz(u,v,r),s);}
        void box(int xa,int ya,int za,int xb,int yb,int zb,BlockState s){
            for(int v=za;v<=zb;v++)for(int u=xa;u<=xb;u++)for(int h=ya;h<=yb;h++)set(u,h,v,s);
        }
        boolean solid(BlockState s){
            return s.isSolid()&&!s.is(Blocks.SNOW)&&!s.is(Blocks.ICE)&&!s.is(Blocks.PACKED_ICE)
                 &&!s.is(net.minecraft.tags.BlockTags.LOGS)&&!s.is(net.minecraft.tags.BlockTags.LEAVES);
        }
        boolean footing(int wx,int wy,int wz,int max,BlockState state){
            if(contour && max==12){
                // Old saved pieces and designed wharf piles keep their old writer.
                // New land: prove shallow contact before placing the first support.
                // Never grow a shaft into a late-carved void or replace a stream.
                int anchored=0;
                for(int off=1;off<=5;off++){
                    pos.set(wx,wy-off,wz);if(!contains(pos))return false;
                    BlockState below=level.getBlockState(pos);
                    if(!below.getFluidState().isEmpty())return false;
                    if(solid(below)){anchored=off;break;}
                }
                if(anchored==0)return false;
                max=anchored-1;
            }
            for(int off=1;off<=max;off++){
                pos.set(wx,wy-off,wz);
                if(!contains(pos))break;
                if(solid(level.getBlockState(pos)))break;
                level.setBlock(pos,state,FLAGS);
            }
            return true;
        }
        // A one-block service skirt around the walls exposes the plinth and
        // ground-floor windows. The outer cell is a short retaining masonry
        // face at its original elevation; the untouched slope starts beyond it.
        void gradeSite(){
            for(int i=0;i+3<grade.length;i+=4){
                int u=grade[i],v=grade[i+1],relief=grade[i+2],kind=grade[i+3];
                if(contour){contourApron(u,v,relief,kind);continue;}
                if(kind==1){
                    BlockPos g=global(u,0,v);
                    // Each piece is invoked once per intersecting chunk. Do
                    // not read the apron in a distant chunk before clipping.
                    if(!contains(g))continue;
                    footing(g.getX(),g.getY(),g.getZ(),12,p.foundation);
                    if(blueprint.startsWith("v07_")||blueprint.startsWith("v19_trek_")){
                        // Preserve level native ground at rural courtyards.
                        // A graded cut or raised plinth instead receives a
                        // coherent local stone/drainage strip, never a deck of
                        // decorative timber surrounding every foundation.
                        boolean rural=role==EDGE_COTTAGE||role==COTTAGE||role==LONGHOUSE||role==BARN||role==STABLE;
                        BlockState existing=level.getBlockState(g);
                        if(relief!=0||!rural||!solid(existing)){
                            BlockState cap=p.foundation;
                            if(rural&&relief>=0&&p!=Palette.DESERT&&p!=Palette.BADLANDS&&p!=Palette.SAVANNA)
                                cap=Math.floorMod(u+v,4)==0?p.foundation:Blocks.GRAVEL.defaultBlockState();
                            set(u,0,v,cap);
                        }
                    }else set(u,0,v,relief==0&&Math.floorMod(u+v,3)!=0?p.foundation:p.floor);
                    // Grade before architecture so window sills, porches and
                    // awnings are placed after clearance; never erase them.
                    for(int h=1;h<=4;h++)set(u,h,v,AIR);
                }else if(relief>0){
                    for(int h=0;h<=Math.min(relief,3);h++)set(u,h,v,p.foundation);
                }
            }
        }
        /**
         * A dry native fringe is not a wooden deck. Leave the downhill skirt
         * at its own elevation; on a 3–4 block descent form a single low tread
         * below the house. The outside native grass cap stays on uphill masonry.
         */
        void contourApron(int u,int v,int relief,int kind){
            BlockPos g=global(u,0,v);
            if(!contains(g))return;
            if(kind==1){
                int tread=Math.clamp(relief,-2,0);
                BlockPos cap=global(u,tread,v);
                if(!contains(cap))return;
                BlockState ground=level.getBlockState(cap);
                if(!ground.getFluidState().isEmpty())return;
                if(tread!=relief||!solid(ground)){
                    if(!solid(ground)&&!footing(cap.getX(),cap.getY(),cap.getZ(),12,p.foundation))return;
                    BlockState surface=p.foundation;
                    if(tread<=relief&&p!=Palette.DESERT&&p!=Palette.BADLANDS){
                        // Drainage strip under the cut, not a pure stone outline at every sill.
                        surface=Blocks.GRAVEL.defaultBlockState();
                    }
                    set(u,tread,v,surface);
                }
                // Do not scour the lower, descending slope up to the house floor.
                // Clear only the occupied cut; authored porches are stamped later.
                for(int h=tread+1;h<=Math.max(3,relief+1);h++){
                    pos.set(g.getX(),y+h,g.getZ());if(!contains(pos))continue;
                    if(!level.getBlockState(pos).getFluidState().isEmpty())continue;
                    set(u,h,v,AIR);
                }
            }else if(kind==2&&relief>=2){
                for(int h=0;h<Math.min(3,relief);h++){
                    pos.set(g.getX(),y+h,g.getZ());if(!contains(pos))continue;
                    BlockState was=level.getBlockState(pos);
                    if(solid(was)&&was.getFluidState().isEmpty())set(u,h,v,p.foundation);
                }
            }
        }
        void plate(int a,int v0,int b,int v1,int clear){
            for(int v=v0;v<=v1;v++)for(int u=a;u<=b;u++){
                BlockPos g=global(u,0,v);
                footing(g.getX(),g.getY(),g.getZ(),12,p.foundation);
                set(u,0,v,p.floor);
                for(int h=1;h<=clear;h++)set(u,h,v,AIR);
            }
        }
        long hash(int a,int b,int c){
            long s=seed^((long)a*0x9E3779B97F4A7C15L)^((long)b*0xD6E8FEB86659FD93L)^((long)c*0xA0761D6478BD642FL);
            s=(s^(s>>>30))*0xBF58476D1CE4E5B9L;s=(s^(s>>>27))*0x94D049BB133111EBL;return s^(s>>>31);
        }
        void road(){
            if(cells==null)return;
            for(int i=0;i+3<cells.length;i+=4){
                int x=cells[i],y=cells[i+1],z=cells[i+2],style=cells[i+3];
                pos.set(x,y,z);if(!contains(pos))continue;
                if(publicWay!=null&&(style==TerrainWorks.BRIDGE||style==TerrainWorks.RAIL)){TerrainWorks.bridge(level,clip,boundingBox,p,x,y,z,style,publicWay[i/4]&255);continue;}
                if(style>=3){TerrainWorks.place(level,clip,boundingBox,p,seed,x,y,z,style);continue;}
                // Cut or fill only a narrow pedestrian strip. The planner excludes water.
                footing(x,y,z,6,p.foundation);
                int pattern=(int)(hash(x,y,z)&7);
                BlockState s=style==2?(pattern<2?p.foundation:Blocks.STONE_BRICKS.defaultBlockState()):style==1?(pattern<3?p.foundation:Blocks.GRAVEL.defaultBlockState()):pattern<2?p.foundation:pattern<5?Blocks.PACKED_MUD.defaultBlockState():Blocks.COARSE_DIRT.defaultBlockState();
                if(p==Palette.DESERT||p==Palette.BADLANDS)s=pattern<2?p.floor:p.foundation;
                at(x,y,z,publicWay==null?RoadSurface.select(s,style,p):TrailPaving.surface(publicWay[i/4]&15,style,p,seed,x,z));
                for(int j=1;j<=4;j++)at(x,y+j,z,AIR);
            }
        }
        void door(int u,int h,int v){
            BlockState s=face(p.door,0,-1);
            set(u,h,v,s.setValue(BlockStateProperties.DOUBLE_BLOCK_HALF,DoubleBlockHalf.LOWER));
            set(u,h+1,v,s.setValue(BlockStateProperties.DOUBLE_BLOCK_HALF,DoubleBlockHalf.UPPER));
        }
        void lantern(int u,int h,int v){set(u,h,v,Blocks.LANTERN.defaultBlockState());}
        void window(int u,int h,int v){
            set(u,h,v,p==Palette.DESERT?Blocks.STAINED_GLASS.brown().defaultBlockState():p==Palette.CHERRY?Blocks.STAINED_GLASS.lightGray().defaultBlockState():Blocks.GLASS.defaultBlockState());
        }
        void villager(int u,int h,int v){
            BlockPos g=global(u,h,v);
            if(!contains(g)||!level.getBlockState(g).isAir()||!level.getBlockState(g.above()).isAir())return;
            var mob=EntityTypes.VILLAGER.create(level.getLevel(),EntitySpawnReason.STRUCTURE);
            if(mob==null)return;
            // Keep stable placement if a failed generation transaction is retried.
            mob.setUUID(new UUID(hash(u,h,v),hash(g.getX(),g.getY(),g.getZ())));
            mob.snapTo(g.getX()+.5,g.getY(),g.getZ()+.5,facing(0,-1).toYRot(),0);
            mob.finalizeSpawn(level,level.getCurrentDifficultyAt(g),EntitySpawnReason.STRUCTURE,null);
            mob.setPersistenceRequired();level.addFreshEntityWithPassengers(mob);
        }
        void chest(int u,int h,int v) {
            BlockPos q=global(u,h,v);if(!contains(q))return;
            set(u,h,v,face(Blocks.CHEST.defaultBlockState(),0,-1));
            RandomizableContainer.setBlockEntityLootTable(level,RandomSource.create(hash(u,h,v)),q,SUPPLIES);
        }
        void bed(int u,int h,int v){
            BlockState s=face(p.bed,0,1);
            set(u,h,v,s.setValue(BlockStateProperties.BED_PART,BedPart.FOOT));
            set(u,h,v+1,s.setValue(BlockStateProperties.BED_PART,BedPart.HEAD));
        }
        void house(){
            int a=w/2;
            boolean grand=role==HALL, cabin=role==LONGHOUSE||role==BARN, mill=role==MILL;
            boolean upper=grand||mill||p==Palette.ALPINE&&role!=BARN||p==Palette.DARKWOOD&&role==WORKSHOP;
            int wall=grand?8:upper?7:4;
            int eave=wall+1, ridge=eave+(p==Palette.DESERT||p==Palette.BADLANDS?1:a);
            plate(-a,0,a,d-1,Math.min(ridge+1,19));
            // Base, structural frame, filled gables. Variants remain legible as regional families.
            for(int v=0;v<d;v++)for(int u=-a;u<=a;u++)if(u==-a||u==a||v==0||v==d-1){
                boolean corner=(u==-a||u==a)&&(v==0||v==d-1),beam=corner||((u==-a||u==a)&&v%4==0);
                set(u,0,v,p.foundation);
                for(int h=1;h<=wall;h++){
                    BlockState state=beam?p.log:h==1&&(p==Palette.ALPINE||p==Palette.HIGHLAND||p==Palette.ATLANTIC)?p.foundation:h==4&&upper?p.log:p.wall;
                    if(cabin&&p==Palette.TAIGA&&!beam)state=p.log.setValue(BlockStateProperties.AXIS,u==-a||u==a?facing(0,1).getAxis():facing(1,0).getAxis());
                    set(u,h,v,state);
                }
            }
            if(p==Palette.DESERT||p==Palette.BADLANDS){
                box(-a-1,eave,-1,a+1,eave,d,p.roof);
                for(int u=-a-1;u<=a+1;u++)for(int v:new int[]{-1,d})if((u&1)==0)set(u,eave+1,v,p.foundation);
                for(int v=0;v<d;v++)for(int u:new int[]{-a-1,a+1})if((v&1)==0)set(u,eave+1,v,p.foundation);
                // Inner shade pergola above the door.
                box(-2,3,-2,2,3,-1,p.slab);
                for(int u:new int[]{-2,2})box(u,1,-2,u,2,-2,p.fence);
            } else {
                for(int u=-a-1;u<=a+1;u++){
                    int top=eave+Math.max(0,a-Math.abs(u));
                    if(p==Palette.ATLANTIC)top=eave+Math.max(0,(a-Math.abs(u))/2);
                    if(p==Palette.SAVANNA)top=eave+Math.max(0,(a-Math.abs(u)+1)/2);
                    for(int v=-1;v<=d;v++){
                        BlockState s=u==0?p.slab:face(p.stairs,u<0?1:-1,0);
                        if((p==Palette.SAVANNA||p==Palette.ATLANTIC)&&((Math.abs(u)&1)==1))s=p.slab;
                        if(p==Palette.ATLANTIC&&Math.abs(u)<a&&v>0&&v<d-1)s=Blocks.MOSS_BLOCK.defaultBlockState();
                        set(u,top,v,s);
                    }
                    if(Math.abs(u)<=a)for(int v:new int[]{0,d-1})for(int h=wall+1;h<top;h++)set(u,h,v,p.wall);
                }
            }
            door(0,1,0);
            if(grand){door(1,1,0);set(0,3,-1,p.slab);set(1,3,-1,p.slab);}
            for(int u:new int[]{-a+1,a-1}){
                window(u,2,0);window(u,2,d-1);
                set(u,1,-1,p.slab);
                if(upper){window(u,6,0);window(u,6,d-1);}
            }
            for(int v=2;v<d-1;v+=3)for(int u:new int[]{-a,a}){
                window(u,2,v);
                if(upper)window(u,6,v);
                set(u+(u<0?-1:1),1,v,p.slab);
            }
            if(upper){
                for(int v=1;v<d-1;v++)for(int u=-a+1;u<a;u++)if(!(u==a-1&&v==d-2))set(u,4,v,p.floor);
                for(int h=1;h<=6;h++)set(a-1,h,d-2,face(Blocks.LADDER.defaultBlockState(),-1,0));
                if(p==Palette.ALPINE||grand){
                    for(int u=-a;u<=a;u++){set(u,4,-1,p.floor);set(u,4,-2,p.floor);set(u,5,-2,p.fence);}
                    door(0,5,0);
                }
                lantern(-a+2,5,d-3);
            }
            // Chimney set into the back third, not in the approach lane.
            int chimney=a-1,cv=d-3;
            if(p!=Palette.DESERT&&p!=Palette.BADLANDS&&role!=BARN){
                for(int h=wall-1;h<=ridge+2;h++)set(chimney,h,cv,p.foundation);
                set(chimney,ridge+3,cv,p.stoneWall);
                set(-a+1,1,d-2,Blocks.FURNACE.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,facing(0,-1)));
            }
            if(grand){
                for(int u=-a+2;u<=a-2;u+=2){set(u,1,d-3,Blocks.BARREL.defaultBlockState());set(u,2,d-3,p.slab);}
                set(0,1,d-2,Blocks.LECTERN.defaultBlockState());
                set(-a+1,1,d/2,Blocks.BOOKSHELF.defaultBlockState());
                set(a-1,1,d/2,Blocks.BOOKSHELF.defaultBlockState());
                for(int u:new int[]{-2,2}){set(u,1,2,p.foundation);lantern(u,2,2);}
                chest(-a+1,1,d-2);
            } else {
                if(resident){
                    bed(-a+1,1,Math.max(2,d-4));
                    if(role==LONGHOUSE)bed(a-1,1,Math.max(2,d-4));
                }
                set(a-1,1,2,(role==WORKSHOP?Blocks.STONECUTTER:role==MILL?Blocks.COMPOSTER:role==BARN?Blocks.HAY_BLOCK:Blocks.CRAFTING_TABLE).defaultBlockState());
                set(a-1,1,Math.min(d-2,4),Blocks.BARREL.defaultBlockState());
                set(0,1,d-3,p.fence);set(0,2,d-3,p.slab);
                lantern(-a+1,1,2);
                if((hash(x,y,z)&3)==0||role==WORKSHOP)chest(a-1,1,d-2);
            }
            lantern(a-1,1,-1);
            if(mill){
                // Sailcloth on four asymmetric diagonal wooden spars, above the approach.
                set(0,7,-1,p.log);set(0,7,-2,p.log);
                for(int i=1;i<=5;i++)for(int sx:new int[]{-1,1})for(int sy:new int[]{-1,1}){
                    int q=sx*i,h=7+sy*i;
                    set(q,h,-2,p.log);
                    if(i>=2)set(q-sy,h,-2,Blocks.WOOL.white().defaultBlockState());
                }
            }
            if(resident){villager(0,1,2);if(role==LONGHOUSE)villager(1,1,d/2);}
        }
        BlockState bs(Block b){return b.defaultBlockState();}
        BlockState oriented(BlockState s,int dx,int dz){
            return s.hasProperty(BlockStateProperties.HORIZONTAL_FACING)?face(s,dx,dz):s;
        }
        BlockState axis(BlockState s,int dx,int dz){
            return s.hasProperty(BlockStateProperties.AXIS)?s.setValue(BlockStateProperties.AXIS,facing(dx,dz).getAxis()):s;
        }
        BlockState bar(BlockState s,Direction dir){
            var property=switch(dir){
                case NORTH->BlockStateProperties.NORTH; case EAST->BlockStateProperties.EAST;
                case SOUTH->BlockStateProperties.SOUTH; case WEST->BlockStateProperties.WEST;
                default->throw new IllegalArgumentException("horizontal direction");
            };
            return s.hasProperty(property)?s.setValue(property,true):s;
        }
        void pane(int u,int h,int v,boolean side,Block tint){
            BlockState s=bs(tint);
            s=bar(s,side?facing(0,1):facing(1,0));
            s=bar(s,side?facing(0,-1):facing(-1,0));
            set(u,h,v,s);
        }
        BlockState connectedRail(boolean across){
            BlockState s=p.fence;
            return across?bar(bar(s,facing(1,0)),facing(-1,0)):bar(bar(s,facing(0,1)),facing(0,-1));
        }
        void shutter(int u,int h,int v,int dx,int dz){
            set(u,h,v,face(p.shutter,dx,dz).setValue(BlockStateProperties.OPEN,true));
        }
        void shelf(int u,int h,int v){set(u,h,v,p.slab);}
        void tallLamp(int u,int h,int v){
            set(u,h,v,p.fence);lantern(u,h+1,v);
        }
        Block signColor(){
            return switch(role){
                case INN,BAKERY->Blocks.WOOL.red(); case FISHERY,MERCHANT->Blocks.WOOL.blue();
                case APOTHECARY->Blocks.WOOL.green(); case WEAVER->Blocks.WOOL.purple();
                default->Blocks.WOOL.yellow();
            };
        }
        int roofRise(UrbanProfile p,int u,int v,int a){
            int span=Math.max(1,a);
            int side=Math.max(0,span-Math.abs(u));
            int end=Math.max(0,Math.min(v,d-1-v));
            int gable2=end*span/Math.max(1,(d-1)/2);
            return switch(p.roof()){
                case FRONT_GABLE->side;
                case SIDE_GABLE->gable2;
                case HIP->Math.min(side,end);
                case CROSS->Math.max(side,gable2);
                case SALTBOX->Math.max(0,(span-Math.abs(u+1))*3/4);
                case SHED->Math.clamp((u+a+1)*3/Math.max(1,2*a+2),0,3);
                case PARAPET->0;
                case TURF->side/2;
            };
        }
        void urbanRoof(UrbanProfile p,int a,int eave){
            if(p.roof()==UrbanProfile.Roof.PARAPET){
                box(-a,eave,0,a,eave,d-1,p.cap());
                for(int v=0;v<d;v++)for(int u=-a;u<=a;u++)if(Math.abs(u)==a||v==0||v==d-1){
                    set(u,eave+1,v,(Math.abs(u)==a&&(v&1)==0||v==0&&u%2==0)?p.base():p.slab());
                }
                // Visible roof deck, shaded pergola and stairs; still no water or entity placement.
                for(int u:new int[]{-a+1,a-1})for(int v:new int[]{d-4,d-2})box(u,eave+1,v,u,eave+3,v,SettlementPiece.this.p.fence);
                box(-a+1,eave+4,d-4,a-1,eave+4,d-2,p.slab());
                return;
            }
            for(int v=-1;v<=d;v++)for(int u=-a-1;u<=a+1;u++){
                int level=roofRise(p,u,v,a);
                boolean rim=v==-1||v==d||Math.abs(u)==a+1;
                BlockState s=p.slab();
                int best=level,dx=0,dz=0;
                for(int[] off:ROOF_DIRECTIONS){
                    int q=roofRise(p,u+off[0],v+off[1],a);
                    if(q>best){best=q;dx=off[0];dz=off[1];}
                }
                if(best>level)s=face(p.stair(),dx,dz);
                if(p.roof()==UrbanProfile.Roof.TURF&&!rim&&v>0&&v<d-1&&Math.abs(u)<a){
                    s=(hash(u,level,v)&7)==0?bs(Blocks.MOSS_CARPET):bs(Blocks.MOSS_BLOCK);
                    if(s.is(Blocks.MOSS_CARPET))set(u,eave+level-1,v,p.cap());
                }
                set(u,eave+level,v,s);
                // Close gables and shed ends instead of leaving open wedges under roof.
                if(Math.abs(u)<=a&&v>=0&&v<d&&(Math.abs(u)==a||v==0||v==d-1)){
                    for(int h=eave;h<eave+level;h++)set(u,h,v,p.upper());
                    if((p.roof()==UrbanProfile.Roof.FRONT_GABLE||p.roof()==UrbanProfile.Roof.CROSS)&&v==0&&u==0&&level>=3)
                        pane(u,eave+1,v,false,Blocks.GLASS_PANE);
                }
            }
            // Unique roof features read from the street, even without a block texture pack.
            if(role==INN||role==WEAVER||role==GUILDHALL){
                int side=(hash(role,w,d)&1)==0?-1:1;
                int u=side*Math.max(1,a-2),v=Math.max(2,d/3);
                int top=eave+roofRise(p,u,v,a);
                for(int t=-1;t<=1;t++)set(u,top+1,v+t,p.upper());
                pane(u,top+1,v,true,Blocks.GLASS_PANE);
                for(int t=-1;t<=1;t++)set(u,top+2,v+t,p.slab());
            }
            if(role==CHAPEL){
                int cv=Math.min(d-3,3),h=eave+Math.max(2,a-1);
                // A compact riding bell gable distinguishes the chapel from civic and domestic roofs.
                box(-1,h,cv-1,1,h+1,cv+1,p.base());
                for(int ou:new int[]{-1,1})for(int ov:new int[]{cv-1,cv+1})box(ou,h+2,ov,ou,h+3,ov,p.base());
                set(0,h+2,cv,bs(Blocks.BELL));
                box(-1,h+4,cv-1,1,h+4,cv+1,p.slab());
                box(0,h+5,cv,0,h+6,cv,p.base());
                set(0,h+7,cv,SettlementPiece.this.p.stoneWall);
            } else if(role==GUILDHALL){
                int cv=d/2,h=eave+roofRise(p,0,cv,a);
                box(-1,h,cv-1,1,h+2,cv+1,p.base());
                pane(0,h+1,cv-1,false,Blocks.STAINED_GLASS_PANE.yellow());
                box(-1,h+3,cv-1,1,h+3,cv+1,p.slab());
                set(0,h+3,cv,p.cap()); // Full center supports the finial above the surrounding slabs.
                set(0,h+4,cv,p.base());
            }
        }
        void tradeSign(int u,int h,int v){
            if(role==TOWNHOUSE||role==EDGE_COTTAGE)return;
            BlockPos g=global(u,h,v);if(!contains(g))return;
            Block sign=p==Palette.VALLEY||p==Palette.COAST?Blocks.BIRCH_WALL_SIGN:Blocks.SPRUCE_WALL_SIGN;
            set(u,h,v,face(bs(sign),0,-1));
            if(level.getBlockEntity(g) instanceof SignBlockEntity be){
                String label=role==CARPENTER?"carpenter":BuildingUse.label(role);
                String title=label.substring(0,1).toUpperCase(Locale.ROOT)+label.substring(1);
                var text=SignText.EMPTY.asMutable().setLine(1,Component.literal(title)).asImmutable();
                // Protochunk block entities have no attached Level: setText()
                // assumes one and emits an update. Apply the vanilla component directly.
                be.applyComponents(DataComponentMap.EMPTY,DataComponentPatch.builder()
                    .set(DataComponents.SIGN_TEXT_FRONT,text).build());
                be.setChanged();
            }
        }
        void urbanFront(UrbanProfile q,int a){
            int sign=Math.max(1,a-1);
            // Old village furniture still has its original floor; these pieces are separate role IDs.
            if(role==WAREHOUSE||role==STABLE){
                // Wide working entrance, without a fence trapping pathfinding at the frontal axis.
                box(-1,1,0,1,2,0,AIR);
                set(-1,3,0,face(q.stair(),1,0));set(1,3,0,face(q.stair(),-1,0));
                set(0,3,0,axis(q.trim(),1,0));
            } else door(0,1,0);

            int s=Math.max(2,a-1);
            Block tint=q.facade()==UrbanProfile.Facade.LANCET?Blocks.STAINED_GLASS_PANE.blue():
                role==APOTHECARY?Blocks.STAINED_GLASS_PANE.lime():Blocks.GLASS_PANE;
            for(int u:new int[]{-s,s}){
                if(q.facade()==UrbanProfile.Facade.OPEN_BAY&&(role==SMITHY||role==CARPENTER||role==FISHERY)){
                    // Open work counter: readable silhouette and clear view of the fixtures.
                    set(u,1,0,q.base());set(u,2,0,AIR);set(u,3,0,q.trim());
                    set(u,1,-1,q.slab());
                } else {
                    pane(u,2,0,false,tint);
                    boolean tall=q.facade()==UrbanProfile.Facade.TRADE||q.facade()==UrbanProfile.Facade.CIVIC||q.facade()==UrbanProfile.Facade.LANCET;
                    if(tall)pane(u,3,0,false,tint);
                    set(u,1,-1,q.slab());
                    if(q.shutter()&&!tall)shutter(u+(u>0?1:-1),2,-1,0,-1);
                }
            }
            if(q.facade()==UrbanProfile.Facade.LANCET){
                pane(0,4,0,false,Blocks.STAINED_GLASS_PANE.blue());
                pane(0,5,0,false,Blocks.STAINED_GLASS_PANE.yellow());
            } else if(q.facade()==UrbanProfile.Facade.TRADE||role==INN){
                int width=role==INN?Math.min(a,2):Math.min(a,3);
                for(int u=-width;u<=width;u++){
                    set(u,4,-1,u%2==0?bs(Blocks.WOOL.white()):bs(signColor()));
                    if(q.stories()==1||role==INN)set(u,3,-2,u%2==0?bs(Blocks.WOOL.white()):bs(signColor()));
                }
                for(int u:new int[]{-width,width}){
                    if(role==INN)set(u,2,-2,SettlementPiece.this.p.fence);
                    if(role==MERCHANT){
                        // Narrow quay-facing shopfront under a sheltered timber arcade.
                        box(u,1,-1,u,3,-1,q.trim());
                        set(u,1,-2,q.slab());
                        set(u<0?u+1:u-1,3,-1,face(q.stair(),u<0?1:-1,0));
                    }
                }
                // Category-specific colored trade plaque, not a random dye palette for the shell.
                set(a,3,-1,bs(signColor()));
                lantern(a,4,-1);
            } else if(q.facade()==UrbanProfile.Facade.OPEN_BAY){
                for(int u=-a;u<=a;u++)set(u,3,-1,q.slab());
                for(int u:new int[]{-a,a})set(u,2,-1,SettlementPiece.this.p.fence);
                if(role==FISHERY){set(a,1,-1,bs(Blocks.BARREL));set(-a,1,-1,bs(Blocks.BARREL));}
                if(role==CARPENTER){set(a,1,-1,axis(q.trim(),1,0));set(a,2,-1,axis(q.trim(),1,0));}
            } else if(q.facade()==UrbanProfile.Facade.CIVIC){
                for(int u=-a+1;u<=a-1;u++)set(u,4,-1,q.slab());
                for(int u:new int[]{-a+2,a-2})box(u,1,-1,u,3,-1,q.base());
                tallLamp(-a,1,-1);tallLamp(a,1,-1);
            }
            if(q.balcony()){
                for(int u=-a;u<=a;u++){
                    set(u,4,-1,SettlementPiece.this.p.floor);
                    set(u,4,-2,SettlementPiece.this.p.floor);
                    set(u,5,-2,connectedRail(true));
                }
                door(0,5,0);
            } else if(q.facade()==UrbanProfile.Facade.JETTY&&q.stories()>=2){
                for(int u=-a;u<=a;u++){
                    set(u,4,-1,axis(q.trim(),1,0));
                    for(int h=5;h<=7;h++)set(u,h,-1,Math.abs(u)==a?q.trim():q.upper());
                }
                for(int u:new int[]{-s,0,s}){
                    pane(u,6,-1,false,Blocks.GLASS_PANE);
                    set(u,5,-2,q.slab());
                }
                for(int u:new int[]{-a,a})set(u,3,-1,face(q.stair(),0,1));
            }
            if(!(q.facade()==UrbanProfile.Facade.CIVIC&&role==GUILDHALL))
                lantern(sign,Math.min(q.wall(),3),-1);
            tradeSign(q.facade()==UrbanProfile.Facade.OPEN_BAY?-a:0,
                q.facade()==UrbanProfile.Facade.OPEN_BAY?2:3,-1);
        }
        void urbanFloors(UrbanProfile p,int a){
            for(int story=1;story<p.stories();story++){
                int floor=story*4;
                int stairU=(story&1)==1?a-1:-a+1;
                for(int v=1;v<d-1;v++)for(int u=-a+1;u<a;u++){
                    if(u==stairU&&v>=3&&v<=5)continue;
                    set(u,floor,v,SettlementPiece.this.p.floor);
                }
                for(int v=2;v<=5;v++){
                    int stairY=floor-3+(v-2);
                    // Walking stair: the preceding landing and following step remain clear.
                    set(stairU,stairY,v,face(SettlementPiece.this.p.stairs,0,1));
                    for(int h=stairY+1;h<=stairY+2;h++)set(stairU,h,v,AIR);
                }
                lantern(stairU==a-1?-a+1:a-1,floor+1,2);
            }
        }
        void tradeLoot(int u,int h,int v,String kind){
            BlockPos g=global(u,h,v);if(!contains(g))return;
            set(u,h,v,face(bs(Blocks.CHEST),0,-1));
            var key=ResourceKey.create(Registries.LOOT_TABLE,TerraSettlements.id("chests/"+kind));
            RandomizableContainer.setBlockEntityLootTable(level,RandomSource.create(hash(u,h,v)),g,key);
        }
        void workBench(int u,int h,int v,Block block){set(u,h,v,oriented(bs(block),0,-1));}
        void urbanInterior(UrbanProfile q,int a){
            BlockState wood=SettlementPiece.this.p.floor;
            int left=-a+1,right=a-1,back=d-2;
            boolean home=BuildingUse.residential(role)&&resident;
            if(home){
                int bedY=q.stories()>1?5:1;
                int bedV=d-3;
                // Keep both bed blocks on the same accessible residential floor.
                bed(left,bedY,bedV);
                if(role==INN){bed(right,5,bedV);}
                set(left,bedY,bedV-1,bs(Blocks.BARREL));
            }
            switch(role){
                case TOWNHOUSE,EDGE_COTTAGE->{
                    workBench(right,1,back,Blocks.CRAFTING_TABLE);
                    workBench(right,1,back-1,Blocks.FURNACE);
                    set(right,1,2,bs(Blocks.BARREL));
                    set(0,1,back-1,SettlementPiece.this.p.fence);shelf(0,2,back-1);
                    tradeLoot(right,2,back,"house_supplies");
                }
                case MERCHANT->{
                    workBench(left,1,3,Blocks.CARTOGRAPHY_TABLE);
                    workBench(left,1,4,Blocks.LECTERN);
                    for(int v=Math.max(2,back-2);v<=back;v++)set(right,1,v,bs(Blocks.BARREL));
                    shelf(right,2,back-1);
                    tradeLoot(right,1,back,"supply_crates");
                }
                case INN->{
                    workBench(right,1,back,Blocks.SMOKER);
                    for(int v=3;v<=back-2;v+=3){
                        set(left,1,v,face(SettlementPiece.this.p.stairs,1,0));set(left+1,1,v,SettlementPiece.this.p.fence);shelf(left+1,2,v);
                    }
                    set(right,1,back-1,bs(Blocks.BARREL));
                    tradeLoot(right,2,back,"baker_goods");
                }
                case SMITHY->{
                    workBench(right,1,back,Blocks.BLAST_FURNACE);
                    workBench(right,1,back-1,Blocks.SMITHING_TABLE);
                    workBench(right,1,back-2,Blocks.GRINDSTONE);
                    set(right,1,2,oriented(bs(Blocks.ANVIL),1,0));
                    set(right,2,back,bs(Blocks.IRON_BARS));set(right,1,3,bs(Blocks.CAULDRON));
                    tradeLoot(0,1,back,"smith_stock");
                }
                case BAKERY->{
                    workBench(right,1,back,Blocks.SMOKER);
                    workBench(right,1,back-1,Blocks.FURNACE);
                    set(right,1,2,bs(Blocks.COMPOSTER));
                    set(right,1,3,bs(Blocks.BARREL));set(right,2,3,bs(Blocks.FLOWER_POT));
                    tradeLoot(0,1,back,"baker_goods");
                }
                case CARPENTER->{
                    workBench(right,1,back,Blocks.FLETCHING_TABLE);
                    workBench(right,1,back-1,Blocks.CRAFTING_TABLE);
                    for(int v=2;v<=4;v++)set(right,1,v,axis(q.trim(),0,1));
                    if(d>=9)set(right,2,3,axis(q.trim(),0,1));
                    tradeLoot(0,1,back,"woodworker_stock");
                }
                case POTTERY->{
                    workBench(right,1,back,Blocks.FURNACE);
                    workBench(right,1,back-1,Blocks.STONECUTTER);
                    set(right,1,2,bs(Blocks.CLAY));set(right,1,3,bs(Blocks.CAULDRON));
                    shelf(right,1,4);set(right,2,4,bs(Blocks.FLOWER_POT));
                    tradeLoot(0,1,back,"potter_stock");
                }
                case FISHERY->{
                    workBench(right,1,back,Blocks.SMOKER);
                    for(int v=2;v<=Math.max(3,back-2);v++)set(right,1,v,bs(Blocks.BARREL));
                    shelf(right,2,3);
                    tradeLoot(0,1,back,"fishery_stock");
                }
                case WAREHOUSE->{
                    for(int u:new int[]{left,right})for(int v=2;v<back;v+=2){
                        set(u,1,v,bs(Blocks.BARREL));set(u,2,v,wood);shelf(u,3,v);
                    }
                    tradeLoot(left,1,back,"supply_crates");
                    tradeLoot(right,1,back,"supply_crates");
                    // Interior hoist beam, under the loft gable.
                    box(left,4,back,right,4,back,axis(q.trim(),1,0));lantern(0,3,back);
                }
                case STABLE->{
                    for(int v=3;v<=back;v+=3){
                        set(left,1,v,bs(Blocks.HAY_BLOCK));set(right,1,v,bs(Blocks.CAULDRON));
                        set(left+1,1,v,connectedRail(false));set(right-1,1,v,connectedRail(false));
                    }
                    workBench(right,1,back,Blocks.COMPOSTER);
                    tradeLoot(left,1,back,"baker_goods");
                }
                case CHAPEL->{
                    for(int v=2;v<=back-3;v+=2)for(int side:new int[]{-1,1}){
                        for(int u=2;u<=a-1;u++)set(side*u,1,v,face(SettlementPiece.this.p.stairs,0,1));
                    }
                    set(0,1,back,q.base());
                    workBench(0,2,back,Blocks.BREWING_STAND);
                    set(left,1,back,bs(Blocks.LECTERN));
                    tallLamp(left,1,2);tallLamp(right,1,2);
                }
                case GUILDHALL->{
                    workBench(left,1,back,Blocks.LECTERN);workBench(right,1,back,Blocks.CARTOGRAPHY_TABLE);
                    for(int v=3;v<back-1;v+=2){set(left,1,v,bs(Blocks.BOOKSHELF));set(right,1,v,bs(Blocks.BOOKSHELF));}
                    set(0,1,back,q.base());set(0,2,back,bs(Blocks.BELL));
                    tradeLoot(right,5,back,"supply_crates");
                }
                case BATHHOUSE->{
                    // Two lined baths and a continuous dry aisle. At minimum width,
                    // the solid exterior wall itself provides the outer basin wall.
                    int outer=a<4?a:a-1;
                    for(int side:new int[]{-1,1})for(int v=3;v<=back-1;v++){
                        set(side,1,v,q.base());set(side*outer,1,v,q.base());
                        for(int uu=2;uu<outer;uu++)set(side*uu,1,v,(v==3||v==back-1)?q.base():bs(Blocks.WATER));
                    }
                    set(left,1,back,bs(Blocks.CAULDRON));workBench(right,1,back,Blocks.FURNACE);
                }
                case WEAVER->{
                    workBench(right,1,back,Blocks.LOOM);
                    set(right,1,2,bs(Blocks.WOOL.blue()));set(right,2,2,bs(Blocks.WOOL.red()));
                    set(right,1,3,bs(Blocks.WOOL.white()));set(right,1,4,bs(Blocks.BARREL));shelf(right,2,4);
                    tradeLoot(0,1,back,"weaver_stock");
                }
                case APOTHECARY->{
                    workBench(right,1,back,Blocks.BREWING_STAND);
                    set(right,1,back-1,bs(Blocks.CAULDRON));set(right,1,2,bs(Blocks.BOOKSHELF));
                    for(int v=3;v<=Math.min(back-2,5);v++){set(right,1,v,wood);set(right,2,v,bs(Blocks.FLOWER_POT));}
                    tradeLoot(0,1,back,"apothecary_stock");
                }
                case GRANARY->{
                    for(int u:new int[]{left,right})for(int v=2;v<back;v+=2){
                        set(u,1,v,bs(Blocks.HAY_BLOCK));set(u,2,v,bs(Blocks.BARREL));shelf(u,3,v);
                    }
                    workBench(right,1,back,Blocks.COMPOSTER);tradeLoot(left,1,back,"baker_goods");
                }
                default->{}
            }
            lantern(left,1,2);
            if(!detail&&q.hearth()&&q.roof()!=UrbanProfile.Roof.PARAPET){
                int v=back-1,u=a-1;
                int lo=q.wall()-2,hi=q.wall()+2+roofRise(q,u,v,a);
                BlockState stone=role==BAKERY||role==POTTERY?bs(Blocks.BRICKS):q.base();
                box(u,lo,v,u,hi,v,stone);set(u,hi+1,v,SettlementPiece.this.p.stoneWall);
            }
            if(home){villager(0,1,2);if(role==INN)villager(1,1,2);}
        }
        void urban(){
            UrbanProfile q=UrbanProfile.choose(role,p,hash(role,w,d));
            int a=w/2,wall=q.wall(),eave=wall+1;
            plate(-a,0,a,d-1,Math.min(wall+8,20));
            // Body silhouettes differ in roof and floor count, while the
            // structural grammar carries through the surrounding street.
            for(int v=0;v<d;v++)for(int u=-a;u<=a;u++){
                boolean side=Math.abs(u)==a,front=v==0,back=v==d-1;
                if(!side&&!front&&!back)continue;
                set(u,0,v,q.base());
                boolean corner=side&&(front||back);
                boolean timber=q.facade()==UrbanProfile.Facade.TIMBER||q.facade()==UrbanProfile.Facade.JETTY||
                    q.facade()==UrbanProfile.Facade.TRADE||q.facade()==UrbanProfile.Facade.OPEN_BAY||p==Palette.ALPINE;
                for(int h=1;h<=wall;h++){
                    BlockState s=q.upper();
                    if(h==1||h<4&&(role==SMITHY||role==BATHHOUSE||q.facade()==UrbanProfile.Facade.LANCET||p==Palette.ALPINE))s=q.base();
                    if(corner)s=timber?q.trim():q.base();
                    if(h%4==0&&timber)s=axis(q.trim(),side?0:1,side?1:0);
                    if(side&&v%4==0&&timber)s=q.trim();
                    if(front&&p==Palette.TAIGA&&timber&&!corner&&h!=1&&q.upper().is(Blocks.STRIPPED_SPRUCE_LOG))s=axis(q.upper(),1,0);
                    set(u,h,v,s);
                }
            }
            for(int h=2;h<=wall-1;h+=4){
                for(int u:new int[]{-a+1,a-1})pane(u,h,d-1,false,Blocks.GLASS_PANE);
                for(int v=2;v<d-1;v+=3)for(int u:new int[]{-a,a}){
                    Block tint=role==CHAPEL?((v&1)==0?Blocks.STAINED_GLASS_PANE.blue():Blocks.STAINED_GLASS_PANE.yellow()):Blocks.GLASS_PANE;
                    pane(u,h,v,true,tint);
                    if(role==CHAPEL&&h+1<wall)pane(u,h+1,v,true,tint);
                    if(role!=WAREHOUSE&&role!=STABLE)set(u+(u>0?1:-1),h-1,v,q.slab());
                }
                if(h>2)for(int u:new int[]{-a+1,a-1})pane(u,h,0,false,Blocks.GLASS_PANE);
            }
            if(role==CHAPEL||role==GUILDHALL){
                for(int u:new int[]{-a-1,a+1})for(int v:new int[]{3,d-3}){
                    box(u,0,v,u,2,v,q.base());
                    set(u,3,v,face(q.stair(),u<0?1:-1,0));
                }
            }
            urbanRoof(q,a,eave);
            urbanFront(q,a);
            urbanFloors(q,a);
            urbanInterior(q,a);
        }

        /** Large-format regional architecture. Front and side exterior details
         * are independently deterministic and contained by the Detail envelope. */
        BlockState masonry(UrbanProfile q,int u,int h,int v){
            if(q.base().is(Blocks.STONE_BRICKS)||q.base().is(Blocks.COBBLESTONE)||q.base().is(Blocks.ANDESITE)||q.base().is(Blocks.MOSSY_COBBLESTONE)){
                int k=(int)(hash(u,h,v)&15);
                return k==0?bs(Blocks.MOSSY_STONE_BRICKS):k<4?bs(Blocks.COBBLESTONE):k<9?bs(Blocks.STONE_BRICKS):q.base();
            }
            return q.base();
        }
        boolean framed(UrbanProfile q){
            return p!=Palette.DESERT&&p!=Palette.BADLANDS&&role!=SMITHY&&role!=CHAPEL&&role!=BATHHOUSE;
        }
        BlockState insetStair(BlockState s,int dx,int dz){
            return face(s,dx,dz).setValue(BlockStateProperties.HALF,net.minecraft.world.level.block.state.properties.Half.TOP);
        }
        void groundPillar(int u,int v,int h,BlockState state){
            BlockPos g=global(u,0,v);
            footing(g.getX(),g.getY(),g.getZ(),12,p.foundation);
            for(int y=0;y<=h;y++)set(u,y,v,state);
        }
        void richWindow(UrbanProfile q,int u,int v,int h,boolean side,int outward,boolean ornate){
            // Twin panes set in a deep timber/masonry casing; the exterior sill
            // and lintel project one block, glazing stays on the actual wall plane.
            for(int j=0;j<=1;j++){
                int a=u+(side?0:j),b=v+(side?j:0);
                Block glass=role==CHAPEL?((hash(a,h,b)&1)==0?Blocks.STAINED_GLASS_PANE.yellow():Blocks.STAINED_GLASS_PANE.blue()):Blocks.GLASS_PANE;
                for(int yy=h;yy<=h+1;yy++)pane(a,yy,b,side,glass);
                set(a+(side?outward:0),h-1,b+(side?0:outward),p.slab);
                if(ornate)set(a+(side?outward:0),h+2,b+(side?0:outward),insetStair(p.stairs,side?-outward:0,side?0:-outward));
            }
            for(int j:new int[]{-1,2})for(int yy=h;yy<=h+1;yy++){
                int a=u+(side?0:j),b=v+(side?j:0);
                if(framed(q))set(a,yy,b,q.trim());
                if(ornate&&q.shutter())shutter(a+(side?outward:0),yy,b+(side?0:outward),side?outward:0,side?0:outward);
            }
        }
        void richBody(UrbanProfile q,int a){
            int wall=q.wall();boolean wood=framed(q);
            for(int v=0;v<d;v++)for(int u=-a;u<=a;u++){
                boolean side=Math.abs(u)==a,front=v==0,back=v==d-1;
                if(!side&&!front&&!back)continue;
                boolean pier=side?(v%4==0||back):u==-a||u==a||Math.floorMod(u+a,4)==0;
                for(int h=0;h<=wall;h++){
                    BlockState state=h<=1||!wood&&h<=3?masonry(q,u,h,v):q.upper();
                    if(h>1&&state.is(Blocks.CALCITE)&&(hash(u,h,v)&31)==0)state=bs(Blocks.DYED_TERRACOTTA.white());
                    if(h>2&&state.is(Blocks.TUFF_BRICKS)&&(hash(u,h,v)&15)==0)state=bs(Blocks.POLISHED_ANDESITE);
                    if(wood&&(h%4==0&&h>0||pier&&h>1))state=h%4==0?axis(q.trim(),side?0:1,side?1:0):q.trim();
                    if(!wood&&pier&&h>0)state=q.base();
                    set(u,h,v,state);
                }
                // Visible plinth and belt cornice. All side projections are in
                // the one-block masonry/trim apron, never beyond the piece.
                if(side){
                    int out=u<0?-1:1;
                    set(u+out,0,v,q.slab());
                    if(wood||role==GUILDHALL)set(u+out,4,v,p.slab);
                    if(pier&&wood)set(u+out,3,v,insetStair(p.stairs,-out,0));
                }else if(front||back){
                    int out=front?-1:1;
                    if(Math.abs(u)>1||back)set(u,0,v+out,q.slab());
                    if(q.stories()>1)set(u,4,v+out,p.slab);
                }
            }
            for(int h=2;h+1<wall;h+=4){
                for(int v=2;v+2<d-1;v+=4)for(int side:new int[]{-1,1}){
                    if(role==CHAPEL){
                        if(h==2){
                            int u=side*a;
                            for(int y=2;y<=5;y++)pane(u,y,v,true,y==5?Blocks.STAINED_GLASS_PANE.yellow():Blocks.STAINED_GLASS_PANE.blue());
                            set(u+side,1,v,q.slab());set(u+side,6,v,insetStair(q.stair(),-side,0));
                            for(int j:new int[]{-1,1})for(int y=2;y<=5;y++)set(u,y,v+j,q.base());
                        }
                    }else richWindow(q,side*a,v,h,true,side,(v%8)==2&&role!=WAREHOUSE);
                }
                for(int u=-a+2;u+2<a;u+=4)richWindow(q,u,d-1,h,false,1,false);
                if(h>2)richFrontWindows(q,a,h);
            }
        }
        void richFrontWindows(UrbanProfile q,int a,int h){
            if(a>=5){
                richWindow(q,-a+2,0,h,false,-1,true);
                richWindow(q,a-3,0,h,false,-1,true);
            }else{
                for(int u:new int[]{-a+1,a-1}){
                    pane(u,h,0,false,Blocks.GLASS_PANE);pane(u,h+1,0,false,Blocks.GLASS_PANE);
                    set(u,h-1,-1,p.slab);
                }
            }
            if(h>2&&a>=7){
                pane(0,h,0,false,Blocks.GLASS_PANE);pane(0,h+1,0,false,Blocks.GLASS_PANE);
                set(0,h-1,-1,p.slab);
            }
        }
        void richFacade(UrbanProfile q,int a){
            boolean dry=q.roof()==UrbanProfile.Roof.PARAPET;
            if(role==WAREHOUSE||role==STABLE){
                box(-1,1,0,1,3,0,AIR);
                for(int u:new int[]{-2,2})box(u,1,0,u,3,0,q.trim());
                for(int u=-2;u<=2;u++)set(u,4,0,axis(q.trim(),1,0));
                for(int u:new int[]{-1,1})set(u,3,0,insetStair(p.stairs,u<0?1:-1,0));
            }else door(0,1,0);
            richFrontWindows(q,a,2);
            if(q.facade()==UrbanProfile.Facade.OPEN_BAY&&role!=WAREHOUSE&&role!=STABLE){
                int s=a-2;
                for(int z:new int[]{-s,s}){
                    set(z,1,0,q.base());set(z,2,0,AIR);set(z,3,0,q.trim());set(z,1,-1,p.slab);
                }
            }
            if(role==CHAPEL){
                for(int h=4;h<=6;h++)pane(0,h,0,false,h==6?Blocks.STAINED_GLASS_PANE.yellow():Blocks.STAINED_GLASS_PANE.blue());
            }
            boolean trade=q.facade()==UrbanProfile.Facade.TRADE||role==INN;
            boolean workshop=q.facade()==UrbanProfile.Facade.OPEN_BAY;
            boolean porch=role==EDGE_COTTAGE||role==GUILDHALL||role==CHAPEL||workshop||trade;
            if(porch||q.balcony()){
                int b= Math.min(a-1,role==GUILDHALL?5:a-1);
                int depth=(trade||q.balcony()||role==GUILDHALL)?3:2;
                // Stout pillars flank an unobstructed door apron; lower roofs
                // are tall enough to retain two-block walking headroom.
                for(int u:new int[]{-b,b}){
                    groundPillar(u,-depth,3,role==GUILDHALL||role==CHAPEL?q.base():q.trim());
                    set(u,3,1-depth,insetStair(p.stairs,0,1));
                }
                for(int u=-b;u<=b;u++)for(int v=-depth;v<=-1;v++){
                    BlockState top=trade?bs((u&1)==0?Blocks.WOOL.white():signColor()):p.floor;
                    if(q.balcony())top=p.floor;
                    if(!q.balcony()&&!trade&&!dry&&v==-depth)top=face(q.stair(),0,1);
                    set(u,4,v,top);
                }
                for(int u:new int[]{-b,b}){
                    set(u,4,-depth,q.trim());
                    lantern(u,3,-depth+1);
                }
                if(q.balcony()){
                    for(int u=-b;u<=b;u++)set(u,5,-depth,connectedRail(true));
                    for(int u:new int[]{-b,b})for(int v=-depth+1;v<=-1;v++)set(u,5,v,connectedRail(false));
                    door(0,5,0);
                }else if(!trade&&!dry&&role==EDGE_COTTAGE){
                    // A distinct entrance gable with an attic-width silhouette.
                    for(int u=-b;u<=b;u++){
                        int rise=Math.max(0,2-Math.abs(u));
                        for(int v=-depth;v<=-1;v++)set(u,5+rise,v,u==0?q.cap():face(q.stair(),u<0?1:-1,0));
                        if(rise>0)for(int h=5;h<5+rise;h++)set(u,h,-depth,q.upper());
                    }
                }
            }
            if(q.facade()==UrbanProfile.Facade.JETTY&&q.stories()>=2&&!q.balcony()){
                // One full projecting floor, framed by corbels; wall opening
                // at the inner plane gives the bay a usable two-block alcove.
                int b=a-1;
                for(int u=-b;u<=b;u++){
                    set(u,4,-1,p.floor);set(u,4,-2,p.floor);
                    set(u,3,-1,insetStair(p.stairs,0,1));
                    for(int h=5;h<=7;h++){
                        set(u,h,-2,Math.abs(u)==b?q.trim():q.upper());
                        set(u,h,-1,AIR);
                    }
                    set(u,8,-2,p.slab);
                }
                for(int u:new int[]{-b,b})box(u,5,-1,u,7,-1,q.trim());
                box(-b+1,5,0,b-1,7,0,AIR);
                for(int u:new int[]{-b+1,0,b-1})for(int h=6;h<=7;h++)pane(u,h,-2,false,Blocks.GLASS_PANE);
            }
            // Practical details at the edges of the entry, not on the road.
            if(trade||workshop){
                int s=a-1;set(s,1,-1,bs(Blocks.BARREL));set(-s,1,-1,bs(Blocks.BARREL));
                if(role==CARPENTER){set(s,2,-1,axis(q.trim(),1,0));set(-s,2,-1,axis(q.trim(),0,1));}
                if(role==BAKERY||role==APOTHECARY)set(-s,2,-1,bs(Blocks.FLOWER_POT));
            }
            if(role==EDGE_COTTAGE||role==TOWNHOUSE){
                // Local garden details to soften the stone frontage.
                for(int u:new int[]{-a+1,a-1}){
                    set(u,0,-1,q.base());
                    set(u,1,-1,bs(p==Palette.SNOW||p==Palette.TAIGA?Blocks.POTTED_SPRUCE_SAPLING:Blocks.POTTED_POPPY));
                }
            }
            lantern(a-1,3,-1);lantern(-a+1,3,-1);
            tradeSign(workshop?-a:0,workshop?2:3,-1);
        }
        void richWing(UrbanProfile q,int a){
            if(role==BATHHOUSE||role==CHAPEL||q.roof()==UrbanProfile.Roof.PARAPET)return;
            int side=(hash(w,d,role)&1)==0?-1:1;
            int mid=Math.max(3,Math.min(d-4,d/2+(int)(hash(a,role,d)&1)));
            int start=mid-2,end=mid+2;
            boolean oriel=q.stories()>1&&(role==TOWNHOUSE||role==MERCHANT||role==INN||role==GUILDHALL||role==WEAVER);
            int base=oriel?4:0,top=base+4;
            int edge=side*(a+2),inner=side*(a+1),wall=side*a;
            // Each wing is physically connected to the room, not a cosmetic
            // roof floating outside its facade. A one-block side corridor
            // reaches a two-block-wide bay.
            for(int v=start;v<=end;v++){
                if(!oriel){groundPillar(edge,v,0,q.base());groundPillar(inner,v,0,p.floor);}
                else {set(edge,base,v,p.floor);set(inner,base,v,p.floor);set(inner,base-1,v,insetStair(p.stairs,-side,0));}
                for(int h=base+1;h<top;h++){
                    set(edge,h,v,v==start||v==end?q.trim():q.upper());
                    if(v==start||v==end)set(inner,h,v,q.trim());else set(inner,h,v,AIR);
                    if(v>start&&v<end)set(wall,h,v,AIR);
                }
                // The outside face is a full windowed gable, with low attached
                // workshop roof or steep oriel cap.
                int rise=Math.max(0,2-Math.abs(v-mid));
                for(int u:new int[]{inner,edge}){
                    int roof=top+rise;
                    set(u,roof,v,v==mid?q.cap():face(q.stair(),0,v<mid?1:-1));
                    if(u==edge)for(int h=top;h<roof;h++)set(u,h,v,q.upper());
                }
            }
            for(int h=base+2;h<top;h++)for(int v:new int[]{mid-1,mid+1})pane(edge,h,v,true,Blocks.GLASS_PANE);
            if(oriel)for(int v:new int[]{start,end})set(edge,base-1,v,insetStair(p.stairs,-side,0));
            else{
                // Workbench in the annex leaves a walkable central bay.
                set(inner,1,start+1,bs(Blocks.BARREL));
                if(role==EDGE_COTTAGE)workBench(inner,1,end-1,Blocks.CRAFTING_TABLE);
            }
        }
        void richRoof(UrbanProfile q,int a,int eave){
            if(q.roof()==UrbanProfile.Roof.PARAPET){urbanRoof(q,a,eave);return;}
            if(q.roof()==UrbanProfile.Roof.TURF){urbanRoof(q,a,eave);return;}
            boolean snow=p==Palette.SNOW;
            // Ridge is always continuous: the solid cap at flat crests is
            // anchored to a bounded shell; exposed ends use darker verge timbers.
            for(int v=-2;v<=d+1;v++)for(int u=-a-2;u<=a+2;u++){
                int vc=Math.clamp(v,-1,d);
                int uc=Math.clamp(u,-a-1,a+1);
                int rise=roofRise(q,uc,vc,a),best=rise,dx=0,dz=0;
                for(int[] off:ROOF_DIRECTIONS){
                    int b=roofRise(q,uc+off[0],vc+off[1],a);
                    if(b>best){best=b;dx=off[0];dz=off[1];}
                }
                boolean verge=v==-2||v==d+1||Math.abs(u)==a+2;
                if((v==-2||v==d+1)&&Math.abs(u)==a+2)continue;
                BlockState s=best>rise?face(verge?p.stairs:q.stair(),dx,dz):verge?p.roof:q.cap();
                if(snow&&!verge&&(hash(u>>1,0,v>>1)&3)!=0){
                    s=q.cap();
                    set(u,eave+rise+1,v,bs(Blocks.SNOW).setValue(BlockStateProperties.LAYERS,3+(int)(hash(u,rise,v)&3)));
                }
                set(u,eave+rise,v,s);
                if((Math.abs(u)==a||v==0||v==d-1)&&Math.abs(u)<=a&&v>=0&&v<d){
                    for(int h=eave;h<eave+rise;h++){
                        BlockState g=q.upper();
                        if(framed(q)&&(u==0||h==eave||Math.abs(u)==Math.max(1,a-(h-eave)-1)))
                            g=h==eave?axis(q.trim(),1,0):q.trim();
                        set(u,h,v,g);
                    }
                    if((v==0||v==d-1)&&u==0&&rise>=4){
                        for(int h=eave+1;h<=eave+2;h++)pane(u,h,v,false,Blocks.GLASS_PANE);
                        set(u,eave,v+(v==0?-1:1),p.slab);
                    }
                }
            }
            if(q.roof()==UrbanProfile.Roof.FRONT_GABLE||q.roof()==UrbanProfile.Roof.CROSS||q.roof()==UrbanProfile.Roof.SALTBOX){
                int side=(hash(role,d,w)&1)==0?1:-1;
                int u=side*Math.max(2,a-2),v=Math.max(3,d/3);
                int h=eave+roofRise(q,u,v,a);
                // Dormer stands on the roof and shares its enclosure; its inner
                // wall is intercepted by the rising slope of the main gable.
                for(int j=-1;j<=1;j++)for(int k=0;k<=1;k++){
                    int x=u-side*k;
                    set(x,h,v+j,q.upper());
                    set(x,h+1,v+j,q.upper());
                    set(x,h+2,v+j,j==0?q.cap():face(q.stair(),0,j<0?1:-1));
                    if(j==0)set(x,h+3,v+j,q.slab());
                }
                pane(u,h+1,v,true,Blocks.GLASS_PANE);set(u+side,h,v,p.slab);
            }
            if(role==INN&&q.stories()>2&&a>=6&&(hash(role,a,d)&1)==0){
                int cv=role==CHAPEL?Math.max(3,d/3):d/2;
                int h=eave+roofRise(q,0,cv,a);
                int width=role==INN?1:2;
                // Bell/clock tower with a broad footings cap in the ridge,
                // open belfry above, narrowing spire and carefully supported finial.
                box(-width,h-1,cv-width,width,h,cv+width,q.base());
                for(int u=-width;u<=width;u++)for(int v=cv-width;v<=cv+width;v++){
                    if(Math.abs(u)!=width&&Math.abs(v-cv)!=width)continue;
                    for(int j=1;j<=3;j++)set(u,h+j,v,(Math.abs(u)==width&&Math.abs(v-cv)==width||j==3)?q.base():q.trim());
                }
                if(role==CHAPEL)set(0,h+1,cv,bs(Blocks.BELL));
                else{
                    for(int v:new int[]{cv-width,cv+width})for(int j=1;j<=2;j++)pane(0,h+j,v,false,Blocks.STAINED_GLASS_PANE.yellow());
                    for(int u:new int[]{-width,width})for(int j=1;j<=2;j++)pane(u,h+j,cv,true,Blocks.GLASS_PANE);
                }
                box(-width,h+4,cv-width,width,h+4,cv+width,q.cap());
                for(int k=1;k<=width;k++)box(-width+k,h+4+k,cv-width+k,width-k,h+4+k,cv+width-k,q.cap());
                set(0,h+5+width,cv,p.stoneWall);
            }
        }
        void richChimney(UrbanProfile q,int a,int eave){
            if(!q.hearth()||q.roof()==UrbanProfile.Roof.PARAPET)return;
            // Large stone shaft rooted at the wall instead of a thin pipe over
            // the attic; chimney is offset to the rear of the workshop.
            int side=(hash(w,d,role)&1)==0?1:-1,v=d-3,u=side*(a+1);
            int top=eave+roofRise(q,side*(a-1),v,a)+3;
            BlockState wall=role==POTTERY||role==BAKERY?bs(Blocks.BRICKS):bs(Blocks.STONE_BRICKS);
            for(int z=v;z<=v+1;z++){
                groundPillar(u,z,top,wall);
                for(int y=1;y<=top;y++)if((hash(u,y,z)&7)==0)set(u,y,z,bs(Blocks.COBBLESTONE));
            }
            box(u,top+1,v,u,top+1,v+1,bs(Blocks.CHISELED_STONE_BRICKS));
            set(u,top+2,v,bs(Blocks.COBBLESTONE_WALL));set(u,top+2,v+1,bs(Blocks.COBBLESTONE_WALL));
        }
        void richFloors(UrbanProfile q,int a){
            for(int story=1;story<q.stories();story++){
                int h=story*4,stairU=(story&1)==1?a-2:-a+2;
                for(int v=1;v<d-1;v++)for(int u=-a+1;u<a;u++){
                    if(u==stairU&&v>=5&&v<=7)continue;
                    set(u,h,v,p.floor);
                }
                for(int v=4;v<=7;v++){
                    int y=h-3+v-4;
                    set(stairU,y,v,face(p.stairs,0,1));
                    set(stairU,y+1,v,AIR);set(stairU,y+2,v,AIR);
                }
                int wall=d-5;
                if(wall>=8){
                    for(int u=-a+1;u<a;u++)if(u!=0&&u!=stairU)for(int y=h+1;y<=h+3;y++)set(u,y,wall,u%3==0?q.trim():q.upper());
                    for(int u:new int[]{-a+1,a-1})lantern(u,h+2,wall-1);
                }
                lantern(0,h+1,d-2);
            }
        }
        void richInterior(UrbanProfile q,int a){
            urbanInterior(q,a);
            if(role==BATHHOUSE||role==STABLE||role==WAREHOUSE||role==CHAPEL||role==GRANARY)return;
            // Add organized furniture to the enlarged floor areas; preserve
            // job benches, door aisle, chest access and staircase landings.
            int h=q.stories()>1?5:1;
            int u=-a+1,v=d/2;
            set(u,h,v,p.floor);set(u,h+1,v,bs(Blocks.FLOWER_POT));
            if(q.stories()>1){
                int chair=a-1;set(chair,h,2,face(p.stairs,-1,0));set(chair-1,h,2,p.fence);set(chair-1,h+1,2,p.slab);
                set(-a+1,h,3,bs(Blocks.BOOKSHELF));set(-a+1,h,4,bs(Blocks.BARREL));
                if(role==TOWNHOUSE||role==MERCHANT||role==INN){
                    int up=(q.stories()>2?9:5);
                    int uu=a-1,vv=d-4;
                    if(role!=INN||q.stories()>2)bed(uu,up,vv);
                    set(uu,up,vv-1,bs(Blocks.BARREL));
                }
            }
            if(role==INN||role==TOWNHOUSE||role==MERCHANT){
                for(int v0:new int[]{3,Math.min(d-4,9)}){
                    set(1,1,v0+1,face(p.stairs,0,-1));set(1,1,v0,p.fence);set(1,2,v0,p.slab);
                }
            }
        }
        boolean hasHeroOriel(UrbanProfile q,int a){
            int n=(int)(hash(role,w,d)&7);
            return a>=5&&q.stories()>1&&q.roof()!=UrbanProfile.Roof.PARAPET&&
                (role==MERCHANT&&n<6||role==TOWNHOUSE&&n>=5);
        }
        // Tall masonry tower joined to one flank of the chapel/guild hall.
        // Positioned to the right of the front entrance; accessible from within
        // and rising continuously from its foundation to the bell chamber.
        void richLandmarkTower(UrbanProfile q,int a){
            if(q.roof()==UrbanProfile.Roof.PARAPET||a<6)return;
            int side=role==CHAPEL?1:-1,cx=side*(a-1),cv=role==CHAPEL?3:d-4;
            int base=0,half=2,top=q.wall()+a+4,belfry=top-3;
            BlockState stone=q.base();
            if(q.upper().is(Blocks.CALCITE)||p==Palette.HIGHLAND||p==Palette.VALLEY||p==Palette.TAIGA)stone=bs(Blocks.STONE_BRICKS);
            for(int u=cx-half;u<=cx+half;u++)for(int v=cv-half;v<=cv+half;v++){
                boolean edge=Math.abs(u-cx)==half||Math.abs(v-cv)==half;
                groundPillar(u,v,0,edge?stone:p.floor);
                for(int h=1;h<=top;h++){
                    if(!edge){set(u,h,v,AIR);continue;}
                    BlockState block=(hash(u,h,v)&15)==0?bs(Blocks.CRACKED_STONE_BRICKS):stone;
                    if(h==4||h==belfry-1||h%7==0)block=q.base();
                    set(u,h,v,block);
                }
            }
            // Interior entry on the building-facing side, then an unobstructed
            // ladder shaft, visible windows and a level belfry platform.
            int entry=cx-side*half;
            for(int v=cv-1;v<=cv+1;v++)for(int h=1;h<=3;h++)set(entry,h,v,AIR);
            for(int h=5;h<belfry-2;h+=6){
                for(int v:new int[]{cv-half,cv+half}){
                    for(int j=0;j<=2;j++)pane(cx,h+j,v,false,Blocks.STAINED_GLASS_PANE.yellow());
                    set(cx,h-1,v,q.slab());
                }
                for(int u:new int[]{cx-half,cx+half})
                    for(int j=0;j<=2;j++)pane(u,h+j,cv,true,Blocks.GLASS_PANE);
            }
            box(cx-1,belfry-1,cv-1,cx+1,belfry-1,cv+1,p.floor);
            for(int h=1;h<=belfry;h++){
                // Ladder's back is the continuous rear wall; preserve its
                // attachment even if a decorative lancet is present elsewhere.
                set(cx,h,cv+half,stone);
                set(cx,h,cv+half-1,face(bs(Blocks.LADDER),0,-1));
            }
            for(int h=belfry;h<=belfry+1;h++){
                for(int v:new int[]{cv-half,cv+half})for(int u=cx-1;u<=cx+1;u++){
                    if(v==cv+half&&u==cx)continue;
                    if(role==CHAPEL)set(u,h,v,AIR);else pane(u,h,v,false,Blocks.STAINED_GLASS_PANE.yellow());
                }
                for(int u:new int[]{cx-half,cx+half})for(int v=cv-1;v<=cv+1;v++){
                    if(role==CHAPEL)set(u,h,v,AIR);else pane(u,h,v,true,Blocks.GLASS_PANE);
                }
            }
            if(role==CHAPEL)set(cx,belfry,cv,bs(Blocks.BELL));
            else lantern(cx,belfry,cv);
            // Stone belt outside all four sides adds visible depth at the
            // belfry; the cap is anchored before each narrowing spire ring.
            for(int u=cx-3;u<=cx+3;u++)for(int v=cv-3;v<=cv+3;v++)
                if(Math.abs(u-cx)==3||Math.abs(v-cv)==3)set(u,top-1,v,q.slab());
            box(cx-3,top,cv-3,cx+3,top,cv+3,q.cap());
            for(int radius=2;radius>=0;radius--){
                int h=top+1+(2-radius)*2;
                box(cx-radius,h,cv-radius,cx+radius,h+1,cv+radius,q.cap());
                if(radius>0)for(int u=cx-radius;u<=cx+radius;u++)for(int v=cv-radius;v<=cv+radius;v++){
                    if(Math.abs(u-cx)==radius||Math.abs(v-cv)==radius)set(u,h+1,v,q.slab());
                }
                // Restore the solid center of every stage under the next ring.
                set(cx,h+1,cv,q.cap());
            }
            set(cx,top+7,cv,p.stoneWall);
        }
        // Medieval merchant's side tower/oriel: usable glazed rooms project
        // asymmetrically, their upper hipped cap intersects the lower main roof.
        void richHeroOriel(UrbanProfile q,int a){
            int side=(hash(w,d,role)&1)==0?-1:1,cx=side*a,cv=Math.max(4,d/3),half=2;
            int base=4,top=q.wall()+2;
            int outer=cx+side*2,inner=cx-side*2;
            for(int v=cv-2;v<=cv+2;v++){
                // Corbels lead the load into the existing wall and stone base.
                if(v==cv-1||v==cv+1){
                    set(cx+side,2,v,insetStair(p.stairs,-side,0));
                    set(outer,3,v,insetStair(p.stairs,-side,0));
                }
                for(int u=cx-2;u<=cx+2;u++){
                    boolean edge=Math.abs(u-cx)==2||Math.abs(v-cv)==2;
                    set(u,base,v,p.floor);
                    for(int h=base+1;h<top;h++){
                        if(!edge){set(u,h,v,h%4==0?p.floor:AIR);continue;}
                        if(u==inner&&Math.abs(v-cv)<2&&h%4!=0&&h<q.wall()){
                            set(u,h,v,AIR);continue;
                        }
                        boolean timber=Math.abs(u-cx)==2&&Math.abs(v-cv)==2||h%4==0;
                        set(u,h,v,timber?q.trim():q.upper());
                    }
                }
            }
            for(int h=6;h+1<top;h+=4){
                for(int v=cv-1;v<=cv+1;v++)for(int j=0;j<=1;j++)pane(outer,h+j,v,true,Blocks.GLASS_PANE);
                for(int v:new int[]{cv-2,cv+2})for(int u=cx-1;u<=cx+1;u++)
                    for(int j=0;j<=1;j++)pane(u,h+j,v,false,Blocks.GLASS_PANE);
            }
            // Five-by-five timber base carries progressively smaller roof rings;
            // extend verges inward only so the agreed bbox is respected.
            for(int rad=2;rad>=0;rad--){
                int h=top+(2-rad)*2;
                box(cx-rad,h,cv-rad,cx+rad,h+1,cv+rad,q.cap());
                if(rad>0)for(int u=cx-rad;u<=cx+rad;u++)for(int v=cv-rad;v<=cv+rad;v++){
                    if(Math.abs(u-cx)!=rad&&Math.abs(v-cv)!=rad)continue;
                    int dx=Math.abs(u-cx)==rad?(u<cx?1:-1):0;
                    int dz=dx!=0?0:v<cv?1:-1;
                    set(u,h+1,v,face(q.stair(),dx,dz));
                }
                set(cx,h+1,cv,q.cap());
            }
            set(cx,top+6,cv,p.stoneWall);
        }
        // The inn's public common-room wing forms a low offset gable on the
        // left of the door. It has its own floor, walls, windows and a passage.
        void richInnWing(UrbanProfile q,int a){
            int lo=-a+1,hi=-2,center=(lo+hi)/2;
            if(hi-lo<2)return;
            for(int u=lo;u<=hi;u++)for(int v=-3;v<=0;v++){
                boolean edge=u==lo||u==hi||v==-3;
                groundPillar(u,v,0,edge?q.base():p.floor);
                for(int h=1;h<=4;h++){
                    if(v==0&&u>lo&&u<hi){set(u,h,v,h==4?p.floor:AIR);continue;}
                    if(v==0)continue;
                    set(u,h,v,edge?(h==1?q.base():u==lo||u==hi||h==4?q.trim():q.upper()):AIR);
                }
            }
            for(int u=lo+1;u<hi;u++)for(int h=2;h<=3;h++)pane(u,h,-3,false,Blocks.GLASS_PANE);
            for(int h=2;h<=3;h++)pane(lo,h,-2,true,Blocks.GLASS_PANE);
            for(int u=lo;u<=hi;u++)for(int v=-3;v<=0;v++){
                int level=Math.max(0,Math.min(u-lo,hi-u)),h=5+level;
                if(q.roof()==UrbanProfile.Roof.PARAPET)set(u,5,v,q.cap());
                else set(u,h,v,u==center?q.cap():face(q.stair(),u<center?1:-1,0));
                if(v==-3||v==0)for(int j=5;j<h;j++)set(u,j,v,q.upper());
            }
            int u=Math.min(hi-1,lo+1);
            set(u,1,-2,face(p.stairs,1,0));set(u+1,1,-2,p.fence);set(u+1,2,-2,p.slab);
        }

        /** Stamp a complete curated voxel design, not a generic house shell.
         * Supports and clearance follow its actual irregular floor footprint. */
        void blueprintUrban(BlueprintCatalog.Blueprint bp){
            // The authored wharf floor mask is intentionally sparse: only
            // piles and the dry gangway, not the complete deck. Extend timber
            // into the actual water until it meets the seabed; leave the boat
            // berths and shallows open. Older land-based blueprints retain
            // their original masonry grading, and legacy docks use dock().
            boolean wharf=role==DOCK&&bp.id.startsWith("v07_10_port_");
            // Vanilla calls this writer for each intersecting chunk. Rotation is
            // a signed axis permutation: the inverse of two opposite clip corners
            // is an exact inclusive local rectangle. Keep final Y / piece checks.
            var window=BlueprintWindow.forClip(x,z,r,clip.minX(),clip.minZ(),clip.maxX(),clip.maxZ());
            for(int[] f:bp.floor_mask){
                if(!window.contains(f[0],f[1]))continue;
                BlockPos g=global(f[0],0,f[1]);
                footing(g.getX(),g.getY(),g.getZ(),wharf?13:12,
                        wharf?Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState():p.foundation);
                if(!bp.floorPresent.contains(BlueprintCatalog.key(f[0],f[1])))set(f[0],0,f[1],p.floor);
                for(int h=1;h<=3;h++)set(f[0],h,f[1],AIR);
            }
            for(var e:bp.columns.entrySet()){
                int u=(int)(e.getKey()>>32),v=(int)(long)e.getKey();int[] bounds=e.getValue();
                if(!window.contains(u,v))continue;
                boolean deck=wharf&&bp.floorPresent.contains(e.getKey());
                int lo=bp.floor(u,v)||deck?1:Math.max(1,bounds[0]);
                int top=deck?Math.max(2,bounds[1]+1):bounds[1]+1;
                for(int h=lo;h<=Math.min(84,top);h++)set(u,h,v,AIR);
            }
            // Compute on source voxels only. No chunk reads to locate an
            // adjoining store, and no mutations to an authored floor, bed
            // or workstation. Missing LifeVersion is an existing old piece.
            var roof=roofFinish>0?VernacularRoof.original(bp.id):null;
            var tone=roof==null?null:VernacularRoof.IDS[roofFinish];
            var stock=InteriorLife.forPiece(lifeVersion,bp,seed,resident,role).orElse(null);
            for(int i=0;i<bp.blocks.length;i+=4){
                int u=bp.blocks[i],h=bp.blocks[i+1],v=bp.blocks[i+2];
                if(!window.contains(u,v))continue;
                BlockState state=bp.state(bp.blocks[i+3],r,p);
                if(roof!=null&&roof.faces().get(i/4))state=tone.apply(state);
                if(state.is(Blocks.STRUCTURE_VOID))continue;
                BlockPos q=global(u,h,v);if(!contains(q))continue;
                // A boat ladder may extend below the water line. Do not cut
                // the seabed on unusually shallow banks.
                if(wharf&&h<0&&state.is(Blocks.LADDER)){
                    BlockState existing=level.getBlockState(q);
                    if(solid(existing))continue;
                    state=state.setValue(BlockStateProperties.WATERLOGGED,
                            !existing.getFluidState().isEmpty());
                }
                at(q.getX(),q.getY(),q.getZ(),state);
                if(lifeVersion==0&&state.is(Blocks.CHEST))
                    RandomizableContainer.setBlockEntityLootTable(level,RandomSource.create(hash(u,h,v)),q,SUPPLIES);
                if(stock!=null&&Chronicle.stocked(stock.position().equals(new InteriorLife.At(u,h,v)),SettlementPiece.this,u,h,v)&&
                    (state.is(Blocks.CHEST)||state.is(Blocks.BARREL))) {
                    var table=ResourceKey.create(Registries.LOOT_TABLE,TerraSettlements.id("chests/"+Chronicle.loot(stock.trade().table(),SettlementPiece.this,u,h,v)));
                    RandomizableContainer.setBlockEntityLootTable(level,RandomSource.create(hash(u,h,v)),q,table);
                }
            }
            if(resident&&bp.spawn!=null&&bp.spawn.length==3)villager(bp.spawn[0],bp.spawn[1],bp.spawn[2]);
        }

        // CraftVersion=1: coherent original architecture built from functional
        // wall bays, real roof and floor sections, and purpose-specific rooms.
        BlockState craftMasonry(CraftProfile c,int u,int h,int v){
            // Low masonry bands have rubble at the foot and dressed courses
            // above, avoiding random unrelated colors scattered on plaster.
            if(h<0&&Math.floorMod(h+u+v,4)==0)return c.masonry();
            return h<=0||h==1&&(hash(u>>1,0,v>>1)&3)==0?c.rough():c.masonry();
        }
        void craftPlinth(CraftProfile c,int a){
            if(grade==null||contour)return;
            // Existing GradeCells already carry the real ground heights. Only
            // exposed foundation faces gain distinct courses and buttresses.
            for(int i=0;i+3<grade.length;i+=4){
                int u=grade[i],v=grade[i+1],relief=grade[i+2],kind=grade[i+3];
                if(v<0)continue;
                if(kind==1&&relief<0){
                    for(int h=relief+1;h<=-1;h++)set(u,h,v,craftMasonry(c,u,h,v));
                }
                if(kind==2&&relief<=-3&&(Math.abs(u)==a+2&&Math.floorMod(v,5)==2||v==d+1&&Math.floorMod(u+a,5)==2)){
                    for(int h=relief+1;h<=-2;h++)set(u,h,v,craftMasonry(c,u,h,v));
                    int dx=Math.abs(u)==a+2?Integer.signum(u):0,dz=dx==0?1:0;
                    set(u,-1,v,face(c.baseStair(),-dx,-dz));
                }
            }
        }
        void craftWindow(CraftProfile c,int u,int v,int h,boolean side,int outward,int width,int tall,boolean shutter,Block glazing){
            var q=c.shape();int len=width;
            for(int i=0;i<len;i++){
                int x=u+(side?0:i),z=v+(side?i:0),ox=x+(side?outward:0),oz=z+(side?0:outward);
                // The thin pane sits inside the full-depth wall opening. The
                // lintel is in the wall and the sill physically meets its jamb.
                set(x,h-1,z,c.framed()?axis(c.post(),side?0:1,side?1:0):c.masonry());
                for(int j=0;j<tall;j++)pane(x,h+j,z,side,glazing);
                set(ox,h-1,oz,c.baseSlab());
                int y=h+tall;
                if(y<=q.wall())set(x,y,z,c.framed()?axis(c.post(),side?0:1,side?1:0):insetStair(c.baseStair(),side?-outward:0,side?0:-outward));
            }
            if(shutter&&q.shutter()&&width==1){
                for(int j:new int[]{-1,width})for(int y=h;y<h+tall;y++){
                    int x=u+(side?0:j),z=v+(side?j:0);
                    // Wall-mounted open shutters are thin vertical panels,
                    // not full wood blocks pasted around every window.
                    shutter(x+(side?outward:0),y,z+(side?0:outward),side?outward:0,side?0:outward);
                }
            }
        }
        void craftWalls(CraftProfile c,int a){
            var q=c.shape();int wall=q.wall();
            for(int v=0;v<d;v++)for(int u=-a;u<=a;u++){
                boolean side=Math.abs(u)==a,front=v==0,back=v==d-1;if(!side&&!front&&!back)continue;
                boolean corner=side&&(front||back);
                // One or two coherent structural bays, not a metre-wide log
                // beside each pane. Posts end at the continuous floor beam.
                boolean middle=side&&d>=15&&v==d/2;
                for(int h=0;h<=wall;h++){
                    BlockState state=h<=1?craftMasonry(c,u,h,v):q.upper();
                    if(c.framed()&&h>=2&&(corner||middle))state=c.post();
                    if(c.framed()&&h>1&&h%4==0)state=axis(c.post(),side?0:1,side?1:0);
                    if(!c.framed()&&(role==CHAPEL||role==GUILDHALL)&&corner)state=c.masonry();
                    set(u,h,v,state);
                }
                // Modest stone base course, a narrow stepped lip only where
                // the wall has a real support. No orange log stripe on eaves.
                if((side||back)&&!corner)set(u+(side?Integer.signum(u):0),0,v+(back?1:0),c.baseSlab());
            }
            for(int story=0;story<q.stories();story++){
                int h=story*4+2;if(h+1>wall)break;
                for(int side:new int[]{-1,1}){
                    for(int v=2;v<d-2;v+=4){
                        int tall=role==WAREHOUSE||role==GRANARY||role==STABLE?1:2;
                        Block tint=Blocks.GLASS_PANE;int wide=d>=14&&v+2<d-1&&role!=CHAPEL&&role!=WAREHOUSE&&role!=STABLE?2:1;
                        if(role==CHAPEL){tall=4;tint=Blocks.STAINED_GLASS_PANE.yellow();}
                        int slot=v;
                        if(d>=15&&slot<=d/2&&slot+wide-1>=d/2)slot+=wide;
                        if(slot+wide<d-1)craftWindow(c,side*a,slot,h,true,side,wide,tall,role!=CHAPEL&&wide==1,tint);
                    }
                }
                // Rear openings leave room for the hearth shaft and stores.
                for(int u:new int[]{-a+2,a-2}){
                    int slot=q.hearth()&&u==a-2?u-1:u;
                    craftWindow(c,slot,d-1,h,false,1,1,2,role==EDGE_COTTAGE,Blocks.GLASS_PANE);
                }
                if(story>0){
                    if(a>=5){
                        craftWindow(c,-a+2,0,h,false,-1,2,2,false,Blocks.GLASS_PANE);
                        craftWindow(c,a-3,0,h,false,-1,2,2,false,Blocks.GLASS_PANE);
                        if(a>=6||role==TOWNHOUSE||role==MERCHANT||role==INN)craftWindow(c,0,0,h,false,-1,1,2,false,Blocks.GLASS_PANE);
                    }else for(int u:new int[]{-a+2,a-2})craftWindow(c,u,0,h,false,-1,1,2,true,Blocks.GLASS_PANE);
                }
            }
        }
        void doorFacing(int u,int h,int v,int dx,int dz){
            BlockState s=face(p.door,dx,dz);
            set(u,h,v,s.setValue(BlockStateProperties.DOUBLE_BLOCK_HALF,DoubleBlockHalf.LOWER));
            set(u,h+1,v,s.setValue(BlockStateProperties.DOUBLE_BLOCK_HALF,DoubleBlockHalf.UPPER));
        }
        void craftHangingLamp(int u,int h,int v){set(u,h,v,bs(Blocks.LANTERN).setValue(BlockStateProperties.HANGING,true));}
        void craftEntry(CraftProfile c,int a){
            var q=c.shape();boolean service=role==WAREHOUSE||role==STABLE||role==GRANARY;
            boolean trade=role==MERCHANT||role==BAKERY||role==WEAVER||role==APOTHECARY||role==INN;
            boolean workshop=role==SMITHY||role==FISHERY||role==CARPENTER||role==POTTERY;
            if(service){
                // An actual three-block cart/animal opening, not a facade
                // decorated to resemble one, with a continuous supported lintel.
                box(-1,1,0,1,3,0,AIR);
                for(int u:new int[]{-2,2})box(u,1,0,u,3,0,c.post());
                for(int u=-2;u<=2;u++)set(u,4,0,axis(c.post(),1,0));
                set(-1,3,0,insetStair(c.timberStair(),1,0));set(1,3,0,insetStair(c.timberStair(),-1,0));
            }else{
                door(0,1,0);
                for(int u:new int[]{-1,1})for(int h=1;h<=2;h++)set(u,h,0,c.framed()?c.post():c.masonry());
                set(0,3,0,c.framed()?axis(c.post(),1,0):insetStair(c.baseStair(),0,1));
            }
            if(role==CHAPEL){
                for(int h=4;h<=7&&h<q.wall();h++)pane(0,h,0,false,(h&1)==0?Blocks.STAINED_GLASS_PANE.yellow():Blocks.STAINED_GLASS_PANE.blue());
                for(int u:new int[]{-a+2,a-2})craftWindow(c,u,0,2,false,-1,1,3,false,Blocks.STAINED_GLASS_PANE.yellow());
            }else if(!service){
                for(int side:new int[]{-1,1}){
                    int start=side<0?-a+1:a-2;
                    if(trade&&a>=5)craftWindow(c,start,0,2,false,-1,2,2,false,role==APOTHECARY?Blocks.STAINED_GLASS_PANE.lime():Blocks.GLASS_PANE);
                    else if(workshop){
                        int from=side<0?-a+1:a-2,to=side<0?-a+2:a-1;
                        for(int u=from;u<=to;u++){
                            set(u,1,0,c.masonry());set(u,2,0,AIR);set(u,3,0,AIR);
                            set(u,1,-1,c.baseSlab());set(u,4,0,insetStair(c.timberStair(),0,1));
                        }
                    }
                    else craftWindow(c,side*(a-2),0,2,false,-1,1,2,true,Blocks.GLASS_PANE);
                }
            }else for(int u:new int[]{-a+1,a-1})craftWindow(c,u,0,2,false,-1,1,1,false,Blocks.GLASS_PANE);
            boolean balcony=q.balcony()&&q.stories()>1&&!service;
            boolean porch=!service&&!trade&&!workshop;
            if(balcony){
                int b=Math.min(a-1,3);
                for(int u=-b;u<=b;u++)for(int v=-2;v<=-1;v++)set(u,4,v,p.floor);
                for(int u:new int[]{-b,b}){
                    set(u,3,-1,insetStair(c.timberStair(),0,1));set(u,3,-2,insetStair(c.timberStair(),0,1));
                    groundPillar(u,-2,0,c.masonry());for(int h=1;h<=3;h++)set(u,h,-2,p.fence);
                }
                for(int u=-b;u<=b;u++){
                    BlockState rail=p.fence;if(u>-b)rail=bar(rail,facing(-1,0));if(u<b)rail=bar(rail,facing(1,0));
                    if(Math.abs(u)==b)rail=bar(rail,facing(0,1));set(u,5,-2,rail);
                }
                for(int u:new int[]{-b,b})set(u,5,-1,bar(bar(p.fence,facing(0,-1)),facing(0,1)));
                door(0,5,0);
                craftHangingLamp(-b,3,-1);craftHangingLamp(b,3,-1);
            }else if(porch){
                // Narrow shelter reads as a real construction: masonry shoes,
                // thin fence posts, a timber beam and joined pitched stairs.
                int b=2;for(int u:new int[]{-b,b}){
                    groundPillar(u,-2,0,c.masonry());for(int h=1;h<=3;h++)set(u,h,-2,p.fence);
                }
                for(int u=-b;u<=b;u++){
                    set(u,4,-2,face(q.stair(),0,1));set(u,5,-1,q.slab());
                    set(u,3,-1,insetStair(c.timberStair(),0,1));
                }
                set(-b,3,-2,axis(c.post(),1,0));set(b,3,-2,axis(c.post(),1,0));set(-b,1,-1,c.masonry());set(-b,2,-1,p.fence);lantern(-b,3,-1);
            }else if(trade){
                // A shop awning shelters its display to one side only. A
                // readable entrance still has two clear blocks of headroom.
                int lo=2,hi=a-1;
                for(int u:new int[]{lo,hi}){groundPillar(u,-2,0,c.masonry());for(int h=1;h<=3;h++)set(u,h,-2,p.fence);}
                for(int u=lo;u<=hi;u++){
                    var top=c.timberSlab().setValue(BlockStateProperties.SLAB_TYPE,net.minecraft.world.level.block.state.properties.SlabType.TOP);
                    Block carpet=(u&1)==0?Blocks.CARPET.white():switch(role){case INN,BAKERY->Blocks.CARPET.red();case APOTHECARY->Blocks.CARPET.green();case WEAVER->Blocks.CARPET.purple();default->Blocks.CARPET.blue();};
                    set(u,4,-1,top);set(u,3,-2,top);
                    set(u,5,-1,bs(carpet));set(u,4,-2,bs(carpet));
                }
                set(-2,1,-1,c.masonry());set(-2,2,-1,p.fence);lantern(-2,3,-1);
            }else if(workshop||service){
                // Roof-supported loading canopy above the open work bay.
                for(int u=-a+1;u<=a-1;u++)set(u,4,-1,face(q.stair(),0,1));
                for(int u:new int[]{-a+1,a-1}){groundPillar(u,-1,0,c.masonry());for(int h=1;h<=3;h++)set(u,h,-1,p.fence);}
            }
            if(role==TOWNHOUSE&&q.facade()==UrbanProfile.Facade.JETTY&&q.stories()>1&&!balcony&&a>=5){
                // A compact upper oriel, connected to the room instead of an
                // unsupported whole floating floor.
                int b=2;for(int u=-b;u<=b;u++){
                    set(u,4,-1,p.floor);set(u,3,-1,insetStair(c.timberStair(),0,1));
                    for(int h=5;h<=7;h++)set(u,h,-1,Math.abs(u)==b?c.post():q.upper());
                    set(u,8,-1,q.slab());
                }
                box(-1,5,0,1,7,0,AIR);pane(0,6,-1,false,Blocks.GLASS_PANE);
            }
            // Exterior furnishings advertise the actual profession; all lie
            // outside the central walking lane.
            int l=-a+1,r=a-1;
            switch(role){
                case EDGE_COTTAGE,TOWNHOUSE->{set(l,1,-1,bs(Blocks.BARREL));set(r,0,-1,c.masonry());set(r,1,-1,bs(Blocks.FLOWER_POT));}
                case MERCHANT,WAREHOUSE,GRANARY->{set(l,1,-1,bs(Blocks.BARREL));set(r,1,-1,bs(Blocks.BARREL));}
                case INN->{set(l,1,-1,face(c.timberStair(),1,0));set(r,1,-1,face(c.timberStair(),-1,0));}
                case SMITHY->{set(l,1,-1,oriented(bs(Blocks.ANVIL),1,0));set(r,1,-1,bs(Blocks.CAULDRON));}
                case BAKERY->{set(r,1,-1,p.floor);set(r,2,-1,bs(Blocks.CAKE));set(l,1,-1,bs(Blocks.BARREL));}
                case CARPENTER->{set(l,1,-1,axis(c.post(),1,0));set(r,1,-1,axis(c.post(),0,1));set(r,2,-1,c.timberSlab());}
                case POTTERY->{set(l,1,-1,bs(Blocks.DECORATED_POT));set(r,1,-1,bs(Blocks.FLOWER_POT));}
                case FISHERY->{set(l,1,-1,bs(Blocks.BARREL));set(r,1,-1,bs(Blocks.BARREL));set(r,2,-1,p.shutter);}
                case WEAVER->{set(l,1,-1,bs(Blocks.WOOL.blue()));set(r,1,-1,bs(Blocks.WOOL.red()));}
                case APOTHECARY->{set(l,1,-1,bs(Blocks.POTTED_FERN));set(r,1,-1,bs(Blocks.POTTED_DANDELION));}
                case STABLE->{set(l,1,-1,bs(Blocks.HAY_BLOCK));set(r,1,-1,bs(Blocks.CAULDRON));}
                default->{}
            }
            if(role!=EDGE_COTTAGE&&role!=TOWNHOUSE)tradeSign(-1,3,-1);
        }
        boolean craftVacant(int u,int h,int v){BlockPos q=global(u,h,v);return contains(q)&&level.getBlockState(q).isAir();}
        void craftForecourt(CraftProfile c,int a){
            var q=c.shape();
            // Low masonry shoes and commissioned wood railing frame the
            // private garden/front workyard. No full wall across the street.
            if(role==EDGE_COTTAGE||role==TOWNHOUSE||role==APOTHECARY||role==WEAVER){
                for(int side:new int[]{-1,1}){
                    for(int u=3;u<=a;u++){
                        int x=side*u;
                        set(x,0,-3,c.masonry());
                        BlockState rail=p.fence;
                        if(u>3)rail=bar(rail,facing(-side,0));if(u<a)rail=bar(rail,facing(side,0));
                        set(x,1,-3,u==a?p.stoneWall:rail);
                    }
                    int u=side*(a-1);
                    // A tiny real planted yard/timber planter. In cold
                    // climates use a potted sapling instead of bright flowers.
                    if(craftVacant(u,1,-2)){
                        set(u,0,-2,c.masonry());
                        set(u,1,-2,bs(p==Palette.SNOW||p==Palette.TAIGA||p==Palette.ALPINE?Blocks.POTTED_SPRUCE_SAPLING:side>0?Blocks.POTTED_POPPY:Blocks.POTTED_FERN));
                    }
                    if(craftVacant(u,1,-1))set(u,0,-1,c.baseSlab().setValue(BlockStateProperties.SLAB_TYPE,net.minecraft.world.level.block.state.properties.SlabType.TOP));
                }
            }
            if((role==INN||role==MERCHANT||role==BAKERY||role==FISHERY)&&!q.balcony()){
                // Outdoor bench or goods shelf on two normal structural
                // feet, visible to a player beside the front display.
                int u=-a+1;
                set(u,1,-2,p.fence);set(u+1,1,-2,p.fence);
                set(u,2,-2,c.timberSlab());set(u+1,2,-2,c.timberSlab());
                if(role==INN)set(u,2,-2,p.floor);
            }
            if(role==CHAPEL||role==GUILDHALL){
                // Masonry gateposts mark a public entrance, not a random
                // stripe of wood. The centered opening remains three wide.
                for(int u:new int[]{-a+1,a-1}){
                    groundPillar(u,-2,1,c.masonry());set(u,2,-2,p.stoneWall);lantern(u,3,-2);
                    set(u,1,-3,face(c.baseStair(),0,1));
                }
            }
            if(role==SMITHY||role==POTTERY||role==CARPENTER){
                int u=a-1;set(u,0,-2,c.masonry());set(u,1,-2,p.stoneWall);set(u,2,-2,p.fence);
                // Sheltered tool/rack lintel meets the upright and rear wall.
                set(u,3,-2,c.timberSlab().setValue(BlockStateProperties.SLAB_TYPE,net.minecraft.world.level.block.state.properties.SlabType.TOP));
                set(u,3,-1,insetStair(c.timberStair(),0,1));
            }
        }
        int craftRise(UrbanProfile q,int u,int v,int a){
            int side=Math.max(0,a-Math.abs(u)),end=Math.max(0,Math.min(a,Math.min(v,d-1-v)));
            return switch(q.roof()){
                case FRONT_GABLE->side;case SIDE_GABLE->end;case HIP->Math.min(side,end);case CROSS->Math.max(side,end);
                case SALTBOX->Math.max(0,a-Math.abs(u+1));case SHED->Math.clamp((u+a+1)/2,0,a);
                case TURF->side/2;case PARAPET->0;
            };
        }
        void craftRoof(CraftProfile c,int a){
            var q=c.shape();int eave=q.wall()+1;
            if(q.roof()==UrbanProfile.Roof.PARAPET){
                box(-a,eave,0,a,eave,d-1,q.cap());
                for(int v=0;v<d;v++)for(int u=-a;u<=a;u++)if(Math.abs(u)==a||v==0||v==d-1){
                    set(u,eave+1,v,c.masonry());if((u+v)%2==0)set(u,eave+2,v,c.baseSlab());
                }
                // Low stone band and covered scupper on flat roof; no fake
                // pergola floating above a roof the resident cannot reach.
                for(int side:new int[]{-1,1})set(side*(a+1),eave,Math.max(2,d/2),face(c.baseStair(),-side,0));
                return;
            }
            int over=p==Palette.ALPINE&&a>=5?2:1;
            for(int v=-over;v<=d-1+over;v++)for(int u=-a-over;u<=a+over;u++){
                if(over==2&&Math.abs(u)==a+2&&(v==-2||v==d+1))continue;
                int rise=craftRise(q,u,v,a),h=eave+rise,dx=0,dz=0,ox=0,oz=0;
                for(int[] off:ROOF_DIRECTIONS)if(craftRise(q,u+off[0],v+off[1],a)>rise){if(dx==0&&dz==0){dx=off[0];dz=off[1];}else if(dx*off[0]+dz*off[1]==0){ox=off[0];oz=off[1];}}
                boolean rim=v<0||v>=d||Math.abs(u)>a;
                BlockState state=q.cap();
                if(dx!=0||dz!=0){
                    state=face(q.stair(),dx,dz);
                    if((ox!=0||oz!=0)&&(q.roof()==UrbanProfile.Roof.HIP||q.roof()==UrbanProfile.Roof.CROSS))state=state.setValue(BlockStateProperties.STAIRS_SHAPE,ox==dz&&oz==-dx?net.minecraft.world.level.block.state.properties.StairsShape.OUTER_LEFT:net.minecraft.world.level.block.state.properties.StairsShape.OUTER_RIGHT);
                }else if(rim)state=q.slab();
                if(q.roof()==UrbanProfile.Roof.TURF&&!rim){state=bs(Blocks.MOSS_BLOCK);set(u,h-1,v,p.floor);}
                boolean snow=(p==Palette.SNOW||p==Palette.ALPINE&&y>=175)&&!rim&&(hash(u>>1,0,v>>1)&3)!=0;
                if(snow)state=q.cap(); // full tile supports snow layers.
                set(u,h,v,state);
                
                if(!rim){
                    // Solid deck below the shaped tiles closes the weather
                    // envelope; no daylight through gable or roof valleys.
                    if(h>eave)set(u,h-1,v,p.floor);
                    if(Math.abs(u)==a||v==0||v==d-1){
                        for(int yy=eave;yy<h;yy++)set(u,yy,v,c.framed()&&(u==0||yy==eave)?c.post():q.upper());
                        if((v==0||v==d-1)&&u==0&&rise>=4){pane(u,eave+1,v,false,Blocks.GLASS_PANE);set(u,eave,v+(v==0?-1:1),c.timberSlab());}
                    }
                }else{
                    // One-block eaves with restrained rafter ends, not a
                    // two-block flat unsupported fringe on every house.
                    if((Math.abs(u)>a&&Math.floorMod(v,4)==1)||(v<0||v>=d)&&Math.floorMod(u+a,3)==1){
                        int inwardU=Math.abs(u)>a?-Integer.signum(u):0,inwardV=inwardU==0?(v<0?1:-1):0;
                        set(u,h-1,v,insetStair(c.timberStair(),inwardU,inwardV));
                    }else if((Math.abs(u)>a&&v>=0&&v<d)||(v<0||v>=d)&&Math.abs(u)<=a)set(u,h-1,v,c.timberSlab().setValue(BlockStateProperties.SLAB_TYPE,net.minecraft.world.level.block.state.properties.SlabType.TOP));
                }
            }
        }
        void craftSnowRoof(CraftProfile c,int a){
            // Apply after dormers, chimneys and towers. Test the actual tile
            // below, so snow cannot be left floating by later roof carving.
            if(p!=Palette.SNOW&&!(p==Palette.ALPINE&&y>=175))return;
            var q=c.shape();if(q.roof()==UrbanProfile.Roof.PARAPET||q.roof()==UrbanProfile.Roof.TURF)return;
            for(int u=-a;u<=a;u++)for(int v=0;v<d;v++){
                int h=q.wall()+1+craftRise(q,u,v,a);if((hash(u>>1,0,v>>1)&3)==0)continue;
                BlockPos above=global(u,h+1,v);if(!contains(above)||!level.getBlockState(above).isAir())continue;
                BlockState snow=bs(Blocks.SNOW).setValue(BlockStateProperties.LAYERS,2+(int)(hash(u,h,v)&3));
                if(level.getBlockState(above.below()).is(q.cap().getBlock())&&snow.canSurvive(level,above))set(u,h+1,v,snow);
            }
        }
        void craftDormer(CraftProfile c,int a){
            var q=c.shape();
            if(q.roof()==UrbanProfile.Roof.PARAPET||q.roof()==UrbanProfile.Roof.TURF||q.roof()==UrbanProfile.Roof.HIP||q.roof()==UrbanProfile.Roof.SHED)return;
            boolean eligible=role==INN||role==MERCHANT||role==TOWNHOUSE||role==WEAVER||role==EDGE_COTTAGE&&a>=5;
            if(!eligible)return;
            int side=(hash(role,w,d)&1)==0?-1:1;
            // Orient the small gable perpendicular to the actual roof slope.
            boolean front=q.roof()==UrbanProfile.Roof.SIDE_GABLE;
            int u=front?0:side*(a-2),v=front?(side<0?2:d-3):Math.max(3,Math.min(d-4,d/2));
            int outU=front?0:side,outV=front?side:0;
            int tanU=front?1:0,tanV=front?0:1;
            int h=q.wall()+1+craftRise(q,u,v,a);
            for(int dep=0;dep<=2;dep++)for(int t=-1;t<=1;t++){
                int x=u-outU*dep+tanU*t,z=v-outV*dep+tanV*t;
                // Attached cheeks sit on the roof deck, while the central
                // rear slot opens into the main roof volume (real lightwell).
                set(x,h-1,z,p.floor);
                if(t!=0){for(int yy=h;yy<=h+1;yy++)set(x,yy,z,c.framed()?c.post():q.upper());}
                else if(dep==0){set(x,h,z,q.upper());pane(x,h+1,z,!front,Blocks.GLASS_PANE);}
                else{set(x,h,z,AIR);set(x,h+1,z,AIR);}
                if(t==0){set(x,h+2,z,q.upper());set(x,h+3,z,q.cap());}
                else set(x,h+2,z,face(q.stair(),-tanU*t,-tanV*t));
                // Remove old snow where a new dormer face intercepts it.
                if(t!=0)set(x,h+3,z,AIR);
            }
            set(u+outU,h,v+outV,c.timberSlab());
        }
        void craftChimney(CraftProfile c,int a){
            var q=c.shape();if(!q.hearth()||q.roof()==UrbanProfile.Roof.PARAPET)return;
            // The chimney is against the back wall, aligned with the actual
            // indoor furnace/oven. It is not a freestanding pillar by chance.
            int u=a-2,v=d,top=q.wall()+1+craftRise(q,u,d-2,a)+3;
            BlockState shaft=role==BAKERY||role==POTTERY?bs(Blocks.BRICKS):c.masonry();
            groundPillar(u,v,top,shaft);
            for(int h=3;h<top;h+=4)set(u,h,v,c.rough());
            set(u,top+1,v,insetStair(c.baseStair(),0,1));set(u,top+2,v,p.stoneWall);
        }
        void craftAnnex(CraftProfile c,int a){
            var q=c.shape();if(role!=SMITHY&&role!=CARPENTER&&role!=FISHERY)return;
            int side=-1,start=3,end=Math.min(d-3,7),inner=side*(a+1),edge=side*(a+2);
            for(int v=start;v<=end;v++){
                groundPillar(inner,v,0,p.floor);groundPillar(edge,v,0,c.masonry());
                set(inner,4,v,q.slab());set(edge,3,v,face(q.stair(),-side,0));
            }
            for(int v:new int[]{start,end})for(int h=1;h<=2;h++)set(edge,h,v,p.fence);
            doorFacing(side*a,1,start+1,side,0);
            if(role==SMITHY)workBench(inner,1,end-1,Blocks.GRINDSTONE);
            else if(role==CARPENTER)workBench(inner,1,end-1,Blocks.CRAFTING_TABLE);
            else set(inner,1,end-1,bs(Blocks.BARREL));
        }
        void craftFloors(CraftProfile c,int a){
            var q=c.shape();
            for(int story=1;story<q.stories();story++){
                int floor=story*4,stairU=(story&1)==1?a-2:-a+2;
                for(int v=1;v<d-1;v++)for(int u=-a+1;u<a;u++){
                    if(u==stairU&&v>=3&&v<=6)continue;
                    set(u,floor,v,p.floor);
                }
                for(int v=3;v<=6;v++){
                    int y=floor-3+v-3;set(stairU,y,v,face(c.timberStair(),0,1));
                    for(int h=y+1;h<=y+2;h++)set(stairU,h,v,AIR);
                }
                // A real open landing at v=7 and railing beside the stairwell.
                int rail=stairU-Integer.signum(stairU);
                for(int v=3;v<=5;v++){BlockState fence=p.fence;if(v>3)fence=bar(fence,facing(0,-1));if(v<5)fence=bar(fence,facing(0,1));set(rail,floor+1,v,fence);}
                if(d>=14&&role!=GUILDHALL){
                    int partition=d-5;
                    for(int u=-a+1;u<a;u++)if(Math.abs(u)>1&&u!=stairU)for(int h=floor+1;h<=floor+3;h++)set(u,h,partition,q.upper());
                    for(int u:new int[]{-2,2})set(u,floor+3,partition,axis(c.post(),1,0));
                }
            }
            // Exposed ceiling joists support lamps even in a one-storey room.
            if(q.stories()==1&&role!=CHAPEL)for(int v=3;v<d-2;v+=4)for(int u=-a+1;u<a;u++)set(u,4,v,axis(c.post(),1,0));
        }
        void craftTable(CraftProfile c,int u,int h,int v,int side){
            set(u,h,v,p.fence);set(u,h+1,v,c.timberSlab());set(u+side,h,v,face(c.timberStair(),-side,0));
        }
        void craftLoft(CraftProfile c,int a){
            int back=d-2,front=Math.max(4,d-5),ladder=a-2;
            for(int v=front;v<=back;v++)for(int u=-a+1;u<a;u++)if(!(u==ladder&&v==back))set(u,4,v,p.floor);
            for(int u=-a+1;u<a;u++)set(u,5,front,connectedRail(true));
            for(int h=1;h<=5;h++){set(ladder,h,d-1,c.masonry());set(ladder,h,back,face(bs(Blocks.LADDER),0,-1));}
            set(-a+1,5,back,bs(Blocks.BARREL));set(-a+2,5,back,bs(Blocks.HAY_BLOCK));
        }
        void craftInterior(CraftProfile c,int a){
            var q=c.shape();int l=-a+1,r=a-1,back=d-2,hearth=a-2;
            // A central circulation aisle stays open. Work room is at ground
            // level, bedroom behind it or reached by the actual stairs.
            switch(role){
                case EDGE_COTTAGE,TOWNHOUSE->{workBench(hearth,1,back,Blocks.FURNACE);workBench(r,1,back-1,Blocks.CRAFTING_TABLE);set(r,1,2,bs(Blocks.BARREL));craftTable(c,l+1,1,3,-1);tradeLoot(r,1,back,"house_supplies");}
                case MERCHANT->{workBench(l,1,back,Blocks.CARTOGRAPHY_TABLE);workBench(l,1,back-1,Blocks.LECTERN);set(r,1,3,bs(Blocks.BARREL));set(r,1,4,bs(Blocks.BARREL));set(r,2,4,c.timberSlab());tradeLoot(r,1,back,"supply_crates");}
                case INN->{workBench(hearth,1,back,Blocks.SMOKER);for(int v=3;v<back-2;v+=3){craftTable(c,l+1,1,v,-1);if(a>=5&&(q.stories()==1||v>=8))craftTable(c,r-1,1,v,1);}set(r,1,back,bs(Blocks.BARREL));tradeLoot(l,1,back,"baker_goods");}
                case SMITHY->{workBench(hearth,1,back,Blocks.BLAST_FURNACE);workBench(r,1,back-1,Blocks.SMITHING_TABLE);workBench(r,1,back-2,Blocks.GRINDSTONE);set(r,1,2,oriented(bs(Blocks.ANVIL),1,0));set(r,1,3,bs(Blocks.CAULDRON));tradeLoot(r,1,back,"smith_stock");}
                case BAKERY->{workBench(hearth,1,back,Blocks.SMOKER);workBench(r,1,back-1,Blocks.FURNACE);set(r,1,3,bs(Blocks.BARREL));set(r,1,4,p.floor);set(r,2,4,bs(Blocks.CAKE));tradeLoot(r,1,back,"baker_goods");}
                case CARPENTER->{workBench(r,1,back,Blocks.FLETCHING_TABLE);workBench(r,1,back-1,Blocks.CRAFTING_TABLE);for(int v=2;v<=4;v++)set(r,1,v,axis(c.post(),0,1));tradeLoot(r-1,1,back,"woodworker_stock");}
                case POTTERY->{workBench(hearth,1,back,Blocks.FURNACE);workBench(r,1,back-1,Blocks.STONECUTTER);set(r,1,2,bs(Blocks.CLAY));set(r,1,3,bs(Blocks.CAULDRON));set(r,1,4,bs(Blocks.DECORATED_POT));tradeLoot(r,1,back,"potter_stock");}
                case FISHERY->{workBench(hearth,1,back,Blocks.SMOKER);for(int v=2;v<back-1;v++)set(r,1,v,bs(Blocks.BARREL));set(r,2,3,c.timberSlab());tradeLoot(r,1,back,"fishery_stock");}
                case WAREHOUSE->{for(int u:new int[]{l,r})for(int v=2;v<back;v+=2){set(u,1,v,bs(Blocks.BARREL));set(u,2,v,bs(Blocks.BARREL));}tradeLoot(l,1,back,"supply_crates");tradeLoot(r,1,back,"supply_crates");craftLoft(c,a);}
                case STABLE->{for(int v=3;v<back;v+=3){set(l,1,v,bs(Blocks.HAY_BLOCK));set(r,1,v,bs(Blocks.CAULDRON));set(l+1,1,v,p.fence);set(r-1,1,v,p.fence);}workBench(r,1,back,Blocks.COMPOSTER);tradeLoot(l,1,back,"baker_goods");craftLoft(c,a);}
                case GRANARY->{for(int u:new int[]{l,r})for(int v=2;v<back;v+=2){set(u,1,v,bs(Blocks.HAY_BLOCK));set(u,2,v,bs(Blocks.BARREL));}workBench(r,1,back,Blocks.COMPOSTER);tradeLoot(l,1,back,"baker_goods");craftLoft(c,a);}
                case CHAPEL->{for(int v=3;v<back-2;v+=3)for(int side:new int[]{-1,1})for(int u=2;u<=a-1;u++)set(side*u,1,v,face(c.timberStair(),0,1));set(0,1,back,c.masonry());workBench(0,2,back,Blocks.BREWING_STAND);workBench(l,1,back,Blocks.LECTERN);tallLamp(l,1,2);tallLamp(r,1,2);}
                case GUILDHALL->{workBench(r,1,back,Blocks.CARTOGRAPHY_TABLE);workBench(l,1,2,Blocks.LECTERN);for(int v=3;v<back-2;v+=3){set(r,1,v,bs(Blocks.BOOKSHELF));craftTable(c,l+1,1,v,-1);}set(0,1,back,c.masonry());set(0,2,back,bs(Blocks.BELL));tradeLoot(r,5,back,"supply_crates");}
                case BATHHOUSE->{for(int side:new int[]{-1,1})for(int v=3;v<back-1;v++){
                    set(side*1,1,v,c.masonry());set(side*(a-1),1,v,c.masonry());for(int u=2;u<a-1;u++)set(side*u,1,v,v==3||v==back-2?c.masonry():bs(Blocks.WATER));
                }workBench(hearth,1,back,Blocks.FURNACE);set(l,1,back,bs(Blocks.CAULDRON));}
                case WEAVER->{workBench(r,1,back,Blocks.LOOM);for(int v=2;v<=4;v++){set(r,1,v,bs(v%2==0?Blocks.WOOL.blue():Blocks.WOOL.red()));set(r,2,v,c.timberSlab());}tradeLoot(r-1,1,back,"weaver_stock");}
                case APOTHECARY->{workBench(r,1,back,Blocks.BREWING_STAND);set(r,1,back-1,bs(Blocks.CAULDRON));set(r,1,2,bs(Blocks.BOOKSHELF));for(int v=3;v<=5;v++){set(r,1,v,p.floor);set(r,2,v,bs(v==4?Blocks.POTTED_FERN:Blocks.FLOWER_POT));}tradeLoot(r-1,1,back,"apothecary_stock");}
                default->{}
            }
            if(resident&&BuildingUse.residential(role)){
                int h=q.stories()>1?5:1;bed(l,h,d-3);set(l,h,d-4,bs(Blocks.BARREL));
                if(q.stories()>1){set(r,h,d-3,bs(Blocks.BOOKSHELF));craftTable(c,l+1,h,1,-1);if(role==INN||role==MERCHANT||role==TOWNHOUSE){int up=q.stories()>2?9:5;bed(r,up,d-3);set(r,up,d-4,bs(Blocks.BARREL));}}
                lantern(l,h,2);villager(0,1,2);
                if(role==INN)villager(1,1,2);
            }
            // Ground-floor lighting sits on a post or hangs from a physically
            // existing floor/joist. Never puts a lamp on the stair landing.
            tallLamp(l,1,1);if(q.stories()>1)craftHangingLamp(0,3,2);
        }
        void craftInteriorDetail(CraftProfile c,int a){
            var q=c.shape();int l=-a+1,r=a-1;
            // Low usable racks at the room edge instead of random blocks in
            // the central aisle. Protect already placed work equipment/bed.
            if(resident&&BuildingUse.residential(role)){
                int v=Math.min(d-5,4);
                Block top=switch(role){case SMITHY->Blocks.IRON_BARS;case BAKERY->Blocks.CAKE;case CARPENTER->Blocks.OAK_TRAPDOOR;case POTTERY->Blocks.DECORATED_POT;case FISHERY->Blocks.BARREL;case WEAVER->Blocks.WOOL.blue();case APOTHECARY->Blocks.POTTED_FERN;default->Blocks.BOOKSHELF;};
                if(craftVacant(l,1,v)&&craftVacant(l,2,v)){
                    set(l,1,v,p.floor);set(l,2,v,top==Blocks.OAK_TRAPDOOR?p.shutter:bs(top));
                }
                int vv=Math.min(d-4,v+2);
                if(craftVacant(l,1,vv))set(l,1,vv,bs(Blocks.BARREL));
                if(craftVacant(l,2,vv))set(l,2,vv,c.timberSlab());
                if(q.stories()>1){
                    for(int story=1;story<q.stories();story++){
                        int h=story*4+1,back=d-2;
                        for(int u:new int[]{l,r}){
                            int z=Math.min(back-2,4);
                            if(craftVacant(u,h,z))set(u,h,z,bs(Blocks.BOOKSHELF));
                            if(craftVacant(u,h+1,z))set(u,h+1,z,c.timberSlab());
                        }
                    }
                }
            }
        }
        void craftUrban(){
            CraftProfile c=CraftProfile.choose(role,p,hash(role,w,d));UrbanProfile q=c.shape();int a=w/2;
            plate(-a,0,a,d-1,Math.min(34,q.wall()+13));craftPlinth(c,a);craftWalls(c,a);craftRoof(c,a);craftDormer(c,a);craftEntry(c,a);craftForecourt(c,a);craftFloors(c,a);craftInterior(c,a);craftInteriorDetail(c,a);
            craftAnnex(c,a);craftChimney(c,a);
            if(role==CHAPEL||role==GUILDHALL)richLandmarkTower(q,a);craftSnowRoof(c,a);
        }

        void richUrban(){
            UrbanProfile q=UrbanProfile.detailed(role,p,hash(role,w,d));
            int a=w/2,eave=q.wall()+1;
            plate(-a,0,a,d-1,Math.min(34,q.wall()+13));
            richBody(q,a);richFloors(q,a);
            richFacade(q,a);richRoof(q,a,eave);
            boolean oriel=hasHeroOriel(q,a);
            if(!oriel&&role!=CHAPEL&&role!=GUILDHALL)richWing(q,a);
            richInterior(q,a);
            if(role==CHAPEL||role==GUILDHALL)richLandmarkTower(q,a);
            else if(oriel)richHeroOriel(q,a);
            if(role==INN&&a>=5)richInnWing(q,a);
            richChimney(q,a,eave);
        }

        void farm(){
            int a=w/2;
            plate(-a,0,a,d-1,3);
            for(int v=0;v<d;v++)for(int u=-a;u<=a;u++){
                boolean edge= u==-a||u==a||v==0||v==d-1;
                if(edge){if(!(u==0&&v==0))set(u,1,v,p.fence);continue;}
                if(u==0)set(u,0,v,Blocks.WATER.defaultBlockState());
                else {
                    set(u,0,v,Blocks.FARMLAND.defaultBlockState().setValue(BlockStateProperties.MOISTURE,7));
                    BlockState crop=(u<0?Blocks.WHEAT:p==Palette.DESERT?Blocks.BEETROOTS:Blocks.CARROTS).defaultBlockState();
                    int age=(int)(hash(u,v,x)&3);
                    if(crop.hasProperty(BlockStateProperties.AGE_7))crop=crop.setValue(BlockStateProperties.AGE_7,4+age);
                    else if(crop.hasProperty(BlockStateProperties.AGE_3))crop=crop.setValue(BlockStateProperties.AGE_3,age);
                    set(u,1,v,crop);
                }
            }
            set(0,1,d-1,Blocks.COMPOSTER.defaultBlockState());set(a-1,1,0,p.foundation);lantern(a-1,2,0);
        }
        void market(){
            int a=w/2;plate(-a,0,a,d-1,5);
            for(int side:new int[]{-1,1}){
                int u=side*(a-1);
                for(int uu:new int[]{u-1,u+1})for(int v:new int[]{2,d-2})box(uu,1,v,uu,3,v,p.fence);
                for(int v=2;v<=d-2;v++)for(int uu=u-1;uu<=u+1;uu++)
                    set(uu,4,v,(v%2==0?Blocks.WOOL.white():side<0?Blocks.WOOL.red():Blocks.WOOL.blue()).defaultBlockState());
                for(int v=2;v<=d-2;v++)set(u+side,1,v,Blocks.BARREL.defaultBlockState());
                set(u,1,d-2,Blocks.COMPOSTER.defaultBlockState());lantern(u,2,d-2);
            }
            set(0,1,d-1,Blocks.BELL.defaultBlockState());
            chest(0,1,d-2);
        }
        void courtyard(){
            // Little paved water trough and bell at the heart of the public square.
            for(int u=-1;u<=1;u++)for(int v=-1;v<=1;v++){
                set(u,0,v,p.foundation);
                if(u!=0||v!=0)set(u,1,v,p.foundation);
            }
            set(0,1,0,Blocks.WATER.defaultBlockState());
            set(0,1,-2,p.foundation);set(0,2,-2,Blocks.BELL.defaultBlockState());
            lantern(-2,1,2);lantern(2,1,2);
        }
        void dock(){
            int a=w/2;
            for(int v=0;v<d;v++)for(int u=-a;u<=a;u++){
                boolean end=v>=d-3,edge=u==-a||u==a;
                if(!end&&edge)continue;
                if(v%3==0&&(u==-a+1||u==a-1)){
                    BlockPos q=global(u,0,v);footing(q.getX(),q.getY(),q.getZ(),13,p.log);
                }
                set(u,0,v,p.floor);
                if((end&&edge)||(v==d-1))set(u,1,v,p.fence);
            }
            for(int u:new int[]{-2,2}){
                set(u,1,d-2,Blocks.BARREL.defaultBlockState());lantern(u,2,d-2);
            }
            chest(0,1,d-2);
        }
        void tower(){
            int a=w/2, height=role==LIGHTHOUSE?16:11;
            plate(-a,0,a,d-1,height+5);
            for(int h=1;h<=height;h++){
                int edge=h>height-2?a-1:a;
                for(int v=a-edge;v<d-a+edge;v++)for(int u=-edge;u<=edge;u++)if(Math.abs(u)==edge||v==a-edge||v==d-a+edge-1){
                    BlockState s=role==LIGHTHOUSE?h>=height-3?Blocks.GLASS.defaultBlockState():h%6==2||h%6==3?Blocks.DYED_TERRACOTTA.red().defaultBlockState():Blocks.CALCITE.defaultBlockState():h>height-2?Blocks.GLASS.defaultBlockState():p.foundation;
                    set(u,h,v,s);
                }
            }
            door(0,1,0);
            for(int h=1;h<=height-1;h++)set(a-1,h,d-2,face(Blocks.LADDER.defaultBlockState(),-1,0));
            for(int h:new int[]{4,8}){window(0,h,0);window(0,h,d-1);}
            box(-a,height-4,0,a,height-4,d-1,p.floor);
            set(a-1,height-4,d-2,face(Blocks.LADDER.defaultBlockState(),-1,0));
            box(-a,height+1,0,a,height+1,d-1,p.slab);
            box(-a+1,height+2,1,a-1,height+2,d-2,p.roof);
            box(-1,height+3,a-1,1,height+3,a+1,p.slab);
            if(role==LIGHTHOUSE)for(int h=height-3;h<=height;h++)set(0,h,a,Blocks.SEA_LANTERN.defaultBlockState());
            else {set(0,height-3,a,Blocks.BELL.defaultBlockState());lantern(0,1,2);}
            chest(-a+1,1,d-2);
        }
    }
}
