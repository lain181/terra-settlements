#!/usr/bin/env bash
# Lay out paired renders in the same scale. ImageMagick 7 and Manrope.
set -euo pipefail
p=$1
out=$2
mkdir -p "$out"
fonts=${MANROPE_DIR:-/usr/share/fonts/truetype/artifacts/manrope}
bold="$fonts/Manrope_700Bold.ttf"
regular="$fonts/Manrope_400Regular.ttf"
paper='#f6f4ed'
ink='#162f2b'
note='#485e57'
line='#b9c9be'
accent='#a94021'
common=(-gravity northwest -font "$bold" -fill "$ink")
street_plate() {
  magick -size 2030x2660 xc:"$paper" "${common[@]}" \
    -pointsize 31 -fill "$note" -annotate +78+43 'TERRA SETTLEMENTS      /      0.27   →   0.28' \
    -fill "$ink" -pointsize 76 -annotate +73+87 'Шесть домов на одной улице' \
    -pointsize 33 -font "$regular" -fill "$note" -annotate +78+194 'Сид 12345     ·     X 13 739 – 13 768     ·     Z 21 711 – 21 714     ·     Одинаковые участки и ракурс' \
    "$p/native28.png" -geometry +65+266 -composite \
    -font "$bold" -fill "$accent" -pointsize 52 -annotate +77+275 '0.28' \
    -fill "$note" -pointsize 33 -annotate +79+343 'После' \
    -stroke "$line" -strokewidth 2 -draw 'line 78,1425 1952,1425' -stroke none \
    "$p/native22.png" -geometry +65+1440 -composite \
    -font "$bold" -fill "$ink" -pointsize 52 -annotate +77+1464 '0.27' \
    -fill "$note" -pointsize 33 -annotate +79+1532 'До' \
    -font "$regular" -pointsize 29 -annotate +78+2580 'Рендеры Blender по планам генератора. Материалы, растительность и поверхность улицы показаны упрощённо.' \
    -strip -sampling-factor 4:4:4 -quality 94 "$out/Terra-Settlements-0.28-Street.jpg"
  magick "$p/close28.png" -background "$paper" -alpha remove -alpha off -strip -sampling-factor 4:4:4 -quality 94 "$out/Terra-Settlements-0.28-Close.jpg"
}
style_plate() {
  local cmd=(-size 2760x3020 xc:"$paper" "${common[@]}"
    -pointsize 36 -fill "$note" -annotate +85+49 'TERRA SETTLEMENTS       /       0.28'
    -pointsize 86 -fill "$ink" -annotate +80+105 'Улицы шести регионов')
  local keys=(guild quay crest pine sun lagoon)
  local names=('Равнина' 'Порт' 'Горы' 'Тайга' 'Засушливый юг' 'Тропики')
  for i in {0..5}; do
    x=$((60+1330*(i%2)))
    y=$((263+887*(i/2)))
    cmd+=(-stroke "$line" -strokewidth 2 -draw "line $((x+22)),$y $((x+1280)),$y" -stroke none
         -font "$bold" -pointsize 39 -fill "$accent" -annotate +$((x+22))+$((y+31)) "0$((i+1))"
         -pointsize 47 -fill "$ink" -annotate +$((x+106))+$((y+21)) "${names[$i]}"
         "$p/${keys[$i]}28.png" -geometry +$x+$((y+76)) -composite)
  done
  magick "${cmd[@]}" -font "$regular" -pointsize 34 -fill "$note" -annotate +85+2913 'Примеры сочетаний рядовых домов из новой серии. Рендеры Blender с упрощёнными материалами.' \
    -strip -sampling-factor 4:4:4 -quality 94 "$out/Terra-Settlements-0.28-Styles.jpg"
}
room_plate() {
  magick -size 2200x2590 xc:"$paper" "${common[@]}" \
    -pointsize 32 -fill "$note" -annotate +80+45 'TERRA SETTLEMENTS      /      0.28' \
    -fill "$ink" -pointsize 72 -annotate +74+95 'Фасад и разрез дома' \
    -stroke "$line" -strokewidth 2 -draw 'line 80,215 2120,215 line 80,1360 2120,1360' -stroke none \
    -fill "$accent" -pointsize 43 -annotate +80+235 '01' -annotate +80+1385 '02' \
    -fill "$ink" -pointsize 51 -annotate +166+226 'Пекарня' -annotate +166+1376 'Аптекарский дом' \
    "$p/exterior_guild_1.png" -geometry +52+317 -composite \
    "$p/cut_guild_1.png" -geometry +1100+317 -composite \
    "$p/exterior_guild_6.png" -geometry +52+1465 -composite \
    "$p/cut_guild_6.png" -geometry +1100+1465 -composite \
    -font "$regular" -pointsize 31 -fill "$note" -annotate +80+2500 'Справа сняты две стены и крыша. Блоки и мебель взяты из моделей 0.28. Рендеры Blender с упрощёнными материалами.' \
    -strip -sampling-factor 4:4:4 -quality 94 "$out/Terra-Settlements-0.28-Rooms.jpg"
}
street_plate
style_plate
room_plate
