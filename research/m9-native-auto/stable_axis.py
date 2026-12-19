"""Can curvature separate the red-blue imbalance from the common scale?"""
from pathlib import Path
from collections import defaultdict
import argparse
import numpy as np
from stable_inputs import sources,known,common,extended,planck
from stable_logs import profiles,records
from stable_native import allowed,daylight
from scale_native import Scale,split,scale_vector
from spectral_inputs import load,literal,sample
from simulate import DATA,table


def extrapolate(x,xp,fp):
    value = np.interp(x,xp,fp)
    # Keep all observations in the profile loss. Linearly extend the end slopes.
    for i,j,side in [(0,1,x<xp[0]),(-1,-2,x>xp[-1])]:
        slope = (fp[j]-fp[i])/(xp[j]-xp[i])
        value[side] += (x[side]-xp[i])*slope
    return value


def scan(path,n,days,offset,bound=.30):
    """Unknown red/blue ratio and unknown common log scale, equal date weights."""
    q,y = split(n)
    axis,level,mired = path
    if np.any(np.diff(axis)<=0) or len(days)!=len(n):
        raise ValueError('Invalid path or occasions')
    delta = np.linspace(-bound,bound,301)
    pred = level+offset*daylight(1e6/mired)
    gaps = y-extrapolate(q[None]-delta[:,None],axis,pred)
    centres = np.stack([np.median(gaps[:,days==d],axis=1) for d in np.unique(days)],axis=1)
    scale = np.median(centres,axis=1)
    # Mean absolute error of date medians after fitting their median.
    loss = np.mean(abs(centres-scale[:,None]),axis=1)
    i = np.argmin(loss)
    d = np.exp([scale[i]+delta[i]/2,0.,scale[i]-delta[i]/2])
    return d,delta[i],loss[150],loss[i],(i in (0,300))


def run(args):
    data = common(args.spectra)
    extra = extended(args.spectra)
    train,_ = sources(args.spectra,data)
    cameras,_,_ = load(args.spectra)
    d55 = sample(literal(args.spectra/'light.py','DATA_ILLUMINANTS_CIE')['D55'])
    warm = planck(data[0],3200.)
    novel = np.stack([warm,d55])
    lamps = []
    for (i,dates,model,k,r,offset),(j,t,n,cm) in zip(profiles(args.logs,args.spectra),
                                                  records(args.logs),strict=True):
        assert i==j and np.array_equal(dates,t)
        if not allowed(k,dates):
            continue
        for width in (.15,.30,.45):
            d,delta,base,err,hit = scan(model.spectral,n,dates,offset,width)
            folds = [scan(model.spectral,n[dates!=day],dates[dates!=day],offset,width)
                     for day in np.unique(dates)]
            lamps.append(dict(stream=i,limit=width,n=len(folds),red=d[0],blue=d[2],
                              delta=delta,fixedLoss=base,fittedLoss=err,boundary=int(hit),
                              foldsAtLimit=sum(q[-1] for q in folds),
                              deltaMin=min(q[1] for q in folds),deltaMax=max(q[1] for q in folds)))
    yield 'axis',lamps
    from stable_native import daylight_offset
    acc = defaultdict(list)
    for bank,cm,s in cameras.values():
        model = Scale(cm,data,extra)
        offset = daylight_offset(model,data[2][0])
        for label,d in [('clean',np.ones(3)),('common',scale_vector(.8)),
                        ('tilted',np.array([.74,1.,.86]))]:
            for group,z in train.items():
                n = (z@s)*d
                fit,delta,base,err,hit = scan(model.spectral,n,np.arange(len(n)),offset)
                acc[bank,label,group].append((fit,d,hit))
            for name,training in [('warmOnly',novel[:1]),('dayOnly',novel[1:]),('independent',novel)]:
                fit = known(model,(training@s)*d,training)
                acc[bank,label,name].append((fit,d,False))
    rows = []
    for (bank,truth,method),items in sorted(acc.items()):
        fits,d,hit = zip(*items)
        rel = np.stack(fits)/np.stack(d)
        err = 100*abs(rel-1).max(1)
        rows.append(dict(bank=bank,truth=truth,method=method,n=len(d),boundary=sum(hit),
                    errorPct=err.mean(),maxErrorPct=err.max(),
                    ratioErrorPct=100*abs(rel[:,0]/rel[:,2]-1).mean()))
    yield 'axis_test',rows


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--logs',type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('stable_'+name+'.csv'),rows,args.write is not None)
