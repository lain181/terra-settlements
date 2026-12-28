package dev.terrasettlements;

import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Actual native block-state/placement audit, all selected blueprints and four rotations. */
public class BlueprintRuntimeAudit {
 static String name(BlockState s){return net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath();}
 static boolean check(String n){return n.endsWith("_bed")||n.endsWith("_door")||n.contains("lantern")||n.startsWith("potted_")||n.endsWith("_carpet")||n.equals("snow")||n.equals("fern")||n.endsWith("_torch")||n.equals("ladder")||n.equals("bell")||n.endsWith("_wall_sign")||n.endsWith("_button")||n.endsWith("_banner")||n.equals("flower_pot")||n.equals("cake")||n.contains("tripwire_hook");}
 public static void main(String[] args)throws Exception{
  SharedConstants.tryDetectVersion();Bootstrap.bootStrap();CraftAudit.AIR=Blocks.AIR.defaultBlockState();CraftAudit.SOLID=Blocks.STONE.defaultBlockState();
  int count=0,clip=0,door=0,apron=0,bed=0,spawn=0,bad=0;var badIds=new TreeMap<String,Integer>();
  String prefix=System.getProperty("terra.audit.blueprintPrefix","");
  for(var bp:BlueprintCatalog.all()){
    if(!bp.id.startsWith(prefix))continue;
    Palette family=Arrays.stream(Palette.values()).filter(pal->bp.familyPenalty(pal)==0).findFirst().orElse(Palette.VALLEY);
    for(int rot=0;rot<4;rot++){
      var p=SettlementPiece.blueprintBuilding(bp.roles[0],family,15,80,-1,bp.w,bp.d,rot,902413L,false,new int[0],bp.id);
      var a=CraftAudit.construct(p,true);var b=CraftAudit.construct(p,false);
      if(!a.blocks().equals(b.blocks())||!a.entities().keySet().equals(b.entities().keySet())){clip++;System.out.println("CLIP "+bp.id+" r="+rot);}
      if(!BuildingUse.streetFixture(bp.roles[0])){
        var lower=a.blocks().getOrDefault(CraftAudit.at(p,0,1,0),CraftAudit.AIR);var upper=a.blocks().getOrDefault(CraftAudit.at(p,0,2,0),CraftAudit.AIR);
        if(!name(lower).endsWith("_door")||!name(upper).endsWith("_door")){
          if(!lower.getCollisionShape(a.level(),CraftAudit.at(p,0,1,0)).isEmpty()||!upper.getCollisionShape(a.level(),CraftAudit.at(p,0,2,0)).isEmpty()){door++;System.out.println("ENTRY "+bp.id+" "+lower+" "+upper);}
        }
        for(int v=-3;v<=-1;v++)for(int h=1;h<=2;h++){
          var q=CraftAudit.at(p,0,h,v);var k=a.blocks().getOrDefault(q,CraftAudit.AIR);
          if(!k.getCollisionShape(a.level(),q).isEmpty()){apron++;System.out.println("APRON "+bp.id+" r="+rot+" v="+v+" h="+h+" "+k);}
        }
      }
      if(bp.beds>0&&a.blocks().values().stream().noneMatch(s->name(s).endsWith("_bed"))){bed++;System.out.println("BED "+bp.id);}
      if(bp.beds>0&&bp.spawn!=null){var q=CraftAudit.at(p,bp.spawn[0],bp.spawn[1],bp.spawn[2]);if(!a.level().getBlockState(q).isAir()||!a.level().getBlockState(q.above()).isAir()){spawn++;System.out.println("SPAWN "+bp.id+" "+a.level().getBlockState(q));}}
      for(var e:a.blocks().entrySet())if(check(name(e.getValue()))){
        try{if(!e.getValue().canSurvive(a.level(),e.getKey())){bad++;badIds.merge(bp.id+":"+name(e.getValue()),1,Integer::sum);if(rot==0)System.out.println("SUPPORT "+bp.id+" "+e.getValue()+" at "+e.getKey());}}
        catch(UnsupportedOperationException ex){System.out.println("UNTESTED "+bp.id+" "+e.getValue()+" "+ex);}
      }
      if(rot==0&&args.length>0&&bp.original())CraftAudit.dump(Path.of(args[0]),bp.id,p,b);
      count++;
    }
  }
  if(count==0)throw new AssertionError("No blueprint matched audit prefix: "+prefix);
  System.out.println("CASES "+count+" clipping="+clip+" entry="+door+" apron="+apron+" bed="+bed+" spawn="+spawn+" support="+bad);System.out.println(badIds);
  if(clip+door+apron+bed+spawn+bad>0)throw new AssertionError("Blueprint validation gate failures");
 }
}
