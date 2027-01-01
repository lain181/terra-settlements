package dev.terrasettlements;
import java.nio.file.*;
/** Run the actual game classes / structure-piece planner on a saved vanilla DEM and adversarial height sources. */
public final class Survey36 {
    public static void main(String[] args) throws Exception {
        net.minecraft.SharedConstants.tryDetectVersion();
        net.minecraft.server.Bootstrap.bootStrap();
        Survey27.main(args);
    }
}
