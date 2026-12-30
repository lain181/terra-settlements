"""Compile the planner and outer catalogue in isolation. pack.py selects only these two classes."""
import os,struct,re,json,subprocess as sp
from pathlib import Path
root=Path(__file__).resolve().parents[2]
os.chdir(root)
src=Path('src/main/java/dev/terrasettlements')
assets=Path('src/main/resources/assets/terra_settlements/blueprints')
tmp=Path('build/wardtest')
tmp.mkdir(parents=True,exist_ok=True)
def read(n):return (src/(n+'.java')).read_text()
def save(n,s):(tmp/(n+'.java')).write_text(s)
for n in ['ArchitectureReview','TerrainFit','AlpineSiting','SettlementKind','RoadSteps','BuildingUse']:save(n,read(n))
save('Palette','package dev.terrasettlements; enum Palette{'+','.join(re.findall(r'^    ([A-Z]+)\(Blocks',read('Palette'),re.M))+';}')
save('TerrainWorks','package dev.terrasettlements; final class TerrainWorks{'+read('TerrainWorks').split('class TerrainWorks {')[1].split('private static final')[0]+'}')
save('Vec3i','package net.minecraft.core; public class Vec3i{public int x,y,z;}')
save('BlockPos','package net.minecraft.core; public class BlockPos extends Vec3i{public BlockPos(int x,int y,int z){this.x=x;this.y=y;this.z=z;}}')
save('BoundingBox','''package net.minecraft.world.level.levelgen.structure;
public record BoundingBox(int minX,int minY,int minZ,int maxX,int maxY,int maxZ){
 public boolean intersects(int a,int b,int c,int d){return a<=maxX&&c>=minX&&b<=maxZ&&d>=minZ;}
 public boolean isInside(net.minecraft.core.Vec3i p){return p.y>=minY&&p.y<=maxY&&intersects(p.x,p.z,p.x,p.z);}
}''')
s=read('SettlementPlan')
s=s[:s.index('    static Optional<Result> create(')]+'}'
s=s[:s.index('    private static Surface surface(')]+s[s.index('    static double coreGradient'):]
save('SettlementPlan',re.sub('import net.minecraft.*','',s))
s=read('SettlementPiece');save('SettlementPiece','''package dev.terrasettlements; import java.util.*;import net.minecraft.world.level.levelgen.structure.BoundingBox;
import static dev.terrasettlements.SettlementPlan.*; import static dev.terrasettlements.BuildingUse.*;
final class SettlementPiece{BoundingBox boundingBox; BoundingBox getBoundingBox(){return boundingBox;}
'''+s[s.index('    final int role,'):s.index('        super(')]+'''this.boundingBox=bb;
'''+s[s.index('        this.role=role;'):s.index('        this.role=role;')].strip()+s[s.index('        this.role=role;'):].split('\n')[0]+'}}')
s=read('BlueprintCatalog')
s=re.sub(r'import (net\.|com\.).*|    private static final (Gson|Rotation).*','',s).replace('BlockState[][]','Object[][]')
s=s[:s.index('        private String regionalName')]+s[s.index('        Blueprint mirrored()'):]
s=s[:s.index('    private static <T')]+'''    private static Map<String,Blueprint> load(){
 var all=new LinkedHashMap<String,Blueprint>();
 try(var f=new DataInputStream(new BufferedInputStream(new FileInputStream("build/wardtest/models.bin")))){
 int count=f.readInt();for(int z=0;z<count;z++){
 Blueprint p=new Blueprint();p.id=f.readUTF();p.source=f.readUTF();p.roles=ints(f);p.families=f.readUTF().split(",");p.contexts=f.readUTF().split(",");
 p.w=f.readInt();p.d=f.readInt();p.height=f.readInt();p.spawn=ints(f);if(p.spawn.length==0)p.spawn=null;p.floor_mask=new int[f.readInt()][2];for(var row:p.floor_mask){row[0]=f.readInt();row[1]=f.readInt();}
 p.palette=new StateSpec[f.readInt()];for(int i=0;i<p.palette.length;i++)p.palette[i]=new StateSpec(f.readUTF(),Map.of("part",f.readUTF()));
 p.blocks=ints(f);p.validate();all.put(p.id,p);
 }}catch(IOException e){throw new RuntimeException(e);}
 '''+s[s.index('        // The wing changes'):]
save('BlueprintCatalog',s.rstrip()[:-1]+'''static int[] ints(DataInputStream f)throws IOException {int[] a=new int[f.readInt()];for(int i=0;i<a.length;i++)a[i]=f.readInt();return a;}}''')
with (tmp/'models.bin').open('wb') as f:
 def num(*a):f.write(struct.pack('>'+str(len(a))+'i',*a))
 def arr(a):num(len(a),*a)
 def txt(t):
  b=t.encode();f.write(struct.pack('>H',len(b))+b)
 files=json.loads((assets/'index.json').read_text());num(len(files))
 for file in files:
  a=json.loads((assets/file).read_text());txt(a['id']);txt(a['source']);arr(a['roles']);txt(','.join(a['families']));txt(','.join(a.get('contexts') or []));num(a['w'],a['d'],a['height']);arr(a.get('spawn') or []);num(len(a['floor_mask']))
  for pair in a['floor_mask']:num(*pair)
  num(len(a['palette']))
  for v in a['palette']:txt(v['Name']);txt((v.get('Properties') or {}).get('part',''))
  arr(a['blocks'])
sp.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',tmp,*tmp.glob('*.java'),*Path('tools/wards').glob('*.java')],check=True)
# Compile the catalogue's outer class with its real JSON loader and game-facing
# descriptors. None of the stand-ins or new nested classes are distributed.
api=Path('build/catalogue')
api.mkdir(exist_ok=True)
def decl(n,s):(api/(n+'.java')).write_text(s)
decl('Gson','''package com.google.gson; public class Gson{
 final dev.terrasettlements.FixtureReader f=new dev.terrasettlements.FixtureReader();
 public <T> T fromJson(java.io.Reader a,Class<T> t){return t.cast(f.index(a));}
 public <T> T fromJson(String a,Class<T> t){return t.cast(f.model(a));}}''')
decl('Rotation','package net.minecraft.world.level.block;public enum Rotation{NONE,CLOCKWISE_90,CLOCKWISE_180,COUNTERCLOCKWISE_90;}')
decl('Property','''package net.minecraft.world.level.block.state.properties;
public abstract class Property<T extends Comparable<T>>{
 public abstract String getName();public abstract java.util.Optional<T> getValue(String s);}''')
decl('BlockState','''package net.minecraft.world.level.block.state;
import net.minecraft.world.level.block.state.properties.Property;
abstract class Holder<S>{public abstract <T extends Comparable<T>> S setValue(Property<T> p,T value);}
public abstract class BlockState extends Holder<BlockState>{}''')
s=read('BlueprintCatalog')
s=s[:s.index('        private String regionalName')]+s[s.index('        Blueprint mirrored()'):]
s=re.sub(r'import net.*\.(BuiltInRegistries|Identifier|Blocks|Mirror);','',s)
decl('BlueprintCatalog',s)
sp.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-cp',tmp,'-d',api,*api.glob('*.java')],check=True)
