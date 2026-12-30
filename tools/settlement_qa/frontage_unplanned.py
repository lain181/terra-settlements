#!/usr/bin/env python3
"""Read two ordinary saves: record extra blocks, beyond the source nonair-ID gate.
Only the four new plans, and only the height interval (floor, uppermost authored
block) within their own authored floor masks. Not a generic indoor-room detector.
"""
import argparse,json,collections,hashlib,zipfile
from pathlib import Path
import frontage_review as F
S=F.S
def read(run,x,z):
    reg,pieces,_,_=S.A.load(run,'city',x,z)
    actual=collections.Counter(); examples=[];volume=0
    with (run/'mods/terra-settlements.jar').open('rb') as binary:
        sha=hashlib.file_digest(binary,'sha256').hexdigest()
    info=json.loads((run/'inputs.json').read_text())
    if info['sha256']!=sha:raise ValueError('loaded JAR and probe receipt disagree')
    with zipfile.ZipFile(run/'mods/terra-settlements.jar') as archive:
        for piece in pieces:
            if not F.new(piece):continue
            ident=piece['BlueprintId'];mirror=-1 if ident.endswith('_mirrored') else 1
            d=json.loads(archive.read('assets/terra_settlements/blueprints/'+ident.removesuffix('_mirrored')+'.json'))
            model={(u*mirror,h,v) for u,h,v,idx in zip(*[iter(d['blocks'])]*4) if d['palette'][idx]['Name'].split(':')[-1] not in S.AIR}
            tops=collections.defaultdict(int)
            for u,h,v in model:tops[u,v]=max(tops[u,v],h)
            for a,v in d['floor_mask']:
                u=a*mirror
                for h in range(1,tops[u,v]):
                    if (u,h,v) in model:continue
                    point=S.A.world(piece,u,h,v)
                    if not S.full(reg,point[0],point[2]):raise ValueError('partial native chunk')
                    volume+=1
                    mat=S.name(reg,*point)
                    if mat not in S.AIR:
                        actual[mat]+=1
                        if len(examples)<50:
                            below=point[0],point[1]-1,point[2]
                            examples.append({'id':ident,'local':[u,h,v],'world':point,'native':mat,'on':S.name(reg,*below)})
    return {'native_sha256':sha, 'seed':info['seed'], 'input_reverse':info['reverse'],'expected_empty_cells_checked':volume,'nonair_extras':dict(actual),'examples':examples}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('run',nargs='+',type=Path)
    parser.add_argument('--xz',nargs=2,type=int,required=True);parser.add_argument('--out',type=Path)
    a=parser.parse_args();rows=[read(run,*a.xz) for run in a.run]
    serialized=json.dumps({'center_xz':a.xz,'method':__doc__.strip(),'runs':rows},indent=2)+'\n'
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(serialized)
    else:print(serialized)
if __name__=='__main__':main()
