# 0.26: what happened to ordinary towns outside the new city quarter?

Two separate new, unedited seed `12345` worlds, vanilla normal terrain, Fabric/Minecraft Java 26.3. `/forceload` generated the complete natural start and `/locate` confirmed it. The exact release JAR is `2727deacc88a90557c37039a0e8e3b4580cc271a0d51747ad7870434f65a2f2a`. Counts below are for the saved structure, not the planning projection. [Hashes, coordinates and raw counts](final026/normal-town-controls.json).

| Natural market town (X, Z) | Homes 0.25 → 0.26 | Pieces | Roofed merchant houses (`v26_`) | All walkable public road cells connected; 0.25 → 0.26 | Resident fronts reachable from public network; through to interior |
|---|---:|---:|---:|---:|---:|
| Coastal (8552, 9064) | 12 → 12 | 81 → 82 | 0 → 0 | 1,603 → 1,610 | 12/12; 12/12, both releases |
| Snow (−2968, 6520) | 12 → 12 | 91 → 91 | 0 → 0 | 1,516 → 1,520 | 12/12; 12/12, both releases |

* **Coast:** Dyer’s Lodging, Tidewatch and Loom Court keep their addresses. A rural croft moved from `(8560,70,9004)` to `(8562,71,9004)` with its garden and a short additional path. Its new front is connected, both beds and all three work targets are accessible.
* **Snow:** An upper road at Y103 crossed two outside foundation cells of the old mirrored valley forge (X−2979, Z6546–6547, floor Y102). A smaller smithy now fits one block west. Its front stays connected; 1/1 bed and 7/7 work targets are accessible. The mirrored forge’s previous scores were 1/1 and 5/5.
* **Attribution:** As a diagnostic only, reverted the one authored-floor-mask/road guard in the first 0.26 candidate and regenerated both natural starts. All serialized child data on both sites then matched 0.25 byte-for-byte in the canonical JSON representation. With the guard on, the initial 0.26 candidate and the final release produced identical serialized children on both sites; no 0.26 city house leaked into these towns. The changes above are deliberate re-siting, not a claim that both towns are bit-identical to 0.25.

Between both 0.26 runs, all 10,056 coastal and 12,873 snowy source-owned positions keep their materials. A few saved state properties differ (including pane connections and open doors). None of the coastal route cells changed; all 13 snowy differences in route/clearance cells are air ↔ one snow layer. This is not a claim that the complete worlds are state-identical.

## Reproduction and limits

`tools/settlement_qa/native_run.py --src . --deps /path/to/deps --jar /path/to/mod.jar --run /path/to/fresh-run --seed 12345 --center 8552 9064 --center -2968 6520 --mode any`. Use independent fresh directories for each JAR. `order_diff.py RUN_A RUN_B --repo . --source LEFT.jar --type market_town --xz X Z --out diff.json` compares the complete saved child lists and exact block states across the 72 / 80 paired `FULL` chunks. Unrelated vegetation or scheduled block-state changes are included in the separate full-extent counters; lighting, entities and block-entity inventories are not. Nonzero baked-source material replacements and road deltas versus 0.25 are explicit in the receipt.

Public access uses the `city_saved.walkable` / `flood_road` test (actual support and two-block clearance, cardinal neighbors, maximum one-block step). In 0.26, 11 coastal and 13 snowy planned road cells fail that conservative test; they are not counted as walkable, and none disconnect a resident entrance from the central component. Interior reach uses `player_walk.py` on each saved world with the vanilla 26.3 collision shape palette: 0.60×1.80 player, openable wood doors/gates, optional one-block step/jump; not live villager job claiming or a GPU client playthrough. These are two controls only, not a certification of all terrain or climates.
