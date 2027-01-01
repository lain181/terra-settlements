#!/usr/bin/env bash
# Use a clean checkout. Arguments are the exact 0.28.0 JAR and 0.28 plan directory.
set -euo pipefail
cd "$(dirname "$0")/../.."
unset PYTHONOPTIMIZE
base="${1:?Expected the 0.28.0 development JAR}"
old="${2:?Expected the 0.28.0 survey directory}"
mkdir -p build
work=$(mktemp -d build/survey29.XXXXXXXX)
echo "Results in $work"
new="$work/Terra-Settlements-0.29.0-Fabric-26.3.jar"
python3 tools/chronicles29/places.py
python3 tools/chronicles29/books.py
python3 tools/plains27/compile.py
python3 tools/chronicles29/package.py "$base" "$new"
for name in main extra; do
    mapfile -t cases < <(tr -s '[:space:]' '\n' <"tools/chronicles29/$name-cases.txt" | grep .)
    java -Xmx2100m -cp build/plains27:src/main/resources dev.terrasettlements.Survey27 "$work/$name-src" "${cases[@]}" | tee "$work/$name-src.log"
    python3 tools/plains27/replay.py "$new" "$work/$name" "${cases[@]}" | tee "$work/$name.log"
    diff -qr "$work/$name-src" "$work/$name"
    for case_name in "${cases[@]}"; do test -s "$work/$name/$case_name.tsv"; done
done
python3 tools/plains27/check.py "$old" "$work/main/"*.tsv | tee "$work/geometry.log"
python3 tools/chronicles29/verify.py "$work/main" | tee "$work/walks.log"
python3 tools/chronicles29/extra.py "$work/extra" | tee "$work/extra-geometry.log"
