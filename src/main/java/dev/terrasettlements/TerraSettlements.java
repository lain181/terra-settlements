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
    public static Identifier id(String path) { return Identifier.fromNamespaceAndPath(ID,path); }
    @Override public void onInitialize() {
        STRUCTURE = Registry.register(BuiltInRegistries.STRUCTURE_TYPE, id("settlement"), () -> SettlementStructure.CODEC);
        PIECE = Registry.register(BuiltInRegistries.STRUCTURE_PIECE, id("settlement_piece"), SettlementPiece::new);
    }
}
