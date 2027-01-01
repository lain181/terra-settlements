import java.nio.file.*;
import java.util.zip.*;
import jdk.internal.org.objectweb.asm.*;

/** Port the two changed expressions in blueprintUrban to the pinned 0.29 host.
 * Same stack types at both continuation points. The existing per-chunk clip,
 * block test, loot key registration and old piece version guard stay intact. */
public class ReceiverOverlay {
    static final String P="dev/terrasettlements/",B=P+"SettlementPiece$Builder";
    static final String PIECE="L"+P+"SettlementPiece;",STR="Ljava/lang/String;";
    public static void main(String[] args)throws Exception{
        byte[] bytes;
        try(var zip=new ZipFile(args[0])){
            bytes=zip.getInputStream(zip.getEntry(B+".class")).readAllBytes();
        }
        if(bytes[7]!=69)throw new IllegalArgumentException("Expected 26.3 host");
        bytes[7]=65;
        var source=new ClassReader(bytes);
        var target=new ClassWriter(source,0);
        int[] edits={0,0};
        source.accept(new ClassVisitor(Opcodes.ASM8,target){
            @Override public MethodVisitor visitMethod(int flags,String method,String desc,String sig,String[] ex){
                var output=super.visitMethod(flags,method,desc,sig,ex);
                if(!method.equals("blueprintUrban"))return output;
                return new MethodVisitor(Opcodes.ASM8,output){
                    void coordinates(){
                        for(int i=5;i<=7;i++)super.visitVarInsn(Opcodes.ILOAD,i);
                    }
                    @Override public void visitMethodInsn(int op,String owner,String name,String descriptor,boolean itf){
                        if(op==Opcodes.INVOKESTATIC&&owner.equals(P+"Chronicle")&&name.equals("loot")&&descriptor.equals("("+STR+PIECE+")"+STR)){
                            coordinates();edits[0]++;
                            descriptor="("+STR+PIECE+"III)"+STR;
                        }
                        super.visitMethodInsn(op,owner,name,descriptor,itf);
                        if(op==Opcodes.INVOKEVIRTUAL&&owner.equals(P+"InteriorLife$At")&&name.equals("equals")&&descriptor.equals("(Ljava/lang/Object;)Z")){
                            edits[1]++;
                            super.visitVarInsn(Opcodes.ALOAD,0);
                            super.visitFieldInsn(Opcodes.GETFIELD,B,"this$0",PIECE);
                            coordinates();
                            super.visitMethodInsn(Opcodes.INVOKESTATIC,P+"Chronicle","stocked","(Z"+PIECE+"III)Z",false);
                        }
                    }
                    @Override public void visitMaxs(int stack,int locals){super.visitMaxs(stack+4,locals);}
                };
            }
        },0);
        if(edits[0]!=1||edits[1]!=1)throw new AssertionError(java.util.Arrays.toString(edits));
        byte[] result=target.toByteArray();result[7]=69;
        Files.write(Path.of(args[1]),result);
    }
}
