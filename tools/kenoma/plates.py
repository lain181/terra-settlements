"""Extract player-guide floor plans from saved 26.3 GameTest chunks, using nbtlib.
Arguments are the test world root and GameTest log file."""
import re,sys,json
from pathlib import Path
from readworld import block
s=Path(sys.argv[2]).read_text()
out={}
for n,x,y,z in re.findall(r'PROBE ([0-3]) #\d+ Site\[pos=BlockPos\{x=(-?\d+), y=(-?\d+), z=(-?\d+)',s):
 y=-50 if n=='3' else int(y)-24
 rows=[]
 for k in range(-8,9):
  row=''
  for i in range(-18,19):
   typ=' '
   if (abs(i+12)<=5 and abs(k)<=5) or (abs(i-12)<=6 and abs(k)<=(8 if n=='3' else 5)) or (abs(i)<=4 and abs(k)<=4) or (abs(i)<=8 and abs(k)<=2):
    bs=[block(int(x)+i,y+h,int(z)+k) for h in [-1,0,1,2]]
    if None in bs: raise Exception([i,k,bs])
    b=bs[2]
    typ='#'
    if b in ['air','cave_air','vine','cave_vines','cave_vines_plant','glow_lichen']:typ='.'
    if b in ['soul_lantern','lantern','candle']:typ='*'
    if b in ['ladder']:typ='@'
    if 'barrel' in bs:typ='B'
   row+=typ
  rows.append(row)
 out[n]=rows
 print(n,'barrels',sum(row.count('B') for row in rows))
assert len(out)==4
Path(__file__).with_name('plates.json').write_text(json.dumps(out,indent=1))
