from pathlib import Path
import json,sys,base64,html
a=Path(__file__).parents[2]/'src/main/resources/assets/terra_settlements'
lang=json.loads((a/'lang/ru_ru.json').read_text())
def pic(i):
 data=base64.b64encode((a/'textures/item/kenoma'/f'{i}.png').read_bytes()).decode()
 return f'<img alt="" width="44" height="44" src="data:image/png;base64,{data}">'
doc="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Кенома и Престол · Путевой лист</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101a19;color:#ebeee5;font:16px/1.52 system-ui,sans-serif}main{width:min(840px,94%);margin:36px auto 60px}header,article,footer{padding:clamp(18px,4vw,34px)}header{border-top:4px solid #ddac58;background:linear-gradient(110deg,#203632,#192726)}article{background:#f4ebd7;color:#352d26}h1,h2{font:normal clamp(36px,7vw,65px)/1.1 Georgia,serif;letter-spacing:-.04em;margin:18px 0}h2{font-size:30px;margin:6px 0 14px}small{font-size:12px;font-weight:700;letter-spacing:.12em;color:#efc679}p{margin:10px 0 16px}img{image-rendering:pixelated;flex-shrink:0}header img{width:84px;height:84px;float:right;margin:4px 0 6px 12px}
details{border-top:1px solid #bdb09b;padding:12px 0}summary{font-weight:650;cursor:pointer;list-style-position:inside}details>p,details>div{margin:10px 0 5px 18px}label,.item{display:flex;align-items:center;gap:10px}label{cursor:pointer}input{width:19px;height:19px;accent-color:#307261}label:has(:checked){color:#47685d}label:has(:checked) img{opacity:.65}section{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:18px}section label{padding:7px 12px;background:#e5dac1;border:1px solid #cfc1a7;border-radius:5px}output{color:#416659;float:right;font:600 18px system-ui}hr{border:0;border-top:1px solid #bdb09b;margin:22px 0}.item{align-items:start;margin:16px 0}.item p{margin:0}.hint{font-size:14px;color:#645548}footer{font-size:14px;color:#bfccc5}code{color:#f1c57d;font-size:14px}@media(max-width:565px){section{grid-template-columns:1fr}header img{width:52px;height:52px}body{font-size:15px}main{margin-top:12px}}@media print{body,article,header{background:white;color:black}summary,small,footer{color:#222}}
</style><main><header>"""+pic("begin")+"""<small>TERRA SETTLEMENTS　 /　 0.36.0</small><h1>Кенома и Престол</h1>
Путевой лист　·　411 год от Великого Мора</header><article>
<h2>Первый переход</h2>
<p>Включи генерацию структур и зайди в обычный мир. «Хлеб у брода» появится при первом входе с модом. Для книги нужен свободный слот. Если потеряешь её, библиотекарь продаст ещё один экземпляр.</p>
<div class="item">"""+pic("route")+"""<p><b>Синяя обложка ведёт дальше.</b> Открой письмо в обычном мире правой кнопкой. После начала поиска его можно убрать в инвентарь. Когда в чате появится адрес, открой книгу заново. Последняя страница укажет на зелёный люк в мостовой.</p></div>
<p><b>Обойтись без F3.</b> Держи книгу с адресом в основной руке, один обычный компас во второй. Присядь на секунду. Так же меняют цель на следующую. Чужой магнетит мод не заменяет.</p>
<p>Спустись по лестнице. В бочке со свечами лежит следующее письмо. Осмотри оба боковых зала. Возьми кирку, лопату, еду и факелы. Часть тайников придётся вскрыть.</p>
<details><summary>Если адрес не появился</summary><p>Если поиск начался, храни книгу в инвентаре в обычном мире. На новом сиде расчёт крупного города может занять несколько минут. Поиск идёт по одной книге за раз. После сообщения о неудаче отойди в неизведанную область и через минуту открой книгу снова. Старые поселения 0.34 останутся без люков.</p></details>
<details><summary>Где покупать книги</summary><p>Библиотекарь продаёт «Хлеб у брода» за 2 изумруда, «Восточную печать» за 6 и «Семерых без сна» за 14. Картограф продаёт «Западную скамью» за 5 и «Торговую дорогу» за 8. Это базовые цены. Последняя книга ищет другой крупный посад или город.</p></details>
<hr><output>0 / 7</output><h2>Семь оттисков</h2>
<p class="hint">Отмечай находки вручную. Лист работает отдельно от игры. Отметки остаются в этом браузере, если доступно локальное хранилище.</p><section>"""
for i in range(1,8):
 key='seal'+str(i)
 doc+=f'<label><input type="checkbox" id="{key}">{pic(key)}{html.escape(lang["terra_settlements.kenoma."+key+".0"])}</label>'
doc+="""</section><h2>Подсказки за печатью</h2><p class="hint">Внутри — расположение тайников и условие получения последней книги.</p>
<details><summary>Два очага</summary><p>Разбери глину между печами. Во втором зале встань перед камнем с четырьмя свечами, отступи от него на свободный блок могилы и копай землю.</p></details>
<details><summary>Нижний хор</summary><p>В хранилище сними прутья над медью. В зале помилованных проверь бревно в полу прямо под цепью.</p></details>
<details><summary>Забой</summary><p>Три ряда кирпича за горшками. В другом зале ищи синий лёд в белом камне.</p></details>
<details><summary>Медный пост</summary><p>За треснувшим кирпичом напротив семи ламп — апокриф. У руки ищи седьмой оттиск под средней железной плитой.</p></details>
<details><summary>Последний шов</summary><p>Собери семь разных Свитков в личном инвентаре, оставь один свободный слот и присядь у руки, не дальше шести блоков от центральной пластины. Награда выдаётся один раз. Свитки останутся при тебе.</p></details>
</article><footer>Java Edition 26.3　·　Fabric Loader 0.20.1+　·　Fabric API 0.166.2+26.3　·　Java 25+
<p>Перед обновлением сделай копию мира. Удали прежний JAR Terra Settlements, положи новую сборку в <code>mods</code> клиента и сервера. Для первого прохождения лучше новый мир. На русском языке включи локаль ru_ru.</p></footer></main>
<script>
const checks=[...document.querySelectorAll('input')], out=document.querySelector('output');
function count(){out.textContent=checks.filter(c=>c.checked).length+' / 7'}
checks.forEach(c=>{const key='ts035.'+c.id;try{c.checked=localStorage.getItem(key)==='1'}catch{}c.onchange=()=>{try{localStorage.setItem(key,c.checked?'1':'0')}catch{}count()}});count()
</script></html>"""
plates=json.loads(Path(__file__).with_name("plates.json").read_text())
for i,title in enumerate(["Два очага","Нижний хор","Забой","Медный пост"]):
 parts=['<svg viewBox="0 0 390 190" style="width:100%;display:block" role="img" aria-label="План залов со входом в центре. Север вверху."><rect width="390" height="190" rx="8" fill="#172525"/>']
 for z,row in enumerate(plates[str(i)]):
  for x,c in enumerate(row):
   if c==' ':continue
   color={'#':'#455955','.':'#d4cdb2','B':'#b6432d','*':'#f5b939','@':'#22867c'}[c]
   a,b=10+x*10,10+z*10
   parts.append(f'<rect x="{a}" y="{b}" width="10" height="10" fill="{color}"/>')
   if c=='B':parts.append(f'<path d="M{a+2} {b+2}l6 6m0 -6l-6 6" stroke="white" stroke-width="1.4"/>')
   if c=='@':parts.append(f'<circle cx="{a+5}" cy="{b+5}" r="3" fill="white"/>')
 parts.append('</svg><p class="hint">Север вверху. Белая точка — лестница. Кресты — бочки, в том числе под полом. Показаны основные залы.</p>')
 start=doc.index('</p>',doc.index('<summary>'+title+'</summary>'))+4
 doc=doc[:start]+''.join(parts)+doc[start:]
extra="""<details><summary>Примеры маршрутов по двум сидам</summary><p>Координаты X / Y / Z из тестовых миров Minecraft 26.3 без других модов генерации. Поиск начинался от X 0, Z 0. На другом старте письмо может выбрать иной адрес.</p>
<p>Ниже — проверенные точки только для архивного выпуска 0.35.0. В новых мирах 0.36 открой письмо, чтобы получить текущий адрес.</p><p><b>654</b><br>Два очага　682 / 71 / −514<br>Нижний хор　1245 / 68 / −207<br>Забой　575 / 92 / −787<br>Медный пост　−338 / 77 / −386</p>
<p><b>88599380</b><br>Два очага　−465 / 79 / −779<br>Нижний хор　−304 / 103 / −1284<br>Забой　338 / 72 / −1414<br>Медный пост　1265 / 71 / −2011</p></details>"""
doc=doc.replace('</article>',extra+'</article>')
Path(sys.argv[1]).write_text(doc)
