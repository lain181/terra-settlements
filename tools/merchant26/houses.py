#!/usr/bin/env python3
"""Four original working houses for the 0.26 merchant lane. No downloaded geometry.
Local north is the street. The two outside X planes are shared *boundaries*, never shared cells.
Run --check in CI to compare every shipped block with this builder's output.
"""
from pathlib import Path
import argparse, json

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'src/main/resources/assets/terra_settlements/blueprints'
PROVENANCE = 'Original Terra Settlements merchant-quarter construction. See docs/merchant-quarter-houses.md.'
CULTURES = ['COAST', 'VALLEY', 'ATLANTIC', 'BIRCH']

def state(name, **props):
    if not name: return None
    return (name, tuple(sorted((k, str(v).lower()) for k,v in props.items())))

def stairs(mat, facing, half='bottom'):
    return state(mat+'_stairs', facing=facing, half=half, shape='straight', waterlogged=False)

def slab(mat, half='bottom'):
    return state(mat+'_slab', type=half, waterlogged=False)

def beam(wood, axis):
    return state('stripped_'+wood+'_log', axis=axis)

def pane(mat='glass_pane'):
    return state(mat, west=True, east=True, south=False, north=False, waterlogged=False)

def rail(wood, *sides):
    return state(wood+'_fence', **{s:s in sides for s in ('north','south','east','west')}, waterlogged=False)

def trap(wood, toward='north', upright=True, half='bottom'):
    return state(wood+'_trapdoor', facing=toward, open=upright, half=half, powered=False, waterlogged=False)

def roof(wood_or_stone, axis, low, high, at, ridge, a, b):
    """Emit the roof shell only; there are no inaccessible filled pyramids."""
    orient = ('east','west') if axis=='z' else ('south','north')
    peak = min(ridge-low,high-ridge)
    for k in range(low,high+1):
        up = peak-abs(k-ridge)
        for t in range(a,b+1):
            x,z = (k,t) if axis=='z' else (t,k)
            if k==ridge: yield x,at+up,z,slab(wood_or_stone)
            else: yield x,at+up,z,stairs(wood_or_stone,orient[k>ridge])

