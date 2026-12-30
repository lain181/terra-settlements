import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import jdk.internal.org.objectweb.asm.*;

/**
 * Insert the two complete source-compiled, game-independent methods into their
 * existing 26.3 owners. All descriptors must agree. Preserve the other methods,
 * interfaces, manifest, game signatures and actual output class version.
 */
public class MethodOverlay {
    static final int API=Opcodes.ASM8;
    static ClassReader read(byte[] bytes) {
        byte[] copy=bytes.clone();
        if (copy[7]==69)copy[7]=65;  // local ASM reader supports Java 21
        return new ClassReader(copy);
    }
    static byte[] replace(byte[] original,byte[] compiled,String method) {
        var host=read(original);
        var update=read(compiled);
        if(!host.getClassName().equals(update.getClassName()))throw new AssertionError("class name");
        var out=new ClassWriter(host,0);
        int[] copied={0};
        host.accept(new ClassVisitor(API,out) {
            @Override public MethodVisitor visitMethod(int flags,String name,String desc,String sig,String[] ex) {
                if(!name.equals(method))return super.visitMethod(flags,name,desc,sig,ex);
                update.accept(new ClassVisitor(API) {
                    @Override public MethodVisitor visitMethod(int f,String n,String d,String s,String[] e){
                        if(!name.equals(n))return null;
                        if(!d.equals(desc)||f!=flags)throw new AssertionError("incompatible method "+n);
                        copied[0]++;
                        return out.visitMethod(flags,name,desc,sig,ex);
                    }
                },0);
                return null;
            }
        },0);
        if(copied[0]!=1)throw new AssertionError(method);
        var bytes=out.toByteArray();bytes[7]=original[7];return bytes;
    }
    static byte[] clearance(byte[] original){
        var host=read(original);
        var out=new ClassWriter(host,0);int[] edits={0};
        host.accept(new ClassVisitor(API,out){
            @Override public MethodVisitor visitMethod(int f,String n,String d,String s,String[] e){
                var result=super.visitMethod(f,n,d,s,e);
                if(!n.equals("blueprintUrban"))return result;
                return new MethodVisitor(API,result){
                    @Override public void visitIntInsn(int op,int x){
                        if(op==Opcodes.BIPUSH && x==50){x=84;edits[0]++;}
                        super.visitIntInsn(op,x);
                    }
                };
            }
        },0);
        if(edits[0]!=1)throw new AssertionError("height clearance");
        var bytes=out.toByteArray();bytes[7]=original[7];return bytes;
    }
    public static void main(String[] args)throws Exception{
        try(var zip=new ZipFile(args[0])){
            for(String name:List.of("SettlementPiece","SettlementPiece$Builder","BlueprintCatalog$Blueprint")){
                String file="dev/terrasettlements/"+name+".class";
                byte[] old=zip.getInputStream(zip.getEntry(file)).readAllBytes();
                var dest=Path.of("build/overlay24",file);
                Files.createDirectories(dest.getParent());
                var result=name.endsWith("$Builder")?clearance(old):
                    replace(old,Files.readAllBytes(Path.of("build/wardtest",file)),name.equals("SettlementPiece")?"makeBuilding":"validate");
                Files.write(dest,result);
            }
        }
    }
}
