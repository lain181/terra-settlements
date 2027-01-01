"""Night watch transcripts. Keep the daytime records and all previous loot IDs."""
import sys,json,textwrap
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'chronicles29'))
import books
DEST=books.DIR.parent/'nightwatch'
CASES=[t.splitlines() for t in (HERE/'cases.txt').read_text().strip().split('\n\n')]
assert len(CASES)==18 and all(len(c)==7 for c in CASES)
CITIES='Гавань|Переправа|Озеро|Крепость|Перевал|Просека|Хутора|Тракт|Обитель'.split('|')
KEY='За средней решёткой архива лежит первая запись твоего голоса'.split()
# The core revelation stands on its own. Each place preserves a different
# experiment in the same repeating watch, in chronological order.
REELS=[
'Мы опустили иглу в море, чтобы ловить сигналы с затонувших судов. С первой же попытки услышали дождь по крыше аппаратной. За три дня до дождя.',
'Передали на тот берег стук. Получили стук в ответ. Перерезали кабель. Утром из обоих концов торчали корни, а у радиста во рту вырос медный зуб.',
'Под озером нашли вторую улицу. Сначала там стояли только фасады. Вечером мы принесли на берег стул. Наутро за каждым окном стоял такой же стул.',
'Решили эвакуировать город. За стеной уже ждали семьи с нашими вещами. Я узнал свою жену по походке. Обеих.',
'С перевала видно, как устроена сеть. По ночам города сдвигаются. Когда между ними остаётся расстояние в один зуб, вся долина глотает.',
'Под пнём нашли самый первый валик. Воск старше леса. На нём я, совсем молодой, читаю приказ о собственном назначении. Номер приказа ещё свободен.',
'Утром мы сменили всех дежурных. Подмена узнаёт человека по памяти. Поэтому перед каждым рассветом мы стираем у сменщика ровно одну ночь.',
'Я придумал проверку. Писать себе до начала смены. Сегодня из щели выпало семь писем. Седьмое я ещё держу в руке.',
'Сегодня я понял, зачем ему города. Так оно учится говорить. В каждом доме отрабатывает один звук. Осталось научиться произносить слово «я».']
END=[
'ВАЛИК 00\nДо начала смены\n\nСлышно, как ты взбираешься по лестнице. Скрипит средняя решётка. Потом твой голос.',
'«Если я опять забуду, оставь мне две метки. У ворот и в лавке. Я сначала поверю им. Потом, может быть, поверю себе».',
'Шорох. Ещё один голос, совсем близко к игле.\n\n«Эту фразу он каждый раз произносит по-другому. Мне очень нравится».',
'Утренний протокол\n\nСмена сдана. Память снята. Нового дежурного оставили там, где он привык приходить в себя.\n\nУ красных ворот.']
HINT=[
'Вахта 00. Запомни число свечей на этой бочке. Это номер первой занятой линии. Если услышишь родной голос, не отвечай.',
'Сосчитай свечи на этой бочке. Теперь ты знаешь номер второй занятой линии. Обе заняты ещё до того, как дежурный начал говорить.',
'Внутри башни слева за бочкой лестница. Наверху три приёмника. Встань к ним лицом. Слева первый, справа третий.',
'Вычеркни два номера, отмеченных свечами. На оставшейся линии записан человек. Сохрани его показания. Остальные можно открыть на свой страх.']
def splitpage(s):
    if len(s)<=115:return [s]
    cuts=[i+1 for i,c in enumerate(s) if c in '.?!' and 28<i<len(s)-25 and s[i+1]==' ']
    if not cuts:cuts=[i for i,c in enumerate(s) if c==' ']
    k=min(cuts,key=lambda i:abs(i-len(s)/2))
    return [s[:k].strip(),s[k:].strip()]
def checkpages(pages):
    assert all(len(t)<=155 and sum(max(1,len(textwrap.wrap(s,width=16))) for s in t.split('\n'))<=13 for t in pages),pages
def record(e,part,bearing):
    case=CASES[e//2]
    obj=books.table(e,part,bearing)
    content=obj['pools'][0]['entries'][0]['functions'][0]['components']['minecraft:written_book_content']
    old,way=content['pages']
    pages=[old,'НОЧНАЯ СМЕНА\n\n'+case[0]+'\n\n'+['01   Опрос у ворот','02   Вещественное доказательство','03   Изъято из описи'][part]]+splitpage(case[part+1])
    pages+=HINT[part:part+1] if part<2 else HINT[2:]
    pages.append(way);checkpages(pages)
    content['pages']=pages
    return obj
def reel(e,voice):
    case=CASES[e//2];j=e//4
    title=['Живой провод','Близкий голос','Нижняя станция','Первый голос'][voice]
    pages=[case[0]+'\n\n'+['Слышно, как человек дважды пытается зажечь спичку.','Чей-то шёпот. Перед каждым словом губы отделяются от стекла.','Ни одного вдоха за всю запись. Под конец волнуется вода в чернильнице.','Отдел наблюдения\n\n'+CITIES[j]+'\nФрагмент '+str(j+1)+' из 9'][voice]]
    if voice<3:pages+=splitpage(case[4+voice])
    else:pages+=splitpage(REELS[j])+END
    if voice==0:
        pages+=['Подпись на воске\n\n'+CITIES[j]+'   '+str(j+1)+' / 9\n\n«'+KEY[j]+'»','В девяти разных городских преданиях уцелело по слову. Прочти их по порядку. Повторный номер можно пропустить.']
    checkpages(pages)
    book=dict(title=title,author='Вахта 00',generation=0,resolved=True,pages=pages)
    pools=[books.pool('written_book',{'minecraft:written_book_content':book})]
    if voice==0:pools.append(books.pool('amethyst_shard',{'minecraft:custom_name':f'Печать {j+1}/9 · '+KEY[j]}))
    if voice==3:pools.append(books.pool('echo_shard',{'minecraft:custom_name':'Слепок твоего голоса'}))
    return {'type':'minecraft:chest','pools':pools}
def build():
    DEST.mkdir(exist_ok=True,parents=True)
    def write(n,o):(DEST/(n+'.json')).write_text(json.dumps(o,separators=(',',':'),ensure_ascii=False)+'\n')
    for e in range(36):
        for part in range(3):
            for d in range(8 if part!=2 else 1):write(f'c{e}_{part}_{d}',record(e,part,d))
        for voice in range(4):write(f'r{e}_{voice}',reel(e,voice))
    print(len(list(DEST.glob('*.json'))),'nightwatch loot tables')
if __name__=='__main__':build()
