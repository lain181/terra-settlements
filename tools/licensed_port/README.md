# Three licensed blocks-first adaptations
The two compact gabled workshops and the three-bay shop row are adapted from individual block states from **Medieval Port City**, release 3.0.21 (Minecraft 1.21.3), project 862643. Owner: ForgiaDeiBuilder; author: Millenniar; contributor: sandto55. For the upstream source, SHA-256, permission notice and terms see [the packaged license](../../src/main/resources/META-INF/licenses/Medieval-Port-City.txt). The source ZIP is not distributed with this mod.

Run from this repository with Python 3.11+:

    python tools/licensed_port/extract_houses.py /path/to/original-port-city.zip

The importer rejects other archives and reads only the single necessary region (no player records or world archive shipped). Its output stores block IDs, block-state properties, a grading mask and entry metadata only, not entity/block-entity data, loot, sign text or inventory. Bounds, entrance transform and block counts are in **source-cuts.json**. The first two use the original doorway; the third centers the street-facing entrance, retains the side one, connects the three rooms, and supplies stairs to the upper stalls and a foundation where the upstream market backed onto a hill. The two gables share the upstream harbor's local architecture but preserve quite different jobs, interiors and chimney/storage details. The third preserves the red/white canopy and distinct timber construction.

Verification against the running 26.3 block registry and placement classes: 3 blueprints × 4 rotations; clipped and unclipped placements identical. No errors for entrance, apron, retained beds, resident spawn, or support checks. Rerunning the importer against the documented archive produced byte-identical model JSON.
