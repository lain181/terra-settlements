"""Clipped northern corner. The planner rotates this joint onto other axes."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"architecture_v08"))
from homes import Home, ASSETS, STONE, SLATE, BEAM, N, E, S, W


def corner():
    h=Home("diagonal",29,27,["ANY"],[37])
    h.id="v07_10_diagonal"
    h.spawn=None
    # Ports are (13,0) facing east and (-13,26) facing south.
    for x in range(-14,14):
        for z in range(-1,27):
            k=x+z-13
            if abs(k)>2 or (abs(x)<=5 and 8<=z<=18):
                continue
            h.floor(x,x,z,z,STONE)
            h.box(x,1,z,x,2,z,"cobblestone")
            h.box(x,3,z,x,6,z,STONE)
            if k<=-1:
                h.at(x,7,z,"polished_andesite")
                if x%3!=1:
                    h.at(x,8,z,STONE)
                    h.slab(x,9,z,"stone_brick_slab")
                if k==-2 and x%4==0:
                    h.box(x,0,z,x,5,z,"polished_andesite")
            elif k==2:
                h.at(x,7,z,STONE)
                if x%5==1:h.lamp(x,8,z)
    # Both wall-walks turn onto the fighting platform around the watchroom.
    h.floor(-5,5,8,18,STONE)
    h.box(-5,1,8,5,6,18,STONE)
    h.walls(-5,5,8,18,7,7,"polished_andesite")
    for x,z in ((5,8),(5,9),(4,8),(-5,18),(-4,18),(-5,17)):
        h.at(x,7,z,None)
    for x in (-5,5):
        h.lamp(x,8,13)
    for x in (-4,4):
        for z in (9,17):
            h.box(x,0,z,x,14,z,"polished_andesite")
    h.walls(-4,4,9,17,7,14,STONE)
    h.floor(-4,4,9,17,y=11)
    h.floor(-4,4,9,17,y=15)
    for y in (7,12):
        for x in (-2,0,2):
            for j in (y+1,y+2):
                h.pane(x,j,9)
                h.pane(x,j,17)
                h.pane(-4,j,13+x,"side")
                h.pane(4,j,13+x,"side")
    h.door(0,7,17,"dark_oak",S)
    h.door(4,7,13,"dark_oak",E)
    for y in (10,14):
        h.box(-4,y,9,4,y,9,BEAM,axis="x")
        h.box(-4,y,17,4,y,17,BEAM,axis="x")
        for x in (-4,4):h.box(x,y,10,x,y,16,BEAM,axis="z")
    h.stairrun(-3,11,6,5)
    h.chest(2,7,16)
    h.lamp(1,7,10)
    h.lamp(1,12,10)
    h.at(2,12,14,"cartography_table")
    for i in range(6):
        a=5-i
        y=15+i*2
        h.walls(-a,a,13-a,13+a,y,y,"deepslate_tiles")
        if a:
            h.walls(-a+1,a-1,14-a,12+a,y,y+1,"deepslate_tiles")
        for x in range(-a,a+1):
            h.stair(x,y,13-a,"deepslate_tile_stairs",S)
            h.stair(x,y,13+a,"deepslate_tile_stairs",N)
        for z in range(14-a,13+a):
            h.stair(-a,y,z,"deepslate_tile_stairs",E)
            h.stair(a,y,z,"deepslate_tile_stairs",W)
    h.post(0,13,25,30,BEAM)
    h.box(1,28,13,3,29,13,"red_wool")
    h.at(2,29,13,"yellow_wool")
    h.at(4,28,13,"red_wool")
    h.at(0,31,13,"cut_copper")
    return h


if __name__=="__main__":
    h=corner()
    obj=h.data()
    obj["source"]="original corner curtain and watchroom, Terra Settlements 0.11"
    (ASSETS/(h.id+".json")).write_text(json.dumps(obj,separators=(",",":"))+"\n")
