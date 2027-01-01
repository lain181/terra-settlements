"""Export the text as packaged, including the three optional endings."""
import base64,sys,json,zipfile
from pathlib import Path
from noon import HERE,old,TAPES,ENDS,CALL,NOTES
jar,img,out=map(Path,sys.argv[1:])
cases=[];tapes=[]
with zipfile.ZipFile(jar) as z:
    def pages(key):
        p=json.loads(z.read('data/terra_settlements/loot_table/chests/underseal/'+key+'.json'))['pools'][-1]
        return p['entries'][0]['functions'][0]['components']['minecraft:written_book_content']['pages']
    for i,c in enumerate(old.CASES):
        desk=pages(f'c{i}_2_0')
        line=lambda s:s.split('\n\n',1)[1]
        cases.append(dict(title=c[0],series=old.SERIES[i//9],origin=i%9,town=old.town(i),intro=c[1],
            boss=line(desk[0]),zoya=line(desk[1]),item=old.ITEMS[i][1],records=c[2:4],voices=c[4:7],secret=c[-1]))
        assert [c[0],cases[-1]['boss'],cases[-1]['zoya']]==NOTES[i]
        tape=pages(f'r{i}_0')
        if i<9:
            name,a,b,*script=TAPES[i]
            assert [line(s) for s in tape[:3]]==script and tape[3].startswith(f'Эфир     {a}\nПовтор   {b}')
            tapes.append(dict(area=name,a=a,b=b,script=script))
        else:assert tape==pages(f'r{i%9}_0')
        final=pages(f'r{i}_3')
        assert final[1].startswith(CALL) and final[2:]==['\n\n'.join(e) for e in ENDS]
content=dict(cases=cases,tapes=tapes,call=CALL.split('\n\n')[-1],endings=ENDS)
html=(HERE/'bureau.html').read_text(encoding='utf-8')
out.write_text(html.replace('BUREAU_JSON',json.dumps(content,ensure_ascii=False).replace('<',r'\u003c')).replace('PHOTO_JPG',base64.b64encode(img.read_bytes()).decode()),encoding='utf-8')
