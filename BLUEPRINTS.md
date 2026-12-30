# Каталог построек Terra Settlements

Версия 0.24.0 загружает 675 моделей из [индекса](src/main/resources/assets/terra_settlements/blueprints/index.json). Префикс в имени файла может обозначать старую версию или семейство моделей. Планировщик и сохранённые поселения используют эти идентификаторы. Для сборки мода достаточно файлов из `src`.

## Архитектура и проверка

| Материал | Что описано |
| --- | --- |
| [Соборная площадь](docs/monuments-024.md) | Четыре главных здания, габариты, проверка входов и улиц |
| [Столицы](docs/capitals-023.md) | Выбор равнины, площадь и застройка на окраинах |
| [Крепости](docs/citadels-022.md) | Замки, стены, торговые ряды и плотная застройка |
| [Жилые кварталы](docs/wards-021.md) | Региональные стили и варианты домов |
| [Уличная сеть](docs/ward-planning.md) | Привязка улиц к рельефу и размещение участков |
| [Отбор построек](src/main/resources/assets/terra_settlements/architecture-approved.tsv) | Контрольные суммы одобренных моделей из карт |

## Авторы и условия использования

- **LostInMC** разрешил использовать отдельные постройки с указанием авторства. [Канал автора](https://www.youtube.com/channel/UCHg4hrFx6US6yRCp7_1L2DQ/) · [Medieval Castle and Village](https://www.planetminecraft.com/project/medieval-castle-and-village-free-map-download/) · [Abandoned to Restored Village](https://www.patreon.com/posts/135922052)
- **ForgiaDeiBuilder, Millenniar, sandto55** создали [Medieval Port City](https://www.curseforge.com/minecraft/worlds/medieval-port-city/files/6117736). [Условия MIT и список авторов](src/main/resources/META-INF/licenses/Medieval-Port-City.txt)
- **rombik / rombik1970 и участники карты** создали [Fantasy Town](https://www.curseforge.com/minecraft/worlds/fantasy-town/files/8288858). [Условия MIT и список авторов](src/main/resources/META-INF/licenses/Fantasy-Town.txt)
- **hotsuop** создал [Trek](https://modrinth.com/datapack/trek). [Условия MIT](src/main/resources/META-INF/licenses/Trek.txt) · [Шесть отобранных моделей](tools/trek19/README.md)
- **Chekmate90** создал [Chek’s Mint Structures](https://www.curseforge.com/minecraft/data-packs/cheks-mint-structures/files/9036494). [Условия MIT](src/main/resources/assets/terra_settlements/blueprints/LICENSE-Chekmate90-MIT.txt)

В JAR включены [сведения об авторах и условиях использования](src/main/resources/META-INF/licenses/). Сохраните их при распространении соответствующих моделей.

## Портовые дома White Harbor

Девять узких домов из эксперимента 0.7.4 можно получить командой `python3 tools/harbour_rows.py`. Она создаёт JSON в `build/white-harbor/`. Для проверки планировки, стен и проходов без записи файлов выполните `python3 tools/harbour_rows.py --check`. Образцом для улицы послужил [White Harbor на WesterosCraft](https://westeroscraft.com/projects/white-harbor).

Эти проекты рассчитаны на старые семиблочные участки. В 0.24.0 портовые кварталы используют региональные дома и собственную схему размещения. Экспорт сохраняет текущий каталог и генерацию мира без изменений.

## Архив испытаний и инструментов

Команды ниже относятся к указанным версиям. Для воспроизведения старых результатов используйте отдельную копию соответствующей версии. Некоторые скрипты перезаписывают файлы каталога.

[Проверка 0.19 в мире](docs/0.19-native-check.md) · [Тесты 0.17](docs/0.17-native-check.md) · [Проверка 0.16](docs/native-016-verification.md) · [Архитектурные источники 0.16](docs/reference-study-016.md)

## Author-map architecture 0.19.0

The new catalogue admits exactly six source-map Trek candidates by independently checked digest, with unchanged old assets and gate entries. See [exact source paths, MIT attribution, rigid native-state transformation and tests](tools/trek19/README.md). Runtime selection is a distinct terrain-profile gate, not generic or legacy fallback. [Native results](docs/0.19-native-check.md).

---

## Terra Settlements 0.15.0

Seven new layouts occupy existing lots 22, 23, 26, 33, 34, 35 and 109. Their IDs, families, roles, sizes, spawn coordinates and legacy source information are preserved. The six Mint entries retain their attribution and MIT notice. The gallery links are references only. No external build files are imported.

Use Python 3.10+ from the repository root, with assertions enabled. The build script writes seven catalogue files in place. The verifier and exporter can also run directly on the checked-in files. Use an empty destination for the export.

```sh
python3 tools/architecture_v15/build15.py
python3 tools/architecture_v15/verify15.py
python3 tools/architecture_v15/export15.py /tmp/terra-export-015
```

To compare the catalogue with 0.14, pass the path to its extracted blueprints directory as the first argument to `verify15.py`. It checks the other 141 files byte for byte. The builder checks spawn and bed access using a two-block walk approximation. The verifier checks the stable passage, ladders, paired doors and beds, lantern supports, rotor symmetry, connected components and placement in both study streets. The export round-trips each of 159 Sponge v2 files. These checks do not simulate Minecraft physics, actual villager navigation or WorldEdit.

## History 0.14

The JAR reads the 148 committed blueprints. This version only changes resource data and the mod version. It preserves the source and license metadata, including the 36 MIT derivatives. No external reference build files are bundled. New streets are optional study scenes for the exporter.

To reproduce the changes, first unpack the **0.13.0** release into a separate directory. Use Python 3.10+ from the checkout root with assertions enabled. The generator overwrites 82 JSON files. Keep the input directory separate. To check without regenerating, skip the craft.py line.

```sh
python3 -m zipfile -e /path/to/Terra-Settlements-0.13.0-Fabric-26.3.jar /tmp/terra-base-013
base=/tmp/terra-base-013/assets/terra_settlements/blueprints
python3 tools/architecture_v14/craft.py "$base"
python3 tools/architecture_v14/verify.py "$base"
python3 tools/architecture_v13/audit.py
python3 tools/architecture_v14/districts.py /tmp/terra-export-014
```

The new audit compares metadata, retained beds and work blocks, bounds, connected components, supports and reachable spawn and bedside cells against the baseline. Its two-block walk is an approximation. It does not run game physics or check the live block registry. The 0.13 audit still covers the unchanged 66 buildings. The exporter reads back all 148 individual Sponge v2 files and 11 scenes and checks the block states. The old flat 105/6 fixture has the earlier layout with current catalogue models.

## History 0.13

## Lot plans and skyline

The game reads the 148 committed resources. Run the following from the repository root with Python 3.10+ and assertions enabled to reproduce the 0.13 models and export a separate reference set. The input is the 0.12 catalogue. The two build passes are also idempotent on this checkout. Running an older historical generator will overwrite newer files.

```sh
python3 tools/architecture_v13/build.py
python3 tools/architecture_v13/skyline.py
python3 tools/architecture_v13/audit.py
python3 tools/architecture_v13/export.py /tmp/terra-013
```

The first pass builds 59 original residential and commercial lots. The second keeps the occupied lower floors of seven existing landmarks and changes their upper architecture. Numeric keys are positions in the stable catalogue index. The geometry checks cover the entrance path, reachable stair landings during generation, paired doors and beds, occupied neighbours of lights, connected components, lot bounds and voxel uniqueness. Checks use an approximate block walker. Native collision shapes, support updates and villager behaviour still require a game test.

The exporter writes gzip-compressed Sponge v2 NBT using DataVersion 5023. It reads each file back with the project's independent NBT parser and compares non-air coordinates and state strings. The four exhibition streets are designed arrangements. For the fifth scene, 105-6.txt captures the local flat fixture from CityAudit, planner seed 105, scenario 6. Rows starting with b give origin, rotation, role, lot size and optional blueprint ID. Rows starting with c give road or field coordinates and material code. The scene uses the actual selected modules, deterministic surface materials and no runtime-only courtyard ornament. It does not include loot, biome substitutions or residents.

## History 0.12

## Rebuilding the architectural details

The repository includes all 148 finished JSON files. A normal build reads those resources directly. The optional generator takes the **unmodified** 0.11.0 JAR as its source. It uses no downloaded schematics. Existing source and license information stays with the corresponding designs.

```sh
python3 tools/architecture_v12/finish.py /path/to/Terra-Settlements-0.11.0-Fabric-26.3.jar
python3 tools/architecture_v12/audit.py /path/to/Terra-Settlements-0.11.0-Fabric-26.3.jar
```

The Python checks compare model IDs, lots, workstations, doors, beds, spawn coordinates and two-block clearance from the threshold. They check bounds and attachment of added components, and reproduce each finished model. Keep Python assertions enabled. Stairs and slabs use an approximate walking model. Minecraft block survival and villager pathfinding still need native checks. Re-running older generators overwrites part of the finished catalogue. Reapply the 0.12 pass before building in that case.

## History 0.11

## New in 0.11

Run `python3 tools/architecture_v11/generate.py` from the repository root to regenerate the fifteen additions. They share the `v07_10_` family for catalogue scoring and wharf support. All 133 earlier entries keep their IDs and positions. The indexer appends missing names in sorted order. The new piers specify only exposed timbers and the deck. The existing wharf placement code sinks the sparse pile mask to the bed.

`CityAudit` checks both wall designs and compares foundation coverage in three bands on forty fixed city sites. It excludes roads, water, piers, street fixtures and the central courtyard. These samples cover level ground, a shore, a gentle slope and hills. Each band is clipped to the test area. Planner seeds are local inputs and should not be used as world seeds. The separate native tests below still require the Minecraft 26.3 toolchain.

## New in 0.10

18 original assets under `v07_10_`: seven homes/shops, three enlarged civic buildings, four castle structures, four port structures. The exact source generators live in `tools/architecture_v10/{houses,civic,castle,harbor}.py`; run `update_index.py` after regeneration to retain the historical catalogue ordering. Role 40 is the non-residential castle. The new port deck has a sparse support mask; timber piles are grounded with native terrain clipping, and underwater ladders preserve the actual water state. Older IDs remain resolvable. Six 0.9 Dutch lantern brackets have native-supported full-block undersides.

Native tests: `RegionalStateAudit`, `BlueprintRuntimeAudit`, `GradeClipAudit` (actual graded footprints and strict chunk-read boundaries), `WetHarborAudit` (native blocks, detached variable depth fixture). `CityAudit` exercises the real planner through 80 deterministic scenarios with official Minecraft APIs. Native server world generation is a separate check, not inferred from these detached tests.

## History: 0.9.0 — cities and working villages

The new generation path selects complete immutable building layouts before sizing and grading a lot. Existing saved 0.4.0 and older structure pieces retain their previous geometry. New blueprint placements use the actual occupied ground mask, original Minecraft block states and a centered doorway; a chosen identity is serialized as `BlueprintId`. Shops without a bed are workplaces rather than fake residential buildings. The settlement's existing road and terrain placement remains in force.

## City plans in 0.9

The first 95 catalogue entries retain their identifiers and order. The 20 additions use the `v07_09_` prefix to participate in the existing footprint and mirror logic. The four registered tiers remain unchanged. The planner assigns a settlement kind for each site. Only the resulting pieces and their existing identifiers need to be persisted.

| Module in `tools/architecture_v09` | Assets | Features |
| --- | ---: | --- |
| `amsterdam.py` | 6 | Canal pair, three-house row, bell gable, weaver, spice exchange and saloon |
| `civic.py` | 4 | Cathedral, clock hall, court and domed parliament |
| `places.py` | 5 | Market, fountain, park, windmill and fishery |
| `fortifications.py` | 5 | Lamp, tree bench, wall, bastion and gatehouse |

Roles 31–34 are civic lots. Roles 35–39 are street fixtures, which have explicit foundation masks and no resident, entrance apron or housing quota. Streets, lots and fixtures share a 99-block axial limit. The fortress reserves its perimeter before assigning lots. It rejects the whole ring if any module fails its site check. The new density test allows the middle band to be busiest when parks occupy central sites. A steep or constrained site may fall back to the older layout.

Run `python3 tools/architecture_v09/check_city.py` to validate the committed resources against their generators, including the gate passage and stair routes. Use `--write` to regenerate the files and index. These are geometry checks using a grid walker. Run the existing `RegionalStateAudit` and `BlueprintRuntimeAudit` with Minecraft 26.3 for native block states and chunk placement.

For planner regression tests, compile `tools/PlannerAudit.java` and `tools/CityAudit.java` together with the mod and its normal dependencies on the classpath. Run `dev.terrasettlements.CityAudit` with the resources on the classpath. The test uses planner seeds 101–110 and eight site profiles. Scenarios 0–5 cover villages, towns and cities on rolling ground inland and at the shore. Scenarios 6 and 7 cover flat and hilly inland cities. These seeds do not represent world coordinates. The tests check street connectivity, residential access, field separation, fixture footprints and the integrity of four-gate walls.

## Regional homes in 0.8

The 16 new assets use the existing regional catalogue contract. The prefix `v07_08_` keeps the 0.7 selector, foundation grading and mirrored floor plans active. The old 79 resources retain their geometry, identifiers and order. The new entries compete with those buildings on site fit and prior use. Existing generated chunks are left alone.

| Setting | Designs |
| --- | --- |
| Alps and forest | Brienz flower gallery, Matten workshop chalet, Lauterbrunnen guesthouse, Emmental orchard house, Black Forest woodshed |
| North Atlantic and coast | Reine net loft, Lofoten cod store, Mousehole sailmaker, Skye croft, Whitby quay house |
| Towns and crafts | Colmar paired shops, Rothenburg oriel, baker with oven wing, open forge, pottery, Goslar herbalist |

Run `python3 tools/architecture_v08/homes.py` to rebuild from source, then `python3 tools/architecture_v08/check_homes.py`. The latter checks source-to-resource parity, lot bounds, paired blocks, support, indoor space and two-block-high routes from the road to 34 doors and 104 destinations, including 22 beds. It approximates collision with a grid and checks property names against similar existing blocks. Use the existing RegionalStateAudit and BlueprintRuntimeAudit under Minecraft 26.3 for native block registry and placement checks.

Visual studies included [Grindelwald](https://www.tour-switzerland.ch/destinations/grindelwald/), [Reine](https://visitlofoten.com/en/accommodation/rorbus-and-seahouses/reine-rorbuer-2/), [alpine eaves](https://www.pinterest.com/pin/alpine-chalet-minecraft-map--1337074885690179/), [harbour buildings](https://www.pinterest.com/pin/i-built-a-small-medieval-port-minecraft--74802043801102906/) and [street gables](https://ph.pinterest.com/pin/37717715625123757/). All new voxel layouts were authored here. No reference images, third-party schematics or textures are bundled.

## Original designs

Original full voxel archetypes are independently authored for Terra Settlements, including an asymmetric alpine chalet, fishing house with a working wing, an irregular medieval merchant house, a three-wing inn, the stone chapel with offset bell tower, a bakery with real ovens, a guildhall with council chamber, and a paired-gable courtyard townhouse. Full reflected floor plans add actual layout variation. They are original layouts, not reconstructed unlicensed buildings.

## MIT-licensed selected architectural references

Some intentionally selected templates are adapted from **Chek's Mint Structures (Villages), © 2026 Chekmate90**, MIT license. Original download and license: https://www.curseforge.com/minecraft/data-packs/cheks-mint-structures/files/9036494 and https://www.curseforge.com/minecraft/data-packs/cheks-mint-structures/license. Modrinth release: https://modrinth.com/datapack/cheks-mint-structures/version/26.3. We retain the full MIT notice in `assets/terra_settlements/blueprints/LICENSE-Chekmate90-MIT.txt` and per-blueprint source metadata. Adjustments: normalized entrance/rotation, removal of structure marker/entity NBT and unsuitable landscape cells, full floor-mask conversion, two raised desert arch centers, regional timber substitutions where needed, integration with our original roads/grade/loot. No unlicensed reference build is incorporated.

These are a curated subset, not the entire source pack. Roles that have not yet got a suitable authored or licensed blueprint fall back to the existing regional construction recipe. There are no extra external resource-pack dependencies.


## Organic settlement generation in 0.6

Settlement plans now begin with a small irregular central green or market and terrain-following, seed-asymmetric approaches. Villages use a small fork/town green and rural houses with agricultural yards; market towns add active trading streets; cities grow additional lanes and connected neighborhoods around the civic core. Productive new branches are accepted atomically only if they accommodate at least two viable occupied lots. The plot density declines toward the outskirts, measured from actual footprint cells and sampled usable dry land. Streets and field corridors remain traversably connected, and unused remote spur tips are removed where safe.

Eight additional original voxel plans distinguish low crofts, farmhouse/orchard courts, barn-loading yards and compact hamlet cottages from narrow jettied urban rowhouses, masonry stepped-gable townhouses, arcaded trading houses and stone forges. Context-tagged assets are selected for the appropriate settlement kind; all previous blueprint IDs are preserved unchanged for existing starts.

Minecraft 26.3 / Fabric Loader 0.20.1+ / Java25 / Fabric API 0.166.2+26.3. Only newly generated settlement starts use the new planner. Existing terrain or already generated structures are not rewritten.


## Original regional architecture in 0.7

Twenty-seven new original full-voxel plans, designed by architecture from
region and role rather than using a texture overlay on a common house shell.

- Alpine/forest: gallery chalet, broad farmhouse, mountain inn, small
  shepherd's house, stilted granary, sawyard, winter homestead, woodland
  cottage. Broad timber galleries and supported eaves; stone bases.
- Highland/Atlantic/coastal: Hebridean long croft, shieling, harled Orkney
  crofthouse, two Icelandic turf layouts, timber boathouse, fishing/net
  cottage, elevated loading warehouse, red rorbu. Region-specific shape,
  roof and building-material families.
- Urban: Alsatian jettied house, merchant hall, narrow Flemish stepped
  brick house, market/guildhall with lower arcade, apothecary courtyard,
  bread shop and oven wing, weaver workshop, worker home, compact shop
  with dormer, paired connected street houses. Room hierarchy and
  function-specific windows, interior stairs and workable service courts.

Reference principles came from publicly documented historic vernacular
architecture and building tutorials, including WesterosCraft building
fundamentals, Orkney housing guidance, Highland housing design guidance,
Hitra municipality's maritime building guidance, historic Swiss timber
building surveys and Historic England merchant house documentation.
All geometry is freshly authored, not copied from unlicensed builds; no
proprietary schematics or textures are packaged. Previous MIT notice
continues to cover its unchanged old catalogue subset.

Runtime selection prefers local region/settlement context and penalizes
reusing the same underlying archetype, including its reflection. Complete
architectures are placed on a verified ground footprint with a narrow
graded setback. New models are only eligible in their explicit region
families. The old selection/organic road plan is a last-resort fallback
when a feasible previous site cannot accommodate new plans, without
weakening road, grade, support, capacity or density checks. Previously
serialized blueprint IDs remain present and unchanged.

The original design scripts live under `tools/architecture_v07/{alpine,coastal,urban}/`.
They share the serializer in `tools/authored_blueprints.py`. Run each
`design_*_v07.py` followed by `python3 tools/architecture_v07/blueprint_access.py`
to inspect routes in all three sets. Historical hashes and role metadata
are recorded in `tools/architecture_v07/MANIFEST.json`.
