"""Single-frame scale tests. No training from captures and no adjustment to pixel gains."""
import numpy as np
from native_cal import unit,check
from warm_native import NativeLamp,planck,inverse_base,rebuild,limited
from method import mat


def split(n):
    a = np.asarray(n,float)
    if a.shape[-1]!=3:
        raise ValueError('Expected three sensor channels')
    r,b = np.moveaxis(np.log(unit(a)[...,[0,2]]),-1,0)
    return r-b,(r+b)*.5


def project(axis,level,mired,n):
    """Fit R/B, then measure geometric mean R/G and B/G relative to that locus."""
    if np.any(np.diff(axis)<=0):
        raise ValueError('Non-monotone reference path')
    x,y = split(n)
    z = np.interp(x,axis,mired)
    scale = np.exp(y-np.interp(x,axis,level))
    return 1e6/z,scale,(axis[0]<=x)&(x<=axis[-1])


def direct(cm,nm,xyz):
    check(cm)
    m = np.arange(100.,551.)
    k = 1e6/m
    path = np.einsum('ijk,ik->ij',mat(cm,k),planck(nm,k)@xyz)
    return (*split(path),m)


def scale_vector(a):
    if not np.isfinite(a) or a<=0:
        raise ValueError('Non-positive scale')
    return np.array([a,1.,a])


def bounds(points,n):
    """Find all g for which (R/G,B/G) divided by g is in a mixture hull.

    Scale points to G=1. Mixtures are convex with green-flux weights. Intersect
    the observed ray with the hull by testing pairs of points and exact hits.
    """
    p = unit(np.asarray(points,float))[:,[0,2]]
    v = unit(np.asarray(n,float))[[0,2]]
    cross = p[:,0]*v[1]-p[:,1]*v[0]
    eps = 1e-12
    left,right = np.flatnonzero(cross < -eps),np.flatnonzero(cross > eps)
    hits = list(p[abs(cross)<=eps,0])
    if len(left) and len(right):
        a,b = cross[left,None],cross[None,right]
        hit = (b*p[left,None,0]-a*p[None,right,0])/(b-a)
        hits.extend(hit.ravel())
    if not hits:
        return None
    return v[0]/max(hits),v[0]/min(hits)


def smallest(interval,margin=.02):
    """Leave the portion explainable by model lights or a log-ratio tolerance."""
    if interval is None:
        return 1.
    lo,hi = interval
    if not 0<lo<=hi or margin<0:
        raise ValueError('Invalid scale range')
    return float(np.clip(1.,lo*np.exp(-margin),hi*np.exp(margin)))


class Scale:
    def __init__(self,cm,shared,extra):
        self.cm = cm
        self.lamp = NativeLamp(cm,shared)
        self.native = direct(cm,*shared[:2])
        path = self.lamp.path
        self.spectral = path[:,0]-path[:,1],path.mean(axis=1),self.lamp.mired
        # Both smooth hypotheses, with a broad grid for unlabelled warm lights.
        nm,_,basis = shared[:3]
        lights = np.vstack([basis,extra,planck(nm,np.arange(2000.,10001.,100.))])
        self.points = np.vstack([unit(lights@s) for s in self.lamp.curves])

    def estimate(self,n):
        k,g,ok = project(*self.spectral,n)
        interval = bounds(self.points,n)
        return k,float(g) if ok else 1.,interval,smallest(interval)

    def matrix(self,nominal,n,f,a=1.):
        # Use a common calibration basis for both lookup whites. The pixel
        # division is (raw / d) / (f / d) = raw / f and remains unchanged.
        d = scale_vector(a)
        base = inverse_base(self.cm,nominal,f/d)
        t,_ = limited(self.lamp,n/d,base)
        return rebuild(base,self.lamp.predict(f/d),t)


def consensus(model,scene,reported):
    """Stress trial. Require both estimates outside the mixture range on the same side.

    The reported neutral can also be the scene fallback. They need not be independent.
    The weight is a heuristic that tests an assumption of continuous light.
    """
    from warm_native import fade
    gaps = []
    for n in (scene,reported):
        _,g,interval,_ = model.estimate(n)
        if interval is None:
            return 1.
        gaps.append(np.log(smallest(interval,0.)))
    if gaps[0]*gaps[1]<=0:
        return 1.
    weight = fade(min(abs(x) for x in gaps),.02,.10)
    return float(model.estimate(scene)[1]**weight)


def reference(model,white,light):
    """Positive control only. Requires a neutral under an independently known spectrum.

    Return a common factor and an R/B inconsistency. No production assumption that
    a real sensor or lamp meets this model. One row multiplier is the hypothesis.
    """
    a,b = split(white)
    expected = np.array([split(light@curve) for curve in model.lamp.curves]).mean(axis=0)
    return float(np.exp(b-expected[1])),abs(a-expected[0])
