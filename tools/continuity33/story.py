"""Bilingual master records. Tuple order is English, Russian throughout."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'weather32'))
import noon
old=noon.old
def ru(s):
    for a,b in [('Зоечка','Тесс'),('Зоя','Тесс'),('Жора','Фрэнк'),('Гриша','Фрэнк'),('Коля','Карл'),('Юна','Джун'),('Юны','Джун'),('Юну','Джун'),('Юне','Джун'),('Эль','Нелл'),('Малого кабинета','Тайного кабинета'),('Малый кабинет','Тайный кабинет')]:
        s=s.replace(a,b)
    return s
rows=(HERE/'field.txt').read_text(encoding='utf-8').splitlines()
EN=[r.split('|') for r in rows if not r.startswith('#')]
RU=[[ru(s) for s in [*c,old.ITEMS[i][1],*noon.NOTES[i][1:]]] for i,c in enumerate(old.CASES)]
assert len(EN)==len(RU)==72 and all(len(c)==11 for c in EN+RU)
assert all(len(s.split())<=12 for c in EN+RU for s in c)
assert len({s for c in EN for s in c})==72*11
SERIES=list(zip([r[2:] for r in rows if r.startswith('# ')],['Ночная смена','Дубликаты','Тайный кабинет','Протокол «Корона»','Орден соли','Подлесок','Военный фонд','Особый архив'],strict=True))
AREAS=list(zip(['Harbor','Ferry','Lakeside','Fort','Pass','Clearing','Farmland','Highway','Abbey'],old.CITIES,strict=True))
TOWNS=list(zip(['Port Mercer','Stillwater','Larch Lake','Fort Ellis','Donner Ridge','Twin Pines','Mill Creek','Ashford','St. Jude'],['Порт-Мерсер','Стиллуотер','Ларч-Лейк','Форт-Эллис','Доннер-Ридж','Твин-Пайнс','Милл-Крик','Эшфорд','Сент-Джуд'],strict=True))
KEY=list(zip('Your first recording lies behind the middle archive grate'.split(),old.KEY,strict=True))
SEALS=[list(zip(s.split(),r,strict=True)) for s,r in zip([
    'We started yesterday. It has been yesterday ever since.',
    'Ask your double who you both buried last night.',
    'Ministers carry keys. The staff changes the locks nightly.',
    'The king died again. This morning he forgot us.',
    'When seas rise we will see what drinks them.',
    'Roots grew upward. Someone buried the sun too shallow.',
    'Peace is paid for. Who gets to keep change?',
    'You asked us to wipe your memory first. Again.'
],old.SEALS,strict=True)]
AGENCY=('Office of Continuity','Бюро «Контур»')
BOSS=('Wade Mercer','Уэйд Мерсер')
CLERK=('Tess Reed','Тесс Рид')
SHOW=('Channel 13','Канал 13')
INCOMING=('Tess? Honey? Can I come home now?','Тесс? Родная? Мне уже можно домой?')
ENDINGS=[
 [('Answer','Ответить'),('I said yes. All nine dads came home.','Я сказала «да». Все девять пап вернулись домой.'),('One has my scar. He tucked me in last night.','У одного мой шрам. Вчера он уложил меня спать.')],
 [('Stay quiet','Промолчать'),('Nobody spoke. The hand slipped off its ring.','Все молчали. Рука сняла кольцо.'),('At sunrise we saw the real moon. It has windows.','На рассвете мы увидели настоящую Луну. В ней окна.')],
 [('Pass it to Wade','Передать Уэйду'),('Wade said, “Hey, Dad.” He looked about eight.','Уэйд сказал «Привет, пап». На вид ему было лет восемь.'),('I found our family photo in his wallet. I took it tomorrow.','У него в бумажнике наш семейный снимок. Я сделаю его завтра.')]]
frames=[l.split('|') for l in (HERE/'noon.txt').read_text(encoding='utf-8').splitlines()]
TAPES=[list(zip(a,b,strict=True)) for a,b in zip(frames[::2],frames[1::2],strict=True)]
assert len(TAPES)==9 and all(len(t)==5 for t in TAPES)
for lang,code in enumerate(['DONTREPLY','НЕОТВЕЧАЙ']):
    assert ''.join(noon.clue(t[0][lang],t[1][lang]) for t in TAPES)==code
