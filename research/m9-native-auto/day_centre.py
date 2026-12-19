"""Does treating the median of automatically chosen daylight as D65 help?"""
import argparse
from collections import defaultdict
import numpy as np
from day_align import alignment,classify,observe
from day_inputs import common,load,external,library,interpolate
from day_native import Lights,neutral
from day_trials import arguments,TILT
from blue_inputs import validation
from simulate import DATA,table


def centre(model,w,dates,fit):
    chosen = classify(model,w,fit['d'])
    n = len(np.unique(dates[chosen]))
    m = len(np.unique(dates[~chosen]))
    if n<6:
        return None
    x = np.log(w[:,[0,2]])-model.refs[0][3]
    per = np.stack([np.median(x[chosen & (dates==k)],axis=0) for k in np.unique(dates[chosen])])
    mid = np.median(per,axis=0)
    v = neutral(mid[None])[0]
    change = np.max([abs(np.median(np.delete(per,i,0),axis=0)-mid).max() for i in range(n)])
    spread = np.median(abs(per-mid).max(1))
    agree = (chosen==classify(model,w,v)).mean()
    guard = (m>=6 and not fit['edge'] and abs(mid).max()<=.36 and change<=.03
             and spread<=.06 and agree>=.9)
    return dict(d=v,guard=guard,n=n,m=m,change=change,spread=spread,agreement=agree)


def run(args):
    data = common(args.spectra)
    sky,led,_,glass,palette = external(args.lights,data)
    days,templates = library(args.spectra,data)
    skin = validation(args.spectra)[:-25]
    dates = np.array([p.name.split('-')[0] for p in sorted(args.lights.glob('*K.csv'))])
    use = np.isin(dates,np.unique(dates)[::2])
    ledA,ledB = np.split(led[np.random.default_rng(1733).permutation(len(led))],[68])
    acc = defaultdict(list)
    for idx,(bank,cm,s) in enumerate(load(args.spectra)[0].values()):
        model = Lights(cm,data,days,templates)
        for seed in range(6):
            rng = np.random.default_rng(4465+seed)
            ids = rng.choice(len(sky[use]),12,replace=False)
            a = sky[use][ids]
            b = ledA[rng.choice(len(ledA),12,replace=False)]
            c = sky[~use][rng.choice(len(sky[~use]),12,replace=False)]
            g = glass[use][ids]
            warm = interpolate(days,rng.uniform(0,2,12))
            v = ledB[rng.choice(len(ledB),12,replace=False)]
            for label,l,r in [('first',a,b),('second',c,v),('glass',g,b),('warm',warm,b),
                              ('led',v,b),('mixed',.5*(a+v),b)]:
                z = np.vstack([l,r])
                # Use a single simulated block set. Rescaling it after readout
                # exactly translates white, holding the noise realisation fixed.
                w,keep = observe(z,s,np.ones(3),palette,skin,600+seed)
                assert keep.sum()>=12
                for truth,d in [('tilted',TILT),('clean',np.ones(3)),('reverse',TILT[::-1]),
                                ('common',np.array([.8,1.,.8]))]:
                    obs = w[keep]*d
                    visit = np.arange(len(obs))
                    fit = alignment(model,obs,visit)
                    vote = classify(model,obs,fit['d'])
                    f = centre(model,obs,visit,fit)
                    for method,q in [('align',fit['d']),('median',f and f['d']),
                                     ('guard',f['d'] if f and f['guard'] else None)]:
                        e = 100*abs((q if q is not None else np.ones(3))/d-1)
                        acc[bank,truth,label,method].append([e.max(),q is not None,
                            vote[np.arange(len(z))[keep]<12].mean(),vote[np.arange(len(z))[keep]>=12].mean()])
        print('Checked batch',idx+1,flush=True)
    for (bank,truth,label,method),rows in sorted(acc.items()):
        x = np.stack(rows)
        ok = x[:,1]>0
        e = x[:,0]
        yield dict(bank=bank,truth=truth,pool=label,method=method,n=len(x),
                   selected=int(ok.sum()),success=int((ok&(e<=3)).sum()),bad=int((ok&(e>3)).sum()),
                   leftDay=x[:,2].mean(),rightDay=x[:,3].mean(),within3=int((e<=3).sum()),
                   meanPct=e.mean(),p90Pct=np.percentile(e,90))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    args = cli.parse_args()
    table((args.write or DATA)/'day_centre.csv',list(run(args)),args.write is not None)
