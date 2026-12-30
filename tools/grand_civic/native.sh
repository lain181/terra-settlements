#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
D=${TERRA_DEPS:-$(realpath ../deps)};J=${JAVA_HOME:-$D/jdk25}/bin;CP=$(cat "$D/alpha8-classpath.txt")
TERRA_DEPS="$D" bash tools/build.sh
mkdir -p build/civic-native
"$J/javac" -cp "build/classes:$CP" -d build/civic-native tools/CraftAudit.java tools/BlueprintRuntimeAudit.java tools/grand_civic/CivicAccess.java
cp="build/civic-native:build/classes:src/main/resources:$CP"
"$J/java" -Xmx1g -Dterra.audit.blueprintPrefix=v07_24_atelier_ -cp "$cp" dev.terrasettlements.BlueprintRuntimeAudit
"$J/java" -Xmx1g -cp "$cp" dev.terrasettlements.CivicAccess build/civic-qa/native

if [[ "${CIVIC_BASELINE:-0}" == 1 ]]; then
  "$J/java" -Xmx1g -cp "$cp" dev.terrasettlements.CivicAccess build/civic-qa/native-024 baseline
fi
