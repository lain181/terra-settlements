# Terra Settlements 0.38 — architectural curation and genuinely occupied quarters

Exact source provenance: 0.37.0 release archive SHA-256 `44441e885dc7989f4f6f3c262fd5746b43f78e732bafb8dbb7d8e06e46048fc9`. Reconstructed from the durable released source after temporary environment loss, verified against fresh worlds. No change to prior generated chunks or stored blueprint IDs. The 100-book Kenoma corpus (524 pages per locale), loot, Eastern Seal, Pilgrimage and world-generation performance patches are unchanged.

## Urban planning

An ordinary town/city can test one alternate connected urban fabric on the already selected site. Fewer duplicated secondary passages leave actual deep parcels. Short two-sided closes are surveyed and inhabited before scattered frontage, with fixed terrain envelope, bearing, real threshold and exact voxel/floor masks. The 48 additional deep court-house variants come from eight original habitable plans. The comparison retains actual house count, exact inner area, significant cultural and civic places, all three Chronicle IDs, total spatial extent and the building/road/field integrity. Ineligible alternatives are discarded, not converted into smaller villages. Historical fortress founding and existing large monuments remain. Dry river/drainage rules, grade cap, roads with rises/steps, public squares and cultivated outskirts are preserved.

## Architectural choices

All previous blueprints stay available for saved starts. The owner's explicit 26 favorites are stored in the `FavoriteArchitecture` class, and the original selected reference byte hashes are in `favorite-original-hashes.tsv`. Preferred architectural variants are offered only after the actual urban plan has been verified, with existing doorstep coordinates, floor level, profession, minimum bed count, and at least the previous covered floor area. No generic score changes can downgrade an entire previously viable city. Higher-priority preferred originals not fitting the parcel may instead occupy a real available street frontage, only after full geometry, adjoining windows, foundation and path checks. The licensed 29×48 original Trek manor is offered only on a properly classified suitable market-town mountain bench, not in every city, using bounded established-site geometry and an actual road approach. All 47 original pine street forms of the modern series are retained, and other original taiga models also remain in the catalogue. Exact selected originals keep their authored roofs. Other new original street houses receive muted district tones (slate core, brick trading districts, brown timber outer edge). Existing `RoofFinish36` IDs retain their old interpretation. No rejected broad plaster remap or unapproved experimental prototype enters the current catalogue.

Three expressly requested material-only derivatives (`v17_fantasy_posting_inn_lime38`, `v19_trek_plains_cottage_lime38`, `v21_guild_03_lime38`) use identical voxel indices, floor masks, roles, interiors and geometry as their original instances. The original source IDs and all license credits remain unchanged, and new starts use the corrected material variants only at an already permitted address. See `user-material-edits.json` for exact SHA provenance.

## Test commands

```
python3 tools/borough37/mews.py --check
python3 tools/borough38/deep.py --check
python3 tools/kenoma37/catalog.py
python3 tools/kenoma/check_edition.py
TERRA_DEPS=/path/to/deps bash tools/build.sh
TERRA_DEPS=/path/to/deps JAVA_TOOL_OPTIONS='-Dterra.qa.surface=true -Dterra.plan.debug=true' bash tools/terrain36/server.sh build/libs/terra-settlements-0.38.0-mc26.3-fabric.jar /tmp/new-city38-654 654
TERRA_DEPS=/path/to/deps bash tools/borough38/selected-native.sh build/libs/terra-settlements-0.38.0-mc26.3-fabric.jar /tmp/new-manor38 654 v19_trek_wooden_manor
```

The `SelectedArchitectureSurvey` is a controlled geometric plateau fixture; `SelectedArchitectureRuntime` instead explicitly searches the actual natural random-spread starts and native biome/terrain of Minecraft and reads placed blocks, without an injected or forced structure. It is not a guarantee of placement in every town. Candidate artifact SHA-256 `74ba8c8adb1e4302cd1fecd3106c18581cb0263d1ff8b35029fc10135d6951c6`; final test results appended after completion.

## Release verification

The final tested binary was frozen at SHA-256 `74ba8c8adb1e4302cd1fecd3106c18581cb0263d1ff8b35029fc10135d6951c6`. A separate clean javac/JAR build from this exact source contained all 4,758 identical non-directory archive members, with zero differing bytes in any member. All 2,948 identified lore/chronicle/loot/Pilgrimage source and resource entries match the 0.37 archive byte for byte. The bilingual corpus validator confirms 100 books and 524 pages in each language.

Two actual native Minecraft 26.3 sites were regenerated, not hand-drawn or height approximations:

| World seed | 0.37 dwellings | 0.38 dwellings | Core coverage (exact housing floor) | Observations |
|---|---:|---:|---|---|
| 654 | 138 | 160 | 2,897 → 3,975 blocks | Dense alternative accepted, extent 215×200, 79 distinct house templates |
| 88599380 | 92 | 95 | retained 2,036 after terrain-safe alternative declined | Exact preferred jettied rowhouse at X384 Y92 Z−1353; 9×15 |

Native registry tests checked all 26 exact selected originals, 47 pine street forms from the original modern set, three geometry-identical explicit material changes, 315 roof masks and the safety of old finish IDs. Controlled terrain fixtures cover nine combinations including valley, alpine, guild, pine, coast, fortress, provincial and monumental seats.

**Large manor status:** the exact original estate, unchanged 29×48 and 931 support cells, passes ordinary parcel placement, terrain and real linked driveway checks in an isolated intentionally vacant controlled bench test (0,125,−61). It was not found on eight prefiltered actual natural structure starts, and a 36-settlement controlled search also found no remaining compatible complete town parcel; the egress, neighbouring homes and surveyed envelope prevented placement. Thus it remains a rare offered authentic estate, not a proven natural spawn coordinate. Neither occupied lots nor slopes are flattened to force it. Future civic and street redesign can reserve sufficiently large estates early. The test scripts explicitly distinguish negative natural search and controlled positive parcel fit.
