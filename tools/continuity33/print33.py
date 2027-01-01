"""Generate client-translated page components. No server locale or player state."""
import json,re,textwrap
from story import (old,HERE,EN,RU,SERIES,AREAS,TOWNS,KEY,SEALS,TAPES,AGENCY,SHOW,
                   BOSS,CLERK,ENDINGS,INCOMING)
RES=HERE.parents[1]/'src/main/resources'
LANG=RES/'assets/terra_settlements/lang'
LOOT=old.DEST.parent
folders=('underseal','nightwatch','chronicles')
catalog=[{},{}]
dirs=['north','northeast','east','southeast','south','southwest','west','northwest']
vintage=['Watch glass','Shell from the wreck','Last ferry line','Ferry seal','Old town clay','Keeper’s watch',
         'Gate rivet','Garrison bell','Guide’s lantern','Caravan horn','Last seedling','Branded ax',
         'Bread from Silo Eight','Unsold sheaf','Courier’s compass','Mail carrier’s saddle','Novice’s quill','Abbey wax']
def tr(key,pair):
    key='terra_settlements.story.'+key
    for loc,s in zip(catalog,pair,strict=True):
        assert s and loc.setdefault(key,s)==s,key
    return {'translate':key,'fallback':pair[0]}
def text(key,*parts):
    return tr(key,tuple(''.join(p if isinstance(p,str) else p[j] for p in parts) for j in (0,1)))
def book(pool,key,name,author,pages):
    for p in pages:
        for loc in catalog:
            s=loc[p['translate']]
            assert all(len(w)<=20 for w in s.split()),s
            assert sum(max(1,len(textwrap.wrap(l,width=15))) for l in s.split('\n'))<=13,s
    assert len(name[0])<=32
    # The vanilla bibliographic fields take strings. The displayed title is a component.
    pool['minecraft:custom_name']=tr(key,name)
    pool['minecraft:written_book_content']=dict(title=name[0],author=author,pages=pages,generation=0,resolved=True)
def components(o):
    return [p['entries'][0]['functions'][0]['components'] for p in o['pools']]
def route(step,d,legacy):
    if step==2:
        if legacy:return tr('route.old',('First record at the red banner by the gate.','Начало у красного знамени возле ворот.'))
        return tr('route.top',('Ladder to the left. Channels 1–3, left to right.\n\nCross off both candle counts. One human voice remains.',
            'Лестница слева. Каналы 1–3 слева направо.\n\nВычеркни оба числа свечей. Остался человек.'))
    en=['Green tiles to the shop.','Blue tiles to the tower.'][step]
    ru=['По зелёным плиткам к лавке.','По синим плиткам к башне.'][step]
    hint=('' if legacy else 'Count the candles on this barrel. Rule out that channel.\n\n')
    note=('' if legacy else 'Число свечей на бочке выдаёт ложный канал.\n\n')
    return tr(f'route.{int(legacy)}.{step}.{d}',(hint+f'Head {dirs[d]}. '+en+' Barrel on the left.',
        note+'Иди '+old.books.BEARINGS[d]+'. '+ru+' Бочка слева.'))
def extra(i,code,target):
    n=i%9;num=str(n+1)+'/9';t=TAPES[n]
    if code=='desk':
        book(target,'office',AGENCY,'Wade Mercer',[
            text(f'desk.{i}.boss',BOSS,'\n\n',(EN[i][9],RU[i][9])),
            text(f'desk.{i}.notes',CLERK,'\n\n',(EN[i][10],RU[i][10])),
            tr('office.hint',('Find Channel 13 on the human line upstairs.\n\nLast call behind the middle grate.',
                              'Канал 13 на живой линии наверху.\n\nПоследний звонок за средней решёткой.'))])
    elif code=='feed':
        title=tuple(x+' · '+num for x in SHOW)
        book(target,f'feed.{n}',title,'Tess Reed',[
            text(f'feed.{n}.intro',AREAS[n],' · ',num,'\n\n',t[2]),
            text(f'feed.{n}.wade',BOSS,'\n\n',t[3]),
            text(f'feed.{n}.tess',CLERK,'\n\n',t[4]),
            text(f'feed.{n}.frames',('Live      ','Эфир     '),t[0],('\nReplay  ','\nПовтор   '),t[1],
                 ('\n\nKeep the letter lost in replay. Read all nine in order.',
                  '\n\nВыпиши букву, исчезнувшую при повторе. Собери девять по номерам.'))])
    else:
        book(target,'call',('Collect Call','За счёт абонента'),'Tess Reed',[
            tr('call.start',('Found all nine letters? Pick a page when the phone rings.','Собрал девять букв? Выбери страницу, когда зазвонит телефон.')),
            text('call.menu',INCOMING,('\n\n3  Answer\n4  Stay quiet\n5  Pass it to Wade','\n\n3  Ответить\n4  Молчать\n5  Дать трубку Уэйду')),
            *[text(f'call.{h}',name,'\n\n',a,'\n\n',b) for h,(name,a,b) in enumerate(ENDINGS)]])
