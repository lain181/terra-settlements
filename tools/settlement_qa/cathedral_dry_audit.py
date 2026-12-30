#!/usr/bin/env python3
"""Read naturally generated cathedral blocks from both server saves; do not generate or repair anything."""
import argparse,collections,hashlib,json,zipfile
from pathlib import Path
import frontage_review as F
S=F.S
TEMPLATE='v07_24_atelier_cathedral'
def inspect(run,x,z):
    reg,pieces,_,_=S.A.load(run,'city',x,z); a=json.loads((run/'inputs.json').read_text())
    with (run/'mods/terra-settlements.jar').open('rb') as binary:
        sha=hashlib.file_digest(binary,'sha256').hexdigest()
    if a['sha256']!=sha:raise ValueError('server receipt does not match loaded JAR')
    cat=next(b for b in pieces if b.get('BlueprintId','').removesuffix('_mirrored') in (TEMPLATE,TEMPLATE+'_dry'))
    ident=cat['BlueprintId'];flip=-1 if ident.endswith('_mirrored') else 1
    with zipfile.ZipFile(run/'mods/terra-settlements.jar') as archive:
        tpl=json.loads(archive.read('assets/terra_settlements/blueprints/'+ident.removesuffix('_mirrored')+'.json'))
    model={(u*flip,h,v):tpl['palette'][idx]['Name'].split(':')[-1] for u,h,v,idx in zip(*[iter(tpl['blocks'])]*4)}
    low_high={};carpets=collections.Counter();swaps=collections.Counter();sample=[];found=[]
    for (u,h,v),n in model.items():
        q=S.A.world(cat,u,h,v)
        if not S.full(reg,q[0],q[2]):raise ValueError('missing or partial cathedral chunk')
        actual=S.name(reg,*q)
        if n!=actual:
            swaps[n,actual]+=1
            if len(sample)<24:sample.append([q,n,actual])
        if n=='red_carpet':carpets[actual]+=1
        low_high[u,v]=max(low_high.get((u,v),0),h)
    for (u,v),top in low_high.items():
        for h in range(1,top+1):
            q=S.A.world(cat,u,h,v); name,props=S.A.b(reg,q)
            if name in ('water','lava') or props.get('waterlogged','false')=='true':
                found.append([q,name,props])
    return {'native_sha256':sha,'reversed':a['reverse'],'seed':a['seed'],'city':[x,z],'model':ident,
            'origin':[cat['X'],cat['Y'],cat['Z']],'source_nonair_block_ids_checked':len(model),
            'block_id_mismatches':sum(swaps.values()),'pairs':[[*k,n] for k,n in swaps.most_common()],
            'examples':sample,'authored_red_carpet_result':carpets,'above_floor_in_authored_envelope_fluid_cells':len(found),
            'fluid_source_blocks':[q for q,n,props in found if n in ('water','lava') and props.get('level','0')=='0'],
            'fluid_examples':found[:10]}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('run',nargs='+',type=Path);parser.add_argument('--xz',nargs=2,type=int,required=True)
    parser.add_argument('--out',type=Path);parser.add_argument('--expect-dry',action='store_true');p=parser.parse_args()
    rows=[inspect(f,*p.xz) for f in p.run]
    rejected=p.expect_dry and any(q['model'].removesuffix('_mirrored')!=TEMPLATE+'_dry' or q['block_id_mismatches'] or
                q['above_floor_in_authored_envelope_fluid_cells'] or q['authored_red_carpet_result']!={'red_carpet':225} for q in rows)
    d={'run_results':rows,'expect_dry':p.expect_dry,'expected_dry_gate_passed':not rejected if p.expect_dry else None,
       'scope':'All source block names, and every cell from floor+1 to highest authored block in its own authored column. Not a dynamic fluid simulation or a claim about untested worlds.'}
    text=json.dumps(d,indent=2)+'\n'
    if p.out:p.out.parent.mkdir(parents=True,exist_ok=True);p.out.write_text(text)
    else:print(text)
    if rejected:raise SystemExit('REJECT: wet/mismatched asset, or unselected new generation')
if __name__=='__main__':main()
