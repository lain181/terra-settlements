"""Pack the actual first page of each printed record into an offline reader."""
import base64,json,sys
from pathlib import Path
from press import CASES,DEST,CITIES,KEY,SERIES,SEALS,FINAL,town,ITEMS
image,out,plans=map(Path,sys.argv[1:])
def page(id):
    obj=json.loads((DEST/(id+'.json')).read_text(encoding='utf-8'))
    return obj['pools'][0]['entries'][0]['functions'][0]['components']['minecraft:written_book_content']['pages'][0]
samples={}
for f in sorted(plans.glob('*.trail'),key=lambda f:(not f.name.startswith('native'),f.name)):
    rows=f.read_text().splitlines()
    if not rows:continue
    i=int(rows[0].split('/c')[-1].split('_')[0])
    samples.setdefault(i,[int(s.split()[0][-1]) for s in rows])
data=[]
for i,case in enumerate(CASES):
    a=i%3+1;b=(i+1+i//3%2)%3+1
    a,b,c=samples.get(i,[a,b,6-a-b])
    assert sorted([a,b,c])==[1,2,3]
    clips=[page(f'c{i}_{p}_0') for p in range(3)]+[page(f'r{i}_{v}') for v in range(4)]
    assert clips==case[1:]
    data.append(dict(title=case[0],town=town(i),origin=i%9,area=CITIES[i%9],series=SERIES[i//9],
        item=ITEMS[i][1],lamps=[a,b],evidence=clips[:3],seal=SEALS[i//9][i%9],
        radio=[dict(line=clips[3+(n-c)%3],human=n==c) for n in (1,2,3)],secret=clips[-1]))
html=(Path(__file__).parent/'watch.html').read_text(encoding='utf-8')
for key,obj in [('DATA_JSON',data),('WORDS_JSON',KEY),('FINAL_JSON',FINAL)]:
    html=html.replace(key,json.dumps(obj,ensure_ascii=False).replace('<',r'\u003c'))
out.write_text(html.replace('WALL_JPG',base64.b64encode(image.read_bytes()).decode()),encoding='utf-8')
print(len(samples),'survey codes,',len(data)-len(samples),'demo codes')
