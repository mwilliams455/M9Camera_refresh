"""One-frame source white and virtual starting white are separate estimates."""
import numpy as np
from estimator import M9, evaluate, target
from method import light, mat, mv, solve
from native_cal import unit

SOURCE = ('reported','median','support','tint','strict','diverse','broad')
MAPS = ('direct','nearest','fixedK','sameRB','outlier')
OFFSETS = {'clean':(0.,0.), 'warm':(-.15,.15), 'cool':(.15,-.15),
           'green':(.05,.05), 'magenta':(-.05,-.05)}


def reports(n):
    return {name:unit(n)*np.exp([a,0.,b]) for name,(a,b) in OFFSETS.items()}


def cluster(raw,n):
    """Simple median and a tighter region. No surface identity or exposure label."""
    x = raw[(raw.min(1)>.01)&(raw.max(1)<.80)]
    if len(x)<60:
        return n,n,0,0.,False,False
    allx = x
    x = x[(abs(np.log(unit(x)/n)).max(1)<=.30)]
    if len(x)<60:
        return n,n,0,0.,False,False
    q = unit(x)
    middle = np.median(q,axis=0)
    keep = abs(np.log(q/middle)).max(1)<=.06
    if not keep.any():
        return middle,n,0,0.,False,False
    low,high = np.percentile(x[keep,1],[10,90])
    distance = abs(np.log(unit(allx)/middle)).max(1)
    diverse = (distance>.15).mean()>=.1
    large = distance<=.12
    broad = large.sum()>=180
    if broad:
        a,b = np.percentile(allx[large,1],[10,90])
        broad = b>=1.5*a
    return middle,np.median(q[keep],axis=0),int(keep.sum()),high/low,diverse,broad


def select(n,group,diff):
    middle,focus,count,span,diverse,broad = group
    # Avoid moving integer block decisions on an unchanged white.
    if abs(middle-n).max()<1e-12:
        middle = n
    if abs(focus-n).max()<1e-12:
        focus = n
    use = count>=60 and span>=1.5
    close = use and abs(diff[0])<=.003
    return {'reported':n,'median':middle,'support':focus if use else n,
            'tint':focus if close else n,'strict':focus if close and count>=180 else n,
            'diverse':focus if close and count>=180 and diverse else n,
            'broad':middle if broad and diverse and abs(diff[1])<=.003 else n}


def choose(cm,n,raw):
    group = cluster(raw,n)
    try:
        d = solve(cm,np.stack([n,group[1],group[0]]))[1]
        return select(n,group,d[1:]-d[0])
    except (ValueError,np.linalg.LinAlgError):
        return {name:n for name in SOURCE}


def prior(t):
    # Same daylight transition as the previous study. A modelling assumption.
    return .003*np.clip((t-4000.)/1000.,0.,1.)


def curve(cm):
    t = 1e6/np.arange(80.,500.01,.25)
    rgb = mv(mat(cm,t),light(t,prior(t)))
    ok = (rgb>0).all(1)
    return t[ok],unit(rgb[ok])


def projections(cm,s,lookup,normalise,solved=None):
    """Native-only mappings from source RAW to virtual M9, corrected in both directions."""
    t,d,c = solve(cm,s) if solved is None else solved
    p = mat(M9,t)@np.linalg.inv(c)
    y = 1. if normalise else (p@s)[1]
    k,z = lookup
    delta = np.log(z/s)
    a = np.argmin((delta**2).sum(1))
    b = np.argmin(abs(delta[:,0]-delta[:,2]))
    point = unit(mat(cm,t)@light(t,prior(t)))
    alternatives = {'direct':(t,s),'nearest':(k[a],z[a]),'fixedK':(t,point),
                    'sameRB':(k[b],z[b]),
                    'outlier':(k[a],z[a]) if abs(d-prior(t))>.010 else (t,s)}
    result = {}
    for name,(temp,native) in alternatives.items():
        m = p if name=='direct' or native is s else (
            mat(M9,temp)@np.linalg.inv(mat(cm,temp))*(native/s)[None,:])
        m = m*(y/(m@s)[1])
        result[name] = (m,unit(m@s),float(temp))
    return result


def decide(raw,bv,p,w):
    pre,final,_ = evaluate(raw@p.T,bv)
    def back(pos):
        return unit(np.linalg.solve(p,target(*pos)))
    return back(pre),back(final),w/target(*final),pre!=final
