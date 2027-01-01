package dev.terrasettlements;
import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;
/** Same original key and values, including negative worlds and probes outside the normal envelope. */
public final class HeightTilesCheck {
 static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
 public static void main(String[] args){
  long comparisons=0,sums=0;int x=1256,z=-1424;var m=new HashMap<Long,Surface>();var n=new NativeHeights(x,z);
  for(int dz=-197;dz<=196;dz++)for(int dx=-196;dx<=197;dx++){
   int u=x+dx,v=z+dz,y=67+((dx*dx+dz*3+dx*dz)&63);
   if(n.get(u,v)!=null)throw new AssertionError("unseen coordinate populated");
   var s=new Surface(y,y+(dx&3));m.put(key(u,v),s);n.put(u,v,s);
  }
  for(int dz=196;dz>=-197;dz--)for(int dx=197;dx>=-196;dx--){
   int u=x+dx,v=z+dz;var s=m.get(key(u,v));if(n.get(u,v)!=s)throw new AssertionError("tile differs");comparisons++;
   if((dx&7)==0){var q=new Surface(-s.ground(),s.top()+1);n.put(u,v,q);if(n.get(u,v)!=q)throw new AssertionError("overwrite lost");m.put(key(u,v),q);comparisons++;}
  }
  int[] U=new int[8192],V=new int[8192];var rng=new Random(654);
  for(int i=0;i<U.length;i++){U[i]=x+rng.nextInt(259)-129;V[i]=z+rng.nextInt(259)-129;}
  long mapNs=Long.MAX_VALUE,tilesNs=Long.MAX_VALUE;
  for(int repeat=0;repeat<4;repeat++){
   long a=0,b=0,t=System.nanoTime();
   for(int rep=0;rep<24;rep++)for(int i=0;i<U.length;i++)a+=m.get(key(U[i],V[i])).ground();
   long ma=System.nanoTime()-t;t=System.nanoTime();
   for(int rep=0;rep<24;rep++)for(int i=0;i<U.length;i++)b+=n.get(U[i],V[i]).ground();
   long ti=System.nanoTime()-t;if(a!=b)throw new AssertionError();sums+=a+b;
   if(repeat>0){mapNs=Math.min(mapNs,ma);tilesNs=Math.min(tilesNs,ti);}
  }
  System.out.printf(Locale.ROOT,"HEIGHT_TILES_OK comparisons=%d checksum=%d map=%.1fms tiled=%.1fms per 196608 already cached coordinate queries (microbenchmark, not a game TPS claim)%n",comparisons,sums,mapNs/1e6,tilesNs/1e6);
 }
}
