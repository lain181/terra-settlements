"""Reproduce the catalogue and verify the geometry against a 0.11 JAR."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from finish import DEST, PREFIX, Finish, walk


def geometry(model):
    table = model["palette"]
    coords = model["blocks"]
    assert len(coords) % 4 == 0
    body = {}
    for x, y, z, i in zip(*[iter(coords)] * 4):
        assert (x, y, z) not in body
        assert abs(x) <= model["w"] // 2 + 2 and -3 <= z <= model["d"] + 1
        assert -3 <= y <= model["height"] <= 50 and 0 <= i < len(table)
        body[x, y, z] = table[i]
    return body


def check(old, new):
    key = old["id"]
    for field in ("id", "source", "families", "contexts", "roles", "spawn", "w", "d", "floor_mask"):
        assert old.get(field) == new.get(field), (key, field)
    a, b = geometry(old), geometry(new)
    assert a.keys() <= b.keys()
    for pos, original in a.items():
        name = original["Name"].split(":")[-1]
        if name.endswith(("_door", "_bed")) or name in {
            "chest", "lectern", "cartography_table", "smithing_table", "smoker", "brewing_stand",
            "blast_furnace", "stonecutter", "grindstone", "composter", "loom", "ladder", "water",
            "fletching_table", "barrel", "cauldron"
        }:
            assert original == b[pos], (key, pos, name)
    def reachable(body):
        return walk({p: q["Name"].split(":")[-1] for p, q in body.items()})
    assert reachable(a) <= reachable(b), key
    generator = Finish(old)
    added, changed = generator.finish()
    old["finish"] = "0.12"
    assert old == new, key
    return added, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    args = parser.parse_args()
    with ZipFile(args.base) as jar:
        assert json.loads(jar.read("fabric.mod.json"))["version"] == "0.11.0"
        names = json.loads(jar.read(PREFIX + "index.json"))
        assert names == json.loads((DEST / "index.json").read_text())
        assert len(set(names)) == len(names) == 148
        changes = [check(json.loads(jar.read(PREFIX + name)), json.loads((DEST / name).read_text()))
                   for name in names]
    print(f"{len(changes)} blueprints, {sum(a for a, _ in changes)} new blocks, "
          f"{sum(b for _, b in changes)} replaced states")


if __name__ == "__main__":
    main()
