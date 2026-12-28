package dev.terrasettlements;

// Standalone DEVELOPMENT ONLY exact Alpha16 base-height and biome resolver
// sampler, without generating the expensive spawn or changing saved worlds.
// Minecraft 26.3 plus the installed original Alpha16 jar are required.
import java.lang.reflect.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.*;
import net.minecraft.world.level.biome.*;
import net.minecraft.world.level.levelgen.*;
import net.minecraft.world.level.levelgen.structure.placement.*;
import dev.terraalpina.minecraft.AlpinaBiomeSource;
import dev.terraalpina.terrain.*;

public final class AlpinaAlpha16Scout {
    static final HolderOwner<Biome> owner=new HolderOwner<>(){};
    static Holder<Biome> h(String id){return Holder.Reference.createStandAlone(owner,ResourceKey.create(Registries.BIOME,Identifier.parse(id.indexOf(':')<0?"minecraft:"+id:id)));}
    static Object make(String c,Object... vals)throws Exception{var klass=Class.forName(c);for(var ct:klass.getDeclaredConstructors())if(ct.getParameterCount()==vals.length){ct.setAccessible(true);return ct.newInstance(vals);}throw new IllegalArgumentException(c);}
    static Object call(Object o,String name,Object... vals)throws Exception{for(var m:o.getClass().getDeclaredMethods())if(m.getName().equals(name)&&m.getParameterCount()==vals.length){m.setAccessible(true);return m.invoke(o,vals);}throw new IllegalArgumentException(name);}
    static AlpinaBiomeSource source(long seed)throws Exception{
        String a="dev.terraalpina.minecraft.AlpinaBiomeSource",r="dev.terraalpina.minecraft.AlpinaRegions";
        Object variety=make(r+"$SurfaceVariety",h("old_growth_birch_forest"),h("cherry_grove"),h("windswept_gravelly_hills"));
        Object surface=make(r+"$Surface",h("birch_forest"),h("flower_forest"),h("old_growth_pine_taiga"),h("windswept_forest"),h("snowy_slopes"),Optional.of(variety));
        Object cav=make(r+"$CaveVariety",h("terra_alpina:glowing_fungal_grottos"),h("terra_alpina:frost_vaults"),h("terra_alpina:basalt_reaches"));
        Object ug=make(r+"$Underground",h("terra_alpina:sunken_dunes"),h("terra_alpina:moss_terraces"),h("terra_alpina:amethyst_faults"),h("terra_alpina:underground_lakes"),h("terra_alpina:magma_calderas"),Optional.of(cav),Optional.of(h("deep_dark")));
        Object reg=make(r,surface,ug);
        Object lake=make(a+"$LakeBands",h("terra_alpina:lake_shelf"),h("terra_alpina:lake_shallows"),h("terra_alpina:lake_open"),h("terra_alpina:lake_deep"),h("terra_alpina:lake_basin"));
        Object land=make(a+"$LandscapePalette",h("cold_ocean"),h("deep_cold_ocean"),h("stony_shore"),h("river"),h("terra_alpina:volcanic_uplands"));
        var src=(AlpinaBiomeSource)make(a,WorldgenConfig.Quality.STANDARD,128,26,h("plains"),h("forest"),h("taiga"),h("meadow"),h("grove"),h("stony_peaks"),h("jagged_peaks"),h("river"),Optional.of(lake),Optional.of(reg),Optional.of(h("terra_alpina:scottish_highlands")),Optional.of(land));
        call(src,"bind",seed);
        return src;
    }
    record Site(int x,int z,int tier,double rank){}
    static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        long seed=Long.parseLong(args[0]);int radius=args.length>1?Integer.parseInt(args[1]):10,limit=args.length>2?Integer.parseInt(args[2]):18;
        var source=source(seed);var world=call(source,"world");var nativeTerrain=(TerrainGenerator)call(world,"terrain");
        var resolver=source.createResolver(null);
        var spread=new RandomSpreadStructurePlacement(33,12,RandomSpreadType.LINEAR,10387312);
        var sites=new ArrayList<Site>();
        for(int iz=-radius;iz<=radius;iz++)for(int ix=-radius;ix<=radius;ix++){
            var pos=spread.getPotentialStructureChunk(seed,ix*33,iz*33);
            var rng=new WorldgenRandom(new LegacyRandomSource(0));rng.setLargeFeatureSeed(seed,pos.x(),pos.z());
            int n=rng.nextInt(100),tier=n>=89?3:n>=68?2:n>=20?1:0;if(tier==3)continue;
            int x=pos.getMiddleBlockX(),z=pos.getMiddleBlockZ();
            double alpine=BiomeClimate.alpineWeight(seed,x,z),ocean=BiomeClimate.oceanWeight(seed,x,z);
            double rank=-Math.abs(alpine-.68)*8-ocean*8-Math.hypot(x,z)*.0001;
            if(ocean<.1&&alpine>=.15)sites.add(new Site(x,z,tier,rank));
        }
        sites.sort(Comparator.comparingDouble(Site::rank).reversed());
        int good=0,tested=0;
        for(var site:sites){
            var t=new SettlementPlan.SiteTerrain(){
                final Map<Long,SettlementPlan.Surface> cache=new HashMap<>();
                public SettlementPlan.Surface column(int x,int z){return cache.computeIfAbsent(key(x,z),k->{
                    var r=nativeTerrain.regionAt(x,z);int h=(int)Math.floor(r.heightAt(x,z));return new SettlementPlan.Surface(h,Math.max(h,r.waterAt(x,z)));});}
                public boolean marine(int x,int y,int z){return BiomeClimate.oceanWeight(seed,x,z)>.25;}
                public int maxY(){return 703;}
            };
            int y=t.ground(site.x,site.z);
            String biome=resolver.getNoiseBiome(QuartPos.fromBlock(site.x),QuartPos.fromBlock(y+1),QuartPos.fromBlock(site.z)).unwrapKey().orElseThrow().identifier().toString();
            var profile=AlpineSiting.inspect(t,site.x,site.z,site.tier,biome,63);
            if(profile!=AlpineSiting.Profile.NONE){
                System.out.printf("ALPHA16_EXACT_CANDIDATE %d %d %d %d %d %s %s%n",seed,site.tier,site.x,y,site.z,biome,profile);if(++good>=limit)break;
            }
            if(++tested%8==0)System.out.printf("ALPHA16_PROGRESS %d/%d accepted=%d%n",tested,sites.size(),good);
        }
        System.out.printf("ALPHA16_END seed=%d n=%d%n",seed,good);
    }
}
