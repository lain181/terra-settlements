#!/usr/bin/env python3
"""Original deep merchant houses: longer habitable halls rather than fake footprint decoration."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(root/'tools/borough37'))
from mews import model, KITS, D, B
check='--check' in sys.argv;files=[];rows=[]
def export(p,t):
 if check:assert p.read_text()==t,p
 else:p.write_text(t)
for reg in KITS:
 for j in range(8):
  m,line=model(reg,j,extra=3);name=m['id']+'.json';files.append(name)
  export(B/name,json.dumps(m,separators=(',',':'))+'\n')
  if line[2]:rows.append('\t'.join(line))
idx=B/'index.json';old=[x for x in json.loads(idx.read_text()) if not x.startswith('v38_deep_close_')];export(idx,json.dumps(old+sorted(files),indent=2)+'\n')
export(D/'roof-faces-38.tsv','# Authored indices of the actual deep house pitched roofs.\n'+'\n'.join(sorted(rows))+'\n')
print(f'BURGAGE38 PASS {len(files)} habitable deep house variants of eight forms, {len(rows)} exact roofs')
