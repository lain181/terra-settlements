package dev.terrasettlements;
import java.io.*;import java.util.*;import java.util.zip.*;
import net.minecraft.SharedConstants;import net.minecraft.server.Bootstrap;
/** QA: no plans generated or modified, use exact sampled terrain file and the matching jar's charter method. */
public class WardProjection {
 static long mix(long x){x^=x>>>30;x*=0xbf58476d1ce4e5b9L;x^=x>>>27;x*=0x94d049bb133111ebL;return x^(x>>>31);}static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
 public static void main(String[] args)throws Exception{SharedConstants.tryDetectVersion();Bootstrap.bootStrap();int x=Integer.parseInt(args[1]),z=Integer.parseInt(args[2]),tier=3,r=150;long seed=Long.parseLong(args[3]);Map<Long,SettlementPlan.Surface> data=new HashMap<>();boolean flat=args[0].equals("flat");if(!flat)try(var f=new BufferedReader(new InputStreamReader(new GZIPInputStream(new FileInputStream(args[0]))))){String s=f.readLine();while((s=f.readLine())!=null){String[] a=s.split("\t");data.put(key(Integer.parseInt(a[0]),Integer.parseInt(a[1])),new SettlementPlan.Surface(Integer.parseInt(a[2]),Integer.parseInt(a[3])));}}
 var terrain=new SettlementPlan.SiteTerrain(){public SettlementPlan.Surface column(int i,int j){return flat?new SettlementPlan.Surface(-61,-61):Objects.requireNonNull(data.get(key(i,j)));}public int maxY(){return 319;}public boolean marine(int x,int y,int z){return false;}};long id=mix(seed^key(x,z)^0x432510a04dc4bfa5L);
 for(int axis=0;axis<2;axis++){var h=SettlementHistory.inspect(terrain,x,z,tier,axis,Palette.VALLEY,id);int wet=0;for(int u=-72;u<=72;u+=18)for(int v=-72;v<=72;v+=18)if(terrain.column(x+SettlementPlan.rx(u,v,axis),z+SettlementPlan.rz(u,v,axis)).wet())wet++;
 System.out.println("QA_WARD "+axis+" "+h.origin()+" "+h.economy()+" "+h.charter()+" "+h.stages()+" "+wet);for(var w:SettlementHistory.Ward.values()){var a=switch(w){case OLD->h.oldTown();case CROFT->h.crofts();case EXCHANGE->h.exchange();case YARD->h.workyard();};System.out.println("QA_ANCHOR "+axis+" "+w+" "+(x+SettlementPlan.rx(a.u(),a.v(),axis))+" "+(z+SettlementPlan.rz(a.u(),a.v(),axis)));}}
 }
}
