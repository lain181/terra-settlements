#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
d="$(realpath "${TERRA_DEPS:-../deps}")"; base="${TERRA_MAIN_CLASSES:-build/classes}"; cp=$(cat "$d/alpha8-classpath.txt")
mkdir -p build/heritage/audit build/heritage/assets/terra_settlements/blueprints
python - <<'PY'
from pathlib import Path
import json
a=Path('src/main/resources/assets/terra_settlements/blueprints'); b=Path('build/heritage/assets/terra_settlements/blueprints'); ids=json.loads((a/'index.json').read_text()); (b/'index.json').write_text(json.dumps(list(dict.fromkeys(ids+[m['id']+'.json' for m in json.loads(Path('tools/heritage25/residence-provenance.json').read_text())['models']]))))
PY
"$d/jdk25/bin/javac" --release 25 -cp "$base:$cp" -d build/heritage/audit tools/{CraftAudit,BlueprintRuntimeAudit}.java tools/trek19/TrekWalkGate.java tools/heritage25/ResidenceGate.java
"$d/jdk25/bin/java" -Xmx1g -cp "build/heritage:src/main/resources:build/heritage/audit:$base:$cp" dev.terrasettlements.ResidenceGate "$@"
