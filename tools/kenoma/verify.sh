#!/usr/bin/env bash
# Builds an isolated GameTest add-on. It never enters the release artifact.
set -euo pipefail
cd "$(dirname "$0")/../.."
if grep -q '"version": "0.37.0"' src/main/resources/fabric.mod.json; then
    export TERRA_DEPS="${TERRA_DEPS:-$PWD/../alpina7-deps}"
    exec bash tools/kenoma37/native.sh "$(mktemp -d)" "${1:-654}"
fi
deps="${TERRA_DEPS:-$PWD/../alpina7-deps}"
export PATH="${JAVA_HOME:-$deps/jdk25}/bin:$PATH"
CP=$(cat "$deps/alpha8-classpath.txt")
work=$(mktemp -d)
echo "Test folder $work"
qa=tools/kenoma/qa
preset=data/minecraft/worldgen/world_preset/flat_all_dimensions.json
mkdir -p "$work/test/$(dirname "$preset")" "$work/mods"
unzip -p "$deps/mc-unpacked/META-INF/versions/26.3/server-26.3.jar" data/minecraft/worldgen/world_preset/normal.json >"$work/test/$preset"
javac -proc:none -cp "$CP:build/classes" -d "$work/test" "$qa"/*.java
cp "$qa"/*.json "$work/test/"
jar cf "$work/mods/probe.jar" -C "$work/test" .
version=$(python3 -c 'import json;print(json.load(open("src/main/resources/fabric.mod.json"))["version"])')
cp "build/libs/terra-settlements-${version}-mc26.3-fabric.jar" "$deps/fabric-api.jar" "$work/mods/"
curl --retry 2 -fsSL 'https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-gametest-api-v1/4.0.36+3434d6d95d/fabric-gametest-api-v1-4.0.36+3434d6d95d.jar' -o "$work/mods/gametest.jar"
L=$(echo "$CP"|tr : '\n'|grep -v -e 'fabric-api-unpacked' -e 'fabric-api.jar'|paste -sd:)
cd "$work"
java -Dterra.test.seed="${1:-654}" -Xmx4500m -XX:ActiveProcessorCount=5 -Dfabric-api.gametest -cp "$L" net.fabricmc.loader.impl.launch.knot.KnotServer nogui >log 2>&1
grep PROBE log
grep -q 'PROBE SUCCESS' log
