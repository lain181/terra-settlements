package dev.terrasettlements;

import java.lang.reflect.Proxy;
import java.lang.reflect.InvocationHandler;
import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignTextSlot;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

public final class CraftAudit {
    static BlockState AIR,SOLID;
    record Result(Map<BlockPos,BlockState> blocks,Map<BlockPos,BlockEntity> entities,WorldGenLevel level){}
    static BlockPos at(SettlementPiece p,int u,int h,int v){
        int x=switch(p.r){case 0->u;case 1->-v;case 2->-u;default->v;};
        int z=switch(p.r){case 0->v;case 1->u;case 2->-v;default->-u;};
        return new BlockPos(p.x+x,p.y+h,p.z+z);
    }
    static Result construct(SettlementPiece p,boolean chunked){
        var blocks=new HashMap<BlockPos,BlockState>();var entities=new HashMap<BlockPos,BlockEntity>();
        var spawning=new boolean[]{true};
        var activeClip=new BoundingBox[]{null};
        BlockPos spawn0=at(p,0,1,2),spawn1=at(p,1,1,2);
        var level=(WorldGenLevel)Proxy.newProxyInstance(CraftAudit.class.getClassLoader(),new Class<?>[]{WorldGenLevel.class},(proxy,m,a)->switch(m.getName()){
            case "getBlockState"->{
                BlockPos pos=(BlockPos)a[0];
                if(activeClip[0]!=null && !activeClip[0].isInside(pos))throw new AssertionError("Read outside active piece clip: "+pos);
                // Only suppress spawning in this detached fixture. All actual
                // placed blocks and resident beds remain unchanged.
                if(spawning[0]&&p.resident&&(pos.equals(spawn0)||pos.equals(spawn1)))yield SOLID;
                yield blocks.getOrDefault(pos,pos.getY()<p.y-2?SOLID:AIR);
            }
            case "getFluidState"->{BlockPos pos=(BlockPos)a[0];yield blocks.getOrDefault(pos,AIR).getFluidState();}
            case "getBlockEntity"->entities.get(a[0]);
            case "isOutsideBuildHeight"->false;
            case "getMinY"->-64;case "getHeight"->768;
            case "getMaxY"->703;case "isEmptyBlock"->blocks.getOrDefault((BlockPos)a[0],AIR).isAir();
            case "setBlock"->{
                BlockPos k=((BlockPos)a[0]).immutable();BlockState state=(BlockState)a[1];blocks.put(k,state);
                if(state.hasBlockEntity()&&state.getBlock() instanceof EntityBlock block){
                    var e=block.newBlockEntity(k,state);
                    if(e!=null)entities.put(k,e);else entities.remove(k);
                }else entities.remove(k);
                yield true;
            }
            default->{if(m.isDefault())yield InvocationHandler.invokeDefault(proxy,m,a);throw new UnsupportedOperationException(m.toString());}
        });
        var b=p.getBoundingBox();
        if(chunked){for(int x=b.minX()>>4;x<=b.maxX()>>4;x++)for(int z=b.minZ()>>4;z<=b.maxZ()>>4;z++){
            activeClip[0]=new BoundingBox(x*16,b.minY(),z*16,x*16+15,b.maxY(),z*16+15);
            p.postProcess(level,null,null,null,activeClip[0],null,null);}}
        else p.postProcess(level,null,null,null,b,null,null);
        activeClip[0]=null;spawning[0]=false;
        return new Result(blocks,entities,level);
    }
    static String name(BlockState s){return s.getBlock().toString().replace("Block{minecraft:","").replace("}","");}
    static String family(String n){
        for(String suffix:new String[]{"_stairs","_slab","_fence_gate","_fence","_wall","_pane","_trapdoor","_door","_wall_sign","_sign","_hanging_sign","_banner","_bed","_carpet"})if(n.endsWith(suffix))return suffix.substring(1);
        if(n.startsWith("potted_"))return "potted_plant";
        return Set.of("barrel","chest","lantern","soul_lantern","chain","iron_bars","bell","flower_pot","pointed_dripstone","campfire","bookshelf","ladder","stonecutter","anvil","smithing_table","crafting_table","fletching_table","brewing_stand","loom","lectern","cauldron","hay_block","composter","blast_furnace","furnace","smoker","decorated_pot","cake").contains(n)?n:"";
    }
    static boolean inspectSupport(String n){
        return n.endsWith("_bed")||n.endsWith("_door")||n.endsWith("_wall_sign")||n.endsWith("_sign")||n.endsWith("_torch")||n.equals("torch")||n.contains("lantern")||n.startsWith("potted_")||n.equals("flower_pot")||n.equals("ladder")||n.equals("tripwire_hook")||n.equals("cake")||n.endsWith("_carpet")||n.equals("snow")||n.equals("bell")||n.endsWith("_banner");
    }
    static int[] variety(SettlementPiece p,Result r){
        Set<String> ids=new HashSet<>(),families=new HashSet<>();
        for(int u=-p.w/2-2;u<=p.w/2+2;u++)for(int v=-3;v<=0;v++)for(int h=1;h<=6;h++){
            var s=r.blocks.getOrDefault(at(p,u,h,v),AIR);if(s.isAir())continue;
            String n=name(s);ids.add(n);String f=family(n);if(!f.isEmpty())families.add(f);
        }
        return new int[]{ids.size(),families.size()};
    }
    static void dump(Path dir,String title,SettlementPiece p,Result r)throws Exception{
        Files.createDirectories(dir);var lines=new ArrayList<String>();
        for(var e:r.blocks.entrySet())if(!e.getValue().isAir()){
            var pos=e.getKey();var state=e.getValue();String data=state.toString();int i=data.indexOf('[');
            String props=i<0?"":data.substring(i+1,data.length()-1).replace(',',';');
            lines.add(pos.getX()+","+ (pos.getY()-80)+","+pos.getZ()+","+name(state)+","+props);
        }
        Files.write(dir.resolve(title+".csv"),lines);
        Files.writeString(dir.resolve(title+".txt"),p.w+"x"+p.d+" "+lines.size());
    }
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();AIR=Blocks.AIR.defaultBlockState();SOLID=Blocks.STONE.defaultBlockState();
        int n=0,clipping=0,doors=0,apron=0,empty=0,beds=0,sign=0,legacyIDs=0,newIDs=0,legacyForms=0,newForms=0;
        var bad=new TreeMap<String,Integer>();var badRole=new TreeMap<String,Integer>();var examples=new ArrayList<String>();var untested=new TreeMap<String,Integer>();
        var railEnds=new TreeMap<String,Integer>();var railExamples=new ArrayList<String>();
        for(int role=13;role<=29;role++)for(Palette palette:Palette.values())for(int rot=0;rot<4;rot++){
            boolean civic=role==23||role==24||role==25,core=role==13||role==14||role==15||role==26||role==27;
            int w=civic?15+(rot&1)*4:core?11+(rot&1)*2:9+(rot&1)*2,d=civic?17+(rot&1)*4:core?14+(rot&1)*3:10+(rot&1)*4;
            boolean resident=BuildingUse.residential(role);long seed=76868313L*(1+role+rot);
            var p=SettlementPiece.craftedBuilding(role,palette,15,80,-1,w,d,rot,seed,resident);
            String diag=" role="+role+" palette="+palette+" rotation="+rot+" dimensions="+w+"x"+d;
            var result=construct(p,true);var complete=construct(p,false);
            if(!result.blocks.equals(complete.blocks)||!result.entities.keySet().equals(complete.entities.keySet())){clipping++;System.out.println("CLIP "+diag);}
            var en1=result.blocks.getOrDefault(at(p,0,1,0),AIR);var en2=result.blocks.getOrDefault(at(p,0,2,0),AIR);
            if(role==21||role==22||role==28){if(!en1.isAir()||!en2.isAir())doors++;}
            else if(!name(en1).endsWith("_door")||!name(en2).endsWith("_door"))doors++;
            for(int v=-3;v<=-1;v++)for(int h=1;h<=2;h++){
                BlockPos k=at(p,0,h,v);var s=result.blocks.getOrDefault(k,AIR);
                if(!s.getCollisionShape(result.level,k).isEmpty())apron++;
            }
            for(int u=-1;u<=1;u++)for(int v=2;v<Math.min(d-1,8);v++){
                boolean cover=false;for(int h=4;h<=36;h++)if(!result.blocks.getOrDefault(at(p,u,h,v),AIR).isAir()){cover=true;break;}
                if(!cover)empty++;
            }
            if(resident&&result.blocks.values().stream().noneMatch(s->name(s).endsWith("_bed")))beds++;
            for(var entity:result.entities.values())if(entity instanceof SignBlockEntity sg&&sg.getText(SignTextSlot.FRONT).getMessages(false).get(1).getString().isBlank())sign++;
            for(var e:result.blocks.entrySet()){
                var s=e.getValue();String k=name(s);
                if(k.endsWith("_fence")){
                    var props=List.of(BlockStateProperties.NORTH,BlockStateProperties.EAST,BlockStateProperties.SOUTH,BlockStateProperties.WEST);
                    var dirs=List.of(Direction.NORTH,Direction.EAST,Direction.SOUTH,Direction.WEST);
                    for(int i=0;i<4;i++)if(s.hasProperty(props.get(i))&&s.getValue(props.get(i))&&result.blocks.getOrDefault(e.getKey().relative(dirs.get(i)),AIR).isAir()){
                        railEnds.merge("role="+role,1,Integer::sum);
                        if(railExamples.size()<20)railExamples.add(k+" arm "+dirs.get(i)+" ends in air at "+e.getKey()+diag);
                    }
                }
                if(!inspectSupport(k))continue;
                try{
                    if(!s.canSurvive(result.level,e.getKey())){
                        bad.merge(k,1,Integer::sum);badRole.merge(role+" "+k,1,Integer::sum);
                        if(examples.size()<50)examples.add(k+" "+e.getKey()+diag+" state="+s);
                    }
                }catch(UnsupportedOperationException ex){untested.merge(k+":"+ex.getMessage(),1,Integer::sum);}
            }
            var old=SettlementPiece.detailedBuilding(role,palette,15,80,-1,w,d,rot,seed,resident);
            int[] ov=variety(old,construct(old,false)),nv=variety(p,result);
            legacyIDs+=ov[0];legacyForms+=ov[1];newIDs+=nv[0];newForms+=nv[1];
            n++;
        }
        System.out.printf("MATRIX %d; clipping=%d doors=%d apron=%d roof_center_sky=%d missing_beds=%d empty_signs=%d%n",n,clipping,doors,apron,empty,beds,sign);
        System.out.printf("Ground-band mean distinct block ids old %.2f new %.2f; shape/use families old %.2f new %.2f%n",legacyIDs/(double)n,newIDs/(double)n,legacyForms/(double)n,newForms/(double)n);
        System.out.println("NATIVE canSurvive negatives "+bad);System.out.println("Negative by role "+badRole);
        examples.forEach(System.out::println);System.out.println("Untested APIs: "+untested);
        System.out.println("Decorative fence arms ending in air: "+railEnds);railExamples.forEach(System.out::println);
        if(args.length>0){
            Path dir=Path.of(args[0]);int[] roles={13,14,15,16,20,23,24,29};Palette[] pals={Palette.ALPINE,Palette.COAST,Palette.VALLEY,Palette.TAIGA,Palette.COAST,Palette.HIGHLAND,Palette.VALLEY,Palette.SNOW};
            for(int i=0;i<roles.length;i++){
                int role=roles[i],w=role==23||role==24?17:role==13||role==14||role==15?13:11,d=role==23||role==24?19:role==13||role==14||role==15?17:12;
                long seed=1320213L*(i+3);boolean resident=BuildingUse.residential(role);
                var p=SettlementPiece.craftedBuilding(role,pals[i],0,80,0,w,d,0,seed,resident);
                var old=SettlementPiece.detailedBuilding(role,pals[i],0,80,0,w,d,0,seed,resident);
                dump(dir,"new_"+role,p,construct(p,false));dump(dir,"old_"+role,old,construct(old,false));
            }
        }
        if(clipping+doors+apron+empty+beds+sign!=0)throw new AssertionError("Geometry, clipping or use gates failed");
    }
}
