package dev.terrasettlements;
import java.util.*;
import static dev.terrasettlements.KenomaShelves.*;
/** Independent exhaustive fixed-placement and quantitative pool checks. No world/file discovery. */
public final class ProvenanceAudit {
    static void require(boolean b,String s){if(!b)throw new AssertionError(s);}
    public static void main(String[] ignored){
        int[] bins=new int[6];var different=new HashSet<String>();
        for(var e:CATALOG.entries().entrySet()){
            var b=e.getValue();bins[b.grade()]++;
            for(var s:Site.values()){
                for(long m=0;m<192;m++){
                    var out=knownAt(b.id(),s,m);
                    if(out!=null&&b.grade()>=3&&!b.id().startsWith("path"))
                        require(b.places().contains(s),"leaked "+b.id()+" into "+s);
                }
            }
            if(b.grade()>=3&&!b.id().startsWith("path"))
                for(long m=0;m<192;m++)require(knownAt(b.id(),null,m)==null,"leaked "+b.id()+" into public fixed shelf");
        }
        require(Arrays.equals(bins,new int[]{0,38,25,20,12,5}),Arrays.toString(bins));
        int rare=0;int[] witnesses=new int[5];
        for(int n=0;n<100000;n++){
            long mark=mix(n+2715);
            int kind=roll(mark,1L,4);
            witnesses[witness(kind,mark)]++;
            if(kind==3&&sealed(mark)){rare++;different.add(original(mark));}
            for(var s:Site.values()){
                String id=select(s,mark,null);
                if(id!=null){
                    var b=CATALOG.entries().get(id);require(b.places().contains(s)&&b.grade()==s.grade&&b.grade()<5,"wrong random provenance");
                }
            }
        }
        require(rare>620&&rare<930&&different.size()==5,"sealed-rate "+rare+different);
        for(int i=1;i<=4;i++)require(witnesses[i]>5700&&witnesses[i]<6900,"witness rate "+witnesses[i]);
        require(STOCK.keySet().stream().allMatch(k->k.identifier().getNamespace().equals("terra_settlements")),"vanilla loot modified");
        System.out.println("PROVENANCE_OK corpus="+Arrays.toString(bins)+" sampled=100000 sealed="+rare+" originals="+different+" witnesses="+Arrays.toString(witnesses));
    }
}
