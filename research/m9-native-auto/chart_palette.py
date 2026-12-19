"""Legacy five-surface stress test. Its M9 matrix reference differs from the KAF target."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np
from chart_test import anchors, inputs, load, load_renderer, matrices, render
from colour_support import prepare, probe
from estimator import evaluate, target
from simulate import ANCHORS, DATA, layouts, sources, table
from split_return import cases, IDX
from transfer import balanced


def score(core,meta,root):
    cameras,refs,signals = load(root)
    fits = {model:anchors(model,cm,signals,refs)
            for model,(bank,cm,_) in cameras.items() if bank=='peers'}
    rng,more = np.random.default_rng(1216),np.random.default_rng(19464)
    groups,checks = defaultdict(list),defaultdict(list)
    for bank,model,light,cm,n,u,x,y,ax,ay in sources():
        if bank=='peers':
            clean = prepare(cm,n)[0]
        # Advance the two random generators identically across non-peer inputs too.
        for layout,_,a,b in layouts(x,y,ax,ay,rng,more):
            if bank!='peers':
                continue
            raw = a*n
            info,_ = probe(raw,358,clean)
            maps,_,f = cases(n,info,raw)
            end = target(*evaluate(b*u)[1])
            expected = np.vstack([np.full(3,.4),y])*(u/end)*.5
            reference = render(core,expected)
            samples = np.vstack([np.full(3,.4),x])*n*.5
            for key,ix in [('auto',IDX['base','base']),('inputOnly',IDX['colour','base'])]:
                m = matrices(core,meta,cm,f[ix],fits[model],False)
                pair = m['improved']
                old = balanced(maps['base'],n)
                lab = render(core, (samples/f[ix])@np.concatenate([pair,old[None]]).transpose(0,2,1))
                ab = np.linalg.norm((lab-reference)[:,:,1:],axis=2)
                for label,v in [('grey',ab[:,0]),('colours',ab[:,1:].mean(1))]:
                    checks[key,label].append(v[2])
                    for g in ('all33',layout,model):
                        groups[key,label,g].append(v[:2])
                    if light not in ANCHORS:
                        groups[key,label,'withoutAnchors'].append(v[:2])
    with (DATA/'split_return_lab.csv').open() as fh:
        previous = {r['sample']:r for r in csv.DictReader(fh)
                    if (r['matrix'],r['group'],r['part'])==('native','all','colour')}
    for (key,label),v in checks.items():
        r = previous['neutral' if label=='grey' else 'colour']
        assert len(v)==2310 and abs(np.mean(v)-float(r['base' if key=='auto' else 'estimateOnly']))<1e-6
    for (key,label,g),vals in sorted(groups.items()):
        a,b = np.asarray(vals).T
        d = b-a
        yield dict(white=key,sample=label,group=g,n=len(a),on=a.mean(),off=b.mean(),
                   change=d.mean(),better=int((d < -1e-9).sum()),worse=int((d > 1e-9).sum()))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('gain-archive','firmware','spectra'):
        cli.add_argument('--'+arg,required=True,type=Path)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    rows = list(score(core,inputs(args.gain_archive),args.spectra))
    table((args.write or DATA)/'chart_palette.csv',rows,args.write is not None)
