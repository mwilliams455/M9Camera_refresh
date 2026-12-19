"""Offline per-calibration estimation of a common R and B scale relative to green.

Use each independent occasion once. No render, skin sample, historic chart term,
device name, scene label or manual temperature enters the unlabelled fits.
"""
import numpy as np
from scale_native import split,project,scale_vector
from native_cal import unit
from start_white import projections
from estimator import evaluate,target


def band(k):
    return np.searchsorted([3800.,5500.],k,side='right')


def centres(x,groups):
    values,groups = np.asarray(x),np.asarray(groups)
    if len(groups)!=len(values) or not len(groups) or not np.isfinite(values).all():
        raise ValueError('Invalid observations')
    return np.array([np.median(values[groups==g],axis=0) for g in np.unique(groups)])


def median(x,groups):
    return np.median(centres(x,groups),axis=0)


def coverage(k,groups):
    b = band(k)
    return [len(np.unique(np.asarray(groups)[b==i])) for i in range(3)]


def allowed(k,groups):
    warm,_,cool = coverage(k,groups)
    return min(warm,cool)>=3 and len(np.unique(groups))>=6


def daylight(k):
    return np.clip((np.asarray(k)-4000.)/1000.,0.,1.)


def daylight_offset(model,d65):
    # Predicted D65 departure from the smooth path at matched R/B.
    z = np.array([np.log(unit(d65@s)) for s in model.lamp.curves])
    _,g,valid = project(*model.spectral,np.exp(z.mean(0)))
    if not valid:
        raise ValueError('Cannot locate D65')
    return float(np.log(g))


def fit(k,logg,groups,offset):
    """Compare two constant hypotheses with a fitted slope and the identity.

    The slope uses median pairwise slopes between distinct occasions. Fit
    diagnostic coefficients even when coverage is poor, but mark that separately.
    """
    k,logg,groups = map(np.asarray,(k,logg,groups))
    if k.shape!=logg.shape or k.ndim!=1 or np.min(k)<=0:
        raise ValueError('Bad light coordinates')
    r = logg-daylight(k)*offset
    t = 1e6/k
    xy = centres(np.stack([t,r],axis=1),groups)
    i,j = np.triu_indices(len(xy),1)
    dx,dy = (xy[j]-xy[i]).T
    use = abs(dx)>=50.
    slope = np.median(dy[use]/dx[use]) if use.any() else 0.
    level = median(r,groups)
    intercept = median(r-slope*(t-200.),groups)
    return dict(off=(0.,0.),smooth=(median(logg,groups),0.),fixed=(level,0.),
                slope=(intercept,slope))


def predict(coef,k):
    # Clip the varying model to a common A-D65 range. Zero slope is constant.
    u = np.clip(1e6/np.asarray(k),1e6/6504.,1e6/2856.)
    return np.exp(coef[0]+coef[1]*(u-200.))


def white(model,neutrals):
    k,g,ok = project(*model.spectral,np.asarray(neutrals))
    if not np.all(ok):
        raise ValueError('Outside spectral range')
    return k,np.log(g)


def auto(cm,lookup,source,raw,bv,d,route,normalise):
    """Hold calibration fixed for this frame and run the project's M9 no-flash Auto."""
    p,w,_ = projections(cm,source/d,lookup,normalise)[route]
    pre,final,labels = evaluate((raw/d)@p.T,bv)
    def back(pos):
        return unit(np.linalg.solve(p,target(*pos)))*d
    return back(pre),back(final),w,pre!=final,labels,w/target(*final)


def matrix(model,nominal,n,f,d):
    # Both whites belong to the calibrated basis. Pixel and final-white
    # divisions cancel, so this never smuggles a tint into balanced pixels.
    return model.matrix(nominal,n/d,f/d)
