"""Reproduce the 0.9 city catalogue. Pass --write to regenerate its resources."""
from pathlib import Path
import json
import subprocess
import sys

import amsterdam
import civic
import fortifications
import places
from homes import ASSETS, STEP


def check_stairways(h):
    # Walk from the ground entrance to the two wall-walk exits. A gate
    # connects its twin staircases by a bridge with two more doors.
    doors={pos for pos,(b,state) in h.b.items() if b.endswith("_door") and state["half"]=="lower"}
    start=next(p for p in doors if p[1]==1)

    def air(x,y,z):
        b=h.state(x,y,z)
        return b=="air" or b.endswith("_door")

    def stair(x,y,z,dx,dz):
        b,state=h.b.get((x,y,z),("air",{}))
        return b.endswith("_stairs") and state["half"]=="bottom" and STEP[state["facing"]]==(dx,dz)

    def clear(x,y,z):
        return air(x,y,z) and air(x,y+1,z)

    seen=set()
    todo=[start]
    while todo:
        x,y,z=todo.pop()
        if (x,y,z) in seen or not clear(x,y,z):
            continue
        below=h.state(x,y-1,z)
        if below not in ("stone_bricks","spruce_planks","spruce_stairs","polished_andesite"):
            continue
        seen.add((x,y,z))
        for dx,dz in STEP.values():
            a,b=x+dx,z+dz
            todo.append((a,y,b))
            if stair(a,y,b,dx,dz) and air(x,y+2,z):
                todo.append((a,y+1,b))
            if stair(x,y-1,z,-dx,-dz) and air(a,y+1,b):
                todo.append((a,y-1,b))
    assert doors<=seen, (h.id,doors-seen)


def check_fixture(h):
    assert h.spawn is None and h.mask
    for (x,y,z),(b,s) in h.b.items():
        if b=="lantern" or b.startswith("potted_"):
            support=h.state(x,y+(1 if s.get("hanging")=="true" else -1),z)
            assert support!="air", (h.id,b,x,y,z)
        if b.endswith("_door") and s["half"]=="lower":
            assert h.state(x,y-1,z)!="air" and h.state(x,y+1,z)==b
    if h.id.endswith(("gate","bastion")):
        check_stairways(h)
    if h.id.endswith("gate"):
        for x in range(-3,4):
            for z in range(9):
                assert (x,z) not in h.mask
                assert all(h.state(x,y,z)=="air" for y in range(6))
    if h.id.endswith("wall"):
        assert all(h.state(x,y,1)=="air" for x in range(-5,6) for y in (7,8))


def main(write):
    index=ASSETS/"index.json"
    files=json.loads(index.read_text())
    expected={}
    for group in (amsterdam,civic,places,fortifications):
        if write:
            subprocess.run([sys.executable,str(Path(group.__file__))],check=True)
        for design in group.DESIGNS:
            h=design()
            if group==amsterdam:
                errors,_=amsterdam.check(h)
                assert not errors, (h.id,errors)
            elif group==fortifications:
                check_fixture(h)
            else:
                group.validate(h)
            assert h.id not in expected
            data=h.data()
            assert all(-3<=y<=36 and abs(x)<=h.w//2+2 and -3<=z<=h.d+1 for x,y,z in h.b)
            expected[h.id+".json"]=data
    keep=[name for name in files if not name.startswith("v07_09_")]
    if write:
        files=keep+sorted(expected)
        index.write_text(json.dumps(files,indent=2)+"\n")
    assert len(set(files))==len(files)
    assert len(expected)==20 and set(files)-set(keep)==set(expected)
    for name,obj in expected.items():
        assert json.loads((ASSETS/name).read_text())==obj, name
    print(len(expected),"city resources verified in",len(files),"catalogue entries")


if __name__=="__main__":
    main("--write" in sys.argv)
