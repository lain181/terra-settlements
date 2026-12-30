#!/bin/bash
set -eu
fonts=/usr/share/fonts/truetype/artifacts/manrope
reg=$fonts/Manrope_400Regular.ttf
bold=$fonts/Manrope_700Bold.ttf
header=(-gravity NorthWest -font "$bold" -fill '#207466' -pointsize 31 -annotate +87+60 'TERRA  SETTLEMENTS      /      0.22.0')
convert -size 2240x2160 xc:'#f7f5ef' "${header[@]}" \
 -fill '#173c3a' -pointsize 85 -annotate +82+112 'Крепость в долине' \
 -font "$reg" -fill '#48615d' -pointsize 38 -annotate +89+245 '57 жилых домов      /      4 воротных комплекса      /      6 уличных прилавков' \
 '(' build/valley22.png -resize 2150x1760 ')' -geometry +45+302 -composite \
 -pointsize 31 -annotate +89+2055 'План 12345   ·   Тестовый рельеф   ·   Рендер в Blender по блокам построек с упрощёнными материалами' \
 -depth 8 -strip ../Terra-Settlements-0.22-Fortress.png
opts=(-size 2460x2200 xc:'#f7f5ef' "${header[@]}" -fill '#173c3a' -pointsize 89 -annotate +82+111 'Замки и торговые ряды'
 -font "$reg" -fill '#48615d' -pointsize 36 -annotate +89+242 'Три силуэта замка. Материалы стен, кровли и флагов зависят от местной архитектуры.')
function fortress {
 local x=$1 name=$2 title=$3 sub=$4
 opts+=('(' build/v22_"$name".png -resize 742x784 ')' -geometry +$x+330 -composite
 -font "$bold" -fill '#173c3a' -pointsize 47 -annotate +$((x+32))+1134 "$title"
 -font "$reg" -fill '#48615d' -pointsize 33 -annotate +$((x+32))+1210 "$sub")
}
fortress 60 spire 'Высокий шпиль' '31 × 29 блоков   ·   высота до 50'
fortress 858 watch 'Дозорный замок' '25 × 24 блока   ·   высота до 43'
fortress 1652 palace 'Княжеский двор' '29 × 27 блоков   ·   высота до 47'
opts+=(-stroke '#cbd5cd' -strokewidth 3 -draw 'line 90,1300 2370,1300' -stroke none
 -font "$bold" -fill '#173c3a' -pointsize 48 -annotate +90+1336 'Лавки в долине' -annotate +1270+1336 'Дома у набережной'
 '(' build/v22_guild.png -resize 1110x699 ')' -geometry +80+1375 -composite
 '(' build/v22_quay.png -resize 1110x699 ')' -geometry +1264+1375 -composite
 -font "$reg" -fill '#48615d' -pointsize 33 -annotate +90+2095 'Рендеры блочных моделей в Blender. Для сравнения дома собраны в два демонстрационных ряда.')
convert "${opts[@]}" -depth 8 -strip ../Terra-Settlements-0.22-Details.png
