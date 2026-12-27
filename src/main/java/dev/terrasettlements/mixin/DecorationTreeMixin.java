package dev.terrasettlements.mixin;
import dev.terrasettlements.SettlementDecoration;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.feature.TreeFeature;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
@Mixin(TreeFeature.class)
abstract class DecorationTreeMixin {
    @Inject(method="place",at=@At("HEAD"),cancellable=true)
    private void terra$settlementAvoidTree(WorldGenLevel level,ChunkGenerator generator,RandomSource random,BlockPos origin,CallbackInfoReturnable<Boolean> ci){
        if(SettlementDecoration.rejectTree(level,origin))ci.setReturnValue(false);
    }
}
