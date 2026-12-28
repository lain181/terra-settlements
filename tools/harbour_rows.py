#!/usr/bin/env python3
"""Build original narrow harbor rowhouses and verify their indexed assets."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from architecture_v07.coastal.base_blueprints import House


ASSETS = (
    Path(__file__).resolve().parents[1]
    / "src/main/resources/assets/terra_settlements/blueprints"
)
SOURCE = "original harbor rowhouse architecture"
TILE = "deepslate_tiles"
STONE = "polished_andesite"
SLATE = "deepslate_tile_stairs"
FOUNDATION = ("stone_bricks", "tuff_bricks", "polished_andesite")


@dataclass(frozen=True)
class Design:
    name: str
    roles: tuple[int, ...]
    depth: int
    floors: int
    facade: str
    main: str
    accent: str
    bed: str
    workshop: tuple[str, ...]


DESIGNS = (
    Design("limehouse", (13,), 12, 3, "ashlar", "calcite", "stone_bricks", "white",
           ("bookshelf", "crafting_table", "barrel", "furnace")),
    Design("salt_house", (13,), 11, 2, "framed", "white_concrete", "spruce_planks", "blue",
           ("cartography_table", "barrel", "bookshelf", "furnace")),
    Design("gable_house", (13, 29), 11, 2, "stepped", "calcite", "polished_diorite", "cyan",
           ("loom", "crafting_table", "bookshelf", "furnace")),
    Design("chandlery", (14, 27), 13, 3, "shop", "white_concrete", "spruce_planks", "green",
           ("barrel", "brewing_stand", "cartography_table", "cauldron")),
    Design("oven_inn", (17, 15), 13, 3, "framed", "calcite", "dark_oak_planks", "red",
           ("barrel", "smoker", "crafting_table", "furnace")),
    Design("smith_and_joiner", (16, 18), 12, 2, "ashlar", "white_concrete", "tuff_bricks", "gray",
           ("smithing_table", "crafting_table", "stonecutter", "blast_furnace")),
    Design("loom_and_kiln", (26, 19), 12, 2, "shop", "calcite", "dark_oak_planks", "yellow",
           ("loom", "decorated_pot", "cauldron", "furnace")),
    Design("fishmonger", (20,), 11, 2, "shop", "white_concrete", "spruce_planks", "light_blue",
           ("barrel", "barrel", "cauldron", "smoker")),
    Design("bonded_store", (21,), 13, 2, "stepped", "calcite", "tuff_bricks", "",
           ("barrel", "barrel", "crafting_table", "barrel")),
)


def envelope(h, spec, eave):
    h.floor(-3, 3, 0, h.d - 1, "spruce_planks", "stone_bricks")
    for x, z in sorted(h.mask):
        if abs(x) == 3 or z in (0, h.d - 1):
            h.at(x, 0, z, FOUNDATION[(x + 2 * z) % len(FOUNDATION)])
            h.at(x, 1, z, STONE)
            h.box(x, 2, z, x, eave - 1, z, spec.main)
    for y in range(4, 4 * spec.floors, 4):
        h.box(-2, y, 1, 2, y, h.d - 2, "spruce_planks")

    for z, facing, out in ((0, "north", -1), (h.d - 1, "south", 1)):
        for y in range(4, min(eave, 4 * spec.floors), 4):
            for x in range(-2, 3):
                if spec.facade == "framed":
                    h.log(x, y, z, "stripped_spruce_log", "x")
                else:
                    h.at(x, y, z, spec.accent)

        for x in (-2, 2):
            for y in (1, 2, 3):
                h.at(x, y, z, spec.main)
            for floor_y in range(0, min(eave - 3, 4 * spec.floors), 4):
                window_y = floor_y + 2
                if spec.facade == "shop" and floor_y == 0:
                    h.at(x, window_y, z, "glass")
                    h.at(x, window_y + 1, z, "glass")
                    h.slab(x, window_y - 1, z + out, "spruce_slab", "top")
                else:
                    h.pane(x, window_y, z)
                    h.pane(x, window_y + 1, z)
                    h.slab(x, window_y - 1, z + out, "stone_brick_slab", "top")
                    if spec.facade in ("shop", "framed"):
                        for y in (window_y, window_y + 1):
                            h.trap(x // 2, y, z + out, "spruce", facing)
                if z == 0 and spec.facade == "ashlar":
                    h.slab(x, window_y + 2, -1, "stone_brick_slab")
        if spec.facade == "framed":
            for y in range(2, eave):
                for x in (-3, 3):
                    h.log(x, y, z, "stripped_spruce_log")
        h.at(0, 3, z, spec.accent)

    h.door(0, 1, 0)
    h.at(0, 0, 0, STONE)
    h.stair(0, 0, -1, "stone_brick_stairs", "south")
    h.stair(0, 3, -1, "stone_brick_stairs", "south", "top")
    h.at(1, 3, -1, "stone_bricks")
    h.lamp(1, 2, -1, hanging=True)

    # Full-depth reveals beside the entrance give the shop fronts deep jambs.
    if spec.facade == "shop":
        for x in (-1, 1):
            h.log(x, 1, 0, "stripped_dark_oak_log")
            h.log(x, 2, 0, "stripped_dark_oak_log")


def roof(h, spec, eave):
    # Each course climbs two blocks per run. Full tiles back the stair lips.
    roof_depth = range(-1, h.d + 1)
    for x in range(-3, 4):
        rise = 3 - abs(x)
        top = eave + 2 * rise
        for z in roof_depth:
            bottom = top - (2 if rise else 0)
            h.box(x, bottom, z, x, top - 1, z, TILE)
            if x:
                h.stair(x, top, z, SLATE, "east" if x < 0 else "west")
            else:
                h.at(x, top, z, TILE)
                h.slab(x, top + 1, z, "deepslate_tile_slab")
        for z in (0, h.d - 1):
            h.box(x, eave, z, x, top - 3, z, spec.main)

    for z, out in ((0, -1), (h.d - 1, 1)):
        for y in (eave + 1, eave + 2):
            h.pane(0, y, z)
        h.slab(0, eave, z + out, "stone_brick_slab", "top")
        if spec.facade == "stepped":
            # The ashlar front and coping sit a block ahead of the slate rake.
            for x in range(-3, 4):
                rise = 3 - abs(x)
                for y in range(eave + 2 * rise - 1, eave + 2 * rise + 1):
                    h.at(x, y, z + out, spec.accent)
                h.slab(x, eave + 2 * rise + 1, z + out, "stone_brick_slab")
        elif spec.facade == "framed":
            for x in (-1, 1):
                h.log(x, eave, z, "stripped_spruce_log")
                h.trap(x, eave + 1, z + out, "spruce", "north" if out < 0 else "south")
            h.log(0, eave + 3, z, "stripped_spruce_log", "x")

    chimney_x = -2 if spec.facade in ("ashlar", "stepped") else 2
    chimney_style = "bricks" if spec.name in ("oven_inn", "loom_and_kiln") else "stone_bricks"
    chimney_z = h.d - 3
    if spec.name == "bonded_store":
        start = 5
    else:
        start = 2
    h.box(chimney_x, start, chimney_z, chimney_x, eave + 5, chimney_z, chimney_style)
    h.slab(chimney_x, eave + 6, chimney_z, "stone_brick_slab", "top")
    h.at(chimney_x, eave + 7, chimney_z, "brick_wall" if chimney_style == "bricks" else "stone_brick_wall",
         east="none", north="none", south="none", west="none", up=True, waterlogged=False)


def stair(h, x, y, start, direction):
    for i in range(4):
        z = start + i * direction
        h.box(x, y + 1, z, x, y + i, z, "spruce_planks")
        h.stair(x, y + i + 1, z, "spruce_stairs", "south" if direction > 0 else "north")
        h.box(x, y + i + 2, z, x, y + i + 3, z, None)
    return x, y + 5, start + 4 * direction


def furnishings(h, spec):
    chimney_x = -2 if spec.facade in ("ashlar", "stepped") else 2
    work_spots = ((-2, 2), (2, 2), (-2, 4), (chimney_x, h.d - 3))
    for (x, z), block in zip(work_spots, spec.workshop):
        props = {"facing": "east" if x < 0 else "west"} if block in (
            "furnace", "smoker", "blast_furnace", "stonecutter", "loom", "barrel"
        ) else {}
        h.at(x, 1, z, block, **props)
    h.lamp(0, 3, 3, hanging=True)
    h.at(-2, 1, h.d - 2, "barrel", facing="east")
    if spec.name == "oven_inn":
        for x in (-1, 1):
            h.stair(x, 1, 6, "spruce_stairs", "south")
        h.at(0, 1, 6, "spruce_fence")
        h.trap(0, 2, 6, "spruce", half="bottom", open=False)
    if spec.name in ("chandlery", "loom_and_kiln", "fishmonger"):
        h.slab(-2, 2, 3, "spruce_slab", "top")
        h.slab(2, 2, 3, "spruce_slab", "top")

    landings = [stair(h, 1, 0, 5, 1)]
    h.lamp(0, 5, 1)
    h.chest(-2, 5, 1, "east")
    if spec.bed:
        h.bed(1, 5, 2, spec.bed, "north")
        h.at(-2, 5, 3, "bookshelf")
    else:
        for x in (-2, 2):
            for z in (2, 4, 7):
                h.at(x, 5, z, "barrel", facing="east" if x < 0 else "west")
    if spec.floors == 3:
        landings.append(stair(h, -1, 4, 8, -1))
        h.bed(1, 9, 2, spec.bed, "north")
        h.chest(0, 9, 2, "south")
        h.lamp(0, 9, h.d - 3)
        h.at(1, 9, h.d - 3, "bookshelf")
    elif spec.bed:
        h.chest(-2, 5, h.d - 2, "east")
        h.slab(-1, 5, h.d - 3, "spruce_slab")

    return landings


def build(spec):
    h = House("harbour_" + spec.name, 7, spec.depth, ["ANY"], list(spec.roles))
    eave = 9 if spec.floors == 3 else 8
    envelope(h, spec, eave)
    roof(h, spec, eave)
    landings = furnishings(h, spec)
    palette, state_ids, blocks = [], {}, []
    for (x, y, z), (block, properties) in sorted(h.b.items()):
        key = block, tuple(sorted(properties.items()))
        if key not in state_ids:
            state_ids[key] = len(palette)
            state = {"Name": "minecraft:" + block}
            if properties:
                state["Properties"] = properties
            palette.append(state)
        blocks.extend((x, y, z, state_ids[key]))
    obj = {
        "id": h.id,
        "source": SOURCE,
        "roles": h.roles,
        "families": h.families,
        "contexts": ["harbour_row"],
        "w": h.w,
        "d": h.d,
        "height": max(y for _, y, _ in h.b),
        "spawn": h.spawn,
        "floor_mask": [list(point) for point in sorted(h.mask)],
        "palette": palette,
        "blocks": blocks,
    }
    validate(obj, spec, landings)
    return obj


def validate(obj, spec, landings):
    """Check the serialized footprint, party walls and routes to occupied rooms."""
    raw = iter(obj["blocks"])
    blocks = {}
    for x, y, z, i in zip(raw, raw, raw, raw):
        assert (x, y, z) not in blocks
        assert -3 <= x <= 3 and -2 <= y <= 19 and -1 <= z <= spec.depth
        blocks[x, y, z] = obj["palette"][i]["Name"].removeprefix("minecraft:")

    def at(x, y, z):
        return blocks.get((x, y, z), "air")

    expected = {(x, z) for x in range(-3, 4) for z in range(spec.depth)}
    assert set(map(tuple, obj["floor_mask"])) == expected
    assert {(x, z) for x, y, z in blocks if y == 0 and z >= 0} == expected
    assert all(at(x, 0, z) != "air" and at(x, -1, z) != "air" for x, z in expected)
    for x in (-3, 3):
        for z in range(spec.depth):
            for y in range(1, 9 if spec.floors == 3 else 8):
                assert at(x, y, z) not in ("air", "glass", "glass_pane")
    for z in (0, spec.depth - 1):
        assert any(block.startswith("glass") for (x, y, v), block in blocks.items() if v == z)
    assert [at(0, y, 0) for y in (1, 2)] == ["spruce_door"] * 2
    assert all(at(0, y, z) == "air" for y in (1, 2) for z in (-1, 1, 2))
    assert obj["height"] == max(y for _, y, _ in blocks)

    def stands(x, y, z):
        if not (-2 <= x <= 2 and 0 <= z < spec.depth and 1 <= y <= 10):
            return False
        return (
            at(x, y, z) in ("air", "spruce_door")
            and at(x, y + 1, z) in ("air", "spruce_door", "lantern")
            and at(x, y - 1, z).endswith(("_planks", "_stairs", "_andesite"))
        )

    reachable = {(0, 1, 0)}
    assert stands(0, 1, 0)
    pending = list(reachable)
    while pending:
        x, y, z = pending.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (-1, 0, 1):
                next_cell = (x + dx, y + dy, z + dz)
                if next_cell not in reachable and stands(*next_cell):
                    reachable.add(next_cell)
                    pending.append(next_cell)
    assert tuple(obj["spawn"]) in reachable
    assert all(landing in reachable for landing in landings)
    positions = [pos for pos, block in blocks.items() if block.endswith("_bed")]
    assert len(positions) == (2 * (spec.floors - 1) if spec.bed else 0)
    for x, y, z in positions:
        assert any((x + dx, y, z + dz) in reachable for dx, dz in ((-1, 0), (1, 0), (0, 1)))
    for job in spec.workshop:
        assert any(
            block == job and y == 1
            and any((x + dx, y, z + dz) in reachable
                    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            for (x, y, z), block in blocks.items()
        ), job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify assets without rewriting")
    args = parser.parse_args()
    index_path = ASSETS / "index.json"
    filenames = json.loads(index_path.read_text())
    for spec in DESIGNS:
        try:
            obj = build(spec)
        except AssertionError as error:
            raise AssertionError(f"Invalid harbour_{spec.name}: {error}") from error
        filename = obj["id"] + ".json"
        path = ASSETS / filename
        if args.check:
            assert json.loads(path.read_text()) == obj, filename
            assert filenames.count(filename) == 1, filename
        else:
            path.write_text(json.dumps(obj, separators=(",", ":")) + "\n")
            if filename not in filenames:
                filenames.append(filename)
        print(f"{obj['id']}  {obj['w']}×{obj['d']}  {spec.floors} floors  roles {spec.roles}")
    if not args.check:
        index_path.write_text(json.dumps(filenames, indent=2) + "\n")


if __name__ == "__main__":
    main()
