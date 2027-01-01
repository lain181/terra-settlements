package dev.terrasettlements;
import java.util.*;
import java.lang.reflect.Field;
/** Compare every native template, generated mirror and named regional variant with the original mathematical rule. */
public class ApronEquivalence{
 public static void main(String[] args)throws Exception{
    net.minecraft.SharedConstants.tryDetectVersion();net.minecraft.server.Bootstrap.bootStrap();int templates=0;long points=0;
    for(String name:new String[]{"ALL","FINISHES"}){
        Field f=BlueprintCatalog.class.getDeclaredField(name);f.setAccessible(true);
        var map=(Map<?,?>)f.get(null);
        for(var val:map.values()){
            var b=(BlueprintCatalog.Blueprint)val;templates++;
            for(int u=-b.w/2-4;u<=b.w/2+4;u++)for(int v=-4;v<=b.d+2;v++){
                int min=3;
                for(int dz=-2;dz<=2;dz++)for(int dx=-2;dx<=2;dx++){int norm=Math.abs(dx)+Math.abs(dz);
                    if(norm<min&&b.floor(u+dx,v+dz))min=norm;}
                int actual=b.distanceToFloor(u,v);if(actual!=min)throw new AssertionError(b.id+" "+u+"/"+v+": "+min+" vs "+actual);
                points++;
            }
        }
    }
    System.out.println("APRON EQUIVALENCE PASSED templates="+templates+" samplePoints="+points);
 }
}
