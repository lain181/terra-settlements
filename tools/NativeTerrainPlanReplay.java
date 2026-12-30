package dev.terrasettlements;
import java.io.*;import java.nio.file.*;import java.util.*;import java.util.zip.GZIPInputStream;
import net.minecraft.SharedConstants;import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;
/**
 * Replay unmodified 301x301 height tiles captured by a read-only native survey.
 * Inputs must ALREADY satisfy distribution/biome/catchment; no 3-D substrate
 * is available here, so only the real game's StructureStart can certify a site.
 */
public class NativeTerrainPlanReplay {
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        long seed=Long.parseLong(args[0]);
        for(String file:Arrays.copyOfRange(args,1,args.length)){
            int r=150,w=301;var name=Path.of(file).getFileName().toString().split("[_.]");
            int cx=Integer.parseInt(name[1]),cz=Integer.parseInt(name[2]);int[] g=new int[w*w],t=new int[w*w];Arrays.fill(g,Integer.MIN_VALUE);
            try(var br=new BufferedReader(new InputStreamReader(new GZIPInputStream(new FileInputStream(file))))){
                br.readLine();String line;while((line=br.readLine())!=null){String[] a=line.split("\\s+");int i=(Integer.parseInt(a[0])-cx+r)+w*(Integer.parseInt(a[1])-cz+r);g[i]=Integer.parseInt(a[2]);t[i]=Integer.parseInt(a[3]);}
            }
            var terrain=new SiteTerrain(){
                public Surface column(int x,int z){
                    if(Math.abs(x-cx)>r||Math.abs(z-cz)>r)throw new AssertionError("query outside native tile "+x+" "+z);
                    int i=(z-cz+r)*w+x-cx+r;if(g[i]==Integer.MIN_VALUE)throw new AssertionError("missing column");
                    return new Surface(g[i],t[i]);
                }
                public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}
                public boolean openPlain(int x,int y,int z){return true;} // externally checked by native scout; see above
            };
            for(int axis=0;axis<2;axis++){
                long start=System.nanoTime();var result=testPlanAt(terrain,cx,cz,3,seed,axis,0,Palette.VALLEY);
                int homes=0,plots=0;var landmarks=new ArrayList<String>();
                if(result.isPresent())for(var b:result.get().pieces()){
                    if(b.resident)homes++;if(b.cells==null&&!BuildingUse.streetFixture(b.role)&&b.role!=COURTYARD)plots++;
                    if(b.blueprint.startsWith("v07_24_"))landmarks.add(b.blueprint+"@"+b.x+","+b.y+","+b.z);
                }
                System.out.printf("native-tile seed=%d x=%d z=%d axis=%d form=%s households=%d occupied/public=%d grand-monuments=%s ms=%d%n",seed,cx,cz,axis,result.map(v->v.form().name()).orElse("NO_START"),homes,plots,landmarks,(System.nanoTime()-start)/1000000);System.out.flush();
            }
        }
    }
}
