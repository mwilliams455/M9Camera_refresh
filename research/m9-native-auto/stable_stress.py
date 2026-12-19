"""Does a profile learned from a different mix of lamps misidentify a stable sensor?

The optional rule is exploratory and post hoc. No test light enters the fits.
"""
from collections import defaultdict
import argparse
from pathlib import Path
import numpy as np
from stable_inputs import common,extended
from stable_inputs import sources,coefficients,known
from scale_native import Scale,project,bounds,scale_vector
from stable_support import support
from spectral_inputs import load
from simulate import DATA,table


def run(args):
    data = common(args.spectra)
    train,_ = sources(args.spectra,data)
    extra = extended(args.spectra)
    cameras,_,_ = load(args.spectra)
    acc = defaultdict(list)
    for bank,cm,s in cameras.values():
        model = Scale(cm,data,extra)
        for truth,d in [('clean',np.ones(3)),('common',scale_vector(.8)),
                        ('tilted',np.array([.74,1.,.86]))]:
            for case,z in list(train.items())+[('neutralBias',train['mixed'])]:
                bias = scale_vector(.93 if case=='neutralBias' else 1.)
                n = (z@s)*d*bias
                coef,ready = coefficients(model,data,s,z,d,bias)
                _,_,inside = project(*model.spectral,n)
                fixed = np.exp(coef['fixed'][0])
                box = [bounds(model.points,v) or (2.,.2) for v in n]
                current,fit = support(box,np.arange(len(z)),np.array([1.,fixed]),.05)
                accept = ready and current<.80 and fit>=.90
                # Independent neutral patches at the actual A and D65 spectra.
                standard = data[2][:2]
                measured = known(model,(standard@s)*d,standard)
                # Deliberately misidentify LED-B2 as A.
                wrong = np.stack([standard[0],train['led'][1]])
                false = known(model,(wrong@s)*d,standard)
                for method,v in dict(fixed=scale_vector(fixed),gate=scale_vector(fixed if accept else 1.),
                                     anchors=measured,wrong=false).items():
                    rel = v/d
                    acc[bank,case,truth,method].append([ready,int(accept),sum(~inside),current,fit,
                        v[0],v[2],100*abs(rel-1.).max(),100*abs(rel[0]/rel[2]-1)])
    for (bank,case,truth,method),samples in sorted(acc.items()):
        a = np.array(samples)
        row = dict(bank=bank,training=case,truth=truth,method=method,n=len(a))
        row.update(zip('covered accepted excluded'.split(),a[:,:3].sum(0).astype(int)))
        row.update(zip('atUnity atFit red blue errorPct ratioErrorPct'.split(),a[:,3:].mean(0)))
        yield dict(**row,maxErrorPct=a[:,7].max())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'stable_stress.csv',list(run(args)),args.write is not None)
