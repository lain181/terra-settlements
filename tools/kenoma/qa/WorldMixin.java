package dev.terraqa;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import net.minecraft.gametest.framework.GameTestServer;
@Mixin(GameTestServer.class)
abstract class WorldMixin {
 @ModifyArg(method="<clinit>",at=@At(value="INVOKE",target="Lnet/minecraft/world/level/levelgen/WorldOptions;<init>(JZZ)V"),index=1)
 private static boolean generate(boolean old){return true;}
 @ModifyArg(method="<clinit>",at=@At(value="INVOKE",target="Lnet/minecraft/world/level/levelgen/WorldOptions;<init>(JZZ)V"),index=0)
 private static long seed(long old){return Long.getLong("terra.test.seed",654L);}
}