def render(folder,stem,o):
    fields=components(o)
    edition,*steps=map(int,stem[1:].split('_'))
    modern=folder=='underseal'
    i=edition if modern else (edition//2)%2*9+edition//4
    s,n=divmod(i,9);num=f'{n+1}/9'
    def pair(k):return (EN[i][k],RU[i][k])
    if stem.startswith('c'):
        step,d=steps
        legacy=folder=='chronicles'
        pages=[tr(f'case.{i}.{step}',pair(step+1))]
        if legacy and step==2:pages.extend([tr(f'case.{i}.3',pair(4)),tr(f'case.{i}.6',pair(7))])
        pages.append(route(step,d,legacy))
        title=tuple(v+' · '+('I','II','III')[step] for v in pair(0))
        book(fields[0],f'case.{i}.title.{step}',title,TOWNS[n][0],pages)
        if step==2:
            fields[1]['minecraft:custom_name']=tr(f'item.{i}',pair(8)) if modern else tr(f'vintage.{edition//2}',(vintage[edition//2],old.books.TALES[edition//2][3]))
            if modern:extra(i,'desk',fields[2])
    else:
        v=steps[0];pages=[tr(f'case.{i}.{3+v}',pair(4+v))]
        if v==0:
            pages.append(text(f'shard.{n}',AREAS[n],' · ',num,'\n\n',KEY[n],
                ('\n\nCollect nine distinct seals. Read in order.','\n\nСобери девять разных печатей. Читай по номерам.')))
            fields[1]['minecraft:custom_name']=text(f'key.{n}',('Seal ','Печать '),num,' · ',KEY[n])
            if modern:extra(i,'feed',fields[2])
        elif v==3:
            pages.append(tr('first.voice',('Before the shift\n\n“If I ask you to let me out, rewind the tape.”',old.FINAL)))
            if modern:
                pages.append(text(f'seal.{i}',SERIES[s],'\n\n',num,' · ',SEALS[s][n],('\n\nRead all nine words in this series in order.','\n\nСложи девять слов одной серии по номерам.')))
                fields[1]['minecraft:custom_name']=text(f'echo.{i}',SERIES[s],' · ',num,' · ',SEALS[s][n])
                extra(i,'call',fields[2])
            else:fields[1]['minecraft:custom_name']=tr('old.echo',('Voiceprint','Слепок голоса'))
        name=tuple(a+(' · 00' if v==3 else '') for a in SERIES[s])
        book(fields[0],f'tape.{s}.{int(v==3)}',name,'Tess Reed',pages)
    return o
def dump(f,o):
    f.write_text(json.dumps(o,separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf-8')
def build():
    for folder in folders:
        files=sorted((LOOT/folder).glob('*.json'))
        assert len(files)==dict(underseal=1512,nightwatch=756,chronicles=612)[folder]
        for f in files:dump(f,render(folder,f.stem,json.loads(f.read_text(encoding='utf-8'))))
    LANG.mkdir(exist_ok=True,parents=True)
    for code,loc in zip(['en_us','ru_ru'],catalog):
        assert all('%' not in s for s in loc.values())
        if code=='en_us':assert not re.search('[А-Яа-яЁё]',str(loc))
        dump(LANG/(code+'.json'),loc)
    print(len(catalog[0]),'paired localization keys')
if __name__=='__main__':build()
