import java.util.*;
import java.nio.file.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.state.properties.Property;
import com.google.gson.Gson;
public class VanillaDefaults {
 @SuppressWarnings({"unchecked","rawtypes"}) private static String value(Property a,Comparable v){return a.getName(v);}
 public static void main(String[]args) throws Exception {
    SharedConstants.tryDetectVersion(); Bootstrap.bootStrap();
    var out=new TreeMap<String,Map<String,String>>();
    for(var b:BuiltInRegistries.BLOCK){
        var state=b.defaultBlockState();var vals=new TreeMap<String,String>();
        state.getValues().forEach(v->vals.put(v.property().getName(),v.valueName()));
        if(!vals.isEmpty())out.put(BuiltInRegistries.BLOCK.getKey(b).getPath(),vals);
    }
    Files.writeString(Path.of(args[0]),new Gson().toJson(out));System.out.println(out.size());
 }
}
