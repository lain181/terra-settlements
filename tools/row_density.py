"""Measure attached buildings sharing at least six side-wall blocks in plan."""
from pathlib import Path
import json
import sys
import statistics


def attached(a, b):
    if a is b or a['rot'] != b['rot'] or abs(a['y'] - b['y']) >= 5:
        return False
    r = a['rot']
    x, z = b['x'] - a['x'], b['z'] - a['z']
    forward = (z, -x, -z, x)[r]
    depth = min(a['d'], forward + b['d']) - max(0, forward)
    return abs(x if r % 2 == 0 else z) == 7 and depth >= 6


def analyze(folder):
    plans = {p.stem: json.loads(p.read_text()) for p in Path(folder).glob('p*-t*-s*.json')}
    city = [p for p in plans.values() if p['tier'] == 3]
    assert city, 'missing city plans'
    rows = joined = 0
    for p in city:
        houses = [b for b in p['buildings'] if b['blueprint'].startswith('harbour_')]
        rows += len(houses)
        joined += sum(any(attached(a, b) for b in houses) for a in houses)
    print(folder, 'city plans', len(city), 'buildings per plan', statistics.mean(len(p['buildings']) for p in city),
          'attached', joined, 'of', rows)
    return plans, rows, joined


old, _, _ = analyze(sys.argv[1])
new, rows, joined = analyze(sys.argv[2])
assert old.keys() <= new.keys(), 'lost viable sites'
assert all(new[key] == p for key, p in old.items() if p['tier'] < 3)
assert rows > 0 and joined > rows * .60
