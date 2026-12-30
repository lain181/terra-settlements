# Historic core and rural-ward probe (planner projection)

The native 219c2061 test at seed 12345, X 13784 Z 21784 diagnosed a concrete land-use inversion: a massive ecclesiastical footprint occupied the intended rural ward because the previous score measured its **door's** distance from the charter centre, not the actual building's occupied body. This was not an issue with the name of the ward.

For new dispersed seats only, civic commission candidates now score the actual oriented body's expected centre and may not occupy the agricultural ward. A bounded pass reserves two real connected fields through the existing field/grade/road-access checker. A narrow, irregular historic close survives only when at least two new houses actually pass all site-fit and bearing checks; failed roads, homes and counters roll back. The formal 0.24 monumental forum path is unchanged. No saved piece identity or building template is changed, and no new anchor definition or denominator is introduced.

Same real 301×301 read-only native base height tile, 26.3 game classes, seed 12345. Axis1 (the preferred native survey) planner estimates, not saved chunk measurements:

| Metric | Baseline 05d4716 | Candidate |
|---|---:|---:|
| Inhabited houses | 104 | 90 |
| Distinct exact residential models | 45 | 43 |
| Largest exact-model count | 5 | 5 |
| Dry OLD ward projected roofed area | 37.35% | 37.54% |
| Dry OLD anchor radius32 projected roofed area | 35.07% | 32.44% |
| Dry CROFT ward projected roofed area | 60.36% | 24.49% |
| Dry CROFT anchor radius32 projected roofed area | 85.00% | 9.28% |
| Actual planned cropped/field-edge cells inside CROFT | 71 | 1539 |

The cathedral moves from X13850 Z21802 to X13793 Z21715; two additional local lanes provided four real homes in OLD territory. There is still no guarantee of 55–80% coverage in historic wards: the absolute OLD density barely improved and local aperture density actually fell. The 14-home reduction and altered public-space layout require the independent next saved-world review. Axis0 survey retried axis1, yielding the same layout: do not average the two projection classifications or claim they are two cities. Roof projection counts source raised columns, not native verified saved roof masks; expect different percentages from independent native Anvil QA.

Run `tools/NativeWardPlanProbe.java` with the actual base height tile and output directory, then `python3 tools/ward_plan_probe.py <tile> <dirs/axis*.tsv>`. All candidate bounds, grade checks, dry water boundaries and doorstep connections are the unchanged production solver. Native acceptance remains a release gate.
