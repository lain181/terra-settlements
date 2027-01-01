#!/usr/bin/env bash
set -eu
dest=build/31/probe
mkdir -p "$dest"
java -m jdk.compiler/com.sun.tools.javac.Main -cp build/plains27 -d "$dest" tools/night30/Probe.java tools/underseal31/IssueProbe.java
unzip -oq "$1" 'dev/terrasettlements/Chronicle*.class' -d "$dest"
for probe in Probe IssueProbe; do
 java -ea -Xverify:all -cp "$dest:build/plains27:src/main/resources" "dev.terrasettlements.$probe" "$1"
done
