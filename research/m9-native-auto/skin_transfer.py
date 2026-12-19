"""Optional skin-reflectance check with the owner's earlier numerical gain-order archive."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

from colour_support import prepare, probe
from estimator import evaluate, target
from private_replay import read
from simulate import DATA, table
from transfer import expanded, instructions, output_matrix, rerun_swaps, SWAPS


def grid(x):
    # Reproduce the earlier balanced layout (270 greys, 180 skin and 150 chart blocks).
    ids = np.r_[np.tile(np.arange(1164,1167),90),np.arange(0,1140,6)[:180],
                np.tile(np.arange(1142,1152),15)]
    assert len(ids) == 600
    return x[ids]


def measure(root, firmware):
    sys.path.insert(0,str(root.resolve()))
    import core
    data = root/'inputs'
    def load(name):
        with np.load(data/name,allow_pickle=False) as items:
            return dict(items)

    core.setup(firmware,load('colour.npz'))
    meta,fit = load('metadata.npz'),load('fit.npz')
    cm = meta['calibratedCM'][::-1]
    signals = load('spectra.npz')
    accepted = [r for r in read(root/'measure/decisions.csv')
                if r['layout']=='balanced' and r['bv']=='358' and r['white']=='CM']
    assert len(accepted) == 40
    per_light = defaultdict(list)
    for r in accepted:
        source = r['source']
        key = source+'_'+r['sensor']+'_'
        n,x,y = [signals[key+k] for k in ('neutral','raw','reference')]
        u = np.array([float(r['targetR']),1.,float(r['targetB'])])
        ref = evaluate(grid(y)*u,358)[1]
        assert ref == (int(r['limX']),int(r['limY']))
        end = target(*ref)
        info,_ = probe(grid(x)*n,358,prepare(cm,n)[0],simulated=False)
        a, b = info['base'],info['mid_both']
        assert a['pre'] == (int(r['actualX']),int(r['actualY']))
        assert a['end'] == (int(r['endX']),int(r['endY'])),(source,key,a['end'],r['endX'],r['endY'])
        for condition in ('estimated','correctWhite','correctDecision','supplied','reestimate'):
            p,q = a['V'],b['V']
            t0,t1 = a['after'],b['after']
            if condition in ('correctWhite','supplied','reestimate'):
                # Preserve the balanced response and green exposure at the source white.
                p = p * (u*(p@n)[1]/(p@n))[:,None]
                q = q * (u*(q@n)[1]/(q@n))[:,None]
            if condition in ('correctDecision','supplied'):
                t0 = t1 = end
            if condition == 'reestimate':
                t0, t1 = [target(*evaluate((grid(x)*n)@m.T,358)[1]) for m in (p,q)]
            ops = instructions(n,p,q,t0,t1)
            if condition=='estimated':
                rerun_swaps(ops,n,p,q,grid(x)*n,358)
            lut = lambda v: core.matrix(v,meta,fit)[0]['current']
            paths = expanded(ops,lut)
            transforms = {name:output_matrix(pair,lookup) for name,(pair,lookup) in paths.items()
                          if name in ('recorded','original','direct','originalVirtual','fullVirtual',
                                      'originalBasis','decisionPhone','decisionVirtual','matchedOriginal',
                                      'matchedDirect','matchedStep')+SWAPS}
            transforms['originalFrozen'] = output_matrix(ops['original'],lut(n))
            if condition in ('correctWhite','correctDecision','reestimate'):
                transforms = {k:v for k,v in transforms.items()
                              if k in ('original','originalVirtual','fullVirtual','direct','matchedOriginal','matchedDirect')}
            raw = x[:1140]*n
            ideal = y[:1140]*(u/end)
            # Score all surfaces and the 960 omitted from the grid separately.
            unseen = np.ones(1140,dtype=bool)
            unseen[np.arange(0,1140,6)[:180]] = False
            assert unseen.sum() == 960
            for level in (.25,.5,1.):
                def render(v):
                    return core.lab8(core.render(v*level,0.,False))
                goal = render(ideal)
                for name,matrix in transforms.items():
                    result = render(raw @ matrix.T)
                    d = np.linalg.norm(result[:,1:]-goal[:,1:],axis=1)
                    delta = core.wrap(core.angle(result)-core.angle(goal))
                    strong = (np.linalg.norm(goal[:,1:],axis=1) >= 5) & (np.linalg.norm(result[:,1:],axis=1) >= 5)
                    hue = delta[unseen & strong]
                    if len(hue)==0:
                        raise ValueError('No valid hue samples')
                    scores = [d.mean(),d[unseen].mean(),np.percentile(d[unseen],90),
                              np.mean(abs(hue)),np.mean(hue),len(hue)]
                    for group in ([source,'held3'] if r['group']=='held' else [source]):
                        per_light[group,condition,level,name].append(scores)
    res = []
    for (group,mode,level,name), rows in sorted(per_light.items()):
        a = np.array(rows)
        assert len(a) == (15 if group=='held3' else 5)
        original = np.array(per_light[group,mode,level,'original'])
        out = dict(group=group,mode=mode,level=level,method=name,cases=len(a))
        out.update(zip(('allAB','omittedAB','omittedP90','absHue','signedHue','hueCount'),a.mean(axis=0)))
        out.update(better=int((a[:,1] < original[:,1]-1e-7).sum()),
                   worse=int((a[:,1] > original[:,1]+1e-7).sum()))
        res.append(out)
    return res


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Use Python with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gain-archive',type=Path,required=True)
    parser.add_argument('--firmware',type=Path,required=True)
    parser.add_argument('--write',type=Path)
    args = parser.parse_args()
    table((args.write or DATA)/'skin_transfer.csv',measure(args.gain_archive,args.firmware),
          args.write is not None)
