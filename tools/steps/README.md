# Sloped streets · Fabric 26.3

The normal full build uses tools/build.sh. Alternatively run python3 tools/steps/build.py <0.19.0-jar> <output-jar> on JDK 21. This compiles the two helpers against minimal signatures and inserts their calls into the two methods of the pinned release. Test doubles and the weaver are excluded from the mod.

The Cells array stores uphill direction as -1 east, -2 south, -3 west, -4 north and -5 bottom slab. Existing nonnegative cells keep their old surfaces. Plan before chunk partitioning. Ordinary roads only. Bridge decks and field pieces stay unchanged. A stair can represent one direction, so a complicated multi-slope junction may still require a jump from some sides.

Audit.java checks synthetic layouts with mock states and does not run Minecraft. Check actual intersections and village paths in newly generated settlements in game.
