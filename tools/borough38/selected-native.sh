#!/usr/bin/env bash
set -euo pipefail
mod=$(realpath "$1"); W="$2"; seed="$3"; target="$4"; root=$(cd "$(dirname "$0")/../..";pwd); D="${TERRA_DEPS:?native dependency folder required}"
CP=$(cat "$D/alpha8-classpath.txt"); B="$D/jdk25/bin"
mkdir -p "$W/mods" "$W/qa/data/minecraft/worldgen/world_preset"
"$B/javac" --release 25 -proc:none -cp "$CP:$mod" -d "$W/qa" "$root/tools/borough38/SelectedArchitectureRuntime.java" "$root/tools/kenoma/qa/WorldMixin.java"
cp "$root/tools/kenoma/qa/probe.mixins.json" "$W/qa/"
echo '{"schemaVersion":1,"id":"terra_architecture_qa","version":"1.0.0","entrypoints":{"main":["dev.terrasettlements.SelectedArchitectureRuntime"]},"mixins":["probe.mixins.json"]}' > "$W/qa/fabric.mod.json"
unzip -p "$D/mc-unpacked/META-INF/versions/26.3/server-26.3.jar" data/minecraft/worldgen/world_preset/normal.json > "$W/qa/data/minecraft/worldgen/world_preset/flat_all_dimensions.json"
"$B/jar" cf "$W/mods/test-probe.jar" -C "$W/qa" .
cp "$D/fabric-api.jar" "$D/gametest.jar" "$mod" "$W/mods/"
L=$(echo "$CP"|tr : '\n'|grep -v -e fabric-api-unpacked -e fabric-api.jar|paste -sd:)
cd "$W"
"$B/java" -Dterra.test.seed="$seed" -Dterra.qa.target="$target" -Dterra.qa.regions="${REGIONS:-12}" -Dterra.qa.limit="${LIMIT:-24}" -Dterra.qa.cx="${CX:-0}" -Dterra.qa.cz="${CZ:-0}" -Xms200m -Xmx1400m -XX:ActiveProcessorCount=2 -Dfabric-api.gametest -cp "$L" net.fabricmc.loader.impl.launch.knot.KnotServer nogui >qa.log 2>&1
grep 'SELECTED38 SUCCESS' qa.log
