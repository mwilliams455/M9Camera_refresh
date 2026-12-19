"""Infer a fixed log-chromaticity translation from several unidentified whites."""
import numpy as np


def coords(q):
    red,blue = q.T
    return red-blue, .5*(red+blue)


def curve(q):
    x,y = coords(q)
    order = x.argsort()
    assert np.all(np.diff(x[order])>0)
    return x[order],y[order]


def solve(whites,curves,trim=False):
    """Accept log ratios only. Assume two separated groups, one warm and one daylight."""
    x,y = coords(whites)
    if len(x)<2 or not np.all(np.isfinite(whites)):
        raise ValueError('Need multiple finite whites')
    order = x.argsort()
    x,y = x[order],y[order]
    split = 1+np.argmax(np.diff(x))
    # Centre the horizontal search on the observed range. This makes a pure
    # channel change translate the solution instead of changing the search grid.
    mid = .5*(x[0]+x[-1]-curves[0][0][0]-curves[1][0][-1])
    dx = mid+np.linspace(-.7,.7,701)
    diffs = []
    penalty = []
    for (u,v),idx in zip(curves,(slice(None,split),slice(split,None))):
        t = x[idx,None]-dx
        diffs.append(y[idx,None]-np.interp(t,u,v))
        penalty.append(.25*(t-np.clip(t,u[0],u[-1]))**2)
    residual = np.vstack(diffs)
    p = np.vstack(penalty)
    dy = residual.mean(0)
    rss = ((residual-dy)**2+p).sum(axis=0)
    n = len(x)
    if trim:
        if n<6:
            raise ValueError("Need at least six observations for trimming")
        # Exact least-squares cost of dropping each point in turn, then
        # refitting the common vertical shift. Group assignment stays fixed.
        rss = rss-p-(residual-dy)**2*n/(n-1)
        dy = (n*dy-residual)/(n-1)
        n -= 1
    loss = np.sqrt(np.maximum(rss,0)/n).ravel()
    # Identical repeated lights can give exactly tied deletions.
    j = np.round(loss**2,13).argmin()
    dropped = int(order[j//len(dx)]) if trim else -1
    q = np.stack([dy+.5*dx,dy-.5*dx],axis=-1).reshape(-1,2)
    plausible = loss<=loss[j]+.003
    span = np.ptp(q[plausible],axis=0).max()
    small = min(split-(trim and j//len(dx)<split),len(x)-split-(trim and j//len(dx)>=split))
    ok = loss[j]<=.010 and span<=.06 and small>=2
    return np.exp(q[j]),loss[j],span,split,bool(ok),dropped
