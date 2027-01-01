package dev.terrasettlements;
import java.util.*;
import java.util.zip.GZIPInputStream;
import java.io.*;
import java.nio.file.*;
import static dev.terrasettlements.SettlementPlan.*;

/** Identical ground inputs for baseline and candidate. The captured tile is
 * an elevation replay, not an actual StructureStart in a running world. */
public final class Survey27 {
    static final class Land implements SiteTerrain {
        final Surface[] heights=new Surface[301*301];
        final boolean[] bearing=new boolean[301*301],plain=new boolean[301*301],sea=new boolean[301*301];
        final int cx,cz;
        int idx(int x,int z){
            if(Math.abs(x-cx)>150||Math.abs(z-cz)>150)throw new AssertionError("outside survey "+x+","+z);
            return x-cx+150+(z-cz+150)*301;
        }
        public Surface column(int x,int z){return heights[idx(x,z)];}
        public boolean bearing(int x,int z){return bearing[idx(x,z)];}
        public boolean openPlain(int x,int y,int z){return plain[idx(x,z)];}
        public boolean marine(int x,int y,int z){return sea[idx(x,z)];}
        public int maxY(){return 319;}
        Land(String kind)throws IOException{
            boolean real=kind.equals("native");
            cx=real?13784:168;cz=real?21784:168;
            if(real){
                try(var in=new BufferedReader(new InputStreamReader(new GZIPInputStream(Files.newInputStream(Path.of("docs/qa-quarter/seed12345_13784_21784.tsv.gz")))))){
                    in.readLine();
                    for(String line;(line=in.readLine())!=null;){
                        String[] c=line.split("\\s+");int i=idx(Integer.parseInt(c[0]),Integer.parseInt(c[1]));
                        heights[i]=new Surface(Integer.parseInt(c[2]),Integer.parseInt(c[3]));
                        bearing[i]=c[4].equals("1");plain[i]=c[5].equals("1");sea[i]=c[6].equals("1");
                    }
                }
                return;
            }
            for(int x=-150;x<=150;x++)for(int z=-150;z<=150;z++){
                int k=idx(x+cx,z+cz);
                int y=80+(int)Math.floor(z*.016+1.35*Math.sin(x/22.));
                double border=switch(kind){
                    case "valley" -> Math.abs(z-13*Math.sin(x/39.))-57;
                    case "pass" -> Math.abs(x+17*Math.sin(z/43.))-54;
                    case "fork" -> Math.min(Math.abs(z+19*Math.sin(x/53.))-48,Math.abs(x-69)-46);
                    case "slope" -> Math.abs(z-x*.46)-62;
                    case "bay" -> Math.hypot(x-70,z-67)<48 ? 1 : -1;
                    case "port" -> z-52+Math.sin(x/30.)*5;
                    case "bend" -> 3-Math.abs(z-54-0.007*Math.pow(Math.max(0,40-x),2));
                    case "ford" -> 4-Math.abs(z-52);
                    case "river" -> Math.abs(x-79-11*Math.sin(z/37.))<6 ? 1 : -1;
                    case "isle" -> Math.hypot(x,z)>77 ? 1 : -1;
                    case "level","flat","ordinary","snow" -> -1;
                    default -> throw new IllegalArgumentException(kind);
                };
                if(kind.equals("level"))y=80;
                boolean wet=border>=0&&Set.of("bay","river","isle","port","ford","bend").contains(kind);
                sea[k]=wet&&kind.equals("port");
                if(border>=0&&!wet)y+=Math.min(48,(int)(border*1.35)+6);
                heights[k]=wet?new Surface(71,79):new Surface(y,y);
                plain[k]=border<0;bearing[k]=true;
            }
        }
    }
    public static void main(String[] args)throws Exception{
        Path out=Path.of(args[0]);Files.createDirectories(out);
        for(int i=1;i<args.length;i++){
            String[] spec=args[i].split("_");String name=spec[0];Land t=new Land(name);
            long start=System.nanoTime();int tier=spec.length>3?Integer.parseInt(spec[3]):3;
            var plan=testPlanAt(t,t.cx,t.cz,tier,Long.parseLong(spec[1]),Integer.parseInt(spec[2]),spec.length>5?Integer.parseInt(spec[5]):0,spec.length>4?Palette.valueOf(spec[4]):name.equals("snow")?Palette.SNOW:Palette.VALLEY);
            if(plan.isEmpty()){System.out.println(args[i]+" declined");continue;}
            var r=plan.get();int homes=0,minX=0,maxX=0,minZ=0,maxZ=0,roads=0;
            try(var f=new PrintWriter(Files.newBufferedWriter(out.resolve(args[i]+".tsv")));
                var tiles=new PrintWriter(Files.newBufferedWriter(out.resolve(args[i]+".tiles")));
                var walk=new PrintWriter(Files.newBufferedWriter(out.resolve(args[i]+".trail")))){
                for(var b:r.pieces()){
                    var q=b.getBoundingBox();
                    if(Math.abs((q.minX()>>4)-(t.cx>>4))>8||Math.abs((q.maxX()>>4)-(t.cx>>4))>8||
                       Math.abs((q.minZ()>>4)-(t.cz>>4))>8||Math.abs((q.maxZ()>>4)-(t.cz>>4))>8)
                        throw new AssertionError("outside 8 chunks "+b.blueprint);
                    if(b.role==ROAD||b.role==TerrainWorks.FIELDS){
                        for(int j=0;j<b.cells.length;j+=4){
                            if(b.role==ROAD){
                                roads++;
                                int tile=b.publicWay==null?0:b.publicWay[j/4]&255;
                                if(b.cells[j+3]<=2&&tile>=10&&tile<=12){
                                    if(b.cells[j+3]<0)throw new AssertionError("marked stair");
                                    tiles.println((b.cells[j]-t.cx)+" "+(b.cells[j+2]-t.cz)+" "+tile);
                                }
                            }
                            f.println(b.role+" "+(b.cells[j]-t.cx)+" "+b.cells[j+1]+" "+(b.cells[j+2]-t.cz)+" 0 0 0 0 - "+b.cells[j+3]);
                        }
                        continue;
                    }
                    int x=b.x-t.cx,z=b.z-t.cz;
                    if(b.blueprint.startsWith(Chronicle.PREFIX))
                        walk.printf(Locale.ROOT,"%s %d %d %d %d %s%n",b.blueprint,x,b.y,z,b.r,Chronicle.loot("life_market",b));
                    if(b.resident){homes++;minX=Math.min(minX,x);maxX=Math.max(maxX,x);minZ=Math.min(minZ,z);maxZ=Math.max(maxZ,z);}
                    f.println(b.role+" "+x+" "+b.y+" "+z+" "+b.r+" "+b.w+" "+b.d+" "+(b.resident?1:0)+" "+(b.blueprint.isBlank()?"-":b.blueprint)+" 0");
                }
            }
            Path dem=out.resolve(name+".bin");
            if(!Files.exists(dem))try(var d=new DataOutputStream(Files.newOutputStream(dem))){
                for(var v:t.heights){d.writeShort(v.ground());d.writeShort(v.top());}
            }
            System.out.printf(Locale.ROOT,"%s %s homes=%d dx=%d dz=%d roads=%d time=%.2fs%n",args[i],r.form(),homes,maxX-minX,maxZ-minZ,roads,(System.nanoTime()-start)*1e-9);
        }
    }
}
