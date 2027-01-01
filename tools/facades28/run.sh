#!/usr/bin/env bash
# Reproducible test overlay. Full JDK 25 build uses tools/build.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."
unset PYTHONOPTIMIZE
base="${1:-releases/0.26.0/Terra-Settlements-0.26.0-Fabric-26.3.jar}"
mkdir -p build
work=$(mktemp -d build/survey28.XXXXXXXX)
echo "Results in $work"
new="$work/Terra-Settlements-0.28.0-Fabric-26.3.jar"
cases=(native_12345_1 valley_5_0 pass_5_1 slope_5_0 fork_5_0 bay_5_0 flat_3_0 flat_5_0 river_5_0 isle_5_0 snow_5_0 ordinary_5_1_2 ordinary_5_0_1)
extra=(flat_5_0_3_JUNGLE flat_5_0_3_COAST flat_5_0_3_DESERT flat_5_0_3_TAIGA)
python3 tools/facades28/audit.py
python3 tools/plains27/compile.py
python3 tools/plains27/package.py "$base" "$new"
python3 tools/facades28/verify_archive.py "$new"
python3 tools/plains27/replay.py "$new" "$work/current" "${cases[@]}" "${extra[@]}"
for name in "${cases[@]}" "${extra[@]}"; do test -s "$work/current/$name.tsv"; done
python3 tools/facades28/sites.py "$work/current" "${2:-survey/0.27}"
