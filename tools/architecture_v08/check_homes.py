"""Offline geometry gates for the 0.8 catalogue. Run after homes.py."""
import json
from collections import Counter
from homes import ASSETS, DESIGNS, PREFIX, STEP


def routes(h):
    # A two-cell-high walker can open a door and climb stairs in their
    # actual direction, but cannot jump onto furniture or cross a railing.
    def clear(x,y,z):
        n = h.state(x,y,z)
        return n == "air" or n.endswith("_door")

    def walkable(x,y,z):
        n = h.state(x,y-1,z)
        floor = n in ("stone_bricks","andesite","mossy_cobblestone","tuff",
                      "cobblestone","coarse_dirt","spruce_planks","dark_oak_planks")
        floor |= n.endswith(("_stairs","_log"))
        floor |= n.endswith("_slab") and h.b[x,y-1,z][1]["type"] == "top"
        street = abs(x)<=1 and -3<=z<0 and y==1
        return (street or floor) and clear(x,y,z) and clear(x,y+1,z)

    def uphill(x,y,z,dx,dz):
        block, props = h.b.get((x,y-1,z), ("air", {}))
        return (block.endswith("_stairs") and props["half"]=="bottom"
                and STEP[props["facing"]] == (dx,dz))

    queue = [(0,1,-3)]
    seen = set()
    while queue:
        x,y,z = queue.pop()
        if (x,y,z) in seen or not walkable(x,y,z):
            continue
        seen.add((x,y,z))
        for dx,dz in STEP.values():
            a,b = x+dx,z+dz
            queue.append((a,y,b))
            if uphill(a,y+1,b,dx,dz) and clear(x,y+2,z):
                queue.append((a,y+1,b))
            if uphill(x,y,z,-dx,-dz) and clear(a,y+1,b):
                queue.append((a,y-1,b))
    return seen


def outside_air(h):
    """Flood empty cells with the doors shut, ignoring sub-block gaps."""
    seen, todo = set(), [(0,1,-3)]
    while todo:
        x,y,z = todo.pop()
        if not (1<=y<=22 and abs(x)<=h.w//2+3 and -4<=z<=h.d+2):
            continue
        if (x,y,z) in seen or h.state(x,y,z)!="air":
            continue
        seen.add((x,y,z))
        todo.extend(((x+1,y,z),(x-1,y,z),(x,y,z+1),(x,y,z-1),
                     (x,y+1,z),(x,y-1,z)))
    return seen


def check_state_keys(index):
    """Compare property sets to the existing catalogue by block family.
    This catches e.g. log axes accidentally applied to stone corner blocks.
    Native state resolution remains the job of RegionalStateAudit.java.
    """
    aliases = {"light_blue_stained_glass_pane":"glass_pane",
               "stripped_birch_log":"stripped_spruce_log",
               "warped_door":"spruce_door", "warped_trapdoor":"spruce_trapdoor",
               "birch_trapdoor":"spruce_trapdoor", "mangrove_trapdoor":"spruce_trapdoor",
               "oak_leaves":"flowering_azalea_leaves"}
    baseline = set()
    for name in index:
        if not name.startswith(PREFIX):
            for spec in json.loads((ASSETS/name).read_text())["palette"]:
                baseline.add((spec["Name"].split(":")[-1],tuple(sorted(spec.get("Properties",{})))))
    for design in DESIGNS:
        for name,props in design().b.values():
            assert (aliases.get(name,name),tuple(sorted(props))) in baseline, (name,props)


def check(h):
    seen = routes(h)
    outside = outside_air(h)
    counts = Counter()
    problems = []
    def test(value, *msg):
        if not value:
            problems.append(msg)
    test(tuple(h.spawn) in seen and tuple(h.spawn) not in outside, "spawn")
    test(h.state(0,1,0).endswith("_door"), "street door")
    test(all((0,1,z) in seen for z in range(-3,2)), "entry")
    for x,z in h.mask:
        test(h.state(x,0,z)!="air", "missing foundation", x,z)
    for (x,y,z),(n,p) in h.b.items():
        test(abs(x)<=h.w//2+2 and -3<=z<=h.d+1 and -3<=y<=36, "bounds",x,y,z)
        below = h.state(x,y-1,z)
        if n.endswith("_door"):
            if p["half"]=="lower":
                counts["doors"]+=1
                test(h.state(x,y+1,z)==n and below!="air", "door pair",x,y,z)
                test((x,y,z) in seen, "inaccessible door",x,y,z)
            else:
                test(below==n, "orphan door",x,y,z)
        if n.endswith("_bed"):
            dx,dz = STEP[p["facing"]]
            foot = p["part"]=="foot"
            if not foot:
                dx,dz = -dx,-dz
            test(h.state(x+dx,y,z+dz)==n and below!="air", "bed pair", x,y,z)
            test(h.state(x,y+1,z)=="air" and (x,y+1,z) not in outside, "blocked or exposed bed",x,y,z)
            counts["bed halves"] += 1
        if n.startswith("potted_") or n.endswith("_pressure_plate") or n=="lantern":
            hanging = p.get("hanging")=="true"
            pos = x,y+(1 if hanging else -1),z
            support, props = h.b.get(pos,("air",{}))
            test(support!="air" and (not support.endswith("_slab") or
                 props["type"]==("bottom" if hanging else "top")), "support",x,y,z)
        if n=="chest":
            test(h.state(x,y+1,z)=="air", "chest lid",x,y,z)
        if n in ("barrel","chest","loom","blast_furnace","crafting_table","smithing_table",
                 "cauldron","stonecutter","anvil","smoker","furnace","composter") or (
                 n.endswith("_bed") and p["part"]=="foot"):
            counts["destinations"]+=1
            test(any((x+dx,y,z+dz) in seen for dx,dz in STEP.values()),"route",n,x,y,z)
        if n.endswith("_bed") or n.endswith("_door"):
            test(any((x,t,z) in h.b for t in range(y+2,37)), "no roof", x,y,z)
    test(counts["bed halves"]>=2,"no beds")
    return problems, counts


if __name__=="__main__":
    index = json.loads((ASSETS/"index.json").read_text())
    assert len(set(index))==len(index)
    expected = {f().id+".json" for f in DESIGNS}
    assert expected == {n for n in index if n.startswith(PREFIX)}
    check_state_keys(index)
    failures, total = {}, Counter()
    for design in DESIGNS:
        h = design()
        assert json.loads((ASSETS/(h.id+".json")).read_text()) == h.data()
        issues, counts = check(h)
        total.update(counts)
        if issues:
            failures[h.id] = issues
            print(h.id, issues)
    print(len(expected),"designs",dict(total))
    if failures:
        raise SystemExit(1)
