#!/usr/bin/env bash
# Inputs from the 0.27 control and 0.28 replay. Use the same camera for both.
set -euo pipefail
export TEST_27="$1" TEST_28="$2"
dest="$3"
make_views() {
    export WIDTH="$1" SHOTS="$2"
    shift 2
    blender -b --factory-startup -t "${THREADS:-6}" --python-exit-code 1 -P tools/facades28/render.py -- "$dest/renders" "$@"
}
make_views 1040 12 cut_guild_1 exterior_guild_1 cut_guild_6 exterior_guild_6
make_views 1900 15 native28 native22 close28
make_views 1320 10 guild28 quay28 crest28 pine28 lagoon28 sun28
bash tools/facades28/plates.sh "$dest/renders" "$dest"
