"""Validate a single D55 ambient grey measurement without access to test illuminant labels."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from stable_native import auto,matrix
from stable_inputs import common,extended
from scale_native import Scale,planck
from start_white import curve
from blue_inputs import signal
from blue_virtual import inputs,load_renderer,labs
from spectral_inputs import load,surfaces
from chart_test import TEST,UNSEEN
from native_cal import unit
from method import mat,td0
from estimator import evaluate,target,M9
from simulate import DATA,table
from stable_virtual import scores
from flash_inputs import lamps,TILT
from flash_ambient import measure
from flash_native import known_white,recover


def run(args):
    data = common(args.spectra)
    palette = lamps(args.spectra)
    palette['BB3200'] = planck(data[0],3200.)
    extra = extended(args.spectra)
    cams = load(args.spectra)[0]
    core = load_renderer(args.gain_archive,args.firmware)
    nominal = inputs(args.gain_archive)[0]['current'][::-1]
    stimuli = surfaces(args.spectra)
    refs = []
    for name in ('A','BB3200','D65','LED-B4','FL11'):
        z = palette[name]
        xyz = z@data[1]
        u = unit(mat(M9,td0(xyz)[0])@xyz)
        _,y = signal(stimuli,z,data[3])
        _,end,_ = evaluate(y[UNSEEN]*u,358)
        refs.append((name,z,labs(core,y[TEST]*(u/target(*end))*.5)))
    acc = defaultdict(list)
    one = np.ones(3)
    for bank,cm,s in cams.values():
        model = Scale(cm,data,extra)
        path = curve(cm)
        test = [('fixed',TILT,TILT,TILT),
                ('reportedOnly',one,one,TILT),
                ('changed',TILT,TILT*[1.05,1.,.95],TILT*[1.05,1.,.95])]
        for case,calib,pixel,white in test:
            # The third case has a different basis at test time. Use true test
            # neutrals there to isolate a failure of a constant correction.
            measured = measure(data[0],s,calib,palette['D55'],0.,0)
            guess = recover(measured,known_white(model,palette['D55']))
            options = dict(off=one,knownD55=guess,trueAtTest=pixel)
            for name,z,goal in refs:
                neutral,x = signal(stimuli,z,s)
                raw = x[UNSEEN]*neutral*pixel
                n = neutral*white
                for method,d in options.items():
                    _,f,_,limited,_,_ = auto(cm,path,n,raw,358,d,'nearest',True)
                    m = matrix(model,nominal,n,f,d)
                    pred = (x[TEST]*((neutral*pixel)/f))@m.T
                    score = scores(core,[pred],goal)[0]
                    acc[bank,case,name,method].append(np.r_[score,limited,100*max(abs(d/pixel-1))])
    for (bank,case,name,method),rows in sorted(acc.items()):
        row = dict(bank=bank,case=case,lamp=name,method=method,n=len(rows))
        row.update(zip('skin colours grey skinB greyB limitFraction scaleErrPct'.split(),np.mean(rows,axis=0)))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'flash_transfer.csv',list(run(args)),args.write is not None)
