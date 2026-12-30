# Headless native QA (not required by the mod)

Use the official JDK/Fabric/Minecraft inputs from `tools/bootstrap_native_deps.py /absolute/path/deps --client-textures`. Do not distribute any downloaded client, server or JDK. `native_run.py` starts an **empty, private save on loopback**, uses `/forceload`, `/save-all`, `/locate`, `/stop`, reads MCA and counts authoritative child records + FULL extent; never `/place`s buildings, does not alter generator settings. `--existing-copy PATH` creates a new copy, never opens original for editing. With multiple centers, run `--mode any` to expand even non-monumental settlements. `--reverse` reverses requested quadrant order, not scheduling of every Minecraft thread. For Alpha add `--type terra_alpina:alpine --companion /path/to/alpha18.jar`. Always record JAR SHA and preserve that immutable file.

Example from checkout root:

```sh
export D=/absolute/path/deps
export J=/absolute/path/mod.jar
python3 tools/settlement_qa/native_run.py --help
python3 tools/settlement_qa/native_run.py --src . --deps "$D" --jar "$J" --run /tmp/qa-fresh-a --seed 12345 --port 24691 --center 13784 21784 --mode any
python3 tools/architecture_replay/city_saved.py /tmp/qa-fresh-a --src "$J" --type city --x 13784 --z 21784 --out /tmp/qa-audit
mkdir -p /tmp/qa-adapters
"$D/jdk25/bin/javac" -cp "$(cat "$D/alpha8-classpath.txt")" -d /tmp/qa-adapters tools/settlement_qa/CollisionPalette.java
"$D/jdk25/bin/java" -cp "/tmp/qa-adapters:$(cat "$D/alpha8-classpath.txt")" CollisionPalette /tmp/shape26.3.json.gz
python3 tools/settlement_qa/player_walk.py /tmp/qa-fresh-a --repo . --type city --xz 13784 21784 --out /tmp/qa-audit/collision-walk.json --shapes /tmp/shape26.3.json.gz
# Repeat native_run with --reverse and a NEW --run /tmp/qa-fresh-b. After both close:
python3 tools/settlement_qa/order_diff.py /tmp/qa-fresh-a /tmp/qa-fresh-b --repo . --source "$J" --xz 13784 21784 --out /tmp/qa-audit/order.json
```

`player_walk.py` uses 0.6 × 1.8 centered cardinal player volumes, sweeps them over exact registered static vanilla collision boxes, permits 1-block jumps/openable wooden doors/fence gates. It does not model dynamic/scaffolding/powder-snow interactions, crouching or free-form sub-block lateral motion. Its failure is a **review flag**, not proof a player is trapped. It reports source-owned physical mass in addition to the preexisting more permissive two-block path approximation. It does not prove villager AI schedules. `saved_views.py` reads actual vanilla block states/models and explicit eye coordinates/targets from JSON: `[{"name":"church","eyeXZ":[13863,21830],"target":[13851,101,21796],"far":95,"height":90,"fov":86}]`. `--client` is the official client jar for local use only. Pictures are not claimed to be client screenshots, lightmaps, animated gameplay or weather verification.

`NativeCapitalScout.java` is an optional read-only flatness prefilter (Fabric diagnostic mod, separate sandbox without Terra Settlements). Use a temporary `fabric.mod.json` with an entrypoint `dev.terrasettlements.qa.NativeCapitalScout` to run a private native server at the ordinary seed. The observer only reads the actual generator's two native terrain height samplers, sea level and biome resolver, never places/modifies a block. It filters center biomes aggressively for performance and does not compute placement of individual houses, so cannot prove absence. Follow-up confirmation always requires a second untouched save with the real production JAR, without this plugin.
