package dev.terrasettlements;
import java.io.*;
import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;
/** Placement fixture at chunk centre (10,10) with real world-seed mixing.
 * The surface and the biome are synthetic, not game coordinates. */
public class CapitalSurvey {
 static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}
 static boolean selected(long seed,int x,int z){
  long key=((long)x<<32)^(z&0xffffffffL);
  return Math.floorMod(mix(mix(seed^key^0x432510a04dc4bfa5L)^0x7a51d36bL),8)==0;
 }
 public static void main(String[] args)throws Exception{
  int q=0;var seeds=new ArrayList<Long>();
  for(long s=1;s<=10000;s++)if(selected(s,168,168)){q++;if(seeds.size()<12)seeds.add(s);}
  System.out.println(q+" of 10000 rolled, first "+seeds);
  for(String tag:args){
   String[] spec=tag.split("_");int index=Integer.parseInt(spec[1]);
   int x0=spec[0].equals("edge")?8:168,z0=168;
   long seed=seeds.get(index);
   if(spec[0].equals("edge"))while(!selected(seed,x0,z0))seed++;
   if(spec[0].equals("ordinary"))while(selected(seed,x0,z0))seed++;
   boolean coast=spec[0].equals("coast");
   SiteTerrain site=new SiteTerrain(){
    public Surface column(int wx,int wz){
     int x=wx-x0,z=wz-z0;
     if(spec[0].equals("water")&&Math.abs(x-80)<=3||coast&&z>35)return new Surface(73,81);
     int h=80+(int)Math.floor(z*(spec[0].equals("steep")?.085:.016)+1.35*Math.sin(x/22.));
     return new Surface(h,h);
    }
    public boolean marine(int x,int y,int z){return coast&&column(x,z).wet();}
    public int maxY(){return spec[0].equals("ceiling")?159:319;}
   };
   var palette=spec[0].equals("snow")?Palette.SNOW:Palette.VALLEY;
   var result=testPlanAt(site,x0,z0,3,seed,index%2,coast?1:0,palette);
   if(result.isEmpty()){if(spec[0].equals("plain"))throw new AssertionError(tag+" rejected");System.out.println(tag+" rejected");continue;}
   var counts=new TreeMap<Integer,Integer>();int homes=0,farms=0,fields=0;boolean special=false,hasParts=false;
   try(var f=new PrintWriter("build/"+tag+".tsv")){
    for(var b:result.get().pieces()){
     var box=b.getBoundingBox();
     if(spec[0].equals("plain") &&
        (Math.abs((box.minX()>>4)-(x0>>4))>8||Math.abs((box.maxX()>>4)-(x0>>4))>8||
         Math.abs((box.minZ()>>4)-(z0>>4))>8||Math.abs((box.maxZ()>>4)-(z0>>4))>8))
         throw new AssertionError("chunk range "+tag+" "+b.blueprint);
     if(b.blueprint.startsWith("v07_24_")){
       var model=BlueprintCatalog.byId(b.blueprint);
       if(b.y+model.height>box.maxY()||b.y+model.height>site.maxY())throw new AssertionError("top "+b.blueprint);
     }
     if(b.cells!=null){
      for(int i=0;i<b.cells.length;i+=4)f.println(b.role+" "+(b.cells[i]-x0)+" "+b.cells[i+1]+" "+(b.cells[i+2]-z0)+" "+b.cells[i+3]+" 1 1 false -");
      if(b.role==30)fields+=b.cells.length/4;
      continue;
     }
     f.println(b.role+" "+(b.x-x0)+" "+b.y+" "+(b.z-z0)+" "+b.r+" "+b.w+" "+b.d+" "+b.resident+" "+(b.blueprint.isEmpty()?"-":b.blueprint));
     if(b.resident)homes++;
     if(b.blueprint.contains("_croft_"))farms++;
     hasParts|=b.blueprint.startsWith("v07_23_")||b.blueprint.startsWith("v07_24_");
     special|=b.blueprint.equals("v07_24_cathedral");
     counts.merge(b.role,1,Integer::sum);
    }
   }
   System.out.println(tag+" "+seed+" capital="+special+" homes="+homes+" crofts="+farms+" fields="+fields+" gradient="+coreGradient(result.get(),site)+" "+counts);
   if(hasParts!=special||special!=spec[0].equals("plain"))throw new AssertionError(tag);
  }
 }
}
