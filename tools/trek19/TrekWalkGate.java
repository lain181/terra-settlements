package dev.terrasettlements;
import java.util.*;import net.minecraft.SharedConstants;import net.minecraft.server.Bootstrap;import net.minecraft.core.BlockPos;import net.minecraft.world.level.block.Blocks;import net.minecraft.world.level.block.DoorBlock;import net.minecraft.world.level.block.FenceGateBlock;import net.minecraft.world.level.block.state.BlockState;import net.minecraft.world.level.block.state.properties.BlockStateProperties;import net.minecraft.world.phys.AABB;import net.minecraft.core.RegistryAccess;import net.minecraft.core.registries.BuiltInRegistries;import net.minecraft.server.packs.PackType;import net.minecraft.server.packs.repository.ServerPacksSource;import net.minecraft.server.packs.resources.MultiPackResourceManager;import net.minecraft.tags.TagLoader;

/** Positive doorway-access traces using real 26.3 collision boxes, not an XZ bounding rectangle.
 * The paving/floor around isolated templates is level at y=0, matching a flat accepted lot;
 * original solid cells always take precedence. Player width .6 height 1.8; openable wooden
 * doors are tested OPEN (not removed). Fences/walls cannot be used as shortcuts. */
public class TrekWalkGate{
 static AABB localBox(AABB b,int r){return switch(r){case 1->new AABB(b.minZ,b.minY,1-b.maxX,b.maxZ,b.maxY,1-b.minX);case 2->new AABB(1-b.maxX,b.minY,1-b.maxZ,1-b.minX,b.maxY,1-b.minZ);case 3->new AABB(1-b.maxZ,b.minY,b.minX,1-b.minZ,b.maxY,b.maxX);default->b;};}
 record P(int x2,int y16,int z2){} record K(int a,int b){} record Shape(List<AABB> boxes,boolean stand){}
 record Def(int[] door,int[] inner){} static final Map<String,Def> specs=Map.of(
 "snow_cottage",new Def(new int[]{-1,2,4},new int[]{0,2,5}),"spruce_cottage",new Def(new int[]{1,2,4},new int[]{1,2,6}),
 "church",new Def(new int[]{-2,1,2},new int[]{-2,1,4}),"explorer_cabin",new Def(new int[]{-2,3,9},new int[]{-2,3,10}),
 "plains_cottage",new Def(new int[]{0,1,12},new int[]{0,1,14}),"wooden_manor",new Def(new int[]{0,1,10},new int[]{0,1,11}));
 static final int[][] D={{1,0},{-1,0},{0,1},{0,-1}};
 static class Surface{
  final Map<K,List<Shape>> cols=new HashMap<>();final Map<K,List<Integer>> stands=new HashMap<>();final int w,zmax,ymax,xmin,xmax; final double epsilon=0.0001;
  Surface(SettlementPiece p,BlueprintCatalog.Blueprint bp,CraftAudit.Result terrain,Def d){
   w=bp.w;zmax=Math.max(d.door[2],d.inner[2])+3;ymax=Math.max(d.door[1],d.inner[1])+3;
   xmin=Math.min(0,Math.min(d.door[0],d.inner[0]))-4;xmax=Math.max(0,Math.max(d.door[0],d.inner[0]))+4;
   for(int x=xmin-1;x<=xmax+1;x++)for(int z=-4;z<=zmax+1;z++){
    var shapes=new ArrayList<Shape>();
    for(int y=-1;y<ymax+2;y++){
     BlockPos g=CraftAudit.at(p,x,y,z);BlockState s=terrain.level().getBlockState(g);
     if(y==0&&s.isAir())s=Blocks.GRASS_BLOCK.defaultBlockState(); // exterior substrate if NBT has no occupied source floor here
     if(s.isAir())continue;
     if(s.getBlock() instanceof DoorBlock || s.getBlock() instanceof FenceGateBlock)s=s.setValue(BlockStateProperties.OPEN,true);
     String name=BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath();boolean stand=!(name.endsWith("_fence")||name.endsWith("_wall")||name.endsWith("_door")||name.endsWith("_pane")||name.endsWith("_fence_gate")||name.endsWith("_bed"));
     final double xx=x,yy=y,zz=z;
     var bounds=s.getCollisionShape(terrain.level(),g).toAabbs().stream().map(box->localBox(box,p.r).move(xx,yy,zz)).toList();
     if(!bounds.isEmpty())shapes.add(new Shape(bounds,stand));
    }cols.put(new K(x,z),shapes);
   }
  }
  static int floor(double x){return (int)Math.floor(x);}
  List<AABB> nearby(double X,double Z){var out=new ArrayList<AABB>();for(int x=floor(X-.3+epsilon);x<=floor(X+.3-epsilon);x++)for(int z=floor(Z-.3+epsilon);z<=floor(Z+.3-epsilon);z++)for(var shape:cols.getOrDefault(new K(x,z),List.of()))out.addAll(shape.boxes);return out;}
  boolean bodyClear(double x,double y,double z){
   var person=new AABB(x-.3+epsilon,y+epsilon,z-.3+epsilon,x+.3-epsilon,y+1.8-epsilon,z+.3-epsilon);
   return nearby(x,z).stream().noneMatch(person::intersects);
  }
  List<Integer> land(int ix,int iz){
   var k=new K(ix,iz);if(stands.containsKey(k))return stands.get(k);
   var out=new TreeSet<Integer>();double X=ix/2.,Z=iz/2.;
   if(X>=xmin&&X<=xmax+.5&&Z>=-2.5&&Z<=zmax)for(int x=floor(X-.3+epsilon);x<=floor(X+.3-epsilon);x++)for(int z=floor(Z-.3+epsilon);z<=floor(Z+.3-epsilon);z++)for(var shape:cols.getOrDefault(new K(x,z),List.of()))if(shape.stand)for(var a:shape.boxes){
    if(a.maxX<=X-.3+epsilon||a.minX>=X+.3-epsilon||a.maxZ<=Z-.3+epsilon||a.minZ>=Z+.3-epsilon)continue;
    int iy=(int)Math.round(a.maxY*16);if(a.maxY>.6&&a.maxY<ymax&&bodyClear(X,a.maxY,Z))out.add(iy);
   }
   var l=List.copyOf(out);stands.put(k,l);return l;
  }
  boolean in(P p,int[] block){return p.x2==2*block[0]+1&&p.z2==2*block[2]+1&&Math.abs(p.y16-16*block[1])<=3;}
  int go(P start,int[] b,double step){
   ArrayDeque<P> q=new ArrayDeque<>();Map<P,Integer> dist=new HashMap<>();dist.put(start,0);q.add(start);
   while(!q.isEmpty()){P p=q.remove();if(in(p,b))return dist.get(p);
    for(int[] d:D){
     int x=p.x2+d[0],z=p.z2+d[1];
     for(int y:land(x,z)){
      double dy=(y-p.y16)/16.;if(dy>step||dy< -1.01)continue;P n=new P(x,y,z);if(dist.containsKey(n))continue;
      double Y=Math.max(y,p.y16)/16.;
      // Swept .5-block step at raised floor height (not diagonal teleportation).
      if(!bodyClear((p.x2+x)/4.,Y,(p.z2+z)/4.))continue;
      dist.put(n,dist.get(p)+1);q.add(n);
     }
    }
   }return -1;
  }
 }
 public static void main(String[] args)throws Exception{
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
  int tests=0;try(var manager=new MultiPackResourceManager(PackType.SERVER_DATA,List.of(ServerPacksSource.createVanillaPackSource().fullResources()))){
   TagLoader.loadTagsForExistingRegistries(manager,new RegistryAccess.ImmutableRegistryAccess(List.of(BuiltInRegistries.BLOCK))).forEach(p->p.apply());
   for(var e:new TreeMap<>(specs).entrySet()){
    String id="v19_trek_"+e.getKey();var bp=BlueprintCatalog.byId(id);var d=e.getValue();Palette f=Arrays.stream(Palette.values()).filter(bp::exactFamily).findFirst().orElseThrow();
    for(int r=0;r<4;r++){var piece=SettlementPiece.blueprintBuilding(bp.roles[0],f,15,80,-1,bp.w,bp.d,r,11091,false,new int[0],id);var a=CraftAudit.construct(piece,true);
    var w=new Surface(piece,bp,a,d);P start=new P(1,16,-3),door=new P(d.door[0]*2+1,d.door[1]*16,d.door[2]*2+1);
    int to=w.go(start,d.door,.6),inside=w.go(door,d.inner,.6);System.out.println(id+" r="+r+" ordinary 0.6 m player road→open source door="+to+" half-steps; threshold→interior="+inside+" half-steps");
    if(to<0||inside<0){
     int jump=w.go(start,d.door,1.05),jinside=w.go(door,d.inner,1.05);
     throw new AssertionError(id+" ordinary walking failed, one-block-jump diagnostic "+jump+"/"+jinside);
    }tests++;}
   }
  }if(tests!=24)throw new AssertionError();System.out.println("Authored road-facing door and interior route verified in all 6 geometries and their 4 native rotations (flat placement fixture).");
 }
}
