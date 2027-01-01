#!/usr/bin/env bash
# Args: release.jar outputDirectory case...  Uses the original planner, real game classes + either a read-only native DEM or a named synthetic fixture.
set -euo pipefail
mod=$(realpath "$1"); W=$(realpath -m "$2"); shift 2; root=$(cd "$(dirname "$0")/../..";pwd); D="${TERRA_DEPS:?native dependency folder required}"
CP=$(cat "$D/alpha8-classpath.txt"); B="$D/jdk25/bin"; test -f "$mod"; mkdir -p "$W/classes"
"$B/javac" --release 25 -proc:none -cp "$CP:$mod" -d "$W/classes" "$root/tools/plains27/Survey27.java" "$root/tools/terrain36/Survey36.java"
cd "$root"; "$B/java" -Dterra.plan.debug=true -Xmx1250m -XX:ActiveProcessorCount=2 -cp "$W/classes:$mod:$CP" dev.terrasettlements.Survey36 "$W" "$@"
