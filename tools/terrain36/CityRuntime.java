package dev.terrasettlements;
import java.util.*;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import static dev.terrasettlements.SettlementPlan.*;
/** Dedicated Fabric GameTest, on the ordinary noise generator. Only the small QA add-on loads this class. */
public final class CityRuntime implements ModInitializer {
  public void onInitialize(){ServerLifecycleEvents.SERVER_STARTED.register(server->{
    try{
      var w=server.overworld();var src=w.getChunkSource();long seed=w.getSeed();
      int x=Integer.getInteger("terra.qa.cx",seed==654?1245:338),z=Integer.getInteger("terra.qa.cz",seed==654?-207:-1414);
      int cx=Math.floorDiv(x,16),cz=Math.floorDiv(z,16);long started=System.nanoTime();
      for(int r=0;r<=2;r++)for(int dx=-r;dx<=r;dx++)for(int dz=-r;dz<=r;dz++){
        if(Math.max(Math.abs(dx),Math.abs(dz))!=r)continue;
        var chunk=src.getChunk(cx+dx,cz+dz,ChunkStatus.STRUCTURE_STARTS,true);
        for(var start:chunk.getAllStarts().values()){
          var lots=start.getPieces().stream().filter(p->p instanceof SettlementPiece).map(p->(SettlementPiece)p).filter(p->p.resident).toList();
          if(lots.size()<8)continue;
          var roles=new TreeSet<Integer>();var ids=new HashSet<String>();
          for(var p:start.getPieces())if(p instanceof SettlementPiece b){roles.add(b.role);if(!b.blueprint.isBlank())ids.add(b.blueprint);}
          if(start.getPieces().stream().noneMatch(p->p instanceof Reliquary))throw new AssertionError("lore route absent");
          int mnX=99999999,mxX=-99999999,mnZ=mnX,mxZ=mxX;
          for(var b:lots){mnX=Math.min(mnX,b.x);mxX=Math.max(mxX,b.x);mnZ=Math.min(mnZ,b.z);mxZ=Math.max(mxZ,b.z);}
          // Export the *actual* selected StructureStart; not an artist's render.
          try(var f=java.nio.file.Files.newBufferedWriter(java.nio.file.Path.of("generated-plan.tsv"))){
            int ox=16*(cx+dx)+8,oz=16*(cz+dz)+8;
            for(var p:start.getPieces())if(p instanceof SettlementPiece b){
              if(b.role==ROAD||b.role==TerrainWorks.FIELDS){
                for(int j=0;j<b.cells.length;j+=4)f.write(b.role+" "+(b.cells[j]-ox)+" "+b.cells[j+1]+" "+(b.cells[j+2]-oz)+" 0 0 0 0 - "+b.cells[j+3]+"\n");
              }else f.write(b.role+" "+(b.x-ox)+" "+b.y+" "+(b.z-oz)+" "+b.r+" "+b.w+" "+b.d+" "+(b.resident?1:0)+" "+(b.blueprint.isBlank()?"-":b.blueprint)+" 0\n");
            }
          }
          if(Boolean.getBoolean("terra.qa.surface")){
            int ox=16*(cx+dx)+8,oz=16*(cz+dz)+8;
            var generator=src.getGenerator();var noise=src.getGeneratorState().randomState();
            try(var f=java.nio.file.Files.newBufferedWriter(java.nio.file.Path.of("terrain-grid8.tsv"))){
              f.write("dx dz ocean_floor surface\n");
              for(int rz=-128;rz<=128;rz+=8)for(int rx=-128;rx<=128;rx+=8){
                int floor=generator.getBaseHeight(ox+rx,oz+rz,net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR_WG,w,noise)-1;
                int top=generator.getBaseHeight(ox+rx,oz+rz,net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE_WG,w,noise)-1;
                f.write(rx+" "+rz+" "+floor+" "+top+"\n");
              }
            }
          }
          // Verify geometry-safe roof finish on genuine FULL chunks, not a render or an injected fake world.
          var tail=new java.util.TreeMap<String,Integer>();var beforeRoof=new java.util.TreeMap<String,Integer>();
          var codec=net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext.fromLevel(w);int physical=0,touched=0;
          for(var b:lots){var original=VernacularRoof.original(b.blueprint);if(original==null)continue;String from=original.finish();beforeRoof.merge(from,1,Integer::sum);
            String after=b.roofFinish!=0?VernacularRoof.IDS[b.roofFinish].name():from;tail.merge(after,1,Integer::sum);if(b.roofFinish==0)continue;touched++;
            var tag=b.createTag(codec);var recovered=new SettlementPiece(codec,tag);if(recovered.roofFinish!=b.roofFinish)throw new AssertionError("roof finish lost in save");
            tag.remove("RoofFinish36");if(new SettlementPiece(codec,tag).roofFinish!=0)throw new AssertionError("an old save changed finish");
            if(physical>=6)continue;var bp=BlueprintCatalog.byId(b.blueprint);var tone=VernacularRoof.IDS[b.roofFinish];int sampled=0;
            for(int j=original.faces().nextSetBit(0);j>=0;j=original.faces().nextSetBit(j+1)){
                int k=j*4,u=bp.blocks[k],h=bp.blocks[k+1],v=bp.blocks[k+2];var source=bp.state(bp.blocks[k+3],b.r,b.p);var target=tone.apply(source);
                if(source.getBlock()==target.getBlock())continue;var pos=new BlockPos(b.x+rx(u,v,b.r),b.y+h,b.z+rz(u,v,b.r));
                var actual=w.getBlockState(pos);if(actual.getBlock()!=target.getBlock())throw new AssertionError("roof "+b.blueprint+" at "+pos+" expected="+target+" actual="+actual);
                if(++sampled==2){physical+=sampled;break;}
            }
          }
          if(touched>0&&physical<4)throw new AssertionError("insufficient physical roof finish evidence");
          System.out.printf("CITY36 ROOFS native material faces=%d NBT roundtrip assigned=%d original=%s finished=%s%n",physical,touched,beforeRoof,tail);
          for(int i=0;i<3;i++){
            var b=lots.get(i*(lots.size()-1)/2); int ax=b.x+rx(0,-1,b.r),az=b.z+rz(0,-1,b.r);
            boolean valid=false;
            for(int dy=-1;dy<=1;dy++){
              var foot=new BlockPos(ax,b.y+dy,az);
              BlockState st=w.getBlockState(foot);
              var shape=st.getCollisionShape(w,foot);
              if(shape.isEmpty()||!st.getFluidState().isEmpty())continue;
              double roof=shape.max(net.minecraft.core.Direction.Axis.Y)+foot.getY();
              if(w.noCollision(new AABB(ax+.22,roof+.001,az+.22,ax+.78,roof+1.79,az+.78))){valid=true;break;}
            }
            if(!valid)throw new AssertionError("blocked/unsupported threshold "+b.blueprint+" at "+ax+","+b.y+","+az);
            System.out.printf("CITY36 walkable doorway %s %d %d %d%n",b.blueprint,ax,b.y,az);
          }
          System.out.printf(Locale.ROOT,"CITY36 SUCCESS seed=%d startChunk=%d,%d houses=%d span=%dx%d distinctBlueprints=%d roles=%s elapsedSeconds=%.2f%n",seed,cx+dx,cz+dz,lots.size(),mxX-mnX,mxZ-mnZ,ids.size(),roles,(System.nanoTime()-started)*1e-9);
          return;
        }
      }
      throw new AssertionError("no town in start neighbourhood "+cx+","+cz);
    }catch(Throwable e){e.printStackTrace();System.out.println("CITY36 FAILURE "+e);}
  });}
}
