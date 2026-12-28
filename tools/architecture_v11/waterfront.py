"""Pile-supported quays with work sheds, landing steps and moored boats."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "architecture_v08"))
from homes import ASSETS, Home, BEAM, N, E, S, W, STEP, WOOD


class Pier(Home):
    def __init__(self,name,w,d):
        super().__init__(name,w,d,["ANY"],[8],["village","town","city"])
        self.id="v07_10_port_"+name
        self.spawn=None

    def data(self):
        obj=super().data()
        obj["source"]="original timber quays and moored craft, Terra Settlements 0.11"
        return obj

    def deck(self,left,right,start,end):
        for z in range(start,end+1):
            for x in range(left,right+1):
                self.at(x,0,z,WOOD if z%5 else "oak_planks")

    def pile(self,x,z,top=1):
        # The placement engine extends only these columns to the seabed.
        # All other deck blocks span open water.
        self.mask.add((x,z))
        self.post(x,z,0,top,"spruce_log")

    def cask(self,x,z,h=1):
        self.at(x,h,z,"barrel",open=False,facing="up")

    def hoist(self,x,z):
        self.pile(x,z,9)
        for side in (-1,1):
            self.stair(x+side,1,z,"dark_oak_stairs",E if side<0 else W)
        self.box(x-1,8,z,x+5,8,z,BEAM,axis="x")
        self.slab(x,10,z,"dark_oak_slab")
        for i in range(1,4):
            self.stair(x+i,4+i,z,"spruce_stairs",W,"top")
            self.log(x+i,5+i,z,BEAM,"x")
        self.box(x+5,5,z,x+5,7,z,"iron_chain",axis="y",waterlogged=False)
        self.cask(x+5,z,4)
        self.trap(x+5,4,z-1,"spruce",N)
        self.lamp(x-1,7,z,True)
        self.box(x-1,7,z+1,x,7,z+1,"dark_oak_planks")
        self.at(x,6,z-1,"grindstone",face="wall",facing=N)

    def sails(self,x,z,large):
        # Low clinker hull sits just proud of the water, with a raised stern.
        length=12 if large else 8
        self.box(x,0,z,x,0,z+length,"dark_oak_planks")
        for side in (-1,1):
            for i in range(1,length):
                self.stair(x+side,0,z+i,"dark_oak_stairs",W if side<0 else E)
            self.trap(x+side,1,z+length-1,"spruce",W if side<0 else E)
        for i in (0,length):
            self.log(x,0,z+i,BEAM)
            self.fence(x,1,z+i,"dark_oak")
        self.lamp(x,2,z+length)
        for i in (2,length-2):
            self.slab(x,0,z+i,"spruce_slab")
        mid=z+length//2
        mast=13 if large else 9
        self.post(x,mid,0,mast,BEAM)
        self.box(x,mast,mid+1,x,mast,mid+2,"red_wool")
        for i in range(-length//2+2,length//2):
            self.log(x,mast-2,mid+i,BEAM,"z")
            for y in range(3+abs(i)//2,mast-2):
                if i==0:continue
                dx=1 if y<mast-4 and y>4 else 0
                self.at(x+dx,y,mid+i,"red_wool" if large and i%3==0 else "white_wool")
                if dx and y in (5,mast-5):
                    self.at(x,y,mid+i,"white_wool")
        if large:
            self.cask(x,z+3,0)
            self.cask(x,z+length-3,0)
            self.lamp(x,2,z)

    def shelter(self,left,right,start,end):
        for x in (left,right):
            for z in (start,end):
                self.pile(x,z,4)
            self.box(x,4,start,x,4,end,BEAM,axis="z")
        self.box(left,1,start+1,left,2,end-1,"spruce_planks")
        self.box(left,1,end,right-1,2,end,WOOD)
        self.eaves(left,right,start,end,5,"z","brick",WOOD,"dark_oak")
        self.box(left,4,start,right,4,start,BEAM,axis="x")
        self.lamp((left+right)//2,3,start,True)
        self.cask(left+1,start+1)
        self.cask(left+1,start+2)
        self.cask(left+1,start+1,2)
        self.at(left+1,1,end-1,"crafting_table")
        self.chest(right-1,1,end-1,N)
        for z in range(start+1,end):
            self.slab(right,1,z,"spruce_slab","top")
        for y in (3,4):
            for z in range(start+1,end):
                self.at(left,y,z,"iron_bars",north=True,south=True,west=False,east=False,waterlogged=False)

    def edge(self,side,start,end):
        for z in range(start,end+1):
            if (z-start)%4==0:
                self.pile(side,z)
                if (z-start)%8==0:self.lamp(side,2,z)
            else:
                self.fence(side,1,z,"dark_oak",N,S)

    def entry(self):
        self.deck(-1,1,0,3)
        for side in (-1,1):
            self.pile(side,0)
            self.lamp(side,2,0)
            self.pile(side,3)
            for z in (1,2):self.fence(side,1,z,"spruce",N,S)


def fishing_jetty():
    h=Pier("fishing_jetty",13,18)
    h.entry()
    h.deck(-2,1,3,17)
    h.deck(-6,-3,5,12)
    h.shelter(-5,-1,6,11)
    h.edge(1,4,8)
    h.edge(-2,13,17)
    h.pile(1,12)
    h.pile(1,17)
    h.cask(-1,16)
    h.cask(-1,15)
    h.chest(-1,1,13)
    h.sails(4,6,False)
    h.slab(2,0,10,"oak_slab","top")
    h.box(-5,1,12,-4,1,12,"hay_block",axis="x")
    return h


def trade_quay():
    h=Pier("trade_quay",19,24)
    h.entry()
    h.deck(-2,2,3,23)
    h.deck(-9,-3,5,15)
    h.deck(-7,-3,16,21)
    h.deck(3,8,19,23)
    h.edge(2,4,8)
    h.edge(-9,6,14)
    h.shelter(-7,-3,7,13)
    for x,z in ((-8,5),(-2,4),(-2,12),(-7,16),(-7,21),(-2,20),(2,19),(8,19),(8,23),(-2,23)):
        h.pile(x,z)
        if z in (5,21,23):h.lamp(x,2,z)
    h.hoist(2,18)
    h.sails(6,5,True)
    h.slab(3,0,10,"oak_slab","top")
    h.slab(4,0,10,"oak_slab","top")
    for x,z in ((-6,16),(-5,16),(-6,17),(-3,6),(-4,6),(4,21),(5,21),(5,22)):
        h.cask(x,z)
    h.cask(-6,16,2)
    h.cask(5,21,2)
    h.box(-4,1,18,-3,1,19,"hay_block",axis="x")
    h.at(-4,2,18,"hay_block",axis="y")
    h.chest(7,1,21,E)
    for x in range(3,8):h.fence(x,1,23,"spruce",W,E)
    return h


def landing():
    h=Pier("landing",5,12)
    h.entry()
    h.deck(-2,2,4,11)
    h.edge(-2,4,11)
    h.pile(2,4,5)
    h.pile(2,8,5)
    h.box(2,5,4,2,5,8,BEAM,axis="z")
    for z in range(4,9):
        h.at(1,5,z,"blue_wool" if z%2 else "white_wool")
        h.slab(0,5,z,"spruce_slab")
    h.lamp(1,4,4,True)
    h.cask(2,6)
    h.cask(2,7)
    h.pile(2,11)
    h.lamp(2,2,11)
    h.chest(-1,1,10)
    return h


DESIGNS=(landing,fishing_jetty,trade_quay)


def validate(h):
    for z in range(h.d):
        assert h.state(0,0,z)!="air"
        assert all(h.state(0,y,z)=="air" for y in (1,2))
    assert len(h.mask)<h.d*2
    for (x,y,z),(b,p) in h.b.items():
        assert abs(x)<=h.w//2 and 0<=z<h.d and y>=0
        if b=="lantern":
            assert h.state(x,y+(1 if p["hanging"]=="true" else -1),z)!="air"
    # Every visible part must be attached to a pier or the floating hull.
    todo=[q for q in h.b if q[1]==0]
    left=set(h.b)
    while todo:
        x,y,z=todo.pop()
        if (x,y,z) not in left:continue
        left.remove((x,y,z))
        todo.extend((x+dx,y,z+dz) for dx,dz in STEP.values())
        todo.extend(((x,y-1,z),(x,y+1,z)))
    assert not left, sorted(left)[:8]


if __name__=="__main__":
    for factory in DESIGNS:
        h=factory()
        validate(h)
        (ASSETS/(h.id+".json")).write_text(json.dumps(h.data(),separators=(",",":"))+"\n")