class Plot:
    def __init__(self,id,w,d,roles,spawn):
        self.id,self.w,self.d,self.roles,self.spawn=id,w,d,roles,spawn
        self.v={}
    def p(self,x,y,z,s):
        assert -(self.w//2)<=x<=self.w//2 and -1<=z<self.d and y>=0, (self.id,x,y,z)
        if isinstance(s,str): s=state(s)
        if s:self.v[x,y,z]=s
        else:self.v.pop((x,y,z),None)
    def box(self,x1,x2,y1,y2,z1,z2,s):
        for x in range(x1,x2+1):
            for y in range(y1,y2+1):
                for z in range(z1,z2+1):self.p(x,y,z,s)
    def course(self,x1,x2,z,y,s):
        self.box(x1,x2,y,y,z,z,s)
    def floor(self,x1,x2,z1,z2,y,s):
        self.box(x1,x2,y,y,z1,z2,s)
    def wall(self,x1,x2,z1,z2,y1,y2,s):
        for x in range(x1,x2+1):
            for z in range(z1,z2+1):
                if x in (x1,x2) or z in (z1,z2):
                    self.box(x,x,y1,y2,z,z,s)
    def door(self,x,y,z,wood='dark_oak',direction='north',hinge='left'):
        for i,k in enumerate(('lower','upper')):
            self.p(x,y+i,z,state(wood+'_door',facing=direction,hinge=hinge,half=k,open=False,powered=False))
    def light(self,x,y,z):
        self.p(x,y,z,state('lantern',hanging=True,waterlogged=False))
    def bed(self,x,z,y,color='white',south=True):
        f='south' if south else 'north'
        for i,k in enumerate(('foot','head')):
            self.p(x,y,z+(i if south else -i),state(color+'_bed',part=k,facing=f,occupied=False))
    def drawer(self,x,y,z,direction='north'):
        self.p(x,y,z,state('barrel',facing=direction,open=False))
    def bench(self,x,y,z,wood='spruce',direction='south'):
        self.p(x,y,z,stairs(wood,direction))
    def stair_flight(self,x,z,rise,wood,*,y=0,north=False):
        for i in range(rise):
            zz=z+(-i if north else i)
            # Clear enough air below the ceiling ONLY where the head needs it.
            self.box(x,x,y+i+2,y+i+4,zz,zz,None)
            self.p(x,y+i+1,zz,stairs(wood,'north' if north else 'south'))
    def roof(self,mat,axis,low,high,at,ridge,a,b):
        for x,y,z,s in roof(mat,axis,low,high,at,ridge,a,b):self.p(x,y,z,s)
    def pitched_end(self,axis,low,high,y,ridge,coord,mat):
        peak=min(ridge-low,high-ridge)
        for k in range(low,high+1):
            top=y+peak-abs(k-ridge)-1
            if axis=='z':self.box(k,k,y,top,coord,coord,mat)
            else:self.box(coord,coord,y,top,k,k,mat)
    def shaft(self,x,z,y0,top,material='bricks'):
        self.box(x,x,y0,top-1,z,z,material)
        self.p(x,top,z,state('brick_wall',up=True,east='none',west='none',north='none',south='none',waterlogged=False))
    def wicket(self,x,z,wood):
        self.p(x,1,z,state(wood+'_fence_gate',facing='south',in_wall=False,open=False,powered=False))
    def front_reveal(self,xa,xb,bot,top,z=0,mat='glass_pane',inward=1):
        # Actual reveal with unfilled outer aperture. The pane lies one block behind the face.
        self.box(xa,xb,bot,top,z,z,None)
        self.box(xa,xb,bot,top,z+inward,z+inward,pane(mat))
    def data(self):
        palette=[];index={};blocks=[]
        for (x,y,z),s in sorted(self.v.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):
            if s not in index:
                n,p=s;index[s]=len(palette)
                palette.append({'Name':'minecraft:'+n,**({'Properties':dict(p)} if p else {})})
            blocks.extend([x,y,z,index[s]])
        assert all(abs(x)<=self.w//2 and y>=0 and -1<=z<self.d for x,y,z in self.v)
        assert not any(z<0 and y<3 for x,y,z in self.v)
        assert (0,0,0) in self.v and self.spawn[1]==1 and tuple(self.spawn) not in self.v
        return dict(id=self.id,source=PROVENANCE,roles=self.roles,families=CULTURES,contexts=['town','city'],w=self.w,d=self.d,height=max(y for x,y,z in self.v)+1,spawn=self.spawn,
                    floor_mask=[list(p) for p in sorted((x,z) for x,y,z in self.v if y==0)],palette=palette,blocks=blocks)

def cloth():
    """A red stepped-gable cloth hall. Top hoist, habitable front rooms, open dye yard, pitched wash wing."""
    h=Plot('v26_cloth_factors_house',7,15,[26,13],[0,1,2])
    h.floor(-3,3,0,8,0,'mud_bricks');h.floor(-2,2,1,7,0,'spruce_planks')
    h.wall(-3,3,0,8,1,9,'bricks')
    for s in (-3,3):
        h.box(s,s,1,2,1,7,'polished_granite') # Dressed masonry, not a worldgen ore target.
        for z in (1,5,8):h.box(s,s,3,8,z,z,'bricks')
    h.floor(-2,2,1,7,5,'spruce_planks')
    for z in (1,5,7):h.course(-2,2,z,5,beam('dark_oak','x'))
    # Linen shop: divided awning supported by the structural floor, not by thin air.
    for x in (-2,2):
        h.front_reveal(x,x,2,3)
        h.p(x,1,0,slab('polished_andesite','top'))
        h.p(x,4,0,beam('dark_oak','x'))
    h.door(0,1,0,'spruce');h.p(0,3,0,pane('white_stained_glass_pane'))
    h.course(-3,3,0,5,'polished_granite')
    for x in (-3,-1,1,3): h.p(x,4,-1,stairs('dark_oak','south','top'))
    for x in range(-3,4):
        h.p(x,5,-1,slab('dark_oak','bottom'))
        if x and abs(x)<3:h.p(x,4,-1,trap('spruce','north',False,'top'))
    # Upper counting room has a rhythm of three tall recessed lights, not a grille on every block.
    for x in (-2,0,2):
        h.front_reveal(x,x,6,8);h.p(x,9,0,'smooth_sandstone');h.p(x,6,-1,trap('spruce','north',False))
    h.roof('deepslate_tile','z',-3,3,10,0,1,8)
    for z in (0,8):h.pitched_end('z',-3,3,10,0,z,'bricks')
    for x,a in zip(range(-3,4),(10,11,13,14,13,11,10)):
        h.box(x,x,10,a-1,0,0,'bricks');h.p(x,a,0,slab('smooth_sandstone'))
    for x in (-1,1):h.p(x,10,0,pane('gray_stained_glass_pane'))
    h.p(1,3,-1,state('cyan_wall_banner',facing='north'))
    h.p(0,11,0,trap('spruce'));h.p(0,12,0,beam('dark_oak','z'));h.p(0,12,-1,beam('dark_oak','z'));h.p(0,11,-1,state('iron_chain',axis='y',waterlogged=False))
    # Upper sleeping room has a back light, street desk and oil lamp; at ground the back door leads to work.
    h.door(0,1,8,'oak','south');h.front_reveal(-2,-2,2,3,z=8,inward=-1)
    for x in (-1,1):h.p(x,7,8,pane());h.p(x,8,8,pane())
    h.p(-2,1,2,'stripped_spruce_wood');h.p(-2,2,2,'cyan_carpet')
    h.p(-2,1,3,state('loom',facing='east'));h.p(-2,1,4,'cyan_wool');h.drawer(-2,1,5,'east')
    h.p(-2,2,5,trap('spruce','east',False));h.p(-2,1,7,'white_wool')
    h.stair_flight(1,2,5,'spruce');h.bed(-2,5,6,'cyan')
    h.p(-2,6,2,state('lectern',facing='east',has_book=False));h.light(0,4,5)
    h.p(-2,6,7,'bookshelf');h.light(-1,8,5);h.p(-1,9,5,beam('dark_oak','x'))
    # Roofed transverse washhouse is separated from the house by daylight, not just another room.
    h.floor(-3,3,9,14,0,'mud_bricks');h.floor(-1,1,9,12,0,'polished_andesite')
    for x in (-3,3): h.box(x,x,1,2,9,11,'bricks')
    h.wall(-3,3,12,14,1,3,'mud_bricks')
    for x in (-1,0,1):h.box(x,x,1,2,12,12,None)
    for x in (-3,3):h.pitched_end('x',12,14,4,13,x,'spruce_planks')
    h.roof('brick','x',12,14,4,13,-3,3)
    # The enamel dye bath and drying line receive light from a rear delivery shutter.
    for x in (-2,-1):h.p(x,2,14,pane());h.p(x,3,14,beam('spruce','x'))
    for x,col in ((-1,'cyan'),(1,'white')):
        h.p(x,3,12,beam('dark_oak','x'));h.p(x,3,11,state(col+'_wall_banner',facing='north'))
    h.p(-2,1,13,state('water_cauldron',level=2));h.drawer(2,1,13);h.p(-3,3,10,slab('brick'));h.p(3,3,10,slab('brick'))
    h.p(-2,9,7,'bricks');h.shaft(-2,7,8,13)
    return h

def baker():
    """A low cross-eaved bakery and a two-block-wide common cart passage.
    Carpenter's room above the passage turns to a real oven court."""
    h=Plot('v26_bakers_passage',9,14,[17,13],[0,1,2])
    h.floor(-4,4,0,13,0,'mud_bricks');h.floor(-3,0,1,6,0,'polished_andesite')
    h.floor(2,3,0,11,0,'stone_bricks')
    h.wall(-4,1,0,7,1,6,'mud_bricks');h.floor(-4,4,0,7,4,'spruce_planks')
    h.box(4,4,1,7,0,7,'bricks')
    # The pass is genuinely two clear blocks at grade, never filled to manufacture frontage.
    for z in (0,4,7):
        h.course(1,4,z,4,beam('oak','x'))
        h.p(2,4,z,stairs('stone_brick','west','top'))
        h.p(3,4,z,stairs('stone_brick','east','top'))
    h.wall(-4,4,0,7,5,7,'white_terracotta')
    for x in (-4,-1,1,4):h.box(x,x,5,7,0,0,beam('spruce','y'))
    h.course(-4,4,0,7,beam('spruce','x'))
    for x in (-3,-2,0,2,3):h.p(x,6,0,pane())
    for x in (-4,-1,1):h.box(x,x,1,3,0,0,'polished_andesite')
    h.front_reveal(-3,-2,2,3);h.course(-3,-2,0,1,slab('andesite','top'));h.door(0,1,0,'oak')
    h.p(0,3,0,beam('spruce','x'))
    # Provision shutter folded into a horizontal counter, it remains behind the property line.
    h.p(-2,1,1,trap('spruce','south',False,'top'))
    for z in (1,4,6):h.box(-4,-4,5,7,z,z,beam('spruce','y'))
    h.roof('brick','x',-1,7,8,3,-4,4)
    h.course(-4,4,0,8,'spruce_planks')
    for s in (-4,4):h.pitched_end('x',-1,7,8,3,s,'white_terracotta')
    for x in (-2,2):h.p(x,6,7,pane());h.p(x,5,7,pane())
    h.door(0,1,7,'oak','south')
    h.p(2,3,0,stairs('stone_brick','west','top'));h.p(3,3,0,stairs('stone_brick','east','top'))
    h.p(-2,3,-1,trap('spruce','north',False,'top'));h.p(-3,3,-1,trap('spruce','north',False,'top'))

    h.box(1,1,1,3,5,5,None) # back-room connection to cart passage
    h.stair_flight(-2,3,4,'spruce')
    h.door(1,5,4,'oak','east');h.bed(3,2,5,'yellow');h.p(3,5,4,'bookshelf')
    h.p(-1,5,2,state('decorated_pot'));h.bench(-2,5,2,'spruce','east')
    # Bread is sold at a shutter rather than through an opaque second shop window.
    for x in (-4,-1,1):h.p(x,1,0,'tuff_bricks');h.p(x,2,0,'bricks');h.p(x,3,0,'bricks')
    h.p(-3,1,0,'bricks');h.p(-3,2,0,None);h.p(-3,3,0,stairs('brick','south','top'))
    h.p(-3,1,1,'bricks');h.p(-3,2,1,state('smoker',facing='north',lit=True))
    h.box(-3,-3,3,5,1,1,'bricks')
    h.shaft(-3,1,6,12)
    h.p(-2,1,0,'barrel');h.p(-2,2,0,state('cake',bites=1));h.p(-2,2,1,None)
    h.drawer(-2,1,6,'east')
    h.light(0,3,4)
    # Back bake oven: mouth, brick vault and connected flue. Actual oven is accessible from yard.
    h.wall(-4,0,9,13,1,3,'bricks')
    h.box(-3,-2,1,2,9,9,None);h.p(-3,1,11,state('furnace',facing='north',lit=False));h.p(-2,1,11,state('smoker',facing='north',lit=False))
    h.p(-3,2,11,stairs('brick','south','top'));h.p(-2,2,11,stairs('brick','south','top'))
    h.roof('deepslate_tile','z',-4,0,4,-2,9,13)
    for z in (9,13):h.pitched_end('z',-4,0,4,-2,z,'bricks')
    h.shaft(-2,12,1,8);h.p(-2,5,9,slab('brick'))
    h.drawer(0,1,12,'east');h.p(0,2,10,pane())
    h.box(4,4,1,1,8,13,'bricks');h.course(1,4,13,1,'bricks')
    h.p(3,1,10,'composter');h.p(2,1,12,'hay_block');h.p(1,1,9,'flower_pot')
    return h

def chart():
    """Pale narrow bell/neck gable over a glazed map counter. In the rear: south-lit chart gallery."""
    h=Plot('v26_chartmakers_gable',7,13,[14,13],[0,1,2])
    h.floor(-3,3,0,9,0,'polished_andesite');h.floor(-2,2,1,8,0,'birch_planks')
    h.wall(-3,3,0,9,1,9,'white_terracotta')
    # Tide mark in the limestone, a brick party wall behind; render is left only on exposed principal faces.
    for s in (-3,3):
        h.box(s,s,1,8,1,8,'bricks');h.box(s,s,1,2,1,8,'tuff_bricks')
        for z in (1,5,8):h.p(s,5,z,'chiseled_tuff_bricks')
    h.floor(-2,2,1,8,5,'birch_planks')
    h.course(-3,3,0,1,'tuff_bricks')
    for x in (-3,1,3):h.box(x,x,2,4,0,0,beam('dark_oak','y'))
    h.front_reveal(-2,-1,2,3);h.front_reveal(2,2,2,3)
    h.door(0,1,0,'birch');h.p(0,3,0,pane())
    h.course(-3,3,0,4,beam('dark_oak','x'))
    # A two-bay upper oriel, distinct from the stepped neighbour and the quiet lime eaves.
    for x in (-2,-1,0):
        h.p(x,5,-1,stairs('polished_andesite','south','top'))
        for y in (6,7):h.p(x,y,-1,pane('light_gray_stained_glass_pane'));h.p(x,y,0,None)
        h.p(x,8,-1,slab('waxed_oxidized_cut_copper','bottom'))
    for x in (-3,1):
        h.box(x,x,6,7,-1,-1,beam('dark_oak','y'));h.p(x,8,-1,slab('waxed_oxidized_cut_copper'))
    h.front_reveal(2,2,6,7)
    h.roof('dark_prismarine','z',-3,3,9,0,1,9)
    for z in (0,9):h.pitched_end('z',-3,3,9,0,z,'white_terracotta')
    for x,a in zip(range(-3,4),(9,10,12,13,12,10,9)):
        h.box(x,x,9,a-1,0,0,'white_terracotta')
        if x and abs(x)<3:h.p(x,a,0,stairs('smooth_quartz','west' if x>0 else 'east'))
        else:h.p(x,a,0,slab('smooth_quartz'))
    h.p(0,10,0,pane('cyan_stained_glass_pane'));h.p(0,12,0,'chiseled_quartz_block')
    h.door(0,1,9,'birch','south')
    h.front_reveal(-1,-1,2,3,z=9,inward=-1)
    for x in (-1,0,1):h.p(x,7,9,pane());h.p(x,8,9,pane())
    h.p(-2,1,2,'cartography_table');h.drawer(-2,1,3,'east');h.p(-2,2,3,state('flower_pot'))
    h.p(-2,1,5,'bookshelf');h.p(-2,1,6,'bookshelf');h.p(-2,2,6,state('lectern',facing='east',has_book=False))
    h.stair_flight(1,2,5,'dark_oak');h.bed(-2,6,6,'blue')
    h.p(0,6,2,state('lectern',facing='south',has_book=False));h.drawer(2,6,8,'west')
    h.p(1,5,1,beam('birch','z'));h.light(0,4,4)
    h.p(-1,9,6,beam('birch','x'));h.light(-1,8,6)
    # Open yard, dwarf boundary, covered rear drawing bench below the gallery's daylight.
    h.floor(-3,3,10,12,0,'mud_bricks');h.floor(-1,0,10,12,0,'polished_andesite')
    for x in (-3,3):h.box(x,x,1,2,10,12,'tuff_bricks')
    h.course(-2,2,12,1,'tuff_bricks');h.p(0,1,12,None);h.wicket(0,12,'spruce')
    h.p(2,1,11,'cartography_table');h.p(2,1,12,beam('oak','y'));h.p(2,2,12,rail('oak','south'));h.p(2,3,12,slab('waxed_oxidized_cut_copper'))
    return h

def printer():
    """Printer's shop, a roofed entry passage, a sunken-in-plan rather than sunken-in-Y light court,
    separate tall print room with press and type case. Main roof is parallel to street, rear roof perpendicular."""
    h=Plot('v26_printers_court',9,16,[18,14,13],[0,1,2])
    h.floor(-4,4,0,15,0,'mud_bricks');h.floor(-3,3,1,4,0,'oak_planks')
    h.floor(-3,3,10,14,0,'spruce_planks');h.floor(-1,0,0,11,0,'polished_tuff')
    h.wall(-4,4,0,5,1,7,'packed_mud');h.floor(-3,3,1,4,4,'oak_planks')
    h.course(-4,4,0,4,'polished_granite');h.course(-4,4,0,7,'mud_bricks')
    # Paired workshops frame the through-arch. Player may go straight to the open court or browse left or right.
    for x in (-1,0):h.box(x,x,1,3,0,0,None);h.box(x,x,1,3,5,5,None)
    for x in (-1,0):
        h.p(x,3,0,stairs('smooth_sandstone','west' if x==0 else 'east','top'))
        h.p(x,3,5,stairs('brick','west' if x==0 else 'east','top'))
    for x in (-4,-2,1,4):h.box(x,x,1,3,0,0,'bricks')
    h.front_reveal(-3,-3,2,3);h.front_reveal(2,3,2,3)
    # Quiet horizontal facade; only a deep central dormer breaks clay eaves.
    for x in (-3,-2,2,3):
        h.front_reveal(x,x,5,6)
        h.p(x,4,-1,slab('polished_granite','top'))
    h.p(1,3,-1,state('brown_wall_banner',facing='north'))
    for x in (-4,0,4):h.p(x,6,0,'mud_bricks')
    h.roof('mud_brick','x',-1,5,8,2,-4,4)
    h.course(-4,4,0,8,'mud_bricks')
    for s in (-4,4):h.pitched_end('x',-1,5,8,2,s,'packed_mud')
    for x in (-1,0,1):h.box(x,x,8,9,0,0,'mud_bricks')
    h.p(0,9,0,pane());h.p(-1,10,0,stairs('brick','east'));h.p(1,10,0,stairs('brick','west'));h.p(0,11,0,slab('brick'))
    for z in (1,2):
        h.p(-1,10,z,stairs('brick','east'));h.p(1,10,z,stairs('brick','west'));h.p(0,11,z,slab('brick'))
    # Narrow west service gallery carries a real stair into front living rooms, then overlooks court.
    h.floor(-4,-2,4,9,4,'oak_planks')
    h.box(-4,-4,1,6,4,9,'mud_bricks')
    h.box(-3,-2,4,7,5,5,None);h.floor(-3,-2,4,5,4,'oak_planks')
    for z in (6,9):h.box(-2,-2,1,3,z,z,beam('oak','y'))
    for z in (7,8,9):h.p(-2,5,z,rail('oak','north','south'))
    h.box(-3,-2,1,3,5,5,None);h.stair_flight(-2,2,4,'oak')
    h.box(1,1,5,7,1,4,'white_terracotta');h.door(1,5,3,'oak','east')
    h.bed(3,2,5,'red');h.p(3,5,4,'bookshelf');h.p(1,5,4,'bookshelf')
    h.p(2,6,5,pane());h.p(2,7,5,pane())
    h.drawer(3,1,3,'west');h.p(3,1,4,state('lectern',facing='west',has_book=False));h.light(0,3,2)
    # Skylit court: lean drying rack against front of rear print shop; no lateral windows, no decorative bed outside.
    h.box(4,4,1,2,6,9,'mud_bricks');h.p(3,1,8,state('water_cauldron',level=1))
    h.wall(-4,4,10,15,1,5,'bricks')
    h.box(-1,0,1,3,10,10,None);h.course(-1,0,10,3,beam('dark_oak','x'))
    for x in (2,3):h.p(x,2,10,pane());h.p(x,3,10,pane())
    for x in (-2,-1,1,2):h.p(x,3,15,pane());h.p(x,4,15,pane())
    h.roof('deepslate_brick','z',-4,4,6,0,10,15)
    for z in (10,15):h.pitched_end('z',-4,4,6,0,z,'dark_oak_planks')
    # Delivery stoop under the rear gable, recessed within the parcel, not in the service lane.
    h.box(-1,1,1,3,15,15,None);h.door(0,1,14,'spruce','south')
    for x in (-1,1):
        h.box(x,x,1,3,14,14,'bricks')
        h.p(x,3,15,stairs('polished_andesite','east' if x==-1 else 'west','top'))
    h.p(0,3,14,beam('dark_oak','x'));h.p(0,4,15,'chiseled_tuff_bricks');h.floor(-1,1,14,15,0,'tuff_bricks')
    for x in (-2,2):h.p(x,2,15,slab('polished_andesite','top'));h.p(x,5,15,beam('spruce','x'))
    h.p(0,6,15,trap('spruce','south'));h.p(0,7,10,pane());h.p(0,7,15,pane());h.light(0,5,12);h.p(0,6,12,beam('spruce','x'))
    # Block-cut manual press: grounded feet and moving screw, not a suspended 'workbench' symbol.
    for x in (1,3):
        h.p(x,1,13,beam('dark_oak','y'));h.p(x,2,13,rail('dark_oak'));h.p(x,3,13,rail('dark_oak'))
    h.course(1,3,13,4,beam('dark_oak','x'));h.p(2,3,13,rail('dark_oak'))
    h.p(2,2,13,slab('dark_oak','top'));h.p(2,1,13,'birch_planks')
    h.p(2,1,12,'crafting_table');h.p(2,2,12,'white_carpet')
    h.p(1,3,12,state('lever',face='wall',facing='north',powered=False))
    h.p(1,3,13,beam('dark_oak','y'))  # solid fixing for the side handle
    for z in (11,12,13):h.drawer(-3,1,z,'east')
    h.p(-3,2,13,'bookshelf');h.p(-3,2,12,state('lectern',facing='east',has_book=False));h.p(-2,1,14,'bookshelf')
    h.p(-4,7,5,'bricks');h.shaft(-4,4,4,11)
    return h

def open_flank(h,side,upper_only=False):
    # Only for a known free end of this lane. Every genuine abutment keeps its original firewall.
    x=side*(h.w//2); inward=x-side; facing='west' if side<0 else 'east'
    side_pane=state('glass_pane',east=False,west=False,north=True,south=True,waterlogged=False)
    def window(z,y=2,high=2):
        for yy in range(y,y+high):h.p(x,yy,z,side_pane)
        # A full water-table below the pane: stacking a top slab on the floor
        # used to leave a strip of literal sky under each window.
        sill={'v26_cloth_factors_house':'polished_granite','v26_chartmakers_gable':'chiseled_tuff_bricks',
              'v26_bakers_passage':'polished_andesite','v26_printers_court':'mud_bricks'}[h.id]
        cap={'v26_cloth_factors_house':'bricks','v26_chartmakers_gable':'smooth_sandstone',
             'v26_bakers_passage':beam('spruce','z'),'v26_printers_court':'polished_tuff'}[h.id]
        h.p(x,y-1,z,sill)
        h.p(x,y+high,z,cap)
    def yardgate(z):
        h.box(x,x,1,3,z,z,None);h.wicket(x,z,'spruce')
        h.p(x,1,z,state('spruce_fence_gate',facing=facing,in_wall=False,open=False,powered=False))
        h.p(x,0,z,'polished_andesite')
    if upper_only:
        # A slope can legally touch the lower firewall while the upper room
        # has a genuinely exposed side. Never open a buried side door or
        # remove the supporting plinth merely for a view.
        if h.id=='v26_chartmakers_gable':
            for z in (3,6):window(z,6,2)
        elif h.id=='v26_printers_court':
            for z in (1,3):
                # Preserve all y<=4 masonry and don't replace the west flue.
                for y in (5,6):h.p(x,y,z,side_pane)
                h.p(x,7,z,'polished_tuff')
        else:raise ValueError('Unsupported raised flank '+h.id)
        return h
    if h.id=='v26_cloth_factors_house':
        for z in (2,6):window(z,6,2)
        window(3,2,2);yardgate(11)
        # Ironed fabric can be collected at the side of the dye court.
        h.p(x,3,13,beam('spruce','z'));h.p(x,2,13,side_pane)
    elif h.id=='v26_bakers_passage':
        if side<0:
            window(2,5,2);window(5,5,2);window(3,2,2)
            h.p(x,2,10,side_pane);h.p(x,3,10,stairs('brick',facing,'top'))
        else:
            h.box(x,x,1,3,5,6,None);h.p(x,3,5,beam('spruce','z'));h.p(x,3,6,beam('spruce','z'))
            window(2,5,2);window(5,5,2)
            yardgate(9)
    elif h.id=='v26_chartmakers_gable':
        for z in (3,6):window(z,6,2)
        for z in (3,4):
            window(z,2,2);h.box(x,x,2,3,z,z,None);h.box(inward,inward,2,3,z,z,side_pane)
        h.p(x,4,3,beam('dark_oak','z'));h.p(x,4,4,beam('dark_oak','z'))
        yardgate(10)
        h.p(x,2,12,slab('tuff_brick'))
    elif h.id=='v26_printers_court':
        window(2,5,2);window(4,5,2);window(3,2,2)
        if side>0:yardgate(8)
        else:
            # Covered gallery doubles as the staff's side entrance.
            h.door(x,1,7,'spruce',facing);h.p(x,3,7,beam('oak','z'))
        for z in (11,13):window(z,3,2)
        h.p(x,2,14,'polished_tuff');h.p(x,1,14,'tuff_bricks')
    return h

def base_plots():return (cloth(),baker(),chart(),printer())

def all_plots():
    for fn in (cloth,baker,chart,printer):
        yield fn()
        for suffix,flanks in [('west_end',(-1,)),('east_end',(1,)),('both_ends',(-1,1))]:
            h=fn()
            for flank in flanks:open_flank(h,flank)
            h.id+='_'+suffix
            yield h
        if fn in (chart,printer):
            for suffix,a,b in [('west_upper',2,0),('east_upper',0,2),('both_upper',2,2),
                               ('west_end_east_upper',1,2),('west_upper_east_end',2,1)]:
                h=fn()
                if a:open_flank(h,-1,a==2)
                if b:open_flank(h,1,b==2)
                h.id+='_'+suffix
                yield h

def main():
    q=argparse.ArgumentParser(description=__doc__);q.add_argument('--check',action='store_true');args=q.parse_args()
    idx=ASSETS/'index.json'; names=json.loads(idx.read_text())
    for h in all_plots():
        file=ASSETS/(h.id+'.json'); data=json.dumps(h.data(),separators=(',',':'))+'\n'
        if args.check:
            assert file.read_text()==data,file
            assert names.count(file.name)==1,file.name
        else:
            file.write_text(data)
            if file.name not in names:names.append(file.name)
        print(h.id, h.w,'x',h.d,'height',h.data()['height'],len(h.v),'voxels',len(h.data()['palette']),'states')
    if not args.check:idx.write_text(json.dumps(names,indent=2)+'\n')

if __name__=='__main__':main()
