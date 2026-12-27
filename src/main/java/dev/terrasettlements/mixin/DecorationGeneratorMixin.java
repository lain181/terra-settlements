package dev.terrasettlements.mixin;
import dev.terrasettlements.SettlementDecoration;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(ChunkGenerator.class)
abstract class DecorationGeneratorMixin {
    @Inject(method="applyBiomeDecoration",at=@At("HEAD"))
    private void terra$settlementDecorationBegin(WorldGenLevel level,ChunkAccess chunk,StructureManager structures,CallbackInfo ci){SettlementDecoration.begin(level,chunk,structures);}
    @Inject(method="applyBiomeDecoration",at=@At("RETURN"))
    private void terra$settlementDecorationFinish(WorldGenLevel level,ChunkAccess chunk,StructureManager structures,CallbackInfo ci){SettlementDecoration.finish(level,chunk);}
}
