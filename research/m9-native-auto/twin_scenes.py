"""Unlabelled scene sequences for testing whether the pair search can identify A and D65."""
from collections import defaultdict
import argparse
from pathlib import Path
import numpy as np
from stable_inputs import sources,common,extended
from spectral_inputs import load,surfaces,SCENE_SKIN
from native_cal import unit
from scale_native import Scale,scale_vector
from twin_native import anchors,diagonal,logrb,observe,methods,template
from simulate import DATA,table

DRAWS = 12
TILT = np.array([.74,1.,.86])


def decks(root,data):
    mixed = sources(root,data)[0]['mixed']
    a,d = data[2][1::-1]
    distract = mixed[~np.isclose(mixed,d).all(1)]
    assert len(distract)==14
    # Use the same number of captures, and the same other lights, either way.
    # Two more Planckian lights take the place of the reference pair.
    from scale_native import planck
    missing = np.vstack([planck(data[0],np.array([3200.,7200.])),distract])
    exact = np.vstack([a,d,distract])
    assert not np.isclose(missing[:,None,:],exact[None,:2,:]).all(2).any()
    return dict(present=exact,missing=missing)


def draw(nm,skin,s,lights,d,seed,jitter=0.):
    # Four independent visits under each lamp. Shuffle before matching.
    rng = np.random.default_rng(4300+seed)
    ids = rng.permutation(np.repeat(np.arange(len(lights)),4))
    days = np.arange(len(ids))
    zs = lights[ids]
    if jitter:
        # Independent smooth spectral drift per occasion, with fixed RAW noise draws.
        basis = np.stack([(nm-550.)/140.,np.exp(-.5*((nm-540.)/52.)**2)])
        drift = np.random.default_rng(95500+seed).normal(0,jitter,(len(zs),2))
        zs = zs*np.exp(drift@basis)
    white = unit(zs@s)*d
    prior = white*np.exp(rng.normal(0,.035,white.shape)*[1,0,1])
    kernel = np.exp(-.5*((np.arange(360,761,50)[:,None]-nm)/31.)**2)
    kernel /= kernel.sum(0)
    kinds = rng.integers(0,4,len(ids))
    obs = []
    # Random surfaces and exposure. The white point is not known to the matcher.
    for n,z,kind in zip(prior,zs,kinds):
        x = rng.uniform(.04,.92,(240,len(kernel)))@kernel
        if kind==1:
            x[:150] = skin[rng.integers(0,len(skin),150)]
        if kind==2:
            x[:168] = rng.uniform(.12,.70,(168,1))+.035*x[:168]
        if kind==3:
            x[:168] = .05+.60*np.exp(-.5*((nm-rng.uniform(460,610))/50.)**2)
        count = (85,65,0,0)[kind]
        if count:
            x[-count:] = rng.uniform(.13,.80,(count,1))
        rgb = x@(z[:,None]*s*d)/(z@s)[1]
        rgb *= rng.uniform(.18,1.45,(len(rgb),1))*rng.uniform(.25,1.25)
        noisy = np.clip(rgb+rng.normal(size=rgb.shape)*np.sqrt(1e-7+rgb*2e-6),0,1)
        obs.append(observe(n,noisy))
    return obs,days,ids,white


def benchmark(model,shape,nm,skin,s,lights,d,seed):
    obs,days,ids,white = draw(nm,skin,s,lights,d,seed)
    result = methods(model.cm,obs,days,shape)
    # Diagnostics. Only these controls have access to the true white or labels.
    ref = anchors(model.cm)
    true = logrb(white)
    for name,x in [('known',true),('labelled',np.array([o['raw'] for o in obs]))]:
        centre = np.stack([np.median(x[ids==i],axis=0) for i in (0,1)])
        result[name] = dict(d=diagonal((centre-ref).mean(0)),pair=None,ready=False,gap=0.)
    oracle = [dict(o,reported=v) for o,v in zip(obs,true)]
    from twin_native import match
    result['perfectWhite'] = match(ref,oracle,days,'reported')
    return result,ids


def run(args):
    data = common(args.spectra)
    pool = decks(args.spectra,data)
    extra = extended(args.spectra)
    cams = load(args.spectra)[0]
    skin = surfaces(args.spectra)[SCENE_SKIN]
    acc = defaultdict(list)
    for idx,(bank,cm,s) in enumerate(cams.values()):
        model = Scale(cm,data,extra)
        shape = template(model,data)
        for family,lights in pool.items():
            for truth,d in [('tilted',TILT),('clean',np.ones(3))]:
                for seed in range(DRAWS):
                    results,ids = benchmark(model,shape,data[0],skin,s,lights,d,seed)
                    for key,item in results.items():
                        if item is None:
                            raise ValueError('No exploratory pair')
                        if item['pair'] is None and family!='present':
                            continue
                        hit = family=='present' and item['pair'] is not None and tuple(ids[list(item['pair'])])==(0,1)
                        q = item['d']
                        err = 100*(q/d-1)
                        worst = abs(err).max()
                        equal = 100*abs(scale_vector(np.sqrt(q[0]*q[2]))/d-1).max()
                        acc[bank,family,truth,key].append([worst,err[0],err[2],hit,item['ready'],
                                                          item['gap']<=.03,equal])
        print('Tested model',idx+1,flush=True)
    for (bank,family,truth,method),values in sorted(acc.items()):
        worst,r,b,hit,ready,near,equal = np.array(values).T
        labelled = method in ('known','labelled')
        yes = ready.astype(bool)
        yield dict(bank=bank,lights=family,truth=truth,method=method,n=len(worst),
                   meanPct=worst.mean(),medianPct=np.median(worst),p90Pct=np.percentile(worst,90),
                   redAbsPct=abs(r).mean(),blueAbsPct=abs(b).mean(),within3=int((worst<=3).sum()),
                   exactPair=int(hit.sum()) if family=='present' and not labelled else '',
                   close=int(near.sum()) if not labelled else '',accepted=int(ready.sum()) if not labelled else '',
                   badAccepted=int((yes & (worst>3)).sum()) if not labelled else '',
                   closeBad=int(((near>0)&(worst>3)).sum()) if not labelled else '',
                   commonPct=equal.mean())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'twin_scenes.csv',list(run(args)),args.write is not None)
