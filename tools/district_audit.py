"""Compare MorphologyAudit plan directories for 0.7.1 and the current build."""
import json
import sys
from pathlib import Path
from statistics import mean


def load(folder):
    return {p.stem: json.loads(p.read_text()) for p in Path(folder).glob("p*-t*-s*.json")}


def court(plan):
    return any(sum(style == 2 and abs(x-b["x"]) <= 9 and abs(z-b["z"]) <= 9
                   for x,y,z,style in plan["roads"]) >= 12
               for b in plan["buildings"] if b["role"] == 7)


def coverage(plan):
    return sum(plan["ringBuilt"][:2]) / sum(plan["ringDry"][:2])


before, after = map(load, sys.argv[1:])
assert before and before.keys() <= after.keys(), "lost viable sites"
urban = [k for k in before if before[k]["tier"] >= 2]
for k in before.keys() - set(urban):
    assert before[k] == after[k], f"rural plan changed: {k}"
assert sum(court(after[k]) for k in urban) > len(urban)/2, "too few market courts"
for metric in [coverage, lambda p: len(p["buildings"]), lambda p: p["maxRow"]]:
    old, new = [mean(metric(plans[k]) for k in urban) for plans in (before,after)]
    print(f"{old:.3f} -> {new:.3f}")
    assert new > old
print(f"{len(before)} sites retained, {len(urban)} matched urban plans")
