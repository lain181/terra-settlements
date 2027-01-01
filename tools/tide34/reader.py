"""Pack the exact release pages into a small bilingual, offline reading room."""
import json,sys,zipfile
from pathlib import Path
from press import HERE,areas,stories,PREFIX
jar,out=map(Path,sys.argv[1:])
def export(z,lang):
    cat=json.loads(z.read('assets/terra_settlements/lang/'+lang+'.json'))
    def msg(k):return cat[PREFIX+k]
    allcases=[]
    for i,(name,chapters) in enumerate(stories):
        leaves=[]
        for ch,part in enumerate(chapters):
            for j in range(len(part)):
                leaves.append([ch,msg(f'{i}.leaf.{ch}.{j}')])
        allcases.append(dict(title=msg(f'{i}.title.0').split(' · ')[0],leaves=leaves,
          notes=[[a[lang=='ru_ru'],msg(f'{i}.margin.{j}')] for j,a in enumerate(areas)]))
    return allcases
with zipfile.ZipFile(jar) as z:data=[export(z,lang) for lang in ['en_us','ru_ru']]
html=(HERE/'folio.html').read_text(encoding='utf-8')
out.write_text(html.replace('FOLIO_JSON',json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf-8')
