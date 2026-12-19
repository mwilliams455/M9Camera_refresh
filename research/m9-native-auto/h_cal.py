"""Two reference lights. Test independent R/G and B/G recovery without historical H."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from day_inputs import external
from stable_inputs import common,sources
from spectral_inputs import load
from blue_native import estimate
from method import mat,mv,td0
from native_cal import unit
from simulate import DATA,table


def combine(a,b):
    # Green is the reference. Estimate one stable divisor per channel.
    return np.exp(.5*(np.log(a)+np.log(b)))


def agree(a,b):
    return np.max(abs(np.log(a/b)),axis=-1)<=np.log(1.03)


def cases(root,folder,data):
    day,led = external(folder,data)[:2]
    t = td0(day@data[1])[0]
    day = day[(t>=5000)&(t<=7000)]
    t = td0(led@data[1])[0]
    warm = np.stack([z for g,z in sources(root,data)[1] if g=='warm'])
    warm = warm[td0(warm@data[1])[0]<3500]
    return dict(warm=warm,day=day,warmLED=led[t<3500],coolLED=led[(t>=5000)&(t<=7000)])


def run(args):
    data = common(args.spectra)
    nm,xyz,lamps = data[:3]
    groups = cases(args.spectra,args.lights,data)
    assert [len(z) for z in groups.values()]==[6,31,80,16]
    out = defaultdict(list)
    d = np.array([.74,1.,.86])
    for model,(bank,cm,s) in load(args.spectra)[0].items():
        curves = [estimate(cm,xyz,lamps[:2],nm,t) for t in (.15,.60)]
        for method in ('XYZ','spectrum'):
            base = {}
            for group,z in groups.items():
                # Independently supplied reference, unavailable to an ordinary phone.
                if method=='XYZ':
                    x = z@xyz
                    expected = unit(mv(mat(cm,td0(x)[0]),x))
                else:
                    expected = np.exp(np.mean([np.log(unit(z@a)) for a in curves],axis=0))
                base[group] = unit(z@s)/expected
            for first,last in [('warm','day'),('warmLED','day'),('warmLED','coolLED')]:
                u,v = base[first][:,None],base[last][None,:]
                # Only the simulated measurements are scaled. The fit knows no d.
                a,b = u*d,v*d
                fitted = combine(a,b)
                assert np.allclose(fitted/d,combine(u,v),atol=1.e-12,rtol=0.)
                assert np.array_equal(agree(a,b),agree(u,v))
                def err(value):
                    return 100*np.max(abs(value/d-1),axis=-1)
                values = np.stack(np.broadcast_arrays(err(a),err(b),err(fitted),
                    agree(a,b),100*(fitted[...,0]/d[0]-1),100*(fitted[...,2]/d[2]-1)),axis=-1)
                out[bank,method,first,last].append(values.reshape(-1,6))
    for key,rows in sorted(out.items()):
        a,b,both,same,r,blue = np.vstack(rows).T
        assert np.allclose(np.maximum(abs(r),abs(blue)),both)
        good = both<=3.
        agreed = same>0
        yield dict(zip('bank method first last'.split(),key),n=len(good),
                   firstGood=int((a<=3).sum()),lastGood=int((b<=3).sum()),bothGood=int(good.sum()),
                   agree=int(agreed.sum()),agreeGood=int((good&agreed).sum()),
                   agreeBad=int((~good&agreed).sum()),median=np.median(both),p90=np.percentile(both,90),
                   medianR=np.median(r),medianB=np.median(blue))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('spectra','lights'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'h_cal.csv',list(run(args)),args.write is not None)
