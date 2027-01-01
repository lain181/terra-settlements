#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../..";pwd)"; W="$1"; seed="$2"; version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$root/src/main/resources/fabric.mod.json"); mod="${3:-$root/build/libs/terra-settlements-$version-mc26.3-fabric.jar}"
D="${TERRA_DEPS:?native deps required}"; CP=$(cat "$D/alpha8-classpath.txt"); JAVA="$D/jdk25/bin"
mkdir -p "$W/mods" "$W/qa/data/minecraft/worldgen/world_preset"
"$JAVA/javac" --release 25 -proc:none -cp "$CP:$mod" -d "$W/qa" "$root/tools/kenoma37/DiscoveryProbe.java" "$root/tools/kenoma/qa/WorldMixin.java"
cp "$root/tools/kenoma/qa/probe.mixins.json" "$W/qa/"
echo '{"schemaVersion":1,"id":"terra_shelves_qa","version":"1.0.0","entrypoints":{"main":["dev.terrasettlements.DiscoveryProbe"]},"mixins":["probe.mixins.json"]}' > "$W/qa/fabric.mod.json"
unzip -p "$D/mc-unpacked/META-INF/versions/26.3/server-26.3.jar" data/minecraft/worldgen/world_preset/normal.json > "$W/qa/data/minecraft/worldgen/world_preset/flat_all_dimensions.json"
"$JAVA/jar" cf "$W/mods/shelves-test.jar" -C "$W/qa" .
cp "$D/fabric-api.jar" "$D/gametest.jar" "$mod" "$W/mods/"
L=$(echo "$CP"|tr : '\n'|grep -v -e fabric-api-unpacked -e fabric-api.jar|paste -sd:)
cd "$W"
"$JAVA/java" -Dterra.test.seed="$seed" -Dterra.qa.niche="${KENOMA_QA_NICHE:-false}" -Xms200m -Xmx1450m -XX:ActiveProcessorCount=2 -Dfabric-api.gametest -cp "$L" net.fabricmc.loader.impl.launch.knot.KnotServer nogui >qa.log 2>&1
test "$(cat discovery.result)" = PASS
grep DISCOVERY qa.log
