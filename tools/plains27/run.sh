#!/usr/bin/env bash
# Run with java from a JDK 21 on PATH. Work in a fresh directory per run.
set -euo pipefail
cd "$(dirname "$0")/../.."
old="${1:-releases/0.26.0/Terra-Settlements-0.26.0-Fabric-26.3.jar}"
[[ -f "$old" ]] || { echo "Missing original 0.26.0 JAR at $old" >&2; exit 1; }
unset PYTHONOPTIMIZE
mkdir -p build
work=$(mktemp -d build/survey27.XXXXXXXX)
echo "Results in $work"
version=$(python3 -c 'import json; print(json.load(open("src/main/resources/fabric.mod.json"))["version"])')
new="$work/Terra-Settlements-$version-Fabric-26.3.jar"
cases=(native_12345_1 valley_5_0 pass_5_1 slope_5_0 fork_5_0 bay_5_0 flat_3_0 flat_5_0 river_5_0 isle_5_0 snow_5_0 ordinary_5_1_2 ordinary_5_0_1)
python3 tools/plains27/compile.py
python3 tools/plains27/package.py "$old" "$new"
python3 tools/plains27/replay.py "$old" "$work/base" "${cases[@]}"
python3 tools/plains27/replay.py "$new" "$work/current" "${cases[@]}"
for name in "${cases[@]}"; do
    test -s "$work/base/$name.tsv"
    test -s "$work/current/$name.tsv"
done
python3 tools/plains27/check.py "$work/base" "$work/current/"*.tsv
python3 tools/plains27/regress.py "$work/base" "$work/current"
echo "Verified ${#cases[@]} plan pairs in $work"
