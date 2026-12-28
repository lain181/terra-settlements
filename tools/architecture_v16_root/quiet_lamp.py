"""Replace the overlarge glowing copper-grate lamps with simple warm street lanterns."""
import json
from pathlib import Path
p=Path(__file__).resolve().parents[2]/'src/main/resources/assets/terra_settlements/blueprints/v07_09_street_lamp.json'
j=json.loads(p.read_text())
j['source']='original compact medieval street lantern, Terra Settlements 0.16'
j['height']=4
j['palette']=[{'Name':'minecraft:stone_bricks'},{'Name':'minecraft:stone_brick_wall','Properties':{'up':'true'}},{'Name':'minecraft:spruce_fence','Properties':{'north':'false','east':'false','south':'false','west':'false','waterlogged':'false'}},{'Name':'minecraft:lantern','Properties':{'hanging':'false','waterlogged':'false'}}]
j['blocks']=[0,0,0,0,0,1,0,1,0,2,0,2,0,3,0,3]
j['finish']='0.16';p.write_text(json.dumps(j,separators=(',',':'))+'\n')
