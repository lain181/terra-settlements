# Individual, attributed town buildings for 0.17

These are hand-selected **real block-state crops of two independent worlds**, not procedurally recoloured cottages. The original source archives and Mojang textures are not distributed. All metadata coordinates below are inclusive and can be verified against the sources’ hashes.

| Blueprint / role | Original building and coordinates | What changed |
|---|---|---|
| `v17_mpc_sailmakers_row` / coastal port work-and-live row only | ForgiaDeiBuilder / Millenniar / sandto55, Medieval Port City 3.0.21, `Port Medieval City/region/r.-1.-1.mca`, stepped bands within world X −377…−360, Y 62…77, Z −32…−7. Entrance −374,63,−16. | Selected the actual continuous row, not neighbouring roofs; retained its asymmetrical massing, glazing, interior joinery, original street doors. Replaced its old hillside service level with a stepped pier with drainage gaps, piles, rails and end stairs. An internal opening joins the ground-floor loom and sleeping alcove to the street. Former puzzle blocks are inert structural materials. Do not select for ordinary inland houses. |
| `v17_lost_guild_fletcher` / fletcher's house & shop | LostInMC, Abandoned Village Returned to Glory; local Litematica X 144…154, Y 6…22, Z 45…59. Street doors at 152,7,51 and 152,7,53. | Original gabled, jettied half-timber house; one of its original two fletching tables is visible under the workshop awning. The other and the furnace remain inside. All three original upstairs beds are reached by an interior four-riser stair. Kept its own oak timbers and block palette; dropped ridge spikes. |
| `v17_lost_lane_house` / ordinary urban cottage, not a workshop | Same LostInMC world, but an independent small lot at local X 151…159, Y 10…22, Z 87…95. Door 153,11,91 facing west. | Seven blocks of frontage, genuine compact bed, stove, and two doors. Local foundations carry the original porch and contrasting stone gable down to a street rather than including a cut hillside. Removed source crop/pumpkin in pavement, simplified chimney pot and front rail. |

Medieval Port City original: [builder's release](https://www.curseforge.com/minecraft/worlds/medieval-port-city/files/6117736), [upstream MIT](https://www.curseforge.com/minecraft/worlds/medieval-port-city/license), [author screenshot of original waterfront district](https://media.forgecdn.net/attachments/1074/102/2025-01-21_17.png). Archive SHA-256 `fa7127b8c1a92ef5d1adbca1f3d166a1674e429696e8f5ab2f96059e967824eb`.

LostInMC original: [builder's release and project permission](https://www.patreon.com/posts/135922052), [builder's channel](https://www.youtube.com/@lostinminecraft_), [actual build walkthrough](https://www.youtube.com/watch?v=VnuBfgT2F3Q). File SHA-256 `2cdea04759312be7910fd0081b53302a693391597c891c37786eec12cc9869df`. Local Litematica index order is `[y,z,x]` with the signed selection dimensions retained in source; coordinates are unsigned region indices, not global world coords. No interiors were copied from screenshots or reconstructed from generic designs.

The portfolio’s first column includes the original surrounding blocks, sampled directly from the supplied author archive. The second and third place the real adapted states on an illustrative level road (grade y=0). To generate the complete plate supply the two original archives, in the order above, to `portfolio.py` with `MC_CLIENT_JAR` set.

The `source` render is the extracted, unmodified block states in the selected original world region (reoriented and mapped to supported visual block identifiers); `mod` is the exported data parsed back before rendering. The simple presentation ground surrounding these isolated footprints is not the map. Render cuts are not claimed to be live gameplay screenshots. No inventories, sign texts, entity data, scripts or player data are copied.

Recreate with Python 3.11+ and NumPy, supplying separately obtained originals:
```sh
python tools/architecture_v17_port/houses.py /path/to/medieval-port-city.zip
python tools/architecture_v17_port/lostintown.py /path/to/Lost-Abandoned-Village.litematic
python tools/architecture_v17_port/verify_paths.py
mkdir -p build/port17
MC_CLIENT_JAR=/path/to/26.3-client.jar python tools/architecture_v17_port/views.py v17_lost_guild_fletcher /path/to/Lost-Abandoned-Village.litematic
```

Conservative route verification treats full doors as openable, rejects crawling and jumping, and only walks a one-level step if supported by an oriented stair with enough headroom. It checks accessible spawn, a functioning POI and a reachable bed in each. For the port row it does **not** claim all historical room furnishings are accessible from the *one* street door; there are several original street and service doors.

In addition, built with the actual Minecraft 26.3 + Fabric classpath and ran the repository’s `BlueprintRuntimeAudit` for all three assets × four rotations. Results for clipping, entry, blocked apron, beds, spawns and survival of supported states were all zero. This uses actual Minecraft block state/placement methods with the repository's isolated world fixture, not a playthrough. The integration suite separately validates world generation.
