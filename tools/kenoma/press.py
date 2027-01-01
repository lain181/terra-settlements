from pathlib import Path
import re,json
base=Path(__file__).parent
assets=base.parents[1]/'src/main/resources/assets/terra_settlements'
quotes=[None]+[l[1:].replace(' / ','|') for l in (base/'canon.txt').read_text().splitlines() if l.startswith(('~','>'))]
books={}
for l in (base/'text.txt').read_text().splitlines():
 if not l:continue
 if '|/|' not in l:
  key=l;assert key not in books;books[key]=[];continue
 ru,en=l.split('|/|')
 ru=re.sub(r'@(\d+)',lambda m:quotes[int(m[1])],ru)
 if key not in ['tiers','sites','notice'] and not books[key]:assert max(len(ru),len(en))<=32
 # The bilingual source is deliberately paginated: do not cut a sentence, a witness
 # deposition or a stanza in half based on the length of the other language.
 assert ru and en and not any(c in ru+en for c in ('\t','%')), (key,l)
 books[key].append((ru,en))
for n,lang in enumerate(['ru_ru','en_us']):
 file=assets/'lang'/(lang+'.json')
 t={k:v for k,v in json.loads(file.read_text()).items() if not k.startswith('terra_settlements.kenoma.')}
 for key,leaves in books.items():
  for i,pair in enumerate(leaves):
   s=pair[n].replace('|','\n')
   assert '%' not in s and len(s)<=240,(key,s)
   t[f'terra_settlements.kenoma.{key}.{i}']=s
 file.write_text(json.dumps(t,ensure_ascii=False,separators=(',',':')))
(assets/'kenoma.tsv').write_text(''.join('\t'.join([key]+[en for ru,en in leaves])+'\n' for key,leaves in books.items()))
print(len(books)-3,'books',sum(len(l)-1 for k,l in books.items() if k not in ['tiers','sites','notice']),'pages')
