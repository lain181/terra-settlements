package dev.terrasettlements;

import java.util.Optional;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureType;

public final class SettlementStructure extends Structure {
    static final MapCodec<SettlementStructure> CODEC=RecordCodecBuilder.mapCodec(i->i.group(
        settingsCodec(i), Codec.intRange(0,3).fieldOf("tier").forGetter(s->s.tier)
    ).apply(i,SettlementStructure::new));
    private final int tier;
    public SettlementStructure(StructureSettings settings,int tier){ super(settings);this.tier=tier; }
    @Override protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        var plan=SettlementPlan.create(context,tier);
        if(plan.isEmpty())return Optional.empty();
        var built=plan.get();
        return Optional.of(new GenerationStub(new BlockPos(built.x(),built.y()+1,built.z()), b->{built.pieces().forEach(b::addPiece); Reliquary.plan(built,tier,context.seed(),context.chunkPos(),context.heightAccessor().getMinY()).ifPresent(b::addPiece);}));
    }
    @Override public StructureType<?> type(){return TerraSettlements.STRUCTURE;}
}
