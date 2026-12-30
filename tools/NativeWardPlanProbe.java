package dev.terrasettlements;
import java.io.*;import java.nio.file.*;import java.util.*;import java.util.zip.GZIPInputStream;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import static dev.terrasettlements.SettlementPlan.*;
/** Model-side geometric projection using actual native base heights; server
 * saved roofs can differ due to grading and mechanics. QA validates them. */
public class NativeWardPlanProbe {
 static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
 static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
 public static void main(String[] args)throws Exception{
    SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
    var root=Path.of(args[1]);Files.createDirectories(root);int cx=13784,cz=21784,w=301,r=150;long seed=12345;
    var c=new Surface[w*w];
    try(var br=new BufferedReader(new InputStreamReader(new GZIPInputStream(new FileInputStream(args[0]))))){
        br.readLine();String line;while((line=br.readLine())!=null){var a=line.split("\\s+");int i=(Integer.parseInt(a[0])-cx+r)+w*(Integer.parseInt(a[1])-cz+r);c[i]=new Surface(Integer.parseInt(a[2]),Integer.parseInt(a[3]));}
    }
    var site=new SiteTerrain(){
      public Surface column(int x,int z){return c[(z-cz+r)*w+x-cx+r];}
      public boolean marine(int x,int y,int z){return false;}public int maxY(){return 319;}
    };
    for(int axis:new int[]{1,0}){
      var start=System.nanoTime();var result=testPlanAt(site,cx,cz,3,seed,axis,0,Palette.VALLEY);
      var h=SettlementHistory.inspect(site,cx,cz,3,axis,Palette.VALLEY,mix(seed^key(cx,cz)^0x432510a04dc4bfa5L));
      try(var wr=Files.newBufferedWriter(root.resolve("axis"+axis+".tsv"))){
        wr.write("form "+result.map(p->p.form().toString()).orElse("EMPTY")+"\n");
        for(var e:List.of(h.oldTown(),h.exchange(),h.workyard(),h.crofts()))wr.write("anchor "+(cx+rx(e.u(),e.v(),axis))+" "+(cz+rz(e.u(),e.v(),axis))+"\n");
        if(result.isEmpty())continue;
        for(var b:result.get().pieces()){
          if(b.role==ROAD){for(int i=0;i<b.cells.length;i+=4)wr.write("road "+b.cells[i]+" "+b.cells[i+2]+"\n");continue;}
          if(b.role==TerrainWorks.FIELDS){for(int i=0;i<b.cells.length;i+=4)wr.write("field "+b.cells[i]+" "+b.cells[i+2]+"\n");continue;}
          if(BuildingUse.streetFixture(b.role)||b.role==DOCK||b.role==COURTYARD)continue;
          var bp=BlueprintCatalog.byId(b.blueprint);if(bp==null)continue;
          wr.write("plot "+b.x+" "+b.z+" "+b.w+" "+b.d+" "+b.r+" "+b.role+" "+b.resident+" "+b.blueprint+"\n");
          for(var p:bp.columns.entrySet()){
            int u=(int)(p.getKey()>>32),v=(int)(long)p.getKey();if(p.getValue()[1]<4)continue;
            wr.write("roof "+(b.x+rx(u,v,b.r))+" "+(b.z+rz(u,v,b.r))+"\n");
          }
        }
      }
      System.out.println("axis="+axis+" "+result.map(p->p.form()+" houses="+p.pieces().stream().filter(b->b.resident).count()).orElse("EMPTY")+" ms="+(System.nanoTime()-start)/1000000);
    }
 }
}
