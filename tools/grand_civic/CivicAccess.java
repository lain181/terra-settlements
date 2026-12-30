package dev.terrasettlements;

import java.nio.file.*;
import java.util.*;
import com.google.gson.Gson;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

/** Export the *placed* r0 solids with native state collision boxes for the optics
 * and circulation assays. No fabricated materials, no client data vendoring. */
public final class CivicAccess {
    record State(String name,Map<String,String> p,List<double[]> boxes,List<double[]> playerOpen) {}
    record Dump(String id,List<State> states,List<int[]> cells) {}
    static <T extends Comparable<T>>String prop(BlockState s,Property<T> p){return p.getName(s.getValue(p));}
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
        var dest=Path.of(args[0]);Files.createDirectories(dest);var gson=new Gson();
        for(var bp:BlueprintCatalog.all()){
            boolean baseline=args.length>1&&args[1].equals("baseline");
            if(bp.mirror || (baseline?!java.util.Set.of("v07_24_cathedral","v07_24_court","v07_24_palace","v07_24_exchange").contains(bp.id):!bp.id.startsWith("v07_24_atelier_")))continue;
            var p=SettlementPiece.blueprintBuilding(bp.roles[0],Palette.VALLEY,15,80,-1,bp.w,bp.d,0,654,false,new int[0],bp.id);
            var a=CraftAudit.construct(p,true);var states=new ArrayList<State>();var indices=new HashMap<String,Integer>();var cells=new ArrayList<int[]>();
            // Stable geometric order across JDKs. All positions are from native
            // postProcess; differences in neighbour-dependent collision get separate rows.
            var entries=new ArrayList<>(a.blocks().entrySet());entries.sort(Map.Entry.comparingByKey());
            for(var e:entries){var q=e.getKey();var s=e.getValue();if(s.isAir()||q.getY()<p.y)continue;
                var boxes=s.getCollisionShape(a.level(),q).toAabbs().stream().map(b->new double[]{b.minX,b.minY,b.minZ,b.maxX,b.maxY,b.maxZ}).toList();
                String sig=s.toString()+boxes.stream().map(Arrays::toString).toList();var idx=indices.get(sig);
                if(idx==null){idx=states.size();indices.put(sig,idx);var props=new TreeMap<String,String>();for(var prop:s.getProperties())props.put(prop.getName(),prop(s,prop));var stateName=BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath();
                    var interactive=s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock && !stateName.startsWith("iron_");
                    var opened=interactive?s.setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.OPEN,true).getCollisionShape(a.level(),q).toAabbs().stream().map(b->new double[]{b.minX,b.minY,b.minZ,b.maxX,b.maxY,b.maxZ}).toList():null;
                    states.add(new State(stateName,props,boxes,opened));}
                cells.add(new int[]{q.getX()-p.x,q.getY()-p.y,q.getZ()-p.z,idx});
            }
            // Every non-air authored input block physically survives piece rotation zero and clipping; no omitted roof/detail.
            for(int j=0;j<bp.blocks.length;j+=4){var c=CraftAudit.at(p,bp.blocks[j],bp.blocks[j+1],bp.blocks[j+2]);var s=a.blocks().get(c);var expect=bp.state(bp.blocks[j+3],0,Palette.VALLEY);if(s!=expect)throw new AssertionError(bp.id+" "+c+" "+s+" != "+expect);}
            Files.writeString(dest.resolve(bp.id+".json"),gson.toJson(new Dump(bp.id,states,cells)));System.out.println(bp.id+" "+cells.size()+" placed, "+states.size()+" resolved native shapes");
        }
    }
}
