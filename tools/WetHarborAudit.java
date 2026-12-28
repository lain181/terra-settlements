package dev.terrasettlements;
import java.util.*;
import java.lang.reflect.Proxy;
import java.lang.reflect.InvocationHandler;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import static dev.terrasettlements.SettlementPlan.*;
public class WetHarborAudit {
  static int u(SettlementPiece p,BlockPos q){return rx(q.getX()-p.x,q.getZ()-p.z,(-p.r)&3);}
  static int v(SettlementPiece p,BlockPos q){return rz(q.getX()-p.x,q.getZ()-p.z,(-p.r)&3);}
  static int floor(SettlementPiece p,BlockPos q){return p.y-1-(v(p,q)>=1?1+Math.floorMod(u(p,q)*11+v(p,q)*7,12):0);}
  static BlockState base(SettlementPiece p,BlockPos q){return q.getY()<=floor(p,q)?Blocks.STONE.defaultBlockState():q.getY()<p.y&&v(p,q)>=1?Blocks.WATER.defaultBlockState():Blocks.AIR.defaultBlockState();}
  static void need(boolean b,String why){if(!b)throw new AssertionError(why);}
  static Map<BlockPos,BlockState> place(SettlementPiece p,boolean chunked){
     var blocks=new HashMap<BlockPos,BlockState>();
     var entities=new HashMap<BlockPos,BlockEntity>();
     var level=(WorldGenLevel)Proxy.newProxyInstance(WetHarborAudit.class.getClassLoader(),new Class<?>[]{WorldGenLevel.class},(proxy,m,a)->switch(m.getName()){
       case "getBlockState"->{BlockPos q=(BlockPos)a[0];yield blocks.getOrDefault(q,base(p,q));}
       case "getFluidState"->{BlockPos q=(BlockPos)a[0];yield blocks.getOrDefault(q,base(p,q)).getFluidState();}
       case "getBlockEntity"->entities.get(a[0]);
       case "isOutsideBuildHeight"->false;
       case "getMinY"->-64;case "getHeight"->768;case "getMaxY"->703;case "isEmptyBlock"->{BlockPos q=(BlockPos)a[0];yield blocks.getOrDefault(q,base(p,q)).isAir();}
       case "setBlock"->{BlockPos q=((BlockPos)a[0]).immutable();BlockState s=(BlockState)a[1];blocks.put(q,s);if(s.hasBlockEntity()&&s.getBlock() instanceof EntityBlock block){var e=block.newBlockEntity(q,s);if(e!=null)entities.put(q,e);}else entities.remove(q);yield true;}
       default->{if(m.isDefault())yield InvocationHandler.invokeDefault(proxy,m,a);throw new UnsupportedOperationException(m.toString());}
     });
     var b=p.getBoundingBox();
     if(chunked){for(int x=b.minX()>>4;x<=b.maxX()>>4;x++)for(int z=b.minZ()>>4;z<=b.maxZ()>>4;z++)
       p.postProcess(level,null,null,null,new BoundingBox(x*16,b.minY(),z*16,x*16+15,b.maxY(),z*16+15),null,null);}
     else p.postProcess(level,null,null,null,b,null,null);
     return blocks;
  }
  public static void main(String[] args){
    SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
    int cases=0,pileCells=0,wetLadders=0,safeShallow=0;
    for(var bp:BlueprintCatalog.all())if(bp.role(DOCK))for(int r=0;r<4;r++){
      var p=SettlementPiece.blueprintBuilding(DOCK,Palette.COAST,15,80,-1,bp.w,bp.d,r,200L,false,null,bp.id);
      var changes=place(p,true);
      need(changes.equals(place(p,false)),"chunked mismatch "+bp.id+" rot="+r);
      for(var e:changes.entrySet()){
        BlockPos q=e.getKey();BlockState s=e.getValue();
        if(q.getY()>=p.y)continue;
        need(q.getY()>floor(p,q),"seabed changed "+bp.id+" pos="+q);
        if(s.is(Blocks.STRIPPED_SPRUCE_LOG)){
          need(bp.floor(u(p,q),v(p,q)),"unexpected solid in open berth "+q);
          pileCells++;
        }else if(s.is(Blocks.LADDER)){
          need(s.getValue(BlockStateProperties.WATERLOGGED),"dry submerged ladder "+q);
          wetLadders++;
        }else throw new AssertionError("water overwritten by "+s);
      }
      for(int[] f:bp.floor_mask)if(f[1]>=1){
        BlockPos q=new BlockPos(p.x+rx(f[0],f[1],r),p.y,p.z+rz(f[0],f[1],r));
        for(int y=p.y-1;y>floor(p,q);y--)need(changes.getOrDefault(q.atY(y),base(p,q.atY(y))).is(Blocks.STRIPPED_SPRUCE_LOG),"missing pile "+q.atY(y));
      }
      for(int i=0;i<bp.blocks.length;i+=4){
        int x=bp.blocks[i],y=bp.blocks[i+1],z=bp.blocks[i+2];var s=bp.state(bp.blocks[i+3],r,p.p);
        if(y<0&&s.is(Blocks.LADDER)){
          BlockPos q=new BlockPos(p.x+rx(x,z,r),p.y+y,p.z+rz(x,z,r));
          if(q.getY()<=floor(p,q)){need(!changes.containsKey(q),"shallow bottom ladder overwrites ground");safeShallow++;}
        }
      }
      cases++;
    }
    System.out.printf("WET cases=%d pile-cell support=%d submerged ladder=%d shallow ladder skipped=%d seabed modifications=0 open berth solid fills=0 chunked mismatches=0%n",cases,pileCells,wetLadders,safeShallow);
  }
}
