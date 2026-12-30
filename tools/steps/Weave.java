import java.nio.file.*;
import jdk.internal.org.objectweb.asm.*;
public class Weave implements Opcodes {
 static String ns="dev/terrasettlements/", owner=ns+"SettlementPiece", state="Lnet/minecraft/world/level/block/state/BlockState;";
 public static void main(String[] args)throws Exception{
  for(String file:args){
   Path p=Path.of(file);byte[] b=Files.readAllBytes(p);
   if(b[7]!=69)throw new AssertionError();
   b[7]=65;
   ClassReader in=new ClassReader(b);
   ClassWriter out=new ClassWriter(in,0);
   int[] count={0};
   in.accept(new ClassVisitor(ASM8,out){
    public MethodVisitor visitMethod(int access,String name,String desc,String signature,String[] exceptions){
     var mv=super.visitMethod(access,name,desc,signature,exceptions);
     if(!name.equals("roads")&&!name.equals("road"))return mv;
     return new MethodVisitor(ASM8,mv){
      public void visitVarInsn(int code,int v){
       super.visitVarInsn(code,v);
       if(name.equals("roads")&&code==ALOAD&&v==1){
        super.visitMethodInsn(INVOKESTATIC,ns+"RoadSteps","plan","(Ljava/util/Collection;)Ljava/util/Collection;",false);
        count[0]++;
       }
       if(name.equals("road")&&code==ALOAD&&v==7){
        super.visitVarInsn(ILOAD,5);super.visitVarInsn(ALOAD,0);
        super.visitFieldInsn(GETFIELD,owner+"$Builder","this$0","L"+owner+";");
        super.visitFieldInsn(GETFIELD,owner,"p","L"+ns+"Palette;");
        super.visitMethodInsn(INVOKESTATIC,ns+"RoadSurface","select","("+state+"IL"+ns+"Palette;)"+state,false);
        count[0]++;
       }
      }
      public void visitMaxs(int max,int locals){super.visitMaxs(max+2,locals);}
     };
    }
   },0);
   if(count[0]!=1)throw new AssertionError(file+" "+count[0]);
   b=out.toByteArray(); b[7]=69;Files.write(p,b);
  }
 }
}
