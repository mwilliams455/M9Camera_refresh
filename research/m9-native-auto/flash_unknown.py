"""Can a constant unknown emitter constrain unknown ambient lights over repeat visits?"""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from scale_native import Scale,planck
from stable_inputs import common,extended,sources
from spectral_inputs import load
from native_cal import unit
from flash_inputs import lamps,readings,LEDS,TILT
from flash_native import isolate,known_white
from simulate import DATA,table


def solve(pairs,flashes,lights):
    """Only the two RAW measurements and predicted white libraries enter."""
    amb,add = [],[]
    for off,on in pairs:
        f = isolate(off,on)
        if f is None or not f['good']:
            return None
        amb.append(np.median(np.log(unit(off)),axis=0))
        add.append(np.log(f['white']))
    if np.ptp(add,axis=0).max()>.02:
        return None
    f = np.mean(add,axis=0)-np.log(flashes)
    a = np.stack(amb)[:,None,:]-np.log(lights)
    # A true ambient/flash pairing implies the same translation per channel.
    dist = np.linalg.norm(a[:,None]-f[None,:,None],axis=3)
    best = dist.argmin(2)
    fit = a[np.arange(len(amb))[:,None],best]
    loss = np.sqrt((dist.min(2)**2).mean(0))
    win = loss.argmin()
    shift = .5*(f+fit.mean(0))
    rivals = shift[loss<=loss[win]+.01]
    confident = loss[win]<=.03 and np.ptp(rivals,axis=0).max()<=.04
    return np.exp(shift[win]),win,confident


def run(args):
    data = common(args.spectra)
    nm,xyz = data[:2]
    extra = extended(args.spectra)
    lights = lamps(args.spectra)
    bank = np.stack([lights[k] for k in LEDS])
    norm = bank/(bank@xyz[:,1:2])
    held = .4*norm+.6*np.roll(norm,1,axis=0)
    grid = np.vstack([data[2],extra,planck(nm,np.arange(2000.,8501.,50.))])
    days = np.vstack([extra[:3],lights['D65'],extra[3]])
    # Interpolate to avoid relying on exact standard daylight samples.
    days = days/(days@xyz[:,1:2])
    overcast = .55*days[1]+.45*days[2]
    test = sources(args.spectra,data)[1]
    def unusual(name):
        return next(z for family,z in test if family==name)
    z0,z1 = planck(nm,np.array([2730.,3470.]))
    sets = {'one':[z0], 'repeat':[z0]*3, 'broad':[z0,z1,overcast],
            'difficult':[unusual('mixed'),unusual('fluorescent'),unusual('discharge')]}
    acc = defaultdict(list)
    for group,cm,s in load(args.spectra)[0].values():
        model = Scale(cm,data,extra)
        flashes = known_white(model,bank)
        whites = known_white(model,grid)
        for category,emitters in [('listed',bank),('unlisted',held)]:
            for j,z in enumerate(emitters):
                for occasion,ambient in sets.items():
                    for truth,d in [('tilted',TILT),('clean',np.ones(3))]:
                        pairs = [readings(s,d,a,z,i) for i,a in enumerate(ambient)]
                        res = solve(pairs,flashes,whites)
                        assert res is not None
                        v,selected,accepted = res
                        err = 100*abs(v/d-1).max()
                        acc[group,category,occasion,truth].append([err,selected==j,accepted])
    for (group,category,occasion,truth),rows in sorted(acc.items()):
        err,hit,accepted = np.array(rows).T
        ok = accepted>0
        yield dict(bank=group,emitter=category,ambient=occasion,truth=truth,n=len(rows),
                   meanPct=err.mean(),p90Pct=np.percentile(err,90),within3=int((err<=3).sum()),
                   pickedLED=int(hit.sum()) if category=='listed' else '',
                   accepted=int(ok.sum()),acceptedBad=int((err[ok]>3).sum()))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'flash_unknown.csv',list(run(args)),args.write is not None)
