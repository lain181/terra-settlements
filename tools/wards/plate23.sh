#!/usr/bin/env bash
# Clockwise in the game is the reverse of the positive turn in Blender XY.
set -eu
fonts=/usr/share/fonts/truetype/artifacts/manrope
reg=$fonts/Manrope_400Regular.ttf
bold=$fonts/Manrope_700Bold.ttf
paper='#f7f5ef'
ink='#173c3a'
sub='#465e56'
title=(-gravity NorthWest -font "$bold" -fill '#207466' -pointsize 32 -annotate +82+56 'TERRA  SETTLEMENTS      /      0.23.0' -fill "$ink" -pointsize 84)
opt=(-font "$reg" -fill "$sub" -pointsize 38)
footer='Тестовый план   ·   Рендер в Blender по блокам мода   ·   Упрощённые материалы и рельеф'
if [[ $# == 0 || $1 == capital ]]; then
convert -size 2610x2430 xc:"$paper" "${title[@]}" -annotate +77+103 'Столица на равнине' \
 "${opt[@]}" -annotate +84+234 '129 городских домов   ·   26 деревенских домов   ·   4 парадных здания вокруг площади' \
 '(' build/capital23.png -flop -trim +repage -resize 2470x1960 ')' -gravity center -geometry +0+95 -composite \
 -gravity northwest -pointsize 32 -annotate +83+2315 "$footer" \
 -depth 8 -strip ../Terra-Settlements-0.23-Capital.png
fi
if [[ $# == 0 || $1 == buildings ]]; then
opts=(-size 2240x2980 xc:"$paper" "${title[@]}" -annotate +78+103 'Архитектура столицы'
 "${opt[@]}" -annotate +83+234 'Светлый камень, черепичные крыши, медные шпили и зелёные знамёна')
building(){
 local x=$1 y=$2 model=$3 label=$4 text=$5
 opts+=('(' build/v23_"$model".png -flop -trim +repage -resize 925x815 -gravity South -background none -extent 986x838 ')' -gravity NorthWest -geometry +$x+$y -composite
 -font "$bold" -fill "$ink" -pointsize 47 -annotate +$((x+26))+$((y+856)) "$label"
 -font "$reg" -fill "$sub" -pointsize 33 -annotate +$((x+26))+$((y+935)) "$text")
}
building 58 308 cathedral 'Кафедральный собор' 'Две колокольни, трансепт и витражная роза'
building 1140 308 palace 'Дворец правительства' 'Парадная лоджия и башня с часами'
building 58 1350 court 'Городской суд' 'Колоннада, медный купол и зал заседаний'
building 1140 1350 exchange 'Торговая гильдия' 'Крытые ряды и подъёмник под фронтоном'
opts+=(-stroke '#cbd5cd' -strokewidth 3 -draw 'line 82,2384 2158,2384' -stroke none
 -font "$bold" -pointsize 47 -fill "$ink" -annotate +82+2488 'За городскими рядами'
 -font "$reg" -pointsize 34 -fill "$sub" -annotate +82+2576 'Одноэтажные дома у полей'
 -annotate +82+2634 'с печами и цветами под окнами'
 '(' build/v23_village.png -flop -trim +repage -resize 1240x415 ')' -geometry +870+2420 -composite
 -pointsize 30 -annotate +83+2880 'Рендеры моделей в Blender   ·   Упрощённые материалы   ·   Масштаб у каждого здания свой')
convert "${opts[@]}" -depth 8 -strip ../Terra-Settlements-0.23-Architecture.png
fi
if [[ $# == 0 || $1 == square ]]; then
convert -size 2240x3490 xc:"$paper" "${title[@]}" -annotate +78+103 'Соборная площадь' \
 "${opt[@]}" -annotate +83+235 'От фонтана можно пройти к каждому из четырёх главных зданий города.' \
 '(' build/plaza23.png -flop -resize 2080x1570! ')' -geometry +80+332 -composite \
 -font "$bold" -fill "$ink" -pointsize 49 -annotate +82+1956 'Вид с торговых рядов на собор и дворец' \
 '(' -size 1920x1180 gradient:'#93bfd5-#f2eade' build/entry23.png -flop -gravity center -composite -resize 2080x ')' -gravity northwest -geometry +80+2054 -composite \
 -font "$reg" -fill "$sub" -pointsize 33 -annotate +82+3374 "$footer" \
 -depth 8 -strip ../Terra-Settlements-0.23-Square.png
fi
