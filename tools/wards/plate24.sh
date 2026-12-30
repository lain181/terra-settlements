#!/usr/bin/env bash
set -eu
fonts=/usr/share/fonts/truetype/artifacts/manrope
reg=$fonts/Manrope_400Regular.ttf
bold=$fonts/Manrope_700Bold.ttf
paper='#f7f5ef'
ink='#173c3a'
sub='#465e56'
emerald='#207466'
heading=(-gravity NorthWest -font "$bold" -fill "$emerald" -pointsize 32 -annotate +82+55 'TERRA  SETTLEMENTS      /      0.24.0' -fill "$ink" -pointsize 81)
body=(-font "$reg" -fill "$sub" -pointsize 37)
footer='Рендеры по блокам мода в Blender   ·   Тестовый рельеф   ·   Упрощённые материалы и освещение'
if [[ $# == 0 || $1 == city ]]; then
convert -size 2590x2470 xc:"$paper" "${heading[@]}" -annotate +78+106 'Столица на равнине' \
 "${body[@]}" -annotate +84+236 '167 городских домов и 26 домов на окраинах. Восемь улиц ведут на Соборную площадь.' \
 '(' build/whole24.png -flop -trim +repage -resize 2470x1995 ')' -gravity center -geometry +0+92 -composite \
 -gravity northwest -pointsize 31 -annotate +84+2360 "$footer" -depth 8 -strip ../Terra-Settlements-0.24-Capital.png
fi
if [[ $# == 0 || $1 == architecture ]]; then
opts=(-size 2250x2630 xc:"$paper" "${heading[@]}" -annotate +78+104 'Четыре здания на одной площади'
 "${body[@]}" -annotate +83+232 'Светлый камень, тёмный сланец и медь объединяют четыре силуэта.')
building(){
 local x=$1 y=$2 model=$3 label=$4 text=$5
 opts+=('(' build/front24_"$model".png -flop -trim +repage -resize 975x835 -gravity South -background none -extent 1010x854 ')' -gravity NorthWest -geometry +$x+$y -composite
 -font "$bold" -fill "$ink" -pointsize 46 -annotate +$((x+25))+$((y+881)) "$label"
 -font "$reg" -fill "$sub" -pointsize 34 -annotate +$((x+25))+$((y+958)) "$text")
}
building 56 320 cathedral 'Кафедральный собор' '43 × 58 блоков   ·   шпили до 82 блоков'
building 1158 320 palace 'Дворец правительства' '53 × 36 блоков   ·   купол со шпилем до 62'
building 56 1412 court 'Городской суд' '43 × 36 блоков   ·   высота 34 блока'
building 1158 1412 exchange 'Торговая гильдия' '47 × 31 блок   ·   башня с флагом до 63'
opts+=(-stroke '#cbd5cd' -strokewidth 3 -draw 'line 82,2472 2168,2472' -stroke none
 -pointsize 30 -annotate +82+2522 'Рендеры в Blender   ·   Масштаб различается   ·   Размеры основных корпусов указаны без передней террасы')
convert "${opts[@]}" -depth 8 -strip ../Terra-Settlements-0.24-Architecture.png
fi
if [[ $# == 0 || $1 == scale ]]; then
opts=(-size 2280x4020 xc:"$paper" "${heading[@]}" -annotate +78+105 'Как изменился масштаб' "${body[@]}"
 -annotate +83+235 'В каждой паре обе модели показаны с одного ракурса и в одном масштабе.'
 -font "$bold" -fill "$emerald" -pointsize 40 -annotate +380+347 'Версия 0.23' -annotate +1510+347 'Версия 0.24')
pair(){
 local y=$1 h=$2 scale=$3 theme=$4 label=$5 dims=$6
 opts+=(-font "$bold" -fill "$ink" -pointsize 45 -annotate +82+$y "$label"
 -font "$reg" -fill "$sub" -pointsize 34 -annotate +980+$((y+7)) "$dims")
 local k=0
 for v in 23 24;do
  opts+=('(' build/front"${v}_${theme}".png -flop -trim +repage -resize "${scale}%" -gravity South -background none -extent "1050x$h" ')' -gravity NorthWest -geometry +$((50+k*1120))+$((y+82)) -composite)
  k=$((k+1))
 done
 opts+=(-stroke '#cbd5cd' -strokewidth 2 -draw "line 82,$((y+h+133)) 2198,$((y+h+133))" -stroke none)
}
pair 451 781 65 cathedral 'Кафедральный собор' '33 × 38 × 50     →     43 × 58 × 82'
pair 1415 713 74 palace 'Дворец правительства' '35 × 27 × 44     →     53 × 36 × 62'
pair 2303 547 90 court 'Городской суд' '29 × 23 × 34     →     43 × 36 × 34'
pair 3023 715 75 exchange 'Торговая гильдия' '29 × 21 × 37     →     47 × 31 × 63'
opts+=(-font "$reg" -pointsize 31 -annotate +82+3924 'Ширина × глубина × высота в блоках   ·   Рендеры по моделям обеих версий в Blender')
convert "${opts[@]}" -depth 8 -strip ../Terra-Settlements-0.24-Comparison.png
fi
if [[ $# == 0 || $1 == forum ]]; then
convert -size 2310x2260 xc:"$paper" "${heading[@]}" -annotate +78+104 'Соборная площадь' \
 "${body[@]}" -annotate +84+235 'Площадь выросла с 45 × 45 до 65 × 65 блоков. Все четыре входа обращены к фонтану.' \
 '(' build/forum24.png -flop -resize 2150x ')' -geometry +80+329 -composite \
 -font "$reg" -fill "$sub" -pointsize 31 -annotate +82+2166 "$footer" \
 -depth 8 -strip ../Terra-Settlements-0.24-Square.png
fi
if [[ $# == 0 || $1 == street ]]; then
convert -size 2050x2950 xc:"$paper" "${heading[@]}" -annotate +78+107 'Собор и дворец правительства' \
 '(' -size 1890x1210 gradient:'#82accb-#ecdfbf' build/west24.png -flop -gravity center -composite ')' -gravity northwest -geometry +80+246 -composite \
 -font "$bold" -fill "$ink" -pointsize 69 -annotate +78+1503 'Суд и торговая гильдия' \
 '(' -size 1890x1210 gradient:'#82accb-#ecdfbf' build/east24.png -flop -gravity center -composite ')' -gravity northwest -geometry +80+1618 -composite \
 -font "$reg" -fill "$sub" -pointsize 30 -annotate +82+2862 "$footer" \
 -depth 8 -strip ../Terra-Settlements-0.24-Street.png
fi
