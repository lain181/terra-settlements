"""JDK 21 fallback overlay. The main source tree also supports the full 26.3 build."""
from pathlib import Path
import sys,zipfile,tempfile,hashlib,subprocess as sp,json
here=Path(__file__).resolve().parent
root=here.parents[1]
base,out=map(Path,sys.argv[1:])
assert hashlib.sha256(base.read_bytes()).hexdigest()=='a4bade4897ad8199d90d5fee36451d8112600a552bff57df9828a4bf963325ca'
pkg='dev/terrasettlements/'
src=root/'src/main/java'/pkg
export='--add-exports=java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED'
def run(*args):sp.run(list(map(str,args)),check=True)
with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(base) as jar:
 t=Path(tmp)
 def stub(n,body):
  path=t/(n.replace('.','/')+'.java')
  path.parent.mkdir(parents=True,exist_ok=True)
  path.write_text('package '+n.rsplit('.',1)[0]+';\n'+body)
 m='net.minecraft.world.level.block.'
 stub('net.minecraft.core.Direction','public enum Direction{EAST,SOUTH,WEST,NORTH}')
 stub(m+'state.properties.Property','public class Property<T extends Comparable<T>>{}')
 stub(m+'state.properties.EnumProperty','public class EnumProperty<T extends Enum<T>> extends Property<T>{}')
 stub(m+'state.properties.BlockStateProperties','public class BlockStateProperties{public static EnumProperty<net.minecraft.core.Direction> HORIZONTAL_FACING=new EnumProperty<>();}')
 stub(m+'state.BlockState','public class BlockState extends State<BlockState>{public Object facing;}')
 stub(m+'state.State','''import net.minecraft.world.level.block.state.properties.Property;
 public class State<S>{
 @SuppressWarnings("unchecked")
 public <T extends Comparable<T>,V extends T> S setValue(Property<T> p,V value){BlockState s=new BlockState();s.facing=value;return (S)s;}}''')
 stub(m+'Block','public class Block{public net.minecraft.world.level.block.state.BlockState defaultBlockState(){return new net.minecraft.world.level.block.state.BlockState();}}')
 stub(m+'Blocks','public class Blocks{'+''.join('public static Block '+n+'_'+k+'=new Block();' for n in ['STONE_BRICK','MUD_BRICK','COBBLESTONE'] for k in ['STAIRS','SLAB'])+'}')
 stub('dev.terrasettlements.Palette','import net.minecraft.world.level.block.state.BlockState; enum Palette{VALLEY,DESERT,BADLANDS,CHERRY,DARKWOOD,SAVANNA,MARSH,ATLANTIC,SNOW,HIGHLAND,BIRCH; final BlockState stairs=new BlockState(),slab=new BlockState();}')
 stub('dev.terrasettlements.SettlementPlan','class SettlementPlan{record Cell(int x,int y,int z,int style){}}')
 run('java',export,'-m','jdk.compiler/com.sun.tools.javac.Main','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','-d',t,*t.rglob('*.java'),src/'RoadSteps.java',src/'RoadSurface.java',here/'Weave.java',here/'Audit.java')
 run('java','-Xverify:all','-cp',t,'dev.terrasettlements.Audit')
 parts=[jar.extract(pkg+'SettlementPiece'+suffix+'.class',t) for suffix in ('','$Builder')]
 run('java',export,'-cp',t,'Weave',*parts)
 patch={pkg+n+'.class':(t/pkg/(n+'.class')).read_bytes() for n in ['SettlementPiece','SettlementPiece$Builder','RoadSteps','RoadSurface']}
 patch['fabric.mod.json']=(root/'src/main/resources/fabric.mod.json').read_bytes()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as dst:
  for f in jar.namelist():
   if f not in patch:dst.writestr(f,jar.read(f))
  for f,b in patch.items():dst.writestr(f,b)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and set(z.namelist())-set(jar.namelist())=={pkg+'RoadSteps.class',pkg+'RoadSurface.class'}
  assert json.loads(z.read('fabric.mod.json'))['version']=='0.20.0'
