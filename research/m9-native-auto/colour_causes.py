"""Separate block eligibility, classification, class positions and the inverse on fixed grids."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np

from colour_support import prepare, probe
from common_test import inputs, SCENE,SCORED,SEGMENTS
from effects import changes,attribution
from estimator import evaluate,target
from simulate import DATA,layouts,sources,table
from spectral_inputs import HELD
from split_return import lab,load_renderer
from transfer import balanced,pull,swap_matrices


def experiment(core,info,n,raw,signals,goal,meta=None,mode='native'):
    """Run every subset of four interventions. These are diagnostics with known inputs."""
    original = info['base']
    p = original['V']
    c = dict(swap_matrices(n,p,info['mid_both']['V']))['colourOnly']
    assert np.max(abs(c@n-p@n))<1e-10
    pre,end,classes = evaluate(raw@c.T)
    changed = dict(V=c,pre=pre,end=end,classes=classes)
    variants = changes(dict(base=original,mid_both=changed),raw,358)
    tx = [(bits+(inverse,),pull(m,target(*after)))
          for bits,(_,after) in variants.items() for inverse,m in enumerate((p,c))]
    f = np.stack([v for _,v in tx])
    if mode=='native':
        matrices = balanced(p,n).T
    else:
        matrices = np.stack([core.matrix(white,*meta)[0][mode].T for white in f])
    predicted = (signals*n/f[:,None,:])@matrices
    result = lab(core,np.concatenate([predicted,goal[None]])*.5)
    dist = np.linalg.norm(result[:-1,:,1:]-result[-1,:,1:],axis=2)
    parts = SEGMENTS if meta is not None else dict(palette=slice(None))
    for patch,index in parts.items():
        v = {key:score for (key,_),score in zip(tx,dist[:,index].mean(axis=1))}
        # Contrast changing labels only with changing coordinates only, holding the inverse fixed.
        yield patch,np.r_[v[0,0,0,0],v[1,1,1,1],attribution(v),v[0,1,0,0],v[0,0,1,0],
                          int((classes!=original['classes']).any()),int(end!=original['end'])]


def peer_cases(core):
    prior,fresh = np.random.default_rng(1216),np.random.default_rng(19464)
    for bank,model,light,cm,n,u,x,y,ax,ay in sources():
        if bank=='peers':
            calibration = prepare(cm,n)[0]
        for layout,version,a,b in layouts(x,y,ax,ay,prior,fresh):
            if bank!='peers':
                continue
            raw = a*n
            info,_ = probe(raw,358,calibration)
            goal = y*(u/target(*evaluate(b*u)[1]))
            family = next((k for k in ('LED','FL','BB','Mix','Rose','Green') if light.startswith(k)),None)
            assert family
            for patch,vals in experiment(core,info,n,raw,x,goal):
                groups = ['all',model,family,light,layout]
                if layout=='variable':
                    groups.append('variable-'+version)
                yield 'peers','native',patch,groups,vals


def old_cases(core,root):
    meta = inputs(root)
    with (root/'measure'/'decisions.csv').open() as stream:
        settings = [r for r in csv.DictReader(stream) if r['source'] in HELD and r['white']=='CM'
                    and r['layout']=='balanced' and r['bv']=='358']
    with np.load(root/'inputs'/'spectra.npz',allow_pickle=False) as archive:
        for r in settings:
            light = r['source']
            prefix = light+'_'+r['sensor']+'_'
            n,x,y = [archive[prefix+k] for k in ('neutral','raw','reference')]
            u = np.array([float(r['targetR']),1.,float(r['targetB'])])
            raw = x[SCENE]*n
            info,_ = probe(raw,358,prepare(meta[0]['calibratedCM'][::-1],n)[0],simulated=False)
            goal = y[SCORED]*(u/target(*evaluate(y[SCENE]*u)[1]))
            for mode in ('current','bare','native'):
                for patch,vals in experiment(core,info,n,raw,x[SCORED],goal,meta,mode):
                    yield 'primary',mode,patch,['held3',light],vals


def report(core,root):
    groups = defaultdict(list)
    for run in (old_cases(core,root),peer_cases(core)):
        for bank,mode,patch,labels,vals in run:
            for name in labels:
                groups[bank,mode,patch,name].append(vals)
    columns = ('before','after','eligibility','class','coordinate','inverse','classOnly','coordinateOnly')
    for (bank,mode,patch,group),rows in sorted(groups.items()):
        a = np.array(rows)
        v = a.mean(axis=0)
        if group=='all':
            assert len(a)==2310 and np.max(abs(v[:2]-[6.2698966,6.8033440]))<1e-6
        if mode=='current' and patch=='skin' and group=='held3':
            assert len(a)==15 and np.max(abs(v[:2]-[6.2607856,3.8886365]))<1e-6
        assert abs(v[0]+sum(v[2:6])-v[1])<1e-8
        yield dict(bank=bank,matrix=mode,sample=patch,group=group,n=len(rows),
                   **dict(zip(columns,v[:8])),differentLabels=int(a[:,8].sum()),
                   differentEnds=int(a[:,9].sum()))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--gain-archive',required=True,type=Path)
    cli.add_argument('--firmware',required=True,type=Path)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    table((args.write or DATA)/'colour_causes.csv',list(report(core,args.gain_archive)),
          args.write is not None)
