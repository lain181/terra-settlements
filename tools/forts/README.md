# Rebuilding the gate kit / testing the survey

`python tools/forts/architecture.py` reproduces the original 3 gate/gallery templates and 11 curved wall-bay module geometries from the existing 0.22 curtain assets. Those 11 bend values are **one** architectural work bay, not 11 different buildings.

For the credited keep, obtain the separately licensed exact Trek archive identified in `trek-keep-manifest.json` and see its included notice in `src/main/resources/META-INF/licenses/Trek.txt`. From the repository root with the documented Minecraft 26.3 client/server classpath and JDK 25:

```sh
python tools/forts/trek_keep.py prepare /path/to/trek.zip /tmp/keep-states.json
javac --release 25 -cp "$MINECRAFT_CP" -d build/fort-tools tools/trek19/TrekRotate.java
java -cp "build/fort-tools:$MINECRAFT_CP" TrekRotate /tmp/keep-states.json /tmp/keep-rotations.json
python tools/forts/trek_keep.py finish /path/to/trek.zip /tmp/keep-rotations.json
```

Build first via `tools/build.sh`, then compile `tools/forts/FortressSurveyAudit.java` against `build/classes:src/main/resources:$MINECRAFT_CP` and run `dev.terrasettlements.FortressSurveyAudit`. True terrain samples and geography claims are separate; see [the documented seeds and limits](../../docs/fortresses-survey.md).

`wallwalk_saved.py SERVER_RUN START_X START_Z --shapes shape26.3.json.gz --output check.json` reads an unmodified native save in SERVER_RUN/smoke-world. Supply the official 26.3 static vanilla collision-box registry (the independent QA exporter), not axis-aligned bounding boxes of building lots. `inside_views.py` likewise requires the **native** 26.3 Minecraft client JAR and that registry; it only renders an actual saved FULL column at a checked standing position, never a planned/imagined building. See `--help`. Neither tool writes to the world.
