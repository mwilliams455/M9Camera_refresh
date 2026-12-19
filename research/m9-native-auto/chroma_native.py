"""Compare native balanced colour and RAW colour spread to light hypotheses.

No frame history, named devices, chart correction, known surface labels or M9 look
enter the detector. It can also be evaluated with a simulated capture transform.
"""
import numpy as np
from blue_native import constrained,project
from scale_native import split,planck
from native_cal import unit

XYZ_RGB = np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],
                    [.0556434,-.2040259,1.0572252]])
BRADFORD = np.array([[.8951,.2664,-.1614],[-.7502,1.7135,.0367],[.0389,-.0685,1.0296]])


def normal(m):
    m = np.asarray(m,float)
    sums = m.sum(axis=-1,keepdims=True)
    if m.shape[-2:]!=(3,3) or (sums<=0).any() or not np.isfinite(m).all():
        raise ValueError('Bad transform')
    return m/sums


def srgb(w):
    dst = np.array([.95047,1.,1.08883])
    adapt = np.linalg.solve(BRADFORD,((BRADFORD@dst)/(BRADFORD@unit(w)))[:,None]*BRADFORD)
    return XYZ_RGB@adapt


def ccm(s,z,xyz,palette):
    """Idealised white-preserving fit. The actual ISP objective is unknown."""
    w = z@xyz
    observer = z[:,None]*xyz/w[1]@srgb(w).T
    observer /= observer.sum(axis=0)
    x = palette@project(s,z)
    return constrained(x,palette@observer,np.ones(len(x)))


def spread(rgb):
    """Shape and RMS radius of centred log chromaticities, independent of gains."""
    a = np.log(unit(rgb)[...,[0,2]])
    a -= a.mean(axis=-2,keepdims=True)
    cov = a.swapaxes(-1,-2)@a/a.shape[-2]
    trace = np.trace(cov,axis1=-2,axis2=-1)
    return cov/np.maximum(trace[...,None,None],1e-20),np.sqrt(trace)


def basis(nm):
    x = nm[:,None]-nm
    peaks = np.vstack([np.exp(-.5*(x/b)**2) for b in (20.,40.,80.)])
    return .08+.84*np.vstack([peaks,1-peaks])


def signature(curves,z,xyz,palette):
    t = np.mean([ccm(s,z,xyz,palette) for s in curves],axis=0)
    r = np.mean([spread(palette@project(s,z))[0] for s in curves],axis=0)
    return t,r


def distance(a,b):
    return np.linalg.norm(a-b,axis=(-2,-1))


def nearest(a,items):
    return np.argmin(distance(np.asarray(a)[...,None,:,:],items),axis=-1)


class Library:
    """Match only lamps close in R/B. Always include a smooth alternative."""
    def __init__(self,model,data,extra):
        self.model = model
        self.nm,self.xyz,lights = data[:3]
        self.curves = model.lamp.curves
        self.palette = basis(self.nm)
        zs = np.vstack([lights,extra])
        self.xy = np.mean([np.stack(split(zs@s),axis=-1) for s in self.curves],axis=0)
        self.c,self.r = map(np.stack,zip(*(self.at(z) for z in zs)))

    def at(self,z):
        return signature(self.curves,z,self.xyz,self.palette)

    def options(self,n,window=.08):
        k,g,inside = self.locate(n)
        axis,level = split(n)
        idx = np.flatnonzero(abs(self.xy[:,0]-axis)<=window)
        t,r = self.at(planck(self.nm,k))
        return (np.r_[g,np.exp(level-self.xy[idx,1])],
                np.concatenate([t[None],self.c[idx]]),np.concatenate([r[None],self.r[idx]]),inside)

    def locate(self,n):
        from scale_native import project as locate
        return locate(*self.model.spectral,n)


def choose(options,transform,rgb):
    """Correction gate for a material deficit. Never use the phone CCM as a look."""
    g,c,r,inside = options
    shape,width = spread(rgb)
    i = nearest(normal(transform),c)
    j = nearest(shape,r)
    # Only act on low scales. Require colour diversity for any RAW vote.
    a = np.where(inside & (g[i]<.9),g[i],1.)
    b = np.where(inside & (width>.06) & (g[j]<.9),g[j],1.)
    agree = (a<1)&(b<1)&(abs(np.log(a/b))<=.04)
    both = np.where(agree,np.sqrt(a*b),1.)
    contrast = np.where((g>=.9).any() & (np.max(g) >= both*1.1),both,1.)
    return dict(ccm=a,raw=b,both=both,contrast=contrast),i,j,width
