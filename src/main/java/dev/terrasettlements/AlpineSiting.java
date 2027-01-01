package dev.terrasettlements;

import java.util.Arrays;
import java.util.Set;

/** Read-only evidence for author-map architecture. No biome, elevation,
 * terrain or saved settlement IDs are changed by classifying a site. */
final class AlpineSiting {
    enum Profile { NONE, MOUNTAIN, SNOWY_MOUNTAIN;
        boolean allows(String id) {return this!=NONE && switch(FavoriteArchitecture.base(id)){
            // Fixed source snow belongs to the cold climate, not summer meadows.
            case "v19_trek_snow_cottage" -> this==SNOWY_MOUNTAIN;
            case "v19_trek_plains_cottage" -> this==MOUNTAIN;
            case "v19_trek_spruce_cottage", "v19_trek_explorer_cabin", "v19_trek_church", "v19_trek_wooden_manor" -> true;
            default -> false;
        };}
    }
    interface Terrain {int ground(int x,int z);int top(int x,int z);}
    private static final Set<String> COLD=Set.of("grove","snowy_slopes","snowy_taiga");
    private static final Set<String> COOL=Set.of("windswept_hills","windswept_forest","windswept_gravelly_hills","meadow","taiga","old_growth_pine_taiga","old_growth_spruce_taiga");
    private static final Set<String> TEMPERATE=Set.of("plains","forest","flower_forest","birch_forest","old_growth_birch_forest");
    private static final int[][] RING={{1,0},{1,1},{0,1},{-1,1},{-1,0},{-1,-1},{0,-1},{1,-1}};
    static boolean author(String id){return id!=null&&id.startsWith("v19_trek_");}
    static boolean large(int w,int d,int height){return w>=23||d>=25||height>=28;}
    static Profile inspect(Terrain t,int x,int z,int tier,String id,int sea){
        if(tier<0||tier>2||id==null||!id.startsWith("minecraft:")||t.ground(x,z)<t.top(x,z))return Profile.NONE;
        var name=id.substring(10);boolean cold=COLD.contains(name),cool=COOL.contains(name);
        if(!cold&&!cool&&!TEMPERATE.contains(name))return Profile.NONE;
        int y=t.ground(x,z);if(y-sea<32)return Profile.NONE;
        int[] near=new int[9],far=new int[17];near[0]=far[0]=y;int nn=1,nf=1;int deepDry=0;
        for(var d:RING){
            int a=x+18*d[0],b=z+18*d[1],g=t.ground(a,b);
            if(t.top(a,b)<=g)near[nn++]=g;
            for(int radius:new int[]{50,90}){
                a=x+radius*d[0];b=z+radius*d[1];g=t.ground(a,b);
                if(t.top(a,b)<=g){far[nf++]=g;if(g>=y+13)deepDry++;}
            }
        }
        Arrays.sort(near,0,nn);Arrays.sort(far,0,nf);
        int inner=near[nn-1]-near[0],outer=far[nf-1]-far[0];
        // A habitable dry bench near real mountains, not an altitude label.
        if(nn<7||nf<9||inner>17||outer<((cold||cool)?24:34)||!(deepDry>=2||far[nf/5]<=y-20&&far[nf-3]>=sea+60))return Profile.NONE;
        return cold?Profile.SNOWY_MOUNTAIN:Profile.MOUNTAIN;
    }
    /** The exact author's land envelope must be dry and relatively level.
     * Monumental sites may not be rescued by huge artificial plinths or a
     * terrain cut across a valley; refuse them entirely instead. */
    static boolean safeColumn(int floor,int ground,int top,boolean large,boolean skirt){
        int fill=floor-ground,cut=ground-floor;
        return top<=ground&&fill<=(large?3:5)&&cut<=(skirt?2:1);
    }
    private AlpineSiting(){}
}
