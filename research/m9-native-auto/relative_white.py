"""Native-only relative M9 Auto estimates. All source matrices are in cool, warm order."""
import numpy as np
from estimator import M9, evaluate, target
from method import mat
from native_cal import unit, variants
from transfer import pull

# Target constants from the project's 4.16 sensor model, ordered D65 then A.
# No old chart multiplication, reference pixel, source spectrum or phone profile.
KODAK = np.array([[[.479688,-.029797,-.009546],[-.448584,1.168857,.236501],
                   [-.239416,.453425,.717271]],
                  [[.654194,-.076617,-.005291],[-.496707,1.419797,.353481],
                   [-.170281,.417021,1.010125]]])
BASIS = ('original','inputOnly','kodak','whiteOnly','both','kodakPair')


def prepare_relative(cm,n,history=None,normalise=True):
    n = unit(n)
    routes = variants(cm,n,M9,history)
    p,k,_ = routes['base']
    p,k = p[0],k[0]
    q = routes['mid_both'][0][0]
    exposure = 1. if normalise else (p@n)[1]
    p = p*(exposure/(p@n)[1])
    w = unit(p@n)
    q = q*(exposure/(q@n)[1])
    # A third balanced response uses XYZ -> Kodak for colour while retaining
    # the same M9 starting white. All three rows preserve a balanced neutral.
    kodak = mat(KODAK,k)@np.linalg.solve(mat(M9,k),p)
    # Use the same order of operations as swap_matrices. Reassociating
    # near a half-count can move all repetitions of a grey into another bin.
    projections = [m*((anchor@n)/(m@n))[:,None] for anchor in (p,q) for m in (p,q,kodak)]
    assert abs(projections[0]-p).max()<1e-10
    return n,p,w,projections


def predict(prepared,raw,bv=358,extra=False):
    """Estimate start/final gain. Map it back around a single common starting white."""
    n,p,w,proj = prepared
    gains,ends = {},{}
    for name,m in zip(BASIS,proj):
        end = evaluate(raw@m.T,bv)[1]
        ends[name] = end
        gains[name] = unit(m@n)/target(*end)
    # Equal weight per projected white and colour combination. No labels or tuning.
    logs = np.log([gains[k] for k in BASIS])
    gains['mean'] = np.exp(logs.mean(axis=0))
    gains['median'] = np.exp(np.median(logs,axis=0))
    gains['sameStart'] = np.exp(logs[:3].mean(axis=0))
    if extra:
        # Exposure is fixed. Row offsets represent uncertainty in the virtual
        # white, applied to blocks and starting white together.
        for index,key in [(0,'original'),(2,'kodak')]:
            m = proj[index]
            z = raw@m.T
            values = []
            for r,b in ((0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                shift = np.exp(.02*np.array([r,0.,b]))
                end = evaluate(z*shift,bv)[1]
                values.append(np.log(w*shift/target(*end)))
            gains[key+'Sweep'] = np.exp(np.mean(values,axis=0))
    names = tuple(gains)
    # A fixed inverse isolates errors in the requested relative change.
    desired = w/np.stack(list(gains.values()))
    f = (np.linalg.inv(p)@desired.T).T
    f = unit(f)
    assert abs(unit(f@p.T)-desired).max()<1e-10
    assert abs(f[0]-pull(p,target(*ends['original']))).max()<1e-10
    assert abs(f[1]-pull(p,target(*ends['inputOnly']))).max()<1e-10
    return gains,dict(zip(names,f)),ends


def preset(cm,kind,tint=0.):
    """Offline mapping of the project Sunlight and Tungsten xy through native calibration."""
    from method import chromaticity,td0,tilt
    x,y = {'Sunlight':(.3445099,.3569282),'Tungsten':(.4527912,.4062739)}[kind]
    xyz = np.array([x/y,1.,(1.-x-y)/y])
    if tint:
        u,v = chromaticity(xyz)+float(tint)*tilt(td0(xyz)[0])
        xyz = np.array([1.5*u/v,1.,(4-u-10*v)/(2*v)])
        x,y = xyz[:2]/xyz.sum()
    a = (x-.332)/(y-.1858)
    t = -449*a**3+3525*a**2-6823.3*a+5520.33
    return np.floor(1e6*unit(mat(cm,t)@xyz)+.5)/1e6


def historical_tint(cm,observations,kind):
    """Rebuild the two tint bins from the available earlier accepted neutrals."""
    from method import solve,td0
    t,d,_ = solve(cm,observations)
    mired = np.floor(1e6/t+.5)
    offset = np.floor(1e5*(d-.003*np.clip((t-4000)/1000,0.,1.))+.5)/1e5
    bins = []
    for mask in (t>4500,t<=4500):
        if mask.sum()>=3:
            bins.append((np.median(mired[mask]),np.median(offset[mask])))
    if not bins:
        return 0.
    x,y = {'Sunlight':(.3445099,.3569282),'Tungsten':(.4527912,.4062739)}[kind]
    k = td0(np.array([x/y,1.,(1.-x-y)/y]))[0]
    return float(np.clip(np.interp(1e6/k,*zip(*bins)),-.02,.05))
