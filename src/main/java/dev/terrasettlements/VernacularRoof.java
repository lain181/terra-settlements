package dev.terrasettlements;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;

/** Optional municipal roof tile supply for original street housing. Not a global block remapper.
 * IDs are serialized on newly planned pieces: old and incomplete saves keep their original finish.
 * The mask is the exact difference of two runs of our own builder using alternate PRIMARY roof materials.
 * Chimney brickwork, wood trim, glazing, setbacks, street furniture, monuments and imported builds are untouched. */
final class VernacularRoof {
    enum Tone {
        SOURCE(null,null,null), BRICK(Blocks.BRICKS,Blocks.BRICK_STAIRS,Blocks.BRICK_SLAB),
        SLATE(Blocks.DEEPSLATE_TILES,Blocks.DEEPSLATE_TILE_STAIRS,Blocks.DEEPSLATE_TILE_SLAB),
        SPRUCE(Blocks.SPRUCE_PLANKS,Blocks.SPRUCE_STAIRS,Blocks.SPRUCE_SLAB),
        PRISM(Blocks.DARK_PRISMARINE,Blocks.DARK_PRISMARINE_STAIRS,Blocks.DARK_PRISMARINE_SLAB),
        JUNGLE(Blocks.JUNGLE_PLANKS,Blocks.JUNGLE_STAIRS,Blocks.JUNGLE_SLAB);
        final Block full,stair,slab;Tone(Block block,Block stair,Block slab){full=block;this.stair=stair;this.slab=slab;}
        BlockState apply(BlockState source){if(this==SOURCE)return source;Block b=source.getBlock();Block target=b instanceof StairBlock?stair:b instanceof SlabBlock?slab:full;return target==b?source:target.withPropertiesOf(source);}
    }
    record Original(String finish,BitSet faces){}
    static final class Stock {
        static final Map<String,Original> ROOFS=load();
        static Map<String,Original> load(){
            var data=new HashMap<String,Original>();for(String file:List.of("roof-faces-36.tsv","roof-faces-37.tsv","roof-faces-38.tsv"))
                try(var in=VernacularRoof.class.getResourceAsStream("/assets/terra_settlements/"+file)){
                    if(in==null)throw new FileNotFoundException(file);
                    try(var r=new BufferedReader(new InputStreamReader(in,StandardCharsets.UTF_8))){String s;while((s=r.readLine())!=null){
                        if(s.isBlank()||s.charAt(0)=='#')continue;var c=s.split("\t");data.put(c[0],new Original(c[1],BitSet.valueOf(Base64.getDecoder().decode(c[2]))));}}
                }catch(IOException e){throw new UncheckedIOException(e);}
            return Map.copyOf(data);
        }
    }
    static Original original(String id){return id!=null&&(id.startsWith("v28_")||id.startsWith("v37_close_")||id.startsWith("v38_deep_close_"))?Stock.ROOFS.get(id):null;}
    private static long mix(long v){v^=v>>>30;v*=0xbf58476d1ce4e5b9L;v^=v>>>27;v*=0x94d049bb133111ebL;return v^(v>>>31);}
    static final Tone[] IDS=Tone.values();
    /** New starts: roof supplies belong to a coherent 24-block quarter, not a random
     * individual address. The oldest centre is slate-heavy; terracotta/brick roofs
     * define the trading wards, with brown timber farther out. Every pre-existing
     * numeric finish remains valid in saved NBT; owner-selected originals retain
     * the exact roof material visible in the approved atlas. */
    static int choose(String region,long city,int dx,int dz,String id){
        if(id==null||(!id.startsWith("v28_")&&!id.startsWith("v37_close_")&&!id.startsWith("v38_deep_close_"))||region.equals("sun"))return 0;
        String base=FavoriteArchitecture.base(id);
        if(FavoriteArchitecture.EXACT.contains(base)||base.startsWith("v28_pine_")||base.startsWith("v28_row_pine_"))return 0;
        int sx=(int)(city&15),sz=(int)((city>>>4)&15),a=Math.floorDiv(dx+sx,24),b=Math.floorDiv(dz+sz,24);
        int cx=a*24+12-sx,cz=b*24+12-sz;long seed=mix(city^0x69726177L^((long)a<<32)^(b&0xffffffffL));
        // Quarter-wide jitter avoids a perfect annulus or a checkerboard of roofs.
        int distance=(int)Math.hypot(cx,cz)+(int)(seed&15)-7;
        if(distance<42)return Tone.SLATE.ordinal();
        if(distance>=84)return Tone.SPRUCE.ordinal();
        long n=mix(city^0x71557db897L);int sector=(n&1)==0?cx+cz/2:cz-cx/2;
        Tone primary=switch(region){
            case "guild","quay","lagoon" -> sector>=-16?Tone.BRICK:Tone.SLATE;
            case "crest","pine" -> sector>=-16?Tone.SPRUCE:Tone.SLATE;
            default -> Tone.SOURCE;};return primary.ordinal();
    }
    static int saved(int n){return n>0&&n<IDS.length?n:0;}
}
