package dev.terrasettlements;
import java.util.*;
import java.nio.file.*;
import com.google.gson.Gson;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
/** Exact generated planner polygons/cells, not a conceptual drawing. */
public class MorphologyAudit {
 static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
 static int rx(int u,int v,int r){return SettlementPlan.rx(u,v,r);}
 static int rz(int u,int v,int r){return SettlementPlan.rz(u,v,r);}
 static Map<String,Object> metrics(SettlementPlan.Result result,SettlementPlan.SiteTerrain terrain,int tier,int profile,long seed){
  var roads=new ArrayList<int[]>();var fields=new ArrayList<int[]>();var buildings=new ArrayList<Map<String,Object>>();
  var occupied=new LinkedHashSet<Long>();var roadKeys=new HashSet<Long>();var fieldKeys=new HashSet<Long>();
  var centers=new ArrayList<int[]>();var entrances=new ArrayList<int[]>();
  int cx=result.x(),cz=result.z();double extent=0;int homes=0,originals=0,contextual=0;
  for(var p:result.pieces()){
   if(p.role==SettlementPlan.ROAD||p.role==TerrainWorks.FIELDS){
    for(int i=0;i<p.cells.length;i+=4){var a=Arrays.copyOfRange(p.cells,i,i+4);if(p.role==SettlementPlan.ROAD){roads.add(a);roadKeys.add(key(a[0],a[2]));}else{fields.add(a);fieldKeys.add(key(a[0],a[2]));}}continue;
   }
   if(p.role==SettlementPlan.COURTYARD)continue;
   var bp=BlueprintCatalog.byId(p.blueprint);var cells=new ArrayList<int[]>();
   if(bp!=null){for(int[] f:bp.floor_mask){int x=p.x+rx(f[0],f[1],p.r),z=p.z+rz(f[0],f[1],p.r);cells.add(new int[]{x,z});occupied.add(key(x,z));extent=Math.max(extent,Math.hypot(x-cx,z-cz));}}
   else for(int u=-p.w/2;u<=p.w/2;u++)for(int v=0;v<p.d;v++){int x=p.x+rx(u,v,p.r),z=p.z+rz(u,v,p.r);cells.add(new int[]{x,z});occupied.add(key(x,z));extent=Math.max(extent,Math.hypot(x-cx,z-cz));}
   centers.add(new int[]{p.x+rx(0,p.d/2,p.r),p.z+rz(0,p.d/2,p.r)});entrances.add(new int[]{p.x,p.z});
   homes+=p.resident?1:0;originals+=bp!=null&&bp.original()?1:0;contextual+=bp!=null&&bp.contexts!=null&&bp.contexts.length>0?1:0;
   var b=new LinkedHashMap<String,Object>();b.put("role",p.role);b.put("x",p.x);b.put("y",p.y);b.put("z",p.z);b.put("w",p.w);b.put("d",p.d);b.put("rot",p.r);b.put("resident",p.resident);b.put("blueprint",p.blueprint);b.put("cells",cells);buildings.add(b);
  }
  int[] ringBuilt=new int[3],ringDry=new int[3],ringCenters=new int[3];
  double R=extent;int bound=(int)Math.ceil(R);
  for(int z=cz-bound;z<=cz+bound;z++)for(int x=cx-bound;x<=cx+bound;x++){
   double d=Math.hypot(x-cx,z-cz);if(d>R)continue;int ring=Math.min(2,(int)(d*3/R));
   long k=key(x,z);if(occupied.contains(k)){ringBuilt[ring]++;ringDry[ring]++;continue;}
   if(roadKeys.contains(k)||fieldKeys.contains(k))continue;var g=terrain.column(x,z);if(g.wet())continue;
   boolean dry=true;for(int[] f:new int[][]{{1,0},{-1,0},{0,1},{0,-1}}){var q=terrain.column(x+f[0],z+f[1]);if(q.wet()||Math.abs(q.ground()-g.ground())>2)dry=false;}
   if(dry)ringDry[ring]++;
  }
  for(int[] c:centers)ringCenters[Math.min(2,(int)(Math.hypot(c[0]-cx,c[1]-cz)*3/R))]++;
  double[] cover=new double[3];for(int i=0;i<3;i++)cover[i]=ringBuilt[i]/(double)Math.max(1,ringDry[i]);
  int aligned=0,maxRow=0;
  for(int[] a:entrances){int row=0,col=0;for(int[] b:entrances){row+=Math.abs(a[1]-b[1])<=1?1:0;col+=Math.abs(a[0]-b[0])<=1?1:0;}int m=Math.max(row,col);maxRow=Math.max(maxRow,m);if(m>=5)aligned++;}
  double[] sector=new double[8];for(int[] c:centers){double dx=c[0]-cx,dz=c[1]-cz;int a=(int)Math.floor((Math.atan2(dz,dx)+Math.PI)*4/Math.PI);sector[a&7]=Math.max(sector[a&7],Math.hypot(dx,dz));}
  var data=new LinkedHashMap<String,Object>();data.put("tier",tier);if(tier>=2)data.put("form",result.form());data.put("profile",profile);data.put("seed",seed);data.put("center",new int[]{cx,result.y(),cz});data.put("buildings",buildings);data.put("roads",roads);data.put("fields",fields);data.put("homeCount",homes);data.put("originals",originals);data.put("contextual",contextual);data.put("extent",R);data.put("ringCoverage",cover);data.put("ringCenters",ringCenters);data.put("ringDry",ringDry);data.put("ringBuilt",ringBuilt);data.put("alignedFraction",aligned/(double)Math.max(1,entrances.size()));data.put("maxRow",maxRow);data.put("sectorExtent",sector);
  return data;
 }
 public static void main(String[] args)throws Exception{
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  var out=Path.of(args[0]);Files.createDirectories(out);
  Gson gson=new Gson();
  for(int profile=0;profile<5;profile++){
   final int mode=profile;
   var terrain=new SettlementPlan.SiteTerrain(){
    public SettlementPlan.Surface column(int x,int z){
     int h=switch(mode){case 0->80;case 1->80+(int)Math.floor(z*.10+3*Math.sin(x/23.));case 2->80+(int)Math.floor(z*.08+2*Math.cos(x/27.));case 3->100+(int)Math.floor(z*.31+4*Math.sin(x/19.));default->82;};
     if(mode==2&&z>=42)return new SettlementPlan.Surface(65,84);
     if(mode==4&&x>=20&&x<=28)return new SettlementPlan.Surface(76,80);
     return new SettlementPlan.Surface(h,h);
    }
    public boolean marine(int x,int y,int z){return mode==2&&z>=42;}
    public int maxY(){return 703;}
   };
   for(int tier=0;tier<=3;tier++){
    for(long seed:new long[]{12345,73109}){
     var found=SettlementPlan.testPlan(terrain,tier,seed,0,mode==2?1:0,Palette.VALLEY);
     if(found.isEmpty()){System.out.println("rejected profile"+profile+" tier"+tier+" seed"+seed);continue;}
     var m=metrics(found.get(),terrain,tier,profile,seed);
     Files.writeString(out.resolve("p"+profile+"-t"+tier+"-s"+seed+".json"),gson.toJson(m));
     System.out.printf(Locale.ROOT,"p%d t%d s%d B%d H%d original%d contextual%d extent%.1f density %s centers %s aligned %.2f maxRow%d%n",profile,tier,seed,((List<?>)m.get("buildings")).size(),m.get("homeCount"),m.get("originals"),m.get("contextual"),m.get("extent"),Arrays.toString((double[])m.get("ringCoverage")),Arrays.toString((int[])m.get("ringCenters")),m.get("alignedFraction"),m.get("maxRow"));
    }
   }
  }
 }
}
