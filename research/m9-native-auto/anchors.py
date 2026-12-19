"""Local starting-white and conversion-consistency checks. No surface is a certified neutral."""
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

from colour_support import prepare, probe
from method import norm3, locus_history
from native_cal import bind
from private_replay import read
from transfer import balanced, matched_gain, pull


def anchor_test(root, firmware):
    sys.path.insert(0,str(root.resolve()))
    import core, study
    folder = root/'inputs'

    def load(name):
        with np.load(folder/name,allow_pickle=False) as values:
            return dict(values)

    core.setup(firmware,load('colour.npz'))
    native = load('native_pair.npz')
    cm = bind(native['ids'],native['cm'],native['cc'],native['ab'])
    history = locus_history(cm,np.load(folder/'history.npy',allow_pickle=False))
    assert history is not None
    bv = {r['key']:int(r['Bv']) for r in read(folder/'scene.csv')}
    raw, samples = load('blocks.npz'), load('means.npz')
    meta, fit = load('metadata.npz'), load('fit.npz')
    records = defaultdict(list)
    for row in read(folder/'captures.csv'):
        if row['group'] not in ('card','lamp'):
            continue
        k = row['key']
        grey = samples[k+('_grey' if row['group']=='lamp' else '_light')].reshape(-1,3)
        # The proxy is a green-normalised median of positive linear samples.
        g = norm3(np.median(grey,axis=0))
        n = np.array([float(row['nR']),1.,float(row['nB'])])
        mats = {label:core.matrix(white,meta,fit)[0]['current'] for label,white in [('n',n),('g',g)]}
        state = {label:probe(raw[k],bv[k],prepare(cm,white,history)[0],False)[0]
                 for label,white in [('n',n),('g',g)]}
        for path in ('base','mid_both'):
            a = state['n'][path]
            b = state['g'][path]
            p, t = a['V'], a['after']
            f = pull(p,t)
            # With a matched colour matrix the virtual operator cancels the starting white.
            for start in (n,g):
                w = norm3(p@start)
                op = ((w/t)[:,None] * balanced(p,start)) / start[None,:]
                assert np.max(abs(op - p/(p@start)[1]/t[:,None])) < 1e-10
            def ratio(m, white):
                return norm3(m@white)
            def gain(m,white):
                return ratio(m,white)/t
            def lookup(white):
                return core.matrix(white,meta,fit)[0]['current']
            mismatch = 100*np.expm1(np.max(abs(np.log(ratio(mats['n'],f/n)*gain(p,n)))))
            # Change input white and virtual numerator independently, keeping P and t fixed.
            candidates = {
                'recorded': (n,mats['n'],np.ones(3)),
                'proxy': (g,mats['g'],np.ones(3)),
                'direct': (f,lookup(f),np.ones(3)),
                'virtual': (n,mats['n'],gain(p,n)),
                'sourceOnly': (g,mats['g'],gain(p,n)),
                'numeratorOnly': (n,mats['n'],gain(p,g)),
                'bothFrozen': (g,mats['n'],gain(p,g)),
                'both': (g,mats['g'],gain(p,g)),
                'rerun': (g,mats['g'],b['white']/b['after']),
                'matched': (n,mats['n'],matched_gain((n,gain(p,n)),f,mats['n'])[1]),
            }
            for name,(start,lut,delta) in candidates.items():
                for surface in ('skin','grey','light'):
                    key = k+'_'+surface
                    if key not in samples:
                        continue
                    areas = samples[key]
                    if surface == 'light':
                        areas = areas.reshape(1,-1,3)
                    val = study.score(areas/start,lut*delta[:,None],0,False,0)
                    residual = 100*np.expm1(np.max(abs(np.log(ratio(lut,f/start)*delta))))
                    records[path,name,surface].append(np.r_[val,mismatch,residual])
    result = []
    for (path,name,area), entries in sorted(records.items()):
        v = np.array(entries)
        assert len(v) == {'skin':3,'grey':7,'light':1}[area]
        result.append(dict(projection=path,test=name,area=area,n=len(v),
                           meanA=v[:,1].mean(),meanB=v[:,2].mean(),
                           meanHue=v[:,3].mean() if area=='skin' else '',
                           virtualMismatchPct=v[:,4].mean(),residualPct=v[:,5].mean()))
    return result
