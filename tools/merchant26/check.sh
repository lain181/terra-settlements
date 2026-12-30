#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d="$(realpath "${TERRA_DEPS:-../deps}")"; base="${TERRA_MAIN_CLASSES:-build/classes}"; cp=$(cat "$d/alpha8-classpath.txt")
python tools/merchant26/houses.py --check
mkdir -p build/merchant26/audit
"$d/jdk25/bin/javac" --release 25 -cp "$base:$cp" -d build/merchant26/audit tools/{CraftAudit,BlueprintRuntimeAudit}.java tools/trek19/TrekWalkGate.java tools/merchant26/QuarterHouseGate.java
"$d/jdk25/bin/java" -Xmx1g -cp "src/main/resources:build/merchant26/audit:$base:$cp" dev.terrasettlements.QuarterHouseGate "$@"
