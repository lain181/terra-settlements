"""Rebuild the four refurbished capital assets for the production release. The four audition-only alternatives are not generated.
Inputs: the frozen 0.24 generator and two already-licensed, checked-in Fantasy Town cuts.
"""
from geometry import A,json
import refurbish,assemblies
BUILD=[refurbish.cathedral,refurbish.palace,refurbish.court,refurbish.exchange]
if __name__=='__main__':
 ids=json.loads((A/'index.json').read_text());before=list(ids)
 for gen in BUILD:
  m=gen();m.name=m.name.replace('v07_24_','v07_24_atelier_',1);j=m.emit();
  if hasattr(m,'credit'):j['source']='Original Terra Settlements ensemble with a licensed Fantasy Town v1 '+m.credit+' by rombik and contributors, MIT. See META-INF/licenses/Fantasy-Town.txt.'
  f=j['id']+'.json';(A/f).write_text(json.dumps(j,separators=(',',':'))+'\n');print(f,j['w'],j['d'],j['height'],len(j['blocks'])//4,len(j['palette']))
  if f not in ids:ids.append(f)
 if before!=ids:(A/'index.json').write_text(json.dumps(ids,indent=2)+'\n')
