#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
DEPS="${TERRA_DEPS:-$ROOT/../alpina7-deps}"
JAVA_HOME="${JAVA_HOME:-$DEPS/jdk25}"
CP="$(cat "$DEPS/alpha8-classpath.txt")"
mkdir -p build/classes build/libs
rm -rf build/classes
mkdir build/classes
mapfile -t source < <(find src/main/java -name '*.java' -print | sort)
"$JAVA_HOME/bin/javac" --release 25 -cp "$CP" -d build/classes "${source[@]}"
"$JAVA_HOME/bin/jar" --create --file build/libs/terra-settlements-0.7.4-mc26.3-fabric.jar -C build/classes . -C src/main/resources .
