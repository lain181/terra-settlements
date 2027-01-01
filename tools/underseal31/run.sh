#!/usr/bin/env bash
# From the extracted source tree: bash tools/underseal31/run.sh /path/to/0.30.jar survey/0.30 demo/receiver.jpg
set -euo pipefail
base=${1:?0.30 jar required}
ref=${2:-survey/0.30}
image=${3:-demo/receiver.jpg}
here=tools/underseal31
out=build/31
jar="$out/Terra-Settlements-0.31.0-Fabric-26.3.jar"
reader="$out/Terra-Settlements-0.31-Underseal.html"
mkdir -p "$out"
python3 "$here/press.py"
python3 tools/plains27/compile.py
python3 "$here/package.py" "$base"
bash "$here/probe.sh" "$jar" | tee "$out/probe.log"
read -ra cases <<< "$(cat tools/chronicles29/{main,extra}-cases.txt | tr '\n' ' ')"
java -Xmx2100m -cp build/plains27:src/main/resources dev.terrasettlements.Survey27 "$out/plans" "${cases[@]}" >"$out/src.log"
python3 tools/plains27/replay.py "$jar" "$out/replay" "${cases[@]}" >"$out/replay.log"
diff -qr "$out/plans" "$out/replay"
python3 "$here/check.py" "$ref" "$out/replay" "$jar"
python3 tools/plains27/check.py "$ref" "$out/replay/"*.tsv > "$out/audit.log"
python3 "$here/listen.py" "$image" "$reader" "$out/replay"
node "$here/test-reader.cjs" "$reader"
