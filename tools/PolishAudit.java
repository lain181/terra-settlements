package dev.terrasettlements;
import java.io.*;import java.nio.file.*;import java.util.*;import java.util.zip.GZIPInputStream;
import net.minecraft.SharedConstants;import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;
public final class PolishAudit{
    static final int C=13784,Z=21784;
    static String report(Result r){
        Set<String> ids=new HashSet<>(),rawIds=new HashSet<>();Map<String,Integer> copies=new HashMap<>();
        long[] covered=new long[4],resCovered=new long[4],area=new long[4];int[] doors=new int[4];
        var footprint=new HashSet<Long>();var occupiedResidence=new HashSet<Long>();
        for(var b:r.pieces()){
            if(b.resident){var q=BlueprintCatalog.byId(b.blueprint);String base=q==null?b.blueprint:q.archetype().replace("v22_row_","v22_");ids.add(base);rawIds.add(b.blueprint);copies.merge(base,1,Integer::sum);doors[ring(b.x,b.z)]++;}
            var bp=BlueprintCatalog.byId(b.blueprint);
            if(bp==null||BuildingUse.streetFixture(b.role))continue;
            // Roofed physical columns, excluding exposed single floor pads.
            for(var p:bp.columns.entrySet()){
                if(p.getValue()[1]<3)continue;
                int u=(int)(p.getKey()>>32),v=(int)(long)p.getKey();int x=b.x+rx(u,v,b.r),z=b.z+rz(u,v,b.r);
                long k=((long)x<<32)^(z&0xffffffffL);footprint.add(k);if(b.resident)occupiedResidence.add(k);
            }
        }
        for(long p:footprint)covered[ring((int)(p>>32),(int)p)]++;for(long p:occupiedResidence)resCovered[ring((int)(p>>32),(int)p)]++;
        for(int x=C-145;x<=C+145;x++)for(int z=Z-145;z<=Z+145;z++)if(Math.hypot(x-C,z-Z)<145)area[ring(x,z)]++;
        var pct=new double[4];var residentialPct=new double[4];for(int i=0;i<4;i++){pct[i]=100.0*covered[i]/area[i];residentialPct[i]=100.0*resCovered[i]/area[i];}
        return r.form()+" homes="+Arrays.stream(doors).sum()+" raw="+rawIds.size()+" physical-series="+ids.size()+" maxCopies="+copies.values().stream().mapToInt(i->i).max().orElse(0)+" doors="+Arrays.toString(doors)+" roof-density="+Arrays.toString(pct)+" residential-density="+Arrays.toString(residentialPct);
    }
    static int ring(int x,int z){double r=Math.hypot(x-C,z-Z);return r<32?0:r<65?1:r<95?2:3;}
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        int[] g=new int[301*301],t=new int[g.length];Arrays.fill(g,Integer.MIN_VALUE);
        try(var br=new BufferedReader(new InputStreamReader(new GZIPInputStream(new FileInputStream(args[0]))))){
            br.readLine();String line;while((line=br.readLine())!=null){String[] a=line.split("\\s+");int i=(Integer.parseInt(a[0])-C+150)+301*(Integer.parseInt(a[1])-Z+150);g[i]=Integer.parseInt(a[2]);t[i]=Integer.parseInt(a[3]);}
        }
        var site=new SiteTerrain(){
            public Surface column(int x,int z){int i=(z-Z+150)*301+x-C+150;return new Surface(g[i],t[i]);}
            public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}
        };
        for(int axis:new int[]{1,0}){long start=System.nanoTime();var p=testPlanAt(site,C,Z,3,12345,axis,0,Palette.VALLEY);System.out.println("axis="+axis+" "+p.map(PolishAudit::report).orElse("declined")+" ms="+(System.nanoTime()-start)/1000000);}
    }
}
