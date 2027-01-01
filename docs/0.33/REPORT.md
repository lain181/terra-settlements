# Terra Settlements 0.33.0 · Channel 13

Wade Mercer runs the Office of Continuity. Tess Reed keeps the records he misses when he shreds the evidence. A maintenance worker just climbed down from the moon with seawater in his boots.

## Play

Use Minecraft 26.3, Java 25+, Fabric Loader 0.20.1+ and Fabric API 0.166.2+26.3 for this Minecraft version. Back up your world and replace the old mod JAR. Use the same version on the server and client. For a fresh start, visit a city in newly generated chunks.

1. Follow red paving from the square to the gate. Read the book in the barrel. Count the candles on it.
2. Follow the green tiles to the shop and count those candles too. Blue tiles lead to the archive.
3. Read the director's memo downstairs. Go up the ladder. Number the three receivers from left to right. Cross off the two candle counts to find the human channel.
4. Compare the live frame and the replay in the Channel 13 book. Record the missing letter with its number. Nine different settlement origins give nine different numbers. Repeat numbers are normal.
5. The final phone call is behind the middle grate. Choose the indicated page. The three endings are stories. They do not change the world or lock out the other pages.

The settlements spawn standard villagers in eligible buildings. Wade and Tess appear in writing only. There is no custom NPC conversation system or voice acting. The separate HTML edition lets you explore all 72 cases, solve the nine broadcasts and choose an ending without the game. Its language switch preserves completed locations. Browser storage is independent of the mod.

## Language

New story books and displayed clue names use translatable components with US English fallbacks. Only ru_ru has a Russian translation. The client must load the mod assets to display Russian. Legacy loot IDs are retained and updated for future generation. Already issued books with literal text stay unchanged. Internal book titles and author credits use fixed English strings. The displayed item titles are localized. The English version adapts wordplay and several details. The puzzle uses different word pairs and answers in each language, so record location numbers if you switch languages.

## По-русски

При русском интерфейсе и установленном на клиенте моде текст книг и названия улик отображаются по-русски. Для остальных языков предусмотрен американский английский. Уже выданные в прошлом выпуске книги сохранят старый текст. Имена в служебном поле автора и внутренние заголовки остаются латиницей.

От площади идите по красным плиткам к воротам. Зелёные ведут к лавке, синие к архиву. Числа свечей на первых двух бочках исключают два из трёх каналов наверху. На оставшемся ищите «Канал 13». Сравнивайте эфир и повтор. Соберите девять исчезнувших букв по номерам, затем загляните за среднюю решётку. В игре финал выбирается по страницам книги, в отдельном HTML кнопками. Жители обычные. Уэйд и Тесс существуют в записях.

## Build and verification

The resource build keeps the 0.32.0 Java classes, item IDs, pool counts and structure assets. Run from the extracted archive with Bash, Python 3.11+, Node.js and the exact 0.32.0 test JAR. The build script checks the base digest.

    bash tools/continuity33/run.sh /path/to/Terra-Settlements-0.32.0-Fabric-26.3.jar

For the additional isolated route tests use JDK 21 and unzip.

    CHECK_ROUTES=1 bash tools/continuity33/run.sh /path/to/Terra-Settlements-0.32.0-Fabric-26.3.jar

A full source build requires access to the Minecraft and Fabric dependencies on Linux x86-64.

    python3 tools/bootstrap_native_deps.py ../alpina7-deps
    JAVA_HOME="$(cd ../alpina7-deps/jdk25 && pwd)" bash tools/build.sh

The archive contains alternative Git patches for 0.32 and 0.26. Apply only the one matching your base. Text sources are in tools/continuity33. Russian records also draw from tools/underseal31 and tools/weather32. Use print33.py to regenerate the tables. Do not run older generators over the new resources.

The verifier checks 2,880 tables, 3,096 book entries, 6,552 page references and 1,221 keys in each locale, including repeated route variants. The planner reproduced 29 baseline sites before the final English copy edit. Runtime classes are unchanged. The routing probe passed 62,208 combinations. Node.js tests use a DOM stand-in for both locales and two layout widths. These checks do not include a live browser, Minecraft boot, real book rendering or multiplayer session.
