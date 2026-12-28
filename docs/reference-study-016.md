# Terra Settlements: measured reference studies, 2026-12-28

This study examines actual downloadable maps and published structure NBT, rather than treating promotional screenshots as measurements. The reference maps and mod assets remain private analysis inputs; no unlicensed map or mod assets are embedded in this project. Six buildings are newly authored; three coastal buildings are explicitly MIT-licensed, adapted from Medieval Port City with the original author and license notice and reproduction records in tools/licensed_port. Third-party MIT-licensed conifer reference data is a separate Alpina implementation with its own notices.

## Maps (seven distinct worlds)

- [Medieval Lords Venture, Silveran666](https://www.curseforge.com/minecraft/worlds/medieval-lords-venture/files/9186040)
- [Gendry’s Tavern – Medieval Village, TryzzMC](https://www.curseforge.com/minecraft/worlds/gendrys-tavern-medieval-village/files/7768650)
- [Medieval Worldcraft Castle, Silveran666](https://www.curseforge.com/minecraft/worlds/medieval-worldcraft-castle/files/7892686)
- [Town on the Mountain](https://www.curseforge.com/minecraft/worlds/town-on-the-mountain/files/9118524)
- [Medieval Port City](https://www.curseforge.com/minecraft/worlds/medieval-port-city/files/6117736) (ForgiaDeiBuilder/Millenniar), [King's Landing 2017](https://www.curseforge.com/minecraft/worlds/kings-landing-2017-version/files/5482657) (geeberry/WesterosCraft), and [Morgantown](https://www.curseforge.com/minecraft/worlds/morgantown-medieval-map/files/2627700) (MarkKalenArts).
 
Rural map group: 22,876 decoded chunks; 105 segmented roof candidates and 28 individual/candidate bounding volumes totaling 451,435 sampled block cells. Urban group: 5,040 King's Landing, 484 Port City, 900 Morgantown chunks. Town on the Mountain was also examined independently at a smaller crop and is counted only once. Aggregate non-overlapping study passes: 29,300 map chunks, not necessarily distinct built-up chunks.

| Actual study window | Visible roof mask (heuristic) | Median roof bbox |
|---|---:|---|
| Lords dense core, 320×405 | 20.2% | 15×16.5 |
| Lords hamlet, 265×180 | 5.3% | 14×13.5 |
| Lords northern hamlet | 5.1% | 12.5×12.5 |
| Gendry rural | 2.9% | 15×16 |
| Port City individual houses | — | 8×11, 11×8, 13×14 |

These measurements estimate roof coverage, not a building/lot density scoring formula. King's Landing measured 6–8 blocks clear between street-level walls, 4–6 under eaves, 18 blocks on one civic lane. A good street has near-continuous frontages, slight offsets, irregular joined volumes, compact secondary yards and a continuous walkable spine. Villages have separated hamlets, fields and practical shoreline access. Mountain approaches follow the existing slope and do not flatten entire districts. 
Actual sample Gendry inn bbox 46×52 with different door/floor levels, wings, kitchen, inn and delivery space; typical 18×13 house height12 with connected rooms, slabs and shutters. Do not clone the volumes; the objective is a functional roof/floor hierarchy rather than using the same trim repeatedly.

## Published structure mods (Minecraft 26.3 compatible reference versions)
Downloaded publisher distribution through the Modrinth public API; SHA-512 verified. [CTOV](https://modrinth.com/mod/ct-overhaul-village) 4.2.2a, [Towns & Towers](https://modrinth.com/datapack/towns-and-towers) 26.3, [Dungeons and Taverns](https://modrinth.com/mod/dungeons-and-taverns) 6.2.0. CTOV source repository license CC BY-NC-ND; parse only, no copy/modified asset release. Other mod geometry likewise reference only.

1192 selected actual structure NBT templates decoded: 259 CTOV, 501 T&T, 432 DnT. Median houses:

| Mod and house sample | Count | Width × Height × Depth | Occupied blocks | Distinct block IDs | Stair/slab medians |
|---|---:|---:|---:|---:|---:|
| CTOV | 172 | 9×10×9 | 335 | 19 | 55/14 |
| Towns & Towers | 147 | 7×7×8 | 188 | 20 | 19/28 |
| Dungeons and Taverns | 37 | 15×13×14 | 827 | 25 | 111/20 |

The DnT general sample includes smaller modular pieces, hence house data is separately listed. Sample classification from structure path; not all templates are buildings. Material diversity is diagnostic, not a quota. Roof structural sections and floor affordances matter more than decoration counts.

Optional tutorial reference links: [TheMythicalSausage medieval townhouse](https://www.youtube.com/watch?v=4NmGwMCEX_8), [BlueNerd medieval house](https://www.youtube.com/watch?v=CRg7P-tqTAU). These links are further learning references, not automatically transcribed/copied.

## Native baseline
Exact 0.15 source PR #7 head 3483e46 generated a real flat city with Minecraft 26.3/Fabric at seed 12345 X4248 Y79 Z6664. 38 residential doors, connected approaches and beds; 3972 planned connected road cells, 3958 actual walkable connected cells. Version 0.15 changed seven existing IDs. Two changed objects (windmill and stable) appeared; residential pieces were mostly older 0.8–0.10 designs. The absence of a v07_15 prefix alone is not evidence of missing 0.15 changes. Candidate must demonstrate actual native selection plus street-level layout, not just update a schematic atlas.
