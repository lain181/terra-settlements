#!/bin/bash
set -eu
fonts=/usr/share/fonts/truetype/artifacts/manrope
reg=$fonts/Manrope_400Regular.ttf
bold=$fonts/Manrope_700Bold.ttf
opts=(-size 2480x2890 xc:'#f7f5ef' -gravity NorthWest -font "$bold" -fill '#207466' -pointsize 30 -annotate +92+64 'TERRA  SETTLEMENTS      /      0.21.0                                        АРХИТЕКТУРА     ·     01'
 -fill '#173c3a' -pointsize 96 -annotate +86+110 'Шесть характеров города'
 -fill '#47625e' -font "$reg" -pointsize 36 -annotate +92+252 '18 примеров из 168 вариантов жилой застройки. Для каждого города выбирается одна серия.')
function card {
 local name=$1 x=$2 y=$3 num=$4 title=$5 sub=$6
 opts+=(-stroke '#cbd5cd' -strokewidth 2 -draw "line $x,$y $((x+1090)),$y" -stroke none
 -font "$bold" -fill '#29776a' -pointsize 35 -annotate +$x+$((y+33)) "$num"
 -pointsize 54 -fill '#173c3a' -annotate +$((x+83))+$((y+15)) "$title"
 -pointsize 32 -fill '#4e6660' -font "$reg" -annotate +$x+$((y+99)) "$sub"
 '(' build/"$name".png -resize 1068x672 ')' -geometry +$((x+10))+$((y+133)) -composite)
}
card quay 92 360 01 'У моря' 'Кирпич, ступенчатые фронтоны и эркеры'
card crest 1296 360 02 'В горах' 'Еловые шале с балконами и широкими свесами'
card guild 92 1170 03 'В долине' 'Светлый фахверк и лавки под навесами'
card pine 1296 1170 04 'В тайге' 'Тёмные срубы с высокими коньками'
card sun 92 1980 05 'В пустыне' 'Затенённые террасы на плоских крышах'
card lagoon 1296 1980 06 'В тропиках' 'Открытые галереи из мангровой древесины'
opts+=(-fill '#48615d' -pointsize 29 -font "$reg" -annotate +92+2792 'Рендеры блочных моделей в Blender. Материалы упрощены, дома для сравнения поставлены в ряд.')
convert "${opts[@]}" -depth 8 -strip "../Terra-Settlements-0.21-Houses.png"
