#!/usr/bin/env python3
"""CPU view of actual shipped block states with official vanilla textures (client JAR required).
No decorative changes to the buildings or concept-art substitution; street surface is a flat test bed.
"""
from pathlib import Path
import argparse,sys,os,json,multiprocessing
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools/architecture_v16'))
os.environ.setdefault('MC_CLIENT_JAR',str(ROOT.parent/'deps/client.jar'))
import vanilla
from houses import base_plots,open_flank
V=dict(lane=((0,2.62,-20.3),(0,5.2,0),83),walk=((-14.4,2.62,-6.8),(.2,4.0,1.8),81),
       cloth=((-8.5,2.62,2.7),(-10,1.9,5.6),85), passage=((-1.5,2.62,1.8),(-1.4,2.25,9.3),80),
       oven=((-5.1,2.62,7.88),(-6.32,2.0,11.5),76), chart=((5.4,2.62,4),(1.6,2.2,1.5),83),
       press=((11.65,2.62,10.48),(14.3,2.86,13.35),80), court=((12.0,2.62,6.65),(13.8,3.0,11.5),85),
       printer_end=((23.4,2.62,2.5),(15.1,3.8,7.5),83),cloth_end=((-23.5,2.62,10.8),(-14.1,4.0,6.6),82),
       rear=((20.3,2.62,20.5),(9.5,3.8,14.7),82),
       roof=((-32,26,-32),(-.2,5.3,5.0),51))
# Origins are first -12, then -4, then 4, then 12: exact face adjacency, no shared voxels.
XS=(-12,-4,4,12)
def work(spec):
    key,out,width=spec;plots=base_plots();open_flank(plots[0],-1);open_flank(plots[-1],1)
    defaults=json.loads((ROOT/'tools/architecture_replay/vanilla-defaults.json').read_text())
    cells={}
    for xoffset,plot in zip(XS,plots):
        for (x,y,z),(name,pr) in plot.v.items():
            pos=(x+xoffset,y,z)
            assert pos not in cells,(plot.id,pos)
            cells[pos]=(name,{**defaults.get(name,{}),**dict(pr)})
    for x in range(-23,25):
        for z in range(-16,21):
            p=(x,0,z)
            if p not in cells:
                n='tuff_bricks' if -2<=z<0 else 'gravel' if -8<=z<-2 else 'grass_block'
                cells[p]=(n,defaults.get(n,{}))
    eye,aim,fov=V[key]
    im,_=vanilla.render(cells,eye,aim,width,int(width*.62),fov)
    im.save(Path(out)/(key+'.jpg'),quality=92);print('Rendered',key,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('views',nargs='*',default=list(V));p.add_argument('--width',type=int,default=760);p.add_argument('--jobs',type=int,default=2);p.add_argument('--sheet',action='store_true');p.add_argument('--out',type=Path,default=ROOT/'build/merchant26/plates');o=p.parse_args()
    o.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=o.jobs,mp_context=multiprocessing.get_context("spawn")) as ex:list(ex.map(work,[(s,o.out,o.width) for s in o.views]))

    if o.sheet:
        from PIL import Image,ImageDraw,ImageFont
        cells=[('lane','01   The merchant lane'),('passage','02   From the street into the shared passage'),
               ('oven','03   Behind the bread counter'),('press','04   The working side of the press'),
               ('printer_end','05   Occupied corner opening'),('rear','06   Receiving door under the print-room gable')]
        width,height=550,315
        board=Image.new('RGB',(width*2,(height+38)*3+80),'#e7e4dc');text=ImageDraw.Draw(board)
        font=ImageFont.truetype('DejaVuSans.ttf',20);small=ImageFont.truetype('DejaVuSans.ttf',15);large=ImageFont.truetype('DejaVuSans.ttf',28)
        text.text((18,10),'THE MERCHANT LANE',font=large,fill='#232b28')
        text.text((19,50),'Street-level blueprint fixture, vanilla 26.3 models and textures. Not a game screenshot or a natural city.',font=small,fill='#404846')
        for i,(tag,label) in enumerate(cells):
            x=(i%2)*width;y=80+(i//2)*(height+38)
            im=Image.open(o.out/(tag+'.jpg')).convert('RGB');im.thumbnail((width-8,height))
            board.paste(im,(x+(width-im.width)//2,y+(height-im.height)//2))
            text.text((x+12,y+height+6),label,font=font,fill='#232b28')
        board.save(o.out/'merchant-lane-proof.jpg',quality=91,optimize=True)
