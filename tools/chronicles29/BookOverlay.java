import java.nio.file.*;
import java.util.zip.*;
import jdk.internal.org.objectweb.asm.*;

/** Port just the two new expressions in Builder to the matching game-linked
 * class. No branch or type changes on the operand stack at either call site. */
public class BookOverlay {
    private static final String P="dev/terrasettlements/";
    private static final String B=P+"SettlementPiece$Builder";
    private static final String SURFACE="(IIL"+P+"Palette;JII)Lnet/minecraft/world/level/block/state/BlockState;";
    public static void main(String[] args)throws Exception{
        byte[] bytes;
        try(var zip=new ZipFile(args[0])){
            bytes=zip.getInputStream(zip.getEntry(B+".class")).readAllBytes();
        }
        byte version=bytes[7];
        if(version!=69)throw new IllegalArgumentException("Expected 26.3 host");
        bytes[7]=65;
        var source=new ClassReader(bytes);
        var target=new ClassWriter(source,0);
        int[] edits={0,0};
        source.accept(new ClassVisitor(Opcodes.ASM8,target){
            @Override public MethodVisitor visitMethod(int flags,String method,String desc,String sig,String[] ex){
                var output=super.visitMethod(flags,method,desc,sig,ex);
                if(!method.equals("blueprintUrban")&&!method.equals("road"))return output;
                return new MethodVisitor(Opcodes.ASM8,output){
                    @Override public void visitMethodInsn(int op,String owner,String name,String descriptor,boolean itf){
                        if(method.equals("road")&&op==Opcodes.INVOKESTATIC&&owner.equals(P+"StreetWorks")
                              &&name.equals("surface")&&descriptor.equals(SURFACE)){
                            edits[1]++;
                            owner=P+"TrailPaving";
                        }
                        super.visitMethodInsn(op,owner,name,descriptor,itf);
                        if(method.equals("blueprintUrban")&&op==Opcodes.INVOKEVIRTUAL&&owner.equals(P+"InteriorLife$Trade")
                              &&name.equals("table")&&descriptor.equals("()Ljava/lang/String;")){
                            edits[0]++;
                            super.visitVarInsn(Opcodes.ALOAD,0);
                            super.visitFieldInsn(Opcodes.GETFIELD,B,"this$0","L"+P+"SettlementPiece;");
                            super.visitMethodInsn(Opcodes.INVOKESTATIC,P+"Chronicle","loot",
                                "(Ljava/lang/String;L"+P+"SettlementPiece;)Ljava/lang/String;",false);
                        }
                    }
                    @Override public void visitMaxs(int stack,int locals){
                        super.visitMaxs(stack+(method.equals("blueprintUrban")?1:0),locals);
                    }
                };
            }
        },0);
        if(edits[0]!=1||edits[1]!=1)throw new AssertionError(java.util.Arrays.toString(edits));
        byte[] result=target.toByteArray();result[7]=version;
        Files.write(Path.of(args[1]),result);
    }
}
