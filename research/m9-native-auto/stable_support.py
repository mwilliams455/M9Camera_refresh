"""Test whether the fitted scale is required by the observations given an illuminant set.

The extended light set is an audit only. It never alters a fit or render.
"""
import argparse
from pathlib import Path
import numpy as np
from native_cal import unit
from stable_native import fit,allowed
from stable_logs import profiles,records
from scale_native import bounds
from stable_inputs import sources,common
from simulate import DATA,table


def support(intervals,days,grid,margin):
    """Fraction covered. Each occasion contributes the same weight."""
    lo,hi = np.asarray(intervals).T
    good = ((grid>=lo[:,None]*np.exp(-margin))&(grid<=hi[:,None]*np.exp(margin)))
    return np.mean([good[days==d].mean(0) for d in np.unique(days)],axis=0)


def ranges(ok,grid):
    idx = np.flatnonzero(ok)
    if not len(idx):
        return 0,'',''
    return int(1+(np.diff(idx)>1).sum()),grid[idx[0]],grid[idx[-1]]


def run(args):
    grid = np.exp(np.arange(-6000,4001)*.0001)
    data = common(args.spectra)
    add = np.stack([z for _,z in sources(args.spectra,data)[1]])
    for (i,days,m,k,r,offset),(j,t,n,cm) in zip(profiles(args.logs,args.spectra),
                                               records(args.logs),strict=True):
        assert i==j and np.array_equal(days,t) and np.array_equal(cm,m.cm)
        if not allowed(k,days):
            continue
        fitted = np.exp(fit(k,r,days,offset)['fixed'][0])
        other = np.vstack([unit(add@s) for s in m.lamp.curves])
        for label,points in [('standard',m.points),('expanded',np.vstack([m.points,other]))]:
            intervals = np.stack([bounds(points,w) for w in n])
            for margin in (0.,.02,.05):
                v = support(intervals,days,grid,margin)
                no,trained = support(intervals,days,np.array([1.,fitted]),margin)
                assert v[0]<.8 and v[-1]<.8
                for threshold in (.8,.9,1.):
                    pieces,lo,hi = ranges(v>=threshold-1e-10,grid)
                    yield dict(stream=i,lights=label,margin=margin,coverage=threshold,
                               pieces=pieces,minScale=lo,maxScale=hi,best=v.max(),
                               atUnity=no,atFixed=trained)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--logs',type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'stable_support.csv',list(run(args)),args.write is not None)
