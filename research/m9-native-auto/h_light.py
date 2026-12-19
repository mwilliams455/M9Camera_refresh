"""Keep the observer white fixed while changing the spectrum behind it."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from h_test import common,external,td0,trials,DATA,table
from warm_native import planck


def controls(led,nm,xyz):
    k = td0(led@xyz)[0]
    z,t = led[k<3500],k[k<3500]
    assert len(z)==80
    wave = np.arange(380,741)
    w = np.maximum(1.-abs(wave[:,None]-nm)/10.,0.)
    w[[0,-1]] *= .5
    b = planck(wave,t)@w
    b /= b@xyz[:,1:2]
    assert np.max(abs(td0(b@xyz)[0]-t))<1.1
    # Also match tint. Apply a smooth, positive, quadratic-in-log-power
    # tilt to each broad source, solving its three coefficients for XYZ.
    v = (nm-550.)/200.
    p = np.stack((v**0,v,v**2),axis=-1)
    a = b.copy()
    for _ in range(8):
        j = xyz.T@(a[:,:,None]*p)
        c = np.linalg.solve(j,((z-a)@xyz)[...,None])
        a *= np.exp((p@c)[...,0])
    assert np.min(a)>=0 and np.max(abs((z-a)@xyz))<1e-12
    return dict(LED=z,kelvin=b,xyz=a)


def run(args):
    data = common(args.spectra)
    _,led,_,_,palette = external(args.lights,data)
    pool = controls(led,*data[:2])
    lights = [(label,z) for label,values in pool.items() for z in values]
    acc = defaultdict(lambda:defaultdict(list))
    for bank,model,group,name,wb,a in trials(args,data,lights,palette):
        acc[bank,name,wb][group].append(a)
    for key,groups in sorted(acc.items()):
        for control in ('kelvin','xyz'):
            for i,kind in enumerate(('skin','colour','grey')):
                l,b = (np.stack(groups[k])[:,:,i] for k in ('LED',control))
                dl,db = l[:,1]-l[:,0],b[:,1]-b[:,0]
                row = dict(zip('bank target wb'.split(),key),control=control,area=kind,n=len(l))
                row.update(ledOn=l[:,0].mean(),ledOff=l[:,1].mean(),broadOn=b[:,0].mean(),
                           broadOff=b[:,1].mean(),ledChange=dl.mean(),broadChange=db.mean(),
                           ledBetter=int((dl<-1e-7).sum()),broadBetter=int((db<-1e-7).sum()),
                           bothBetter=int(((dl<-1e-7)&(db<-1e-7)).sum()),
                           ledBetterBroadTie=int(((dl<-1e-7)&(abs(db)<=1e-7)).sum()),
                           broadBetterLedTie=int(((db<-1e-7)&(abs(dl)<=1e-7)).sum()),
                           onlyLed=int(((dl<-1e-7)&(db>1e-7)).sum()),
                           onlyBroad=int(((db<-1e-7)&(dl>1e-7)).sum()))
                yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra','lights'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'h_light.csv',list(run(args)),args.write is not None)
