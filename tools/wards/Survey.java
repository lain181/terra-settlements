package dev.terrasettlements;
import java.io.*;
import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;
public class Survey{
 public static void main(String[] args)throws Exception{
  for(String arg:args){
   var spec=arg.split(":");var palette=Palette.valueOf(spec[0]);long seed=Long.parseLong(spec[1]);
   boolean coast=palette==Palette.COAST||palette==Palette.ATLANTIC;
   SiteTerrain site=new SiteTerrain(){
    public Surface column(int x,int z){
     int h=80+(int)Math.floor((palette==Palette.ALPINE?.085:.023)*z+Math.sin(x/22.)*1.6);
     return coast && z>=33+(int)(4*Math.sin(x/26.))?new Surface(75,81):new Surface(h,h);
    }
    public boolean marine(int x,int y,int z){return coast&&column(x,z).wet();}
    public int maxY(){return 319;}
   };
   var result=testPlan(site,3,seed,0,coast?1:0,palette);if(result.isEmpty()){System.out.println("reject "+arg);continue;}
   int homes=0,local=0,other=0;var ids=new HashSet<String>();
   try(var f=new PrintWriter("build/"+palette+seed+".tsv")){
    for(var b:result.get().pieces()){
     if(b.cells!=null){for(int i=0;i<b.cells.length;i+=4)f.println(b.role+" "+b.cells[i]+" "+b.cells[i+1]+" "+b.cells[i+2]+" "+b.cells[i+3]+" 1 1 false -");continue;}
     f.println(b.role+" "+b.x+" "+b.y+" "+b.z+" "+b.r+" "+b.w+" "+b.d+" "+b.resident+" "+(b.blueprint.isEmpty()?"-":b.blueprint));
     if(b.resident){homes++;ids.add(b.blueprint);if(b.blueprint.startsWith("v22_"))local++;}else if(!BuildingUse.streetFixture(b.role))other++;
    }
   }
   System.out.println(arg+" houses "+homes+" local "+local+" distinct "+ids.size()+" public "+other+" gradient "+coreGradient(result.get(),site));
  }
 }
}
