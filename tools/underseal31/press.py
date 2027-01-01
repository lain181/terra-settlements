"""One case per site. The same source feeds the loot and portable reader."""
from pathlib import Path
import json,sys,textwrap
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'chronicles29'))
import books
DEST=books.DIR.parent/'underseal'
CITIES='Гавань|Переправа|Озеро|Крепость|Перевал|Просека|Хутора|Тракт|Обитель'.split('|')
KEY='За средней решёткой архива лежит первая запись твоего голоса'.split()
SEALS=[line.split() for line in [
    'Мы заступили вчера. С тех пор у нас вчера.',
    'Если встретишь себя, спроси, кого вы вчера вместе похоронили.',
    'Министры носят ключи. Замки на ночь меняет дворцовая прислуга.',
    'Сегодня король опять умер. Утром впервые отказался узнавать регента.',
    'Когда море поднимется, мы наконец увидим, что его пьёт.',
    'Осенью корни потянулись вверх. Кто-то закопал солнце слишком мелко.',
    'Мир куплен. Осталось решить, кому из нас достанется сдача.',
    'Первым делом ты велел нам стереть тебе память. Опять.',
]]
FINAL='Запись до начала смены.\n\n«Если попрошу выпустить меня, перемотай к началу».'
SERIES=[];CASES=[]
for line in (HERE/'dossiers.txt').read_text(encoding='utf-8').splitlines():
    if line.startswith('# '):
        assert len(CASES)==len(SERIES)*9
        SERIES.append(line[2:])
    elif line.strip():CASES.append(line.split('|'))
assert len(SERIES)==len(SEALS)==8 and all(len(s)==9 for s in SEALS)
assert len(CASES)==72 and all(len(c)==8 for c in CASES)
assert len(set(sum(CASES,[])))==72*8
assert all(0<len(t)<=70 and len(t.split())<=12 and t==t.strip() for c in CASES for t in c)
evidence=(HERE/'evidence.txt').read_text(encoding='utf-8').splitlines()
assert [l[2:] for l in evidence if l.startswith('# ')]==SERIES
ITEMS=[l.split('|') for l in evidence if '|' in l]
assert len(ITEMS)==len(CASES)==len({name for item,name in ITEMS})
def town(i):
    return books.TALES[i%9*2+i//9%2][i//18%2]
def chest(title,author,pages,item=None):
    assert len(title)<=32 and all(len(t)<=150 and sum(max(1,len(textwrap.wrap(s,width=15))) for s in t.split('\n'))<=13 for t in pages),pages
    book=dict(title=title,author=author,generation=0,resolved=True,pages=pages)
    pools=[books.pool('written_book',{'minecraft:written_book_content':book})]
    if item:pools.append(books.pool(item[0],{'minecraft:custom_name':item[1]}))
    return {'type':'minecraft:chest','pools':pools}
def record(i,step,d):
    c=CASES[i]
    way=[
        f'Число свечей на бочке выдаёт ложный канал.\n\nИди {books.BEARINGS[d]}. Зелёные плитки ведут к лавке.',
        f'Свечи выдают второй ложный канал.\n\nИди {books.BEARINGS[d]}. Синие плитки ведут к башне.',
        'Лестница слева за бочкой. Каналы 1–3 слева направо.\n\nИсключи оба числа свечей. Остался человек.'
    ][step]
    hint=['Бочка слева от входа.','Ищи синий флаг.','Начало у красного знамени.'][step]
    return chest(c[0]+' · '+('I','II','III')[step],town(i),[c[step+1],way+'\n'+hint],ITEMS[i] if step==2 else None)
def reel(i,v):
    c=CASES[i];j,k=divmod(i,9)
    pages=[c[4+v]];item=None
    if v==0:
        pages.append(f'{CITIES[k]} · {k+1}/9\n\n«{KEY[k]}»\n\nСобери девять разных печатей. Читай по номерам.')
        item=('amethyst_shard',f'Печать {k+1}/9 · '+KEY[k])
    elif v==3:
        pages.extend([FINAL,f'{SERIES[j]}\n\n{(k+1)}/9 · {SEALS[j][k]}\n\nСложи девять слов одной серии по номерам.'])
        item=('echo_shard',f'{SERIES[j]} · {k+1} · {SEALS[j][k]}')
    return chest('Валик 00' if v==3 else 'Восковой валик',SERIES[j],pages,item)
def build():
    DEST.mkdir(exist_ok=True,parents=True)
    def write(n,o):
        (DEST/(n+'.json')).write_text(json.dumps(o,separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf-8')
    for i in range(72):
        for step in range(3):
            for d in range(1 if step==2 else 8):write(f'c{i}_{step}_{d}',record(i,step,d))
        for v in range(4):write(f'r{i}_{v}',reel(i,v))
    assert len(list(DEST.glob('*.json')))==1512
    print('72 dossiers, 1512 loot tables')
if __name__=='__main__':build()
