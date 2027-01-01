package dev.terrasettlements;

import net.fabricmc.api.ModInitializer;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;

public final class TerraSettlements implements ModInitializer {
    public static final String ID = "terra_settlements";
    static StructureType<SettlementStructure> STRUCTURE;
    static StructurePieceType PIECE;
    static StructurePieceType RELIQUARY, EAST_PIECE;
    static StructureType<EasternRemnant.Ruin> EAST_RUIN;
    public static Identifier id(String path) { return Identifier.fromNamespaceAndPath(ID,path); }
    @Override public void onInitialize() {
        STRUCTURE = Registry.register(BuiltInRegistries.STRUCTURE_TYPE, id("settlement"), () -> SettlementStructure.CODEC);
        PIECE = Registry.register(BuiltInRegistries.STRUCTURE_PIECE, id("settlement_piece"), SettlementPiece::new);
        RELIQUARY = Registry.register(BuiltInRegistries.STRUCTURE_PIECE,id("kenoma_v1"),Reliquary::new);
        Registry.register(BuiltInRegistries.STRUCTURE_PLACEMENT,id("eastern_singleton"),EasternRemnant.Single.CODEC);
        EAST_RUIN=Registry.register(BuiltInRegistries.STRUCTURE_TYPE,id("eastern_ruin"),()->EasternRemnant.Ruin.CODEC);
        EAST_PIECE=Registry.register(BuiltInRegistries.STRUCTURE_PIECE,id("eastern_remnant"),EasternRemnant::new);
        KenomaShelves.install();
        Leaves.installMigration();
        Pilgrimage.install();
    }
}
