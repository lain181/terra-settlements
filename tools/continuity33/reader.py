"""Both editions share case selection and solved districts, never the literal letters."""
from pathlib import Path
import base64,json,sys,zipfile
from story import HERE,TAPES,AREAS,TOWNS,INCOMING,ENDINGS,EN,RU,SERIES
jar,image,out=map(Path,sys.argv[1:])
def export(z,j,locale):
    catalogue=json.loads(z.read('assets/terra_settlements/lang/'+locale+'.json'))
    def msg(key):return catalogue['terra_settlements.story.'+key]
    cases=[];tapes=[]
    for i,expected in enumerate([EN,RU][j]):
        rec=[msg(f'case.{i}.{n}') for n in range(7)]
        title=msg(f'case.{i}.title.0').rsplit(' · ',1)[0]
        item=msg(f'item.{i}')
        boss,reply=[msg(f'desk.{i}.'+who).split('\n\n')[1] for who in ('boss','notes')]
        assert [title,*rec,item,boss,reply]==expected
        cases.append(dict(title=title,intro=rec[0],item=item,boss=boss,reply=reply,records=rec[1:3],voices=rec[3:6],
                          secret=rec[-1],origin=i%9,town=TOWNS[i%9][j],series=SERIES[i//9][j]))
    for i,t in enumerate(TAPES):
        script=[msg(f'feed.{i}.'+key).split('\n\n')[1] for key in ('intro','wade','tess')]
        a,b=[l.split()[-1] for l in msg(f'feed.{i}.frames').splitlines()[:2]]
        assert [a,b,*script]==[s[j] for s in t]
        tapes.append(dict(area=AREAS[i][j],a=a,b=b,script=script))
    return dict(cases=cases,tapes=tapes,call=msg('call.menu').split('\n')[0],endings=[msg(f'call.{n}').split('\n\n') for n in range(3)])
with zipfile.ZipFile(jar) as z: content=[export(z,j,lang) for j,lang in enumerate(('en_us','ru_ru'))]
html=(HERE/'channel.html').read_text(encoding='utf-8')
out.write_text(html.replace('BUREAU_JSON',json.dumps(content,ensure_ascii=False).replace('<',r'\u003c')).replace('PHOTO_JPG',base64.b64encode(image.read_bytes()).decode()),encoding='utf-8')
