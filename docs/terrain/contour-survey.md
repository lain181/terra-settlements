# Terrain-first earthworks and capital catchments

The 0.24.0 forge could sit at the correct height and still have a pale timber belt:
the writer painted the external service apron with the *interior floor* palette for
all non-v07/v19 blueprints. The old pad also allowed up to eight blocks of fill
at a low corner regardless of how much of the footprint needed to be filled.
The metropolitan site test rejected an entire 257×257 patch on any bad grid
sample. A flat forest and plains also shared a palette.

## Geometry decisions and references

* [The Swiss Open-Air Museum, house from Malvaglia (821)](https://ballenberg.ch/en/discover-the-museum/exhibitions/construction-site-switzerland/) places timber habitation on a masonry cellar on a natural slope. The transferable principle is a visible *local* stone base meeting the slope, not a timber plate out to every boundary. The algorithm keeps level native grass, allows an outside tread as much as two blocks below the entrance, keeps the uphill grass cap over short retaining masonry, and never assigns indoor floor planks to that apron. It does **not** create an inhabitable cellar under every house.
* [Hallstatt town and lake, UNESCO/ICOMOS evaluation](https://whc.unesco.org/document/154323) shows the town following a narrow continuous bench rather than draining the lake or cutting away the entire slope. Dry occupation and water contact are separate: only actual pier designs are allowed to extend piles through water. An unusable interior strip is a reason to abandon a house; an isolated unusable edge is not a reason to flatten an entire district.
* The extents below are *original engineering limits in Minecraft blocks*, not measurements of those historic buildings. The criticised in-mod forge is the specific licensed `v17_rural_village_forge`, not a substitute concept illustration.

## Algorithm and bounds

1. Probe the rotated actual floor, eaves, edge and door landing. A coarse pass
   rejects only definite bad extrema. Every accepted ordinary plot then checks
   every relevant column at one-block resolution. Native fluid, neighboring water
   above the proposed floor, poor headroom or an impractical street connection
   veto the lot. Street geometry and approved map footprints are not moved.
2. Select a door-reachable floor from a bounded histogram of actual load-bearing
   columns. Balance cut and fill before the skirt is emitted. A loaded column may
   rise at most four blocks for a small house, three for a larger one; cuts inside
   the house are at most one block. The mean fill may not exceed 1.2/1.0 blocks
   (small/large). At most about one eighth of supported columns can need three
   or more blocks of fill. Dry natural land outside the actual outline is not
   included as equivalent structural earthwork.
3. Before booking the lot, probe three layers of solid, fluid-free native
   substrate on a staggered 8×8 lattice inside the real floor (including porches);
   a narrow house missing the grid gets one central actual support probe.
   A depth-3 core is a shallow-roof screen, **not** a geotechnical proof of the
   whole volume or of later cave carving. Height data and boreholes are scoped
   to one structure start, shared across retries, never cached globally.
   The 265×265 metropolitan extent has at most 1,156 lattice positions
   (1,139 at the tested origin); the cache also serves narrow off-grid footprints. Hard cap:
   2,560 native bores per start, then reject unevidenced positions. No neighboring
   chunk lookup or world write is used in the survey.
4. Existing nearby-frontage/footprint alternatives run through the same gate.
   Failed lots stay empty. A new land footing must contact dry, solid ground at
   most five blocks below its cap (at most four added courses); it does not
   blindly descend through a late cave or water. Stamped architectural blocks
   still assume the generator's base terrain. A carver or another mod can later
   alter reality, so this is not a universal guarantee against terrain damage.
5. The capital sits on a *connected* wide plain. Gated by unchanged
   regional rarity/spacing, the center and at least 13/25 climate samples must
   belong to the extensible biome tag `#terra_settlements:capital_plains` (vanilla
   plains and sunflower plains by default). An 8-block midpoint checks the edges
   of a 17×17 mesh whose nodes are 16 blocks apart. The region may have ≤8% wet
   nodes; ≥70% must be reachable over dry gentle transitions (≤4/16, ≤3/8,
   within ±16 blocks of the center), ≥50% in every quadrant, plus three of the
   four 96-block cardinal anchors. Each actual square, house and avenue still
   needs its finer terrain tests; broad-plain eligibility is **not** a confirmed capital.

New pieces persist `Contour:1` alongside unchanged grade cell encoding. Old saved
pieces lacking this property retain their old post-process behavior, even if an
unvisited neighboring chunk gets built later. No ID is renamed or removed.

## Validation

* `tools/TerrainFitAudit.java`: 13/13 deterministic assertions including a real
  off-grid failure case in the algorithm (synthetic ravine/river only at the
  midpoint), forest, wet shore, steep field, level plain, edge pond, isolated
  corner, excessive fill, high landing, cache mesh.
* `tools/ContourPieceAudit.java`: real 26.3 native states/writer on controlled
  detached inputs. The exact v17 forge in BIRCH, 4 rotations crossing chunk edges,
  both old and new NBT (full vs per-chunk comparison): 128 exposed legacy birch
  caps, **zero** new birch caps, 128 two-block-lower andesite treads. These are
  aggregate test cells; this is **not** 128 different buildings or a saved natural village.
* Existing `GradeClipAudit`: 840 catalog/rotation cases, zero out-of-clip reads or
  full/per-chunk differences. The old `PlannerAudit` reports a bounding-box
  overlap for profile 0/tier 3 on both the unmodified distributed 0.24.0 JAR and
  this change; flat tiers 0–2 produce the same counts. Do not equate box overlap
  with a demonstrated occupied-voxel overlap, or describe the legacy suite as green.
* Official Fabric 0.20.1 + server 26.3 started in an isolated seed-12345 normal
  world. The old 0.17 village locator near (-1048,1144) did not return within
  its 240 s timebox; this pass does not offer that village as a confirmed seed.
  See the independent integrated native QA for actual saved sites, public
  waypoints and performance, rather than relabelling a terrain scout or a fixture.

Reproduce the two focused tests after the ordinary native build, from repository root:

```bash
export TERRA_DEPS=/absolute/path/to/your/private/deps
bash tools/build.sh
CP="build/classes:src/main/resources:$(cat "$TERRA_DEPS/alpha8-classpath.txt")"
mkdir -p build/terrain-check
"$TERRA_DEPS/jdk25/bin/javac" --release 25 -cp "$CP" -d build/terrain-check \
  tools/CraftAudit.java tools/TerrainFitAudit.java tools/ContourPieceAudit.java tools/GradeClipAudit.java
for test in TerrainFitAudit ContourPieceAudit GradeClipAudit; do
  "$TERRA_DEPS/jdk25/bin/java" -Xmx1g -cp "build/terrain-check:$CP" "dev.terrasettlements.$test"
done
```
