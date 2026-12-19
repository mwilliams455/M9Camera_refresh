"""Conditional tungsten response from a pair of effective colour matrices and one neutral.

Only the matrix pair and RAW white depend on the sensor. The observer, illuminants,
nominal target and reflectances are shared. This never selects white balance.
"""
import numpy as np
from native_cal import unit,check
from blue_native import Response,estimate,constrained,project,relative_blue
from method import mat,solve
from transfer import balanced


def planck(nm,k):
    nm = np.asarray(nm,float)
    return (nm/550.)**-5/np.expm1(1.438776877e7/nm/np.asarray(k)[...,None])


def fit(s,target,z,samples):
    x = samples@project(s,z)
    y = samples@project(target,z)
    return constrained(x,y,np.r_[np.ones(6),np.sqrt(3.),np.sqrt(3.)]/x[:,1])


def fade(x,low,high):
    u = np.clip((x-low)/(high-low),0,1)
    return u*u*(3-2*u)


def confidence(k,gap):
    """Exploratory blend. Gap is Euclidean distance in natural log ratios."""
    if not np.isfinite([k,gap]).all() or k<=0 or gap<0:
        raise ValueError('Bad lamp projection')
    return fade(k,2000,2200)*(1-fade(k,2856,3250))*(1-fade(gap,.01,.03))


def point(n):
    n = np.asarray(n,float)
    if n.shape!=(3,):
        raise ValueError('Expected one RAW white')
    return np.log(unit(n)[[0,2]])


def nearest(path,mired,p):
    """Project onto segments in log R/G, log B/G. Interpolate reciprocal K."""
    v = np.diff(path,axis=0)
    length2 = (v*v).sum(axis=1)
    if length2.min()<=1e-20:
        raise ValueError('Degenerate native locus')
    u = np.clip(((p-path[:-1])*v).sum(axis=1)/length2,0,1)
    error = np.linalg.norm(path[:-1]+u[:,None]*v-p,axis=1)
    i = np.argmin(error)
    m = mired[i]+u[i]*(mired[i+1]-mired[i])
    return 1e6/m,error[i]


class NativeLamp:
    def __init__(self,cm,shared):
        check(cm)
        self.nm,xyz,lamps,self.target,self.samples = shared
        penalties = (.15,.60)
        self.previous = Response(cm,shared,penalties)
        self.curves = [estimate(cm,xyz,lamps[:2],self.nm,p) for p in penalties]
        self.mired = np.arange(100.,551.)
        grid = planck(self.nm,1e6/self.mired)
        self.path = np.mean([np.log(unit(grid@s)[:,[0,2]]) for s in self.curves],axis=0)

    def locate(self,n):
        k,d = nearest(self.path,self.mired,point(n))
        return k,d,confidence(k,d)

    def under(self,z):
        return np.mean([fit(s,self.target,z,self.samples) for s in self.curves],axis=0)

    def predict(self,n):
        k,d,w = self.locate(n)
        old = self.previous.predict(n)
        if w==0:
            return old
        return old+w*(self.under(planck(self.nm,k))-old)


def inverse_base(cm,nominal,f):
    """Alternative to a device ForwardMatrix for the strict two-matrix test."""
    k,_,sensor = solve(cm,unit(f))
    return balanced(mat(nominal,k)@np.linalg.inv(sensor),f)


def rebuild(base,rg,blue):
    """No prior fitted F. Keep the base share of R,G and replace B minus G."""
    return relative_blue((2*rg+base)/3,blue)


def limited(lamp,n,base):
    """Bound the B-G displacement by the disagreement of the two smooth fits.

    Return a blue response proposal and its base fraction. The spread is an
    exploratory sensitivity check, with no probabilistic interpretation.
    """
    k,_,w = lamp.locate(n)
    response = lamp.predict(n)
    if w==0:
        return response,0.
    z = planck(lamp.nm,k)
    lo,hi = [fit(s,lamp.target,z,lamp.samples) for s in lamp.curves]
    def bg(m):
        return m[2]-m[1]
    offset = base-(lo+hi)/2
    distance = np.linalg.norm(bg(offset))
    spread = np.linalg.norm(bg(hi-lo))/2
    fraction = w*min(1/3,spread/max(distance,1e-15))
    assert fraction*distance<=w*spread+1e-12
    return response+fraction*offset,fraction


def ratio_trial(lamp,n):
    """Diagnostic only. Assign the entire common log-ratio residual to green scale."""
    p = point(n)
    axis = lamp.path[:,0]-lamp.path[:,1]
    if np.any(np.diff(axis)<=0):
        raise ValueError('Ambiguous R/B projection')
    q = p[0]-p[1]
    m = np.interp(q,axis,lamp.mired)
    k = 1e6/m
    expected = np.array([np.interp(m,lamp.mired,col) for col in lamp.path.T])
    scale = np.exp(np.mean(p-expected))
    w = confidence(k,0.) if axis[0]<=q<=axis[-1] else 0.
    old = lamp.previous.predict(n)
    response = old+w*(lamp.under(planck(lamp.nm,k))-old) if w else old
    return response,k,scale,w
