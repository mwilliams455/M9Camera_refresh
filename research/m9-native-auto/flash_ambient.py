"""One-time reference measurements under ambient light alone."""
from pathlib import Path
from collections import defaultdict
import argparse
import numpy as np
from scale_native import Scale,planck
from stable_inputs import common,extended
from spectral_inputs import load
from native_cal import unit
from flash_inputs import lamps,TILT
from flash_native import known_white,recover
from flash_pairs import summarize
from simulate import DATA,table


def daylight(lights,k):
    # Interpolated stress spectra, without assuming the precise CCT of the mixture.
    cold = lights['D65']
    warm = lights['D55']
    a = (1./k-1./6500)/(1./5500-1./6500)
    return (1.-a)*cold+a*warm


def measure(nm,s,d,z,tint,seed):
    # 96 grey readings. No flash input and no reported AWB.
    rng = np.random.default_rng(79340+seed)
    grey = 1.+tint*(nm-550.)/170.
    rgb = ((z*grey)@s)*d/(z@s)[1]
    x = rgb*rng.uniform(.09,.4,(96,1))
    x += rng.normal(size=x.shape)*np.sqrt(1e-8+np.maximum(x,0)*7e-7)
    assert x.min()>.002 and x.max()<.94
    return np.exp(np.median(np.log(unit(np.rint(x*4095.)/4095.)),axis=0))


def run(args):
    data = common(args.spectra)
    nm = data[0]
    light = lamps(args.spectra)
    extra = extended(args.spectra)
    acc = defaultdict(list)
    def bb(k):
        return planck(nm,float(k))
    for bank,cm,s in load(args.spectra)[0].values():
        model = Scale(cm,data,extra)
        for label,d in [('tilted',TILT),('clean',np.ones(3))]:
            for name in ['A','D50','D55','D65','BB3200','LED-B4']:
                z = bb(3200.) if name=='BB3200' else light[name]
                obs = measure(nm,s,d,z,0.,0)
                v = recover(obs,known_white(model,z))
                acc[bank,label,'known'+name].append(v/d)
            for delta in (0,100,250,500):
                for sign in ((-1,1) if delta else (1,)):
                    actual = 3200.+sign*delta
                    a = measure(nm,s,d,bb(actual),0.,0)
                    acc[bank,label,'warm'+str(delta)].append(recover(a,known_white(model,bb(3200.)))/d)
                    day = daylight(light,6000.+sign*delta)
                    a = measure(nm,s,d,day,0.,0)
                    acc[bank,label,'day'+str(delta)].append(recover(a,known_white(model,daylight(light,6000.)))/d)
            for name,actual,expected,tint in [('D55calledD65','D55','D65',0.),
                                               ('D65calledD55','D65','D55',0.),
                                               ('D55warmSurface','D55','D55',.04),
                                               ('D55coolSurface','D55','D55',-.04),
                                               ('LEDcalledD55','LED-B4','D55',0.)]:
                a = measure(nm,s,d,light[actual],tint,0)
                acc[bank,label,name].append(recover(a,known_white(model,light[expected]))/d)
            # Fit under one independently known source, validate the predicted
            # neutral under other independently known sources with no refit.
            ref = recover(measure(nm,s,d,light['D55'],0.,0),known_white(model,light['D55']))
            for name,z in [('A',light['A']),('D65',light['D65']),('BB3200',bb(3200.)),
                           ('LED-B4',light['LED-B4']),('FL11',light['FL11'])]:
                held = measure(nm,s,d,z,0.,1)
                acc[bank,label,'transfer'+name].append(recover(held/ref,known_white(model,z)))
    return list(summarize(acc,'bank truth setup'))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'flash_ambient.csv',run(args),args.write is not None)
