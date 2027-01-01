from pathlib import Path
import json,html,base64,re
from collections import Counter
import sys
w=Path(__file__).resolve().parents[2];src=w/'src/main/resources/assets/terra_settlements';v=[json.loads((src/f'lang/{l}.json').read_text())for l in ['ru_ru','en_us']]
p='terra_settlements.kenoma.'
groups=[
('Письма в дорогу','Road letters','begin atlas path0 path1 path2 path3 runner pass'),
('На поверхности','Above ground','ford boat baker brother jetty'),
('Свечи и два собора','The councils','last east west ink scribe fire'),
('Ночь 403-го года','The night in 403','choir agatha trial post'),
('Под землёй','Below ground','singer pardon shaft mason drop door'),
('Семь Свитков','The seven Scrolls','seal1 seal2 seal3 seal4 seal5 seal6 seal7'),
('У Престола','At the Throne','verdict apoc artist epilogue')]
tsv={l.split('\t')[0]:l.split('\t')[1:] for l in (src/'kenoma.tsv').read_text().splitlines()}
if (src/'kenoma-provenance-37.tsv').exists():
 # Player reader: only primary texts, in increasing spoiler order, identical to the final assets.
 by={n:[] for n in range(1,6)}
 for line in (src/'kenoma-provenance-37.tsv').read_text().splitlines():
  if line and not line.startswith('#'):
   id,tier,site=line.split('\t');by[int(tier)].append(id)
 names=[('Письма из города','Town letters'),('На тракте','By the road'),('За кладкой','Behind the masonry'),('Нижний пост','Lower watch'),('У Престола','At the Throne')]
 groups=[(*name,' '.join(sorted(by[n],key=lambda k:v[0][p+k+'.0']))) for n,name in enumerate(names,1)]
found={k for _,_,ks in groups for k in ks.split()}
assert found==set(tsv)-{'sites','tiers','notice'};total=sum(len(tsv[k])-1 for k in found)
esc=html.escape
def label(a,b):return '<span lang="ru">'+esc(a)+'</span><span lang="en">'+esc(b)+'</span>'
files=lambda ext:''
out=['''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Кенома и Престол · Книжная полка</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#e8e4d6;color:#242d2a;font:16px/1.53 system-ui,sans-serif}main{max-width:820px;margin:auto;padding:clamp(18px,4vw,36px)}header{border-top:5px solid #34725e;border-bottom:1px solid #95a59a;padding:20px 0}h1,h2{font-family:Georgia,serif;line-height:1.16;font-weight:normal}h1{font-size:clamp(38px,7vw,68px);margin:8px 0}h2{font-size:29px;margin:36px 0 8px}small,.tag,.notes{color:#4b5a50}aside{font-size:14px;max-width:620px}html[lang=ru] [lang=en],html[lang=en] [lang=ru]{display:none}header strong{letter-spacing:.14em;font-size:12px}button{font:inherit;font-weight:bold;border:1px solid #647c6c;border-radius:4px;padding:4px 10px;background:transparent;color:#184737;min-height:44px;cursor:pointer;margin:8px 6px 0 0}button[aria-pressed=true]{background:#284e40;color:#fff}nav{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 4px}a{color:#28543e}nav a{font-size:14px}section{scroll-margin:20px}details{background:#f8f5e9;border-bottom:1px solid #ccc9b8}summary{cursor:pointer;min-height:46px;padding:12px 14px;font-weight:650}summary small{float:right;font-weight:normal}article{padding:0 16px 8px}article p{border-left:2px solid #819487;margin:.5em 0;padding-left:12px}i{font-style:normal;color:#6b756d;font-size:.75em}footer{margin-top:24px;padding-top:8px;border-top:1px solid #9fa997;font-size:13px}@media print{body{background:white;color:black}nav,button,summary small{display:none}details{break-inside:avoid}article{display:block}}
</style><main><header><strong>TERRA SETTLEMENTS · 411</strong><h1>'''+label('Кенома и Престол','Kenoma and the Throne')+'</h1><p>'+label(f'{len(found)} книг · {total} игровых страниц · полный текст',f'{len(found)} books · {total} in-game pages · full text')+'</p><aside>'+label('Книга открывается по нажатию на название. Порядок на полке не обязателен для игры. В последних разделах спойлеры.','Select a title to read. The order here is not a required route through the game. Later sections contain spoilers.')+'</aside><button id="ru" aria-pressed="true" onclick="lng(\'ru\')">Русский</button><button id="en" aria-pressed="false" onclick="lng(\'en\')">English</button></header><nav>']
for index,(ru,en,ks) in enumerate(groups):out+=['<a href="#g'+str(index)+'">'+label(ru,en)+'</a>']
out+=['</nav>']
for idx,(ru,en,ks) in enumerate(groups):
 out+=['<section id="g'+str(idx)+'"><h2>'+label(ru,en)+'</h2>']
 for id in ks.split():
  n=len(tsv[id])-1; titles=[d[p+id+'.0']for d in v]
  out+=['<details><summary>'+label(*titles)+'<small>'+label(f'{n} стр.',f'{n} pp.')+'</small></summary><article>']
  for i in range(1,n+1):
   vals=[d[p+id+'.'+str(i)]for d in v];l=label(*vals).replace('\n','<br>');out+=['<p><i>'+str(i).zfill(2)+'</i><br>'+l+'</p>']
  out+=['</article></details>']
 out+=['</section>']
out+=['''<footer>Terra Settlements · Minecraft Java 26.3</footer></main><script>function lng(b){document.documentElement.lang=b;document.title=b==='ru'?'Кенома и Престол · Книжная полка':'Kenoma and the Throne · Bookshelf';document.querySelectorAll('header button').forEach(e=>e.setAttribute('aria-pressed',String(e.id===b)))}</script></html>''']
Path(sys.argv[1] if len(sys.argv)>1 else 'Kenoma-411-Books-RU-EN.html').write_text(''.join(out),encoding='utf-8')
