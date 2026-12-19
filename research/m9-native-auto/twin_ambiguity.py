"""Construct two distinct calibration explanations for two full, coloured RAW scenes."""
from collections import Counter
from pathlib import Path
import argparse
import numpy as np
from scipy.optimize import least_squares
from chroma_overlap import overlap
from chroma_native import spread
from stable_inputs import common
from spectral_inputs import load
from simulate import DATA,table
from twin_native import anchors,logrb,diagonal
from twin_scenes import decks


def altered(nm,s,lamp,diagonal):
    # Positive smoothly filtered alternatives. Match the absolute response too.
    kernel = np.exp(-.5*((nm[:,None]-[440.,540.,625.])/48.)**2)
    want = lamp@s
    def filtered(coeff):
        return lamp*np.exp(kernel@coeff)
    def residual(coeff):
        return np.log((filtered(coeff)@s)*diagonal/want)
    fit = least_squares(residual,np.zeros(3),gtol=1e-14,xtol=1e-14,ftol=1e-14)
    assert np.max(abs(fit.fun))<1e-11
    return filtered(fit.x)


def witness(nm,s,lamps,d):
    # Normalise both alternatives with the SAME exposure for a given scene.
    # Each of the six responses must match for each of 26 shared surfaces.
    other = np.stack([altered(nm,s,z,d) for z in lamps])
    exposure = (lamps@s).max(axis=1)
    left = np.hstack([z[:,None]*s/e for z,e in zip(lamps,exposure)])
    right = np.hstack([z[:,None]*s*d/e for z,e in zip(other,exposure)])
    material = overlap(nm,left,right)
    x,y = material@left,material@right
    assert abs(x-y).max()<1e-10 and abs(left.sum(0)-right.sum(0)).max()<1e-10
    assert x.min()>0 and x.max()<1
    shape,width = spread(x.reshape(len(x),2,3).transpose(1,0,2))
    return other,dict(n=len(x),rawMax=abs(x-y).max(),whiteMax=abs((left-right).sum(0)).max(),
                      radiusMin=width.min(),eigenMin=np.linalg.eigvalsh(shape).min(),
                      filterMin=(other/lamps).min(),filterMax=(other/lamps).max(),
                      materialStep=abs(np.diff(material)).max())


def run(args):
    data = common(args.spectra)
    nm,xyz,lamps = data[:3]
    missing = decks(args.spectra,data)['missing']
    lights = ('3200','7200','2400','2600','2800','3000','3450','3650',
              'D50','D55','D60','D75','LED-B2','LED-B4','FL4','FL11')
    counts = Counter()
    d = np.array([.9,1.,1.1])
    for bank,cm,s in load(args.spectra)[0].values():
        counts[bank] += 1
        other,result = witness(nm,s,lamps[1::-1],d)
        for key in ('rawMax','whiteMax'):
            result[key+'Pico'] = result.pop(key)*1e12
        # Which ordinary wrong pair wins even with exact white readings?
        warm,cool = anchors(cm)
        whites = logrb(missing@s)
        u,v = whites-warm,whites-cool
        gap = abs(u[:,None]-v).max(2)
        np.fill_diagonal(gap,np.inf)
        i,j = np.unravel_index(gap.argmin(),gap.shape)
        q = diagonal(.5*(u[i]+v[j]))
        yield dict(bank=bank,model=counts[bank],red=d[0],blue=d[2],**result,
                   wrongA=lights[i],wrongD=lights[j],wrongGap=gap[i,j],
                   wrongRed=q[0],wrongBlue=q[2])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'twin_ambiguity.csv',list(run(args)),args.write is not None)
