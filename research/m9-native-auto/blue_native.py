"""Estimate a neutral-preserving blue row from native calibration and one fixed target.

This module has no device catalogue, stored white observations, historic H matrix,
scene tags, skin masks, reference camera colours from the scene or per-model fit.
The shared nominal KAF target and spectral stimuli are supplied at construction.
"""
import numpy as np
from native_cal import check,unit


def estimate(cm,xyz,lights,nm,penalty,bandwidth=40.):
    """One nonnegative smooth spectral approximation, not a measured sensitivity."""
    from scipy.optimize import nnls
    check(cm)
    width = len(nm)
    # Effective colour matrices map XYZ to camera RGB in D65, A order.
    basis = np.exp(-.5*((nm[:,None]-nm)/bandwidth)**2)
    basis = np.vstack([np.ones(width)*12,basis])
    lights = lights/(lights@xyz[:,1:2])
    stimuli = basis*lights[:,None,:]
    goal = stimuli@xyz@cm.transpose(0,2,1)
    goal = goal/(goal[:,0:1,1:2]/12)
    # Solve simultaneously for three curves and the unknown relative level of A.
    response = np.kron(np.eye(3),np.vstack(stimuli))
    eye = np.eye(width)
    reg = penalty*np.vstack([np.diff(eye,n=2,axis=0),.25*eye[[0,-1]],.02*eye])
    design = np.vstack([response,np.kron(np.eye(3),reg)])
    rhs = np.zeros((2,len(design)))
    for i in range(2):
        piece = np.zeros_like(goal)
        piece[i] = goal[i]
        rhs[i,:goal.size] = np.vstack(piece).T.ravel()
    fit = nnls(np.column_stack([design,-rhs[1]]),rhs[0],maxiter=3000)[0]
    curves = fit[:-1].reshape(3,width).T
    if fit[-1]<=0 or (curves.sum(axis=0)<=0).any():
        raise ValueError('Unusable reference calibration')
    return curves


def project(response,light):
    z = response*light[:,None]
    return z/z.sum(axis=0)


def constrained(x,y,weights):
    """Least squares in the two free channel differences, exactly preserving greys."""
    w = weights[:,None]
    signal = (x[:,:2]-x[:,2:])*w
    if np.linalg.cond(signal)>1e4:
        raise ValueError('Unsupported colour basis')
    a = np.linalg.lstsq(signal,(y-x[:,2:])*w,rcond=None)[0].T
    return np.column_stack([a,1.-a.sum(axis=1)])


class Response:
    def __init__(self,cm,common,penalties=(.15,.60),width=40.):
        nm,xyz,lights,target,training = common
        if training is None:
            training = np.exp(-.5*((nm[:,None]-nm)/40.)**2)
            patches = False
        else:
            if training.shape!=(8,len(nm)):
                raise ValueError('Expected the eight common reflectances')
            patches = True
        self.fits = []
        self.patches = []
        for penalty in penalties:
            s = estimate(cm,xyz,lights[:2],nm,penalty,width)
            locations,models,examples = [],[],[]
            for lamp in lights:
                x = training@project(s,lamp)
                y = training@project(target,lamp)
                weights = np.r_[np.ones(6),np.sqrt(3.),np.sqrt(3.)]/x[:,1] if patches else np.ones(len(x))
                locations.append(np.log(unit(lamp@s)[[0,2]]))
                models.append(constrained(x,y,weights))
                examples.append((x,y,weights))
            self.fits.append((np.array(locations),np.array(models)))
            self.patches.append(examples)

    def predictions(self,white):
        point = np.log(unit(np.asarray(white,float))[[0,2]])
        proposals = []
        for locations,models in self.fits:
            w = 1./(((locations-point)**2).sum(axis=1)+1e-15)
            proposals.append(np.tensordot(w/w.sum(),models,axes=1))
        return np.array(proposals)

    def ratio_fit(self,white,base):
        # Approximate target B/G for a known fixed green row. No pixel division.
        point = np.log(unit(np.asarray(white,float))[[0,2]])
        rows = []
        for (locations,_),samples in zip(self.fits,self.patches):
            w = 1./(((locations-point)**2).sum(axis=1)+1e-15)
            estimates = []
            for x,y,weights in samples:
                green = x@base[1]
                if min(green.min(),y[:,1].min())<=0:
                    raise ValueError('Invalid training green')
                wanted = green*(y[:,2]/y[:,1])
                # Weight residuals in B/G units while preserving the patch weights.
                estimates.append(constrained(x,wanted[:,None],weights*x[:,1]/green)[0])
            rows.append(np.average(estimates,axis=0,weights=w))
        out = base.copy()
        out[2] = np.mean(rows,axis=0)
        return out

    def predict(self,white):
        return self.predictions(white).mean(axis=0)


def relative_blue(base,response,amount=1.):
    """Keep both existing R and G. Predict only the B minus G difference."""
    base = np.asarray(base,float)
    response = np.asarray(response,float)
    if base.shape!=(3,3) or response.shape!=(3,3) or not 0.<=amount<=1.:
        raise ValueError('Expected two 3 by 3 matrices and a fraction')
    if any(not np.isfinite(m).all() or abs(m.sum(axis=1)-1.).max()>1e-9
           for m in (base,response)):
        raise ValueError('Expected two balanced matrices')
    out = base.copy()
    out[2] += amount*(base[1]+response[2]-response[1]-base[2])
    return out


def proposals(off,fit,bare,alternatives,synthetic):
    """Locked-white controls. Only the last three also rebuild red and green."""
    t = alternatives.mean(axis=0)
    def row(v):
        z = off.copy()
        z[2] = v
        return z
    rebuilt = (2*t+bare)/3
    return dict(off=off,fitBlue=row(fit[2]),absolute=row(t[2]),
                soft=relative_blue(off,alternatives[0]),firm=relative_blue(off,alternatives[1]),
                half=relative_blue(off,t,.5),relative=relative_blue(off,t),
                generic=relative_blue(off,synthetic),
                rebuilt=rebuilt,native=relative_blue(rebuilt,t),response=t)


def lock_pair(base,response,scene,final):
    """Keep predicted source grey and selected neutral fixed together.

    In coordinates divided by the final white a flat reflector under the estimated
    light has colour scene/final. Orthogonally project the row change away from its
    non-neutral component. Coincident whites already satisfy both constraints.
    """
    adjusted = relative_blue(base,response)
    offset = unit(np.asarray(scene,float))/unit(np.asarray(final,float))
    if offset.shape!=(3,):
        raise ValueError('Expected one pair of whites')
    axis = offset-offset.mean()
    if axis@axis>1e-20:
        adjusted[2] -= axis*((adjusted[2]-base[2])@axis)/(axis@axis)
    assert abs((adjusted-base)@offset).max()<1e-9
    assert abs(adjusted.sum(axis=1)-1).max()<1e-9
    return adjusted
