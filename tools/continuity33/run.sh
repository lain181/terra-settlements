#!/usr/bin/env bash
set -euo pipefail
base=${1:?original 0.32.0 JAR required}
image=${2:-demo/receiver.jpg}
here=tools/continuity33
out=build/33
jar="$out/Terra-Settlements-0.33.0-Fabric-26.3.jar"
reader="$out/Terra-Settlements-0.33-Channel13.html"
mkdir -p "$out"
python3 "$here/print33.py"
python3 "$here/package.py" "$base" | tee "$out/package.log"
python3 "$here/reader.py" "$jar" "$image" "$reader"
node "$here/test.cjs" "$reader" | tee "$out/reader.log"
if [[ ${CHECK_ROUTES:-0} == 1 ]]; then
 python3 tools/plains27/compile.py
 bash tools/underseal31/probe.sh "$jar" | tee "$out/probe.log"
 read -ra cases <<< "$(cat tools/chronicles29/{main,extra}-cases.txt | tr '\n' ' ')"
 python3 tools/plains27/replay.py "$jar" "$out/replay" "${cases[@]}" >"$out/replay.log"
 diff -qr "${3:-survey/0.32}" "$out/replay"
fi
