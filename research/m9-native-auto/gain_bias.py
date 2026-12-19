"""Diagnostic controls for rendering error cancellation on the original 15 cases."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np
from common_test import inputs,SCENE,SCORED,SEGMENTS
from colour_support import prepare,probe
from estimator import evaluate,target
from simulate import DATA, table
from spectral_inputs import HELD
from split_return import cases, lab, load_renderer, IDX
from transfer import balanced


def geometry(rgb,ideal_surface,goal):
    # All arguments here are already rendered a*,b*. The ideal-surface run
    # retains exactly the same linear grey as the measured conversion.
    e0,e1 = rgb-goal
    grey = ideal_surface[0]-goal
    response = e0-grey
    delta = e1-e0
    def mag(x):
        return np.linalg.norm(x,axis=-1).mean()
    def dot(x,y):
        return (x*y).sum(axis=-1).mean()
    terms = [2*dot(grey,delta),2*dot(response,delta),dot(delta,delta)]
    assert abs(sum(terms) - (dot(e1,e1)-dot(e0,e0)))<1e-8
    return np.r_[mag(e0),mag(e1),mag(ideal_surface[0]-goal),mag(ideal_surface[1]-goal),
                 e0.mean(0),e1.mean(0),terms,dot(e1,e1)-dot(e0,e0)]


def analyse(core,root):
    meta = inputs(root)
    cm = meta[0]['calibratedCM'][::-1]
    rows = defaultdict(list)
    with (root/'measure'/'decisions.csv').open() as stream:
        settings = [r for r in csv.DictReader(stream) if r['group']=='held' and r['white']=='CM'
                    and r['layout']=='balanced' and r['bv']=='358']
    assert len(settings)==15
    with np.load(root/'inputs'/'spectra.npz',allow_pickle=False) as archive:
        for r in settings:
            light = r['source']
            assert light in HELD
            prefix = light+'_'+r['sensor']+'_'
            n,x,y = [archive[prefix+key] for key in ('neutral','raw','reference')]
            u = np.array([float(r['targetR']),1.,float(r['targetB'])])
            raw = x[SCENE]*n
            info,_ = probe(raw,358,prepare(cm,n)[0],simulated=False)
            maps,_,whites = cases(n,info,raw)
            f = whites[[IDX['base','base'],IDX['colour','colour']]]
            end = evaluate(y[SCENE]*u)[1]
            goal = y[SCORED]*(u/target(*end))
            chosen = [core.matrix(v,*meta)[0] for v in f]
            original = np.stack([m['current'] for m in chosen])
            bare = np.stack([m['bare'] for m in chosen])
            assert np.allclose(meta[0]['chart']@bare,original)
            fixed = np.stack([core.matrix(n,*meta)[0]['current']]*2)
            native = np.stack([balanced(maps['base'],n)]*2)
            for name,m in [('current',original),('bare',bare),('frozen',fixed),('native',native)]:
                actual = (x[SCORED]*n/f[:,None,:])@m.transpose(0,2,1)
                neutral = (m @ (n/f)[:,:,None]).squeeze(-1)
                ideal = y[SCORED]*neutral[:,None,:]
                assert abs(actual[:,-1]-ideal[:,-1]).max()<1e-7
                values = lab(core,np.concatenate([actual,ideal,goal[None]])*.5)[...,1:]
                for patch,idx in SEGMENTS.items():
                    result = geometry(values[:2,idx],values[2:4,idx],values[4,idx])
                    for group in (light,'held3'):
                        rows[name,group,patch].append(result)
    labels = ('before','after','idealBefore','idealAfter','a0','b0','a1','b1',
              'greyAlignment','responseAlignment','stepSizeSquared','changeMSE')
    for (mode,group,patch),stats in sorted(rows.items()):
        yield dict(matrix=mode,group=group,sample=patch,n=len(stats),
                   **dict(zip(labels,np.mean(stats,axis=0))))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gain-archive',required=True,type=Path)
    parser.add_argument('--firmware',required=True,type=Path)
    parser.add_argument('--write',type=Path)
    args = parser.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    table((args.write or DATA)/'gain_bias.csv',list(analyse(core,args.gain_archive)),
          args.write is not None)
