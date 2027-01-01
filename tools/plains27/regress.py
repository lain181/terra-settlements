"""Fixed-site regressions for the 0.27.0 change. Coordinates are local X/Z."""
from check import Path, read, sys, collections

def plan(folder, case):
    rows = list(read(Path(folder)/(case + '.tsv')))
    roads = {(x, z): y for r, x, y, z, *_ in rows if r == 12}
    homes = {(b[1], b[2], b[3]) for b in rows if b[7]}
    return homes, roads

def steps(roads, start, end):
    q = collections.deque([(start, 0)])
    seen = {start}
    while q:
        p, distance = q.popleft()
        if p == end:
            return distance
        x, z = p
        for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if n in roads and n not in seen and abs(roads[n]-roads[p]) <= 1:
                q.append((n, distance+1))
                seen.add(n)
    raise AssertionError('no path')

old, new = sys.argv[1:]
h0, r0 = plan(old, 'native_12345_1')
h1, r1 = plan(new, 'native_12345_1')
assert (len(h0),len(r0)) == (107,5136)
assert (len(h1),len(r1)) == (149,6508)
assert h0 <= h1
# Measured difference between the two 149-home runs, before and after
# adding the link. Freeze the 15 extra road cells for a repeatable comparison.
link = {(-73,79),(-72,79),(-71,79),(-70,79),(-69,79),(-68,79),(-67,76),
        (-67,77),(-67,78),(-67,79),(-66,79),(-65,78),(-65,79),(-64,78),(-63,78)}
assert link <= r1.keys()
ends = ((-63,77),(-74,79))
without = steps({p:y for p,y in r1.items() if p not in link}, *ends)
with_link = steps(r1, *ends)
assert (without, with_link) == (195,13)
print('Seed 12345: 107 previous home sites retained, +42. Same 149-home plan, walking distance without/with link:', without, with_link)
for folder, expected in [(old, (75,179,124)), (new, (98,245,124))]:
    h, _ = plan(folder, 'valley_5_0')
    def span(i):
        axis = [p[i] for p in h]
        return max(axis)-min(axis)
    assert (len(h), span(0), span(2)) == expected
print('Valley passed: X span 179 to 245, Z span 124 in both plans')
