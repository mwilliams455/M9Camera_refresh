"""Try to locate two light references without assuming the current sensor gains."""
import numpy as np
from native_cal import unit,U,check
from start_white import cluster


def logrb(rgb):
    return np.log(unit(np.asarray(rgb))[:,[0,2]])


def anchors(cm):
    """Effective A and D65 matrices evaluated at their reference whites."""
    check(cm)
    return logrb((cm[::-1]@U[...,None])[...,0])


def diagonal(q):
    return np.exp([q[0],0.,q[1]])


def observe(n,raw):
    """All inputs in one sensor basis, before WB. No patch or source labels."""
    n = unit(np.asarray(n))
    x = raw[(raw.min(1)>.01)&(raw.max(1)<.8)]
    # Same white cluster as the earlier single-frame study. We also keep an
    # estimate that has no phone-white prior, and a phone-only control.
    _,focus,count,span,diverse,_ = cluster(raw,n)
    supported = count>=60 and span>=1.5
    grey = np.median(logrb(x),axis=0) if len(x)>=60 else np.full(2,np.nan)
    rgb = logrb(np.stack([n,focus if supported else n]))
    if len(x)>1:
        q = logrb(x)
        q -= q.mean(0)
        cov = q.T@q/len(q)
        trace = cov.trace()
        shape = cov/max(trace,1e-20)
    else:
        trace,shape = 0.,np.zeros((2,2))
    return dict(reported=rgb[0],raw=rgb[1],blind=grey,supported=supported,
                diverse=diverse,width=np.sqrt(trace),shape=shape)


def template(model,data):
    """Optional tie breaker from the two matrix-derived response estimates."""
    from chroma_native import basis,spread
    from blue_native import project
    palette = basis(data[0])
    return np.array([np.mean([spread(palette@project(s,z))[0] for s in model.lamp.curves],0)
                     for z in data[2][1::-1]])


def match(ref,obs,days,mode,shape=None,tol=.03):
    """Return an exploratory candidate AND an explicit support flag.

    All candidates use ordered observations on distinct occasions. 'repeat'
    searches for a translation supported independently at both ends. The last
    quality test rejects widely separated candidate translations.
    """
    days = np.asarray(days)
    src = 'raw' if mode in ('shape','repeat') else mode
    m = np.array([o[src] for o in obs])
    good = np.isfinite(m).all(1)
    if mode=='repeat':
        good &= [o['supported'] and o['width']>.06 for o in obs]
    a,b = m-ref[0],m-ref[1]
    i,j = np.where((days[:,None]!=days)&good[:,None]&good)
    if len(i)==0:
        return None
    mismatch = abs(a[i]-b[j]).max(1)
    penalty = mismatch.copy()
    if mode=='shape':
        cov = np.array([o['shape'] for o in obs])
        err = np.linalg.norm(cov[:,None]-shape,axis=(-2,-1))
        penalty += .05*(err[i,0]+err[j,1])
    # The closest pair is returned even if outside tolerance, for stress tests.
    best = penalty.argmin()
    cand = (a[i]+b[j])*.5
    centre = cand[best]
    ok = mismatch<=tol
    if mode=='repeat' and ok.any():
        ix = np.flatnonzero(ok)
        votes = []
        for p in cand[ix]:
            arms = []
            for side in (a,b):
                use = good & (abs(side-p).max(1)<=tol)
                arms.append(len(np.unique(days[use])))
            votes.append(min(arms))
        votes = np.array(votes)
        eligible = ix[votes==votes.max()]
        best = eligible[penalty[eligible].argmin()]
        centre = cand[best]
    arms,estimates = [],[]
    for side in (a,b):
        use = good & (abs(side-centre).max(1)<=tol)
        dates = np.unique(days[use])
        arms.append(len(dates))
        if len(dates)>0:
            est = [np.median(side[use & (days==t)],axis=0) for t in dates]
            estimates.append(np.median(est,axis=0))
    if mode=='repeat' and len(estimates)==2:
        centre = np.mean(estimates,axis=0)
    plausible = cand[ok]
    span = np.ptp(plausible,axis=0).max() if len(plausible) else np.nan
    enough = (mismatch[best]<=tol and min(arms)>=3 and len(np.unique(days[good]))>=6
              and span<=2*tol)
    return dict(d=diagonal(centre),gap=mismatch[best],pair=(i[best],j[best]),
                armA=arms[0],armD=arms[1],span=span,count=ok.sum(),ready=bool(enough))


def methods(cm,obs,days,shape,tol=.03):
    ref = anchors(cm)
    return {k:match(ref,obs,days,k,shape,tol)
            for k in ('reported','blind','raw','shape','repeat')}


def confirm(ref,obs,days,tolerances=(.003,.005,.01,.02,.03)):
    """Require two observed pairs on four different occasions with a common fit.

    Check the full per-channel range of all four implied translations. Reject
    ties where different acceptable quartets propose very different corrections.
    This is an offline test on small, bounded groups.
    """
    days = np.asarray(days)
    m = np.array([o['raw'] for o in obs])
    good = np.array([o['supported'] for o in obs],bool)
    a,b = m-ref[0],m-ref[1]
    i,j = np.where((days[:,None]!=days)&good[:,None]&good)
    ok = abs(a[i]-b[j]).max(1)<=max(tolerances)
    i,j = i[ok],j[ok]
    u,v = np.triu_indices(len(i),1)
    idx = np.stack([i[u],j[u],i[v],j[v]],axis=1)
    keep = (np.diff(np.sort(np.unique(days,return_inverse=True)[1][idx],axis=1),axis=1)>0).all(1)
    idx = idx[keep]
    estimates = m[idx]-ref[[0,1,0,1]]
    scatter = np.ptp(estimates,axis=1).max(1)
    centre = estimates.mean(1)
    for tol in tolerances:
        ok = scatter<=tol
        if not ok.any():
            yield tol,None
            continue
        best = scatter.argmin()
        span = np.ptp(centre[ok],axis=0).max()
        yield tol,dict(d=diagonal(centre[best]),gap=scatter[best],indices=idx[best],
                       spread=span,ready=span<=2*tol)
