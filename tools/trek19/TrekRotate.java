import com.google.gson.*;
import com.mojang.serialization.*;
import java.util.*;
import java.nio.file.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.util.datafix.DataFixers;
import net.minecraft.util.datafix.fixes.References;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

/** Read source block IDs/properties only (never entity NBT). Apply Mojang's BLOCK_STATE
 * fixer 3337 -> current, then all four actual game rotations; fail unknown IDs/values. */
public class TrekRotate {
 static final Rotation[] ROT={Rotation.NONE,Rotation.CLOCKWISE_90,Rotation.CLOCKWISE_180,Rotation.COUNTERCLOCKWISE_90};
 static final Gson G=new Gson();
 static <T extends Comparable<T>> BlockState apply(BlockState s,Property<T> p,String value){return s.setValue(p,p.getValue(value).orElseThrow(()->new IllegalArgumentException(s+":"+p+"="+value)));}
 static <T extends Comparable<T>> String val(BlockState s,Property<T> p){return p.getName(s.getValue(p));}
 public static void main(String[] args)throws Exception{
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
  int version=SharedConstants.getCurrentVersion().dataVersion().version();
  JsonObject raw=JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonObject(),result=new JsonObject();var dfu=DataFixers.getDataFixer();int changed=0;
  for(var entry:raw.entrySet()){
   JsonObject orig=entry.getValue().getAsJsonObject();JsonObject fixed=dfu.update(References.BLOCK_STATE,new Dynamic<JsonElement>(JsonOps.INSTANCE,orig),3337,version).getValue().getAsJsonObject();
   String name=(fixed.has("id")?fixed.get("id"):fixed.get("Name")).getAsString();
   JsonObject properties=fixed.has("properties")?fixed.getAsJsonObject("properties"):fixed.has("Properties")?fixed.getAsJsonObject("Properties"):new JsonObject();
   Identifier code=Identifier.parse(name);if(!BuiltInRegistries.BLOCK.containsKey(code))throw new IllegalArgumentException("Unknown source block after DFU: "+orig+" -> "+fixed);
   BlockState base=BuiltInRegistries.BLOCK.getValue(code).defaultBlockState();
   for(var it:properties.entrySet()){
    Property<?> key=base.getBlock().getStateDefinition().getProperty(it.getKey());
    if(key==null)throw new IllegalArgumentException("Unknown property after DFU: "+orig+" -> "+fixed+" "+it.getKey());
    base=apply(base,key,it.getValue().getAsString());
   }
   if(!name.equals(orig.get("Name").getAsString()))changed++;
   JsonArray rotated=new JsonArray();
   for(Rotation rot:ROT){
    BlockState state=base.rotate(rot);JsonObject row=new JsonObject(),pr=new JsonObject();row.addProperty("Name",BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
    List<Property<?>> valid=new ArrayList<>(state.getProperties());valid.sort(Comparator.comparing(Property::getName));
    for(Property<?> p:valid)pr.addProperty(p.getName(),val(state,p));if(!valid.isEmpty())row.add("Properties",pr);rotated.add(row);
   }
   result.add(entry.getKey(),rotated);
  }
  Files.writeString(Path.of(args[1]),G.toJson(result)+"\n");
  System.out.println("Native "+version+" fixed and rotated "+result.size()+" unique source states, including "+changed+" renamed source-state variants.");
 }
}
