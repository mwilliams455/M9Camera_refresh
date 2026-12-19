"""Repeat two independent pairs. Stress the threshold with fresh lighting and scene draws."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from twin_scenes import common,decks,draw,load,surfaces,SCENE_SKIN,TILT
from twin_ambiguity import altered
from twin_native import anchors,confirm
from twin_pool import groups,subset
from simulate import DATA,table


def run(args):
    data = common(args.spectra)
    pool = decks(args.spectra,data)
    cams = load(args.spectra)[0]
    skin = surfaces(args.spectra)[SCENE_SKIN]
    acc = defaultdict(list)
    for idx,(bank,cm,s) in enumerate(cams.values()):
        ref = anchors(cm)
        # Manufactured challenge. Match both white responses with a different
        # red/blue split, before adding the same distractors as the other trials.
        false = pool['present'].copy()
        for j in range(2):
            false[j] = altered(data[0],s,false[j],np.array([.9,1.,1.1]))
        for name,lights,jitter in [('exact',pool['present'],0.),('drift',pool['present'],.02),
                                    ('missing',pool['missing'],0.),('impostor',false,0.)]:
            for seed in range(100,112):
                for truth,d in [('tilted',TILT),('clean',np.ones(3))]:
                    obs,days,ids,_ = draw(data[0],skin,s,lights,d,seed,jitter)
                    for tol,a in confirm(ref,obs,days):
                        accept = bool(a and a['ready'])
                        err = 100*abs(a['d']/d-1).max() if accept else 0.
                        hit = accept and tuple(ids[a['indices']])==(0,1,0,1)
                        acc[bank,name,truth,tol].append([a is not None,accept,err,hit])
        print('Challenged',idx+1,flush=True)
    rows = []
    for (bank,name,truth,tol),values in sorted(acc.items()):
        found,accept,err,hit = np.array(values).T
        sel = accept>0
        rows.append(dict(bank=bank,lights=name,truth=truth,tol=tol,n=len(found),
                         quartetsFound=int(found.sum()),accepted=int(accept.sum()),
                         within3=int((sel & (err<=3)).sum()),bad=int((err>3).sum()),
                         meanAcceptedPct=err[sel].mean() if sel.any() else '',
                         maxAcceptedPct=err.max() if sel.any() else '',
                         designated=int(hit.sum())))
    yield 'confirm',rows
    real = []
    for idx,model,shape,days,n,original,k,valid,obs in groups(args):
        for name,sel in [('base',original),('allWhites',np.ones(len(days),bool))]:
            if idx!=1 and name!='base':
                continue
            for tol,a in confirm(anchors(model.cm),*subset(obs,days,sel)):
                real.append(dict(stream=idx,subset=name,tol=tol,found=int(a is not None),
                                 accepted=int(bool(a and a['ready'])),gap=a['gap'] if a else '',
                                 red=a['d'][0] if a else '',blue=a['d'][2] if a else '',
                                 spread=a['spread'] if a else ''))
    yield 'confirmed_pool',real


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('pool','raw','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('twin_'+name+'.csv'),rows,args.write is not None)
