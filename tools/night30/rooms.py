"""Retrofit a listening room in the existing archive. Local z increases inward."""
from pathlib import Path
import json
A=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints'
def adapt(old,n):
    m=dict(old)
    m.update(id=old['id']+'_n30'+str(n),source='Terra Settlements / Night Watch 30',families=['NIGHT30'])
    def setblock(x,y,z,block,**props):
        v[x,y,z]=(block,tuple(sorted((k,str(val).lower()) for k,val in props.items())))
    v={}
    for x,y,z,k in zip(*[iter(old['blocks'])]*4):
        q=old['palette'][k]
        setblock(x,y,z,q['Name'][10:],**q.get('Properties',{}))
    if m['id'].startswith('v29_story_2_'):
        # The table hides a maintenance shaft. Its landing is the clear
        # centre aisle of the upper room, independent of the tower cap.
        for y in range(1,6):
            setblock(-2,y,2,'stripped_spruce_log',axis='y')
            setblock(-1,y,2,'ladder',facing='east')
        for x in (-1,0,1):
            setblock(x,5,4,'barrel',facing='north')
            setblock(x,6,4,'note_block',note=3+x)
            setblock(x,7,4,'spruce_trapdoor',facing='north',half='top',open=True)
            setblock(x,7,5,'sculk' if x else 'barrel',**({} if x else {'facing':'north'}))
            setblock(x,8,4,'waxed_exposed_chiseled_copper')
            setblock(x,5,5,'waxed_exposed_cut_copper')
            setblock(x,6,5,'sculk')
        # A vibration pickup with space around it, away from the shutters.
        setblock(1,5,2,'waxed_oxidized_cut_copper')
        setblock(1,6,2,'sculk_sensor')
        setblock(0,8,2,'lantern',hanging=True)
        for y in range(9,12):
            if (0,y,2) in v:break
            setblock(0,y,2,'iron_chain',axis='y')
        for x in (-2,2):
            for y in (5,6,7,8):
                if y<7:setblock(x,y,3,'black_stained_glass_pane',north='true',south='true')
                else:setblock(x,y,3,'waxed_oxidized_copper_grate')
        # Distinct states of the rear cable housing. They do not encode
        # the answer in the appearance of the three cabinet fronts.
        setblock(0,8,5,['waxed_exposed_cut_copper','waxed_weathered_cut_copper','waxed_oxidized_cut_copper'][n-1])
    else:
        setblock(-1,2,1,'candle',candles=n,lit=True)
    pal={};blocks=[]
    for (x,y,z),spec in sorted(v.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):
        blocks.extend((x,y,z,pal.setdefault(spec,len(pal))))
    m['blocks']=blocks;m['palette']=[dict(Name='minecraft:'+b,Properties=dict(props)) for b,props in pal]
    return m
def main():
    files=[f for f in json.loads((A/'index.json').read_text()) if '_n30' not in f]
    assert len(files)==1138
    for f in tuple(files):
        if not f.startswith('v29_story_'):continue
        old=json.loads((A/f).read_text())
        for n in (1,2,3):
            m=adapt(old,n)
            name=m['id']+'.json'
            (A/name).write_text(json.dumps(m,separators=(',',':'))+'\n')
            files.append(name)
    assert len(files)==1534
    (A/'index.json').write_text(json.dumps(files,indent=2)+'\n')
if __name__=='__main__':main()
