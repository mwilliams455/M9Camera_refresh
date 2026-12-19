"""Check whether independent dates exclude candidate gains using plausible light mixtures."""
from pathlib import Path
import argparse
import numpy as np
from stable_logs import records
from scale_native import scale_vector,bounds
from stable_inputs import sources,common
from native_cal import unit
from twin_pool import groups,subset
from twin_native import methods,diagonal,anchors
from simulate import DATA,table


def check(points,n,days,d):
    # Minimum common shift needed at the candidate's fixed R/B, allowing all
    # mixtures in the light set. Missing ray intersections fail the test.
    result = []
    for w in n/d:
        interval = bounds(points,w)
        if interval is None:
            result.append(np.inf)
        else:
            lo,hi = interval
            result.append(max(0.,np.log(lo),-np.log(hi)))
    dist = np.array(result)
    dates = np.unique(days)
    return [np.mean([(dist[days==t]<=tol).mean() for t in dates]) for tol in (0.,.02,.05)]


def run(args):
    idx,model,shape,days,n,original,k,valid,obs = next(groups(args))
    checks,dates = subset(obs,days,original)
    options = methods(model.cm,checks,dates,shape)
    j,t,w,cm = next(records(args.logs))
    assert idx==j and np.array_equal(cm,model.cm)
    keep = ~np.isin(t,[v.decode().replace(':','') for v in dates])
    # Also remove repeated whites in case an archive has an inconsistent date.
    keep &= (abs(w[:,None]-n).max(2).min(1)>1e-6)
    assert keep.sum()>0
    t,w = t[keep],w[keep]
    data = common(args.spectra)
    extra = np.stack([z for _,z in sources(args.spectra,data)[1]])
    extended = np.vstack([model.points]+[unit(extra@s) for s in model.lamp.curves])
    choices = {name:val['d'] for name,val in options.items()}
    q = choices['repeat']
    choices.update(off=np.ones(3),pairedCommon=scale_vector(np.sqrt(q[0]*q[2])))
    a,b = anchors(cm)
    m = np.array([o['raw'] for o in checks])
    warm,cool = m-a,m-b
    ii,jj = np.where((abs(warm[:,None]-cool).max(2)<=.03)&(dates[:,None]!=dates))
    candidates = [diagonal((warm[i]+cool[j])*.5) for i,j in zip(ii,jj)]
    assert len(candidates)==options['raw']['count']
    for source,points in [('standard',model.points),('expanded',extended)]:
        profiles = [check(points,w,t,p) for p in candidates]
        for method,d in choices.items():
            scores = check(points,w,t,d)
            for i,tol in enumerate((0.,.02,.05)):
                supported = np.array(profiles)[:,i]>=.9
                spread = np.array(candidates)[supported]
                yield dict(stream=idx,lamps=source,method=method,margin=tol,n=len(t),dates=len(set(t)),
                           fraction=scores[i],tested=len(candidates),pass90=int(supported.sum()),
                           minRed=spread[:,0].min() if len(spread) else '',
                           maxRed=spread[:,0].max() if len(spread) else '',
                           minBlue=spread[:,2].min() if len(spread) else '',
                           maxBlue=spread[:,2].max() if len(spread) else '')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('pool','raw','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'twin_support.csv',list(run(args)),args.write is not None)
