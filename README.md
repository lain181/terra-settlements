# Terra Settlements 0.7.4

[Download the Fabric JAR for Minecraft 26.3](https://raw.githubusercontent.com/lain181/terra-settlements/city/white-harbor-074/dist/terra-settlements-0.7.4-mc26.3-fabric.jar) · [SHA-256](dist/SHA256SUMS) · [Compare city plans](docs/white-harbor/Whiteport-plan.png)

This branch is based on 0.7.0. The street design takes inspiration from [White Harbor on WesterosCraft](https://westeroscraft.com/projects/white-harbor). The image below is a simplified block rendering of twelve adjacent buildings in a test plan.

![Twelve buildings along one street](docs/white-harbor/Harbour-Street.png)

New cities use a shared palette of pale masonry, dark steep roofs and stone paving. Nine original seven-block-wide houses, shops and workshops can stand wall to wall along a street. Their entrance aprons remain accessible, with gaps at junctions, changes in grade and larger civic buildings. The smaller settlement tiers keep their own architecture. Existing starts retain their saved layouts and palettes.

City placement samples 25 columns across an 80-block span. At least ten must be dry. The filter uses the height range after trimming the highest and lowest tenth of dry samples. With a range up to seven blocks it keeps every plains, meadow or grassland candidate, 34% of other shoreline candidates and 10% of other inland candidates. At 8–13 blocks it keeps 35% on plains or grassland and 6% elsewhere. Above 13 blocks it keeps 2%. These are deterministic acceptance rates before layout checks. The settlement weights are unchanged, so some regions will see fewer cities overall.

Run `python3 tools/harbour_rows.py --check` to verify the generated assets. Run CitySiteAudit and BlueprintRuntimeAudit on the development classpath. Compare two sets of MorphologyAudit plans using `python3 tools/row_density.py previous/plans current/plans`.

## Street layouts

Towns and cities choose a street layout from local water, relief and the settlement seed. Narrow channels favour a crossing with a second bank street. A broad waterfront favours a quay. High ground with drops on three or more sides favours a hilltop circuit. Slopes favour contour streets. Flatter sites choose between an old town belt, a branching trade route and planned blocks. The earlier planners remain fallbacks for sites where the chosen layout cannot meet the placement checks. Existing saved starts and rural plans keep their previous geometry.

## Layout checks

Build with `bash tools/build.sh` using JDK 25 and the Minecraft 26.3 Fabric development classpath. Compile tools/PlannerAudit.java, tools/MorphologyAudit.java and tools/StreetFormAudit.java together against the build output and that classpath. Include src/main/resources in the runtime classpath. Run dev.terrasettlements.StreetFormAudit with a destination directory to produce 30 city plans. The audit checks form coverage, docks, river crossings, repeated generation, grades, routing and plot bounds. The diagnostic form is reported in test JSON and is not required in saved games.

## Earlier changes

Cities and market towns now sample elevation and water on both sides of candidate streets. On flat land, long straight frontages form blocks. On hills, the planner follows contours in short sections and places connecting streets across the slope. Narrower side clearances apply only where the complete building fits. If the terrain pass fails, the planner retries 0.7.1 before earlier layouts. Existing saved pieces retain their bounds.

Run tools/district_audit.py with the 0.7.1 and current MorphologyAudit output directories. PlannerAudit also checks that blueprint blocks and grading stay within the saved lot.

Cities and market towns prioritize distinct residential, craft and trade streets, a paved market forecourt, and waterfront businesses.

Adds 27 hand-authored architectural archetypes across Alpine/forest,
Scottish/Atlantic/coastal, and urban settings. New placements prioritize
region, actual building purpose, and diversity of silhouettes while
preserving 0.6's organic settlement planner. Roads and foundations still
follow terrain; unsuitable large architectures fall back to smaller safe
designs or the former placement plan. Existing saved starts are not edited.
See BLUEPRINTS.md and tools/architecture_v07/MANIFEST.json.


Отдельный мод для **Minecraft Java 26.3, Fabric Loader 0.20.1+, Java 25 и Fabric API 0.166.2+26.3**. Terra Alpina не требуется; мод читает только штатный интерфейс генератора высот и работает с её пресетом. Положите JAR и Fabric API в `mods`, а для мира Alpina добавьте её JAR. Для сравнения генерации лучше создать новый мир с включёнными структурами.

## Что в этой версии

- Четыре уровня: `hamlet`, `village`, `market_town`, `city`. Первые города здесь небольшие, не мегаполисы. Точный вариант и состав зависят от места. Хутора — одна короткая улица, города получают дополнительные поперечные улицы и кварталы.
- 16 семейств архитектуры: альпийские шале, хвойные северные дома, каменная Шотландия, атлантические дерновые крыши, пляжи, равнинный фахверк, пустыня, саванна, джунгли, снег, болота, бедленды, березняки, вишнёвые рощи, тёмный лес, грибные острова. Частные биомы выбирают ближайшее семейство по имени и высоте, собственного шаблона для каждого варианта ещё нет.
- Жилые и рабочие дома, рынки, дворы, огороды, амбары; ратуши, мельницы и дозорные башни при подходящих площадках. Причалы только около устойчивого водоёма подходящей глубины, маяки дополнительно требуют морской подход. Оригинальные блоковые рецепты, без сторонних схем.
- Поселения используют штатные structure starts и сохранённые детали. Строительство детерминировано, отбрасывает мокрые/слишком крутые площадки, подбирает ступенчатые дороги и ограниченные по высоте фундаменты. Структурные детали пишут только в свой чанк. Есть настоящие жители, кровати, двери, рабочие блоки, сундуки и колокол.
- Мод заменяет **только** набор `minecraft:villages` при генерации новых участков. Нет второго набора, создающего дубликаты деревень; остальные ванильные структуры не заменены. Конфликтует с паком, который тоже переопределяет этот набор. Рядом с уже сгенерированным старым поселением абсолютной гарантии нет; сохраните резервную копию мира.

## Проверка и команды

```
/locate structure terra_settlements:hamlet
/locate structure terra_settlements:village
/locate structure terra_settlements:market_town
/locate structure terra_settlements:city
```

Сид 12345, стандартный Overworld (с Fabric API, **без** Alpina):
- Снежная деревня: `/tp @s 56 85 1352`. В сохранённых чанках 5 жильцов, 5 доступных домов, 2 фермы и 439 связанных дорожных клеток.
- Рыночный городок с причалом: `/tp @s 1384 91 -392`. 12 жилых строений, 14 жильцов, 12 проверенных входов и 847 связанных дорожных клеток. 844 клетки сохранили покрытие дороги; остальные совпали с элементами площадки.

Сид 12345, пресет Terra Alpina Alpha‑10 (gen21): `/tp @s 216 117 40`. Долинная деревня, 4 жилых здания, 4 сохранившихся жителя, 4 дома-POI, 2 фермы и 421/421 связанная дорожная клетка.

Это первая сборка поселений, а не переработка всех ванильных структур. Замков, дворцов, межгородских дорог и полного набора биомных вариантов нет. Баланс частоты больших поселений и населённость требуют дополнительных сидов. `/locate` проверяет пригодность удалённых площадок, поэтому поиск редкого города может занять время.

## Сборка

`tools/build.sh` использует установленный JDK 25 и текстовый classpath официального Minecraft 26.3 + Fabric Loader + Fabric API; переменная `TERRA_DEPS` указывает папку зависимостей с `jdk25/` и `alpha8-classpath.txt`. Бинарники Mojang, Loader и API в этом архиве не распространяются. Результат в `build/libs/`.

`tools/smoke.py` создаёт только новый изолированный тестовый мир; `tools/audit.py` и `tools/render_saved.py` читают фактические сохранённые чанки. Для физического рендера нужны Pillow и liblz4.
