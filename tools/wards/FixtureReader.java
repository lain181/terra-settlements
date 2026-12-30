package dev.terrasettlements;
import java.io.*;
import java.util.*;
import static dev.terrasettlements.BlueprintCatalog.*;

/** Planner-only deserialization adapter for running the packaged catalogue without Gson.
 * Uses the fixture stream in the same order as the unmodified JSON files in the jar. */
public final class FixtureReader {
    private final DataInputStream f;
    public FixtureReader(){
        try{f=new DataInputStream(new BufferedInputStream(new FileInputStream("build/wardtest/models.bin")));}
        catch(IOException ex){throw new UncheckedIOException(ex);}
    }
    public String[] index(Reader in){
        try{
            String[] names=new BufferedReader(in).lines().map(String::trim)
                .filter(s->s.startsWith("\"")).map(s->s.split("\"")[1]).toArray(String[]::new);
            if(names.length!=f.readInt())throw new AssertionError("index mismatch");
            return names;
        } catch(IOException e){throw new UncheckedIOException(e);}
    }
    private int[] ints() throws IOException{
        int[] a=new int[f.readInt()];for(int i=0;i<a.length;i++)a[i]=f.readInt();return a;
    }
    public Object model(String json){
        try{
            var p=new Blueprint();p.id=f.readUTF();
            if(!json.contains("\""+p.id+"\""))throw new AssertionError("out of order "+p.id);
            p.source=f.readUTF();p.roles=ints();p.families=f.readUTF().split(",");p.contexts=f.readUTF().split(",");
            p.w=f.readInt();p.d=f.readInt();p.height=f.readInt();p.spawn=ints();if(p.spawn.length==0)p.spawn=null;
            p.floor_mask=new int[f.readInt()][2];for(var row:p.floor_mask){row[0]=f.readInt();row[1]=f.readInt();}
            p.palette=new StateSpec[f.readInt()];for(int i=0;i<p.palette.length;i++)p.palette[i]=new StateSpec(f.readUTF(),Map.of("part",f.readUTF()));
            p.blocks=ints();return p;
        }catch(IOException e){throw new UncheckedIOException(e);}
    }
}
