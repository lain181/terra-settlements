"""Portable, spoiler-safe reader from the same tables. The demo is separate from the mod."""
import base64,json,sys
from pathlib import Path
from press import CASES,DEST,CITIES,books,KEY
image,out,plans=map(Path,sys.argv[1:])
def pages(id):
    o=json.loads((DEST/(id+'.json')).read_text())
    return o['pools'][0]['entries'][0]['functions'][0]['components']['minecraft:written_book_content']['pages']
def file(e,digits):
    a,b,c=digits
    return dict(title=CASES[e//2][0],town=books.TALES[e//2][e%2],origin=e//4,area=CITIES[e//4],
        lamps=[a,b],claims=[books.TALES[e//2][5+2*i] for i in range(3)],
        authors=[books.TALES[e//2][4+2*i] for i in range(3)],
        evidence=CASES[e//2][1:4],
        radio=[dict(s=pages(f'r{e}_{(n-c)%3}')[0].split('\n\n',1)[1],line=CASES[e//2][4+(n-c)%3],human=n==c) for n in (1,2,3)],
        secret=pages(f'r{e}_3')[1:])
allcases={}
for f in sorted(plans.glob('*.trail'),key=lambda a:not a.name.startswith('native')):
    rows=f.read_text().splitlines()
    if not rows:continue
    e=int(rows[0].split('/c')[-1].split('_')[0])
    allcases.setdefault(e//2,file(e,[int(i.split()[0][-1]) for i in rows]))
for i in range(18):
    a=i%3+1;b=(i+1+i//3%2)%3+1
    allcases.setdefault(i,file(i*2,[a,b,6-a-b]))
data=[allcases[14]]+[allcases[i] for i in range(18) if i!=14]
assert all(sum(r['human'] for r in d['radio'])==1 and not d['radio'][d['lamps'][0]-1]['human'] and not d['radio'][d['lamps'][1]-1]['human'] for d in data)
out.write_text((Path(__file__).parent/'watch.html').read_text().replace('DATA_JSON',json.dumps(data,ensure_ascii=False)).replace('WORDS_JSON',json.dumps(KEY,ensure_ascii=False)).replace('WALL_JPG',base64.b64encode(image.read_bytes()).decode()))
