"""Cross the white and colour parts of the estimator with independent inverse maps."""
import argparse
from collections import defaultdict
import csv
import itertools
from pathlib import Path
import sys
import numpy as np

from colour_support import prepare, probe
from estimator import evaluate, target
from native_cal import unit
from return_bench import colour_gap, lookups
from simulate import DATA, sources, layouts, table
from transfer import pull, swap_matrices

MAPS = ('base','white','colour','both')
PAIRS = tuple(itertools.product(MAPS,repeat=2))
IDX = {pair:i for i,pair in enumerate(PAIRS)}
OLD = IDX['base','base']


def cases(n,info,raw,bv=358):
    """Keep one exposure and source RGB grid. Only the two maps vary."""
    p,q = (info[k]['V'] for k in ('base','mid_both'))
    changes = dict(swap_matrices(n,p,q))
    maps = dict(base=p,white=changes['whiteOnly'],colour=changes['colourOnly'],both=q)
    decisions = {k:evaluate(raw @ m.T,bv) for k,m in maps.items()}
    for name,key in [('base','base'),('both','mid_both')]:
        _,end,labels = decisions[name]
        assert end==info[key]['end'] and np.array_equal(labels,info[key]['classes'])
    ends = {k:target(*d[1]) for k,d in decisions.items()}
    whites = np.stack([pull(maps[j],ends[i]) for i,j in PAIRS])
    for (i,j),f in zip(PAIRS,whites):
        assert np.max(abs(unit(maps[j]@f)-ends[i])) < 1e-10
    return maps,decisions,whites


def lab(core,x):
    return core.lab8(core.render(x.reshape(-1,3),0.,False)).reshape(x.shape)


def load_renderer(archive,firmware):
    sys.path.insert(0,str(archive.resolve()))
    import core
    with np.load(archive/'inputs'/'colour.npz',allow_pickle=False) as tables:
        core.setup(firmware,tables)
    return core


def contributions(scores,part):
    """Two-factor attribution, averaged over both orders. Lower errors are better."""
    a = scores[...,OLD]
    b = scores[...,IDX[part,'base']]
    c = scores[...,IDX['base',part]]
    d = scores[...,IDX[part,part]]
    est = .5*((b-a)+(d-c))
    inv = .5*((c-a)+(d-b))
    assert np.allclose(est+inv,d-a,atol=1e-10)
    return np.stack([a,b,c,d,est,inv,d-b-c+a],axis=-1)


def summary(vals,part):
    v = np.stack(vals)
    a,b,c,d,est,inv,inter = contributions(v,part).T
    return dict(n=len(a),base=a.mean(),estimateOnly=b.mean(),inverseOnly=c.mean(),
                joint=d.mean(),estimatorTerm=est.mean(),inverseTerm=inv.mean(),
                interaction=inter.mean(),better=int((d<a-1e-7).sum()),
                worse=int((d>a+1e-7).sum()))


def check_earlier(rows):
    """Exact prior lab and linear means, including separate chart and native lookups."""
    prior = {}
    for filename in ('return_comparison','return_lab'):
        with (DATA/(filename+'.csv')).open() as f:
            for row in csv.DictReader(f):
                if row['bank']=='peers' and row['layout']=='all':
                    prior[filename,row['conversion'],row['method']]=row
    for r in rows:
        if r['group']!='all':
            continue
        name = 'return_lab' if r['units']=='ab' else 'return_comparison'
        key = r['sample']+'Mean'
        for col,p in [('base','original'),('joint',{'colour':'colourOnlyPhone',
                                  'white':'whiteOnlyPhone','both':'direct'}[r['part']])]:
            assert abs(float(prior[name,r['matrix'],p][key])-r[col])<1e-6


def peer_test(core=None):
    """Replay all ten older layouts and their five scoring patches, with identical RNG."""
    prior,fresh = np.random.default_rng(1216),np.random.default_rng(19464)
    groups = defaultdict(list)
    for bank,model,light,cm,n,u,x,y,ax,ay in sources():
        if bank=='peers':
            prepared = prepare(cm,n)[0]
        for layout,_,a,b in layouts(x,y,ax,ay,prior,fresh):
            if bank!='peers':
                continue
            raw = a*n
            info,_ = probe(raw,358,prepared)
            _,decision,f = cases(n,info,raw)
            ref = target(*evaluate(b*u)[1])
            expected = np.vstack([np.ones(3),y])*(u/ref)
            signals = np.vstack([np.ones(3),x])*n
            for matrix,m in lookups(bank,model,info['base'],n).items():
                rgb = (signals/f[:,None,:])@m.T
                stack = np.concatenate([rgb,expected[None]])
                if core:
                    stack[:,0] *= .4
                    v = lab(core,stack*.5)
                    diffs = np.linalg.norm(v[:-1,:,1:]-v[-1,:,1:],axis=2)
                else:
                    diffs = colour_gap(rgb,expected)
                for part in MAPS[1:]:
                    same = decision['base'][1]==decision[part][1]
                    for group in ('all', 'equal' if same else 'moved', model):
                        for patch,values in [('neutral',diffs[:,0]),('colour',diffs[:,1:].mean(axis=1))]:
                            groups[matrix,part,group,patch].append(values)
    rows = []
    for (matrix,part,group,patch),vals in sorted(groups.items()):
        if group=='all':
            assert len(vals)==2310
        scores = summary(vals,part)
        if group=='equal':
            assert abs(scores['estimatorTerm'])<1e-10
        rows.append(dict(units='ab' if core else 'linear',matrix=matrix,part=part,
                         group=group,sample=patch,**scores))
    check_earlier(rows)
    return rows


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive',type=Path)
    cli.add_argument('--firmware',type=Path)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    if bool(args.archive)!=bool(args.firmware):
        cli.error('Pass --archive and --firmware together or omit both.')
    core = load_renderer(args.archive,args.firmware) if args.firmware else None
    name = 'split_return_lab.csv' if core else 'split_return_linear.csv'
    table((args.write or DATA)/name,peer_test(core),args.write is not None)
