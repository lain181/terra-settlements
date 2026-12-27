#!/usr/bin/env python3
"""Append new original catalogue IDs without changing the order of historical IDs."""
from pathlib import Path
import json
assets=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints'
index=assets/'index.json'
old=json.loads(index.read_text())
new=sorted(x.name for x in assets.glob('v07_10_*.json'))
for f in new:
    asset=json.loads((assets/f).read_text()); assert asset['id']+'.json'==f and asset['source'].lower().startswith('original'),f
out=[x for x in old if not x.startswith('v07_10_')]+new
assert len(out)==len(set(out)) and all((assets/f).is_file() for f in out)
index.write_text(json.dumps(out,indent=2)+'\n')
print(f'{len(out)} original/selected catalogue entries, {len(new)} new.')
