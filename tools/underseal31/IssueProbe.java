package dev.terrasettlements;
import java.util.*;
import java.util.zip.ZipFile;
public class IssueProbe{
    public static void main(String[] args)throws Exception{
        int cases=0;
        try(var jar=new ZipFile(args[0])){
            for(int e=0;e<72;e++)for(int a=1;a<=3;a++)for(int b=1;b<=3;b++)if(a!=b){
                int live=6-a-b;
                for(int r=0;r<4;r++)for(int d=0;d<8;d++)for(int part=0;part<3;part++){
                    long base=-14540123919L;
                    long s=Chronicle.stamp(base,Chronicle.encode(e),d);
                    assert (s&~2047L)==(base&~2047L);
                    assert (s&7L)==d;
                    String old="v29_story_"+part+"_"+new String[]{"wayside","grain","see"}[part]+"_guild";
                    String name=old+"_n30"+new int[]{a,b,live}[part];
                    var p=SettlementPiece.blueprintBuilding(7,Palette.VALLEY,3,65,13,5,6,r,s,false,null,name);
                    var prior=SettlementPiece.blueprintBuilding(7,Palette.VALLEY,3,65,13,5,6,r,s,false,null,old);
                    assert Chronicle.loot("ordinary",prior).equals("ordinary");
                    assert !Chronicle.stocked(false,prior,0,5,4);
                    assert Chronicle.stocked(true,prior,1,1,1);
                    assert !Chronicle.stocked(true,p,0,1,0);
                    var keys=new HashSet<String>();
                    for(int i=0;i<5;i++){
                        int x=i==0?-1:i==4?0:i-2,y=i==0?1:i==4?7:5,z=i==0?1:i==4?5:4;
                        boolean stock=Chronicle.stocked(false,p,x,y,z);
                        assert stock==(part==2||i==0);
                        if(!stock)continue;
                        String id=Chronicle.loot("life_market",p,x,y,z);
                        assert jar.getEntry("data/terra_settlements/loot_table/chests/"+id+".json")!=null:id;
                        if(i==0)assert id.equals("underseal/c"+e+"_"+part+"_"+(part==2?0:d));
                        else if(i==4)assert id.equals("underseal/r"+e+"_3");
                        else assert id.equals("underseal/r"+e+"_"+Math.floorMod(i-live,3));
                        assert keys.add(id);
                    }
                    cases++;
                }
            }
        }
        System.out.println(cases+" routing cases for 72 new dossiers verified");
    }
}
