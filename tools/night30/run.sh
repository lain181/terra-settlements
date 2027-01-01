#!/usr/bin/env bash
# Run in a clean source tree with the matching 0.29 JAR and plan directory.
set -euo pipefail
cd "$(dirname "$0")/../.."
unset PYTHONOPTIMIZE
base="${1:?0.29.0 JAR}"
old="${2:?reference plans}"
mkdir -p build
work=$(mktemp -d build/survey30.XXXXXXXX)
echo "Results in $work"
jar="$work/Terra-Settlements-0.30.0-Fabric-26.3.jar"
python3 tools/night30/rooms.py
python3 tools/night30/press.py
python3 tools/plains27/compile.py
python3 tools/night30/package.py "$base" "$jar"
java -m jdk.compiler/com.sun.tools.javac.Main -cp build/plains27 -d "$work/probe" tools/night30/Probe.java
unzip -oq "$jar" 'dev/terrasettlements/Chronicle*.class' -d "$work/probe"
java -ea -Xverify:all -cp "$work/probe:build/plains27:src/main/resources" dev.terrasettlements.Probe "$jar"
mapfile -t cases < <(cat tools/chronicles29/{main,extra}-cases.txt | tr -s '[:space:]' '\n' | grep .)
java -Xmx2200m -cp build/plains27:src/main/resources dev.terrasettlements.Survey27 "$work/src" "${cases[@]}"
python3 tools/plains27/replay.py "$jar" "$work/replay" "${cases[@]}"
diff -qr "$work/src" "$work/replay"
python3 tools/night30/audit30.py "$jar" "$work/replay" "$old"
