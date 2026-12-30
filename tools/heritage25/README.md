# Three inhabited addresses, not another palette pack

Source geometry was measured in authored worlds/templates. The source inputs are pinned in
`residence-provenance.json`. Geometry is MIT under the notices in
`src/main/resources/META-INF/licenses/Heritage25-credits.txt`.
These are **not** substitutions for the exact accepted v16–v19 models.

| Address | Distinguishing fabric | Native player route |
|---|---|---|
| Rombik dyers' lodging | Two intersecting pitched volumes, blue glazed roof over a stone workshop, separate high sleeping wing. Three beds, chimney, working loom and heated dye bath. | Turn off the lane into an existing side doorway; upstairs via the original circulation. |
| Trek tidewatch | A real island cottage composed around a disproportionately tall lookout, NOT a scaled ground-floor hut. Two opposite original doorways four blocks apart in elevation. | Lower street entry and a new walkable flank stair/upper gallery; does not depend on filling the hill. An external upper street is not promised. |
| Port loom court | A pair of attached differently-roofed households under one parcel; lower dye kitchen supports the same wing that originally leaned against the hill; shared timber gallery and split-front entry. | Both original inhabited entry and raised door are reachable from the lane; two workstations and four authored beds. |

The three are **candidates**, not implicitly approved. Production uses an exact-ID
whitelist, the existing independent SHA-256 review ledger, an explicit climate,
terrain and use, and at most one copy per settlement. If the grade, a road, another
structure or an existing terrace would conflict, that commission may be missing.
Benchmark: not every town is supposed to contain a hill lookout and a waterfront workshop.

## Reproduce

On the 26.3 / JDK25 dependency set used by this repo:

    python tools/heritage25/residences.py --fantasy /path/FantasticVillage.zip --trek /path/Trek.zip --port /path/MedievalPortCity.zip
    TERRA_DEPS=/absolute/terra-deps bash tools/build.sh
    TERRA_DEPS=/absolute/terra-deps bash tools/heritage25/check.sh
    MC_CLIENT_JAR=/absolute/cache/client.jar OPENBLAS_NUM_THREADS=1 python tools/heritage25/render.py v25_trek_tidewatch 'upper room'

Each fixture view is an actual official-client model/texture projection of the native
26.3 blockstates. NEVER describe the simple neutral grass display pad as an image of
a generated settlement. Use a second QA pass against a newly generated, normally
saved MCA city before changing the production review ledger. No model or image
synthesis, modded textures, player data, entities, inventory contents or lore copied.

The unit gate checks every authored state against native placement in 4 rotations crossing
a chunk boundary, headroom/apron, unsupported block states, resident spawns, and no-jump
routes through openable doors with vanilla collision shapes and a player-width body.
The acceptance ledger is intentionally NOT modified by this subproject. Adding the accepted
filenames to the catalogue and exact admitted hashes to the independent ledger is the
integration owner's responsibility; adding a filename alone must not enable an unreviewed draw.
