# Terra Settlements 0.34.0 · Two Inquests

Two medieval mysteries told through municipal records, private notes and physical evidence. Each has 28 short leaves and nine regional exhibits. The principal texts are the same in each city. The exhibits vary with the settlement's origin. Both stories fit in one city. The previous anthology and Channel 13 are retired from newly generated loot. The 0.33 release remains separate.

## Where to start

Use Minecraft 26.3, Java 25+, Fabric Loader 0.20.1+ and Fabric API 0.166.2+26.3 for this Minecraft version. Back up your world. Replace the previous JAR on the server and client. Look for an unexplored city. Books you already own keep their old text or use their embedded English fallback. The new stories use Russian for ru_ru and US English otherwise. The client must load the mod assets to see Russian.

Follow red paving to the gate. The first barrel holds both opening volumes. Pick either title. Count its candles and the ones on the shop barrel. Green tiles lead to the shop and blue to the archive. Upstairs, the two candle numbers select two statements among three barrels, counting from the left. Read both. The remaining barrel has the original record. The rest is tucked behind the middle grate. Early cities with the old three-stop route have the last documents bound together downstairs.

There is no required narrator, quest NPC, audio, scripted execution or world-changing choice. The mysteries take place in the documents. The setting and clues are new. Building models and city generation are unchanged.

## Два расследования

«Девятый порт» и «Ночная смена» можно начать независимо. Ищите город на новой территории. Книги из старых сундуков автоматически не переписываются. Язык новых документов зависит от клиента Minecraft. Русский включается при ru_ru. В остальных случаях доступен английский.

От площади идите по красным плиткам к воротам. В первой бочке лежит начало обеих историй. Запомните число свечей на ней, затем на бочке в лавке под зелёным навесом. В башне под синим флагом прочтите бумаги внизу и поднимитесь по лестнице слева. Наверху считайте бочки слева направо. Свечи указывают на два свидетельства. В оставшейся бочке лежит подлинник. Сверьте его с показаниями, загляните за среднюю решётку. На маршрутах старейшего типа без верхней комнаты все документы доступны внизу.

В отдельном HTML переключайте EN/RU, закрепляйте лист для сравнения и выбирайте находки из девяти типов поселений. Стрелки на клавиатуре перелистывают страницы. Закладки хранятся в браузере, если он разрешает локальное сохранение. У читалки нет связи с игровым миром.

## Build and verification

Run from the root of the extracted source tree with Bash, Node.js, Python 3.11+ and the pinned 0.33.0 JAR. Only the story loot, localization resources and version change. No earlier release binaries are redistributed inside the source archive.

    bash tools/tide34/run.sh /path/to/Terra-Settlements-0.33.0-Fabric-26.3.jar

For the optional routing checks with JDK 21 and unzip

    CHECK_ROUTES=1 bash tools/tide34/run.sh /path/to/Terra-Settlements-0.33.0-Fabric-26.3.jar

For a full native build where the game and Fabric dependencies can be fetched on Linux x86-64

    python3 tools/bootstrap_native_deps.py ../alpina7-deps
    JAVA_HOME="$(cd ../alpina7-deps/jdk25 && pwd)" bash tools/build.sh

The two patches apply to separate bases, 0.33 or 0.26. Pick only the matching one. Edit tools/tide34/port.txt, night.txt and margins.txt, then run python3 tools/tide34/press.py. Earlier story tools are historical and would overwrite these resources.

Checks covered 2,880 loot paths, both language dictionaries, 1,296 combinations of witness placement across the two stories and 62,208 routing probe cases. The planner reproduced 29 baseline sites before the final text edits, with identical Java classes and structure assets. The HTML logic passed a Node DOM simulation at two widths and both languages. These checks do not cover a live Minecraft session, actual book layout, multiplayer or rendering in a browser.
