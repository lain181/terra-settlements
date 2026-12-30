# Native QA: 0.24.0 and first surveyed provincial seat

**Independent verdict: a technical improvement at one ordinary site, not a fully certified overhaul.** Build evidence scoped to two exact JARs, not an unspecified future release. Baseline compiled from `08bf02c` SHA `b973fe2ccde5ddff92c9fa0848b12f836ce938f6e4dd66c11d488926a34aa8f5`; surveyed-seat integration from `bb7599b` SHA `9596040e00dc47e3811f8bd99b9aa2db6336acebfd69d6e9caf4a9afb07a1a4b`. The published 0.24.0 artifact's SHA starts `f60cc7c3`: all data resources match the source build, but 20 compiled class entries differ in bytes. No interchangeability claim.

Ordinary Minecraft 26.3 / Fabric Loader 0.20.1 / Fabric API 0.166.2+26.3, two separate new unedited saves, seed **12345**. `/tp @s 13784 75 21784`, `/locate structure terra_settlements:city` reports **13776,21776**. No `/place` or modifications to the generator/palette. Comparison photos use equal position, angle and vanilla-textured reconstruction from FULL Anvil on both sides. They are **not screenshots from an actual GPU client**. Lighting, entities, water and moving parts are not rendered faithfully.

| Actual result | 0.24.0 source | Surveyed seat |
|---|---:|---:|
| Inhabited houses / municipal 0.24 landmark models | 103 / 0 | 125 / 1 (cathedral) |
| Serialized pieces / FULL chunks in full piece extent | 265 / 156 | 288 / 195 |
| Block entities in those chunks, all types | 628 | 740 |
| Residents linked to a usable door and bed | 103/103 | 125/125 |
| Native-sized centered traversal; individual bed feet approached | 143/143 | 188/188 |
| Role-specific workstations reach tested by existing audit | 179/179 | 269/269 |
| Broader native-shape interaction set, includes barrels and crafting benches | 539/539 | 727/727 |
| Main network cleared / serialized street cells | 5,350/5,413 | 5,991/5,992 |
| Disconnected vs otherwise walkable street tiles | 6 | 0 |
| Distinct occupied residential model IDs | **40** | **23** |

**Inspect:** [same street and shop angles](evidence/normal-matched-024-vs-candidate.jpg), [approach towards new cathedral](evidence/normal-cathedral-024-vs-candidate.jpg), [baseline measurements](evidence/normal-024.json), [seat measurements](evidence/normal-seat.json). In the old approach, a roof eave obscures the view; after generation the upper cathedral is a real wayfinding landmark. This does not fix flat half-timber side walls and repeated housing. Actual raised-building roof proxy in the new seat is 28.0%, 24.7%, 31.5% for 0–32/32–65/65–95 blocks; do **not** call that a verified center→edge fade. One gravel block at (13831,66,21809) encroaches on a serialized road cell; the remaining roads are connected. In this candidate, no source-geometry overlaps (above floor / occupied parcel mask) or authored intrusion into road blocks were found. That is not equivalent to testing every bush, window or dynamic entity.

**Chunk order:** two independent new saves of the same candidate, quadrant tickets reversed outside the first center ticket. All 195 FULL pairs and all 288 serialized piece definitions match (digest `dde9a36c…`); no material changes in 87,346 represented architecture positions; no changes to 17,976 nominal road/headroom positions. **88** architectural block states differ only in wooden-door `open=true/false`, consistent with live inhabitants opening doors. **7,624** entire-world block states differ, including ordinary underground terrain/decoration. This is measured reconstruction determinism, not a claim that worlds are byte-identical. [Diff with examples](evidence/candidate-native-order.json).

**Control:** seed 12345 on regular terrain, `/tp @s -2968 96 6520`, `/locate` -2976,6512. Actual market town, 10 homes, no four-landmark capital; five Trek heritage lots across three types. 10/10 homes reachable and 15/15 role-specific workstations. This does not prove year-0.24 capitol generation in normal terrain.

**Superflat positive only:** independently generated 0.24.0 server, seed 12345, `/tp @s -3032 -58 2200`, `/locate -3040 2192`. 187 homes; real cathedral, palace, court, exchange at the one forum. 606 persisted pieces, 289/289 chunks, 1,020 block entities, 13,444 walkable street cells, 187/187 accessible residences. [Flat-world photo](evidence/native-flat-024-forum.jpg), [measurements](evidence/baseline-native-flat.json). This is not a map to a natural supercapital. A seed-12345 sample of 324,036,001 native ordinary random-spread grid cells (radii 0–9000) produced zero sites meeting all strict broadPlain prefilter checks among 594,099 surveyed high-probability lowland candidates. The scout excludes some biome/candidate combinations; this is **not proof of impossibility**. In the new actual site the result is a provincial seat, not a 350–650-home capital.

**Performance:** 4 exposed processors/2.5 GiB heap, shared headless AMD EPYC. Full extent + flush **after** confirming center: ordinary 14.45/15.00 seconds, flat 16.62 s; preparing the ordinary center itself took 47.38/40.44 s (chunk noise, neighbor refs, planner and save included). The latter is a performance warning; no claim of smooth survival FPS on an RTX 3070. Full figures and sizes are in JSON. No safe claim on villager AI path scheduling or game-client visuals/weather from these headless checks.
