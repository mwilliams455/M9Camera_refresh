"""For each calibration make a true warm gain error and a fluorescent lookalike."""
from pathlib import Path
from collections import defaultdict
import argparse
import numpy as np
from scipy.optimize import brentq
from blue_inputs import literal,sample,signal
from blue_virtual import load_renderer,inputs,values
from spectral_inputs import load,surfaces
from chart_test import TEST
from scale_native import Scale,split,scale_vector,planck
from scale_inputs import inputs_for_scale
from simulate import DATA,table


def twin(nm,s,z):
    # Green flux is unity in both scenes. The red/blue ratio sets temperature
    # independently of the channel multiplier in the synthetic second scene.
    light = z/(z@s)[1]
    w = light@s
    def gap(k):
        return split(planck(nm,k)@s)[0]-split(w)[0]
    k = brentq(gap,1800.,6000.)
    warm = planck(nm,k)
    warm /= (warm@s)[1]
    h = warm@s
    g = w[0]/h[0]
    assert abs(h*scale_vector(g)-w).max()<1e-11
    return k,g,w,light,warm


def run(args):
    core = load_renderer(args.gain_archive,args.firmware)
    nominal = inputs(args.gain_archive)[0]['current'][::-1]
    shared = inputs_for_scale(args.spectra)
    nm,_,_,target,_ = shared[0]
    stimulus = surfaces(args.spectra)[TEST]
    curves,_,_ = load(args.spectra)
    fl = sample(literal(args.spectra/'light.py','DATA_ILLUMINANTS_CIE')['FL4'])
    counts = defaultdict(int)
    for bank,cm,s in curves.values():
        counts[bank] += 1
        k,g,w,light,warm = twin(nm,s,fl)
        model = Scale(cm,*shared)
        _,full,_,small = model.estimate(w)
        row = dict(bank=bank,model=counts[bank],kelvin=k,planted=g,planck=full,minimum=small)
        for name,z,sensor in [('fl',light,s),('bb',warm,s*scale_vector(g))]:
            n,x = signal(stimulus,z,sensor)
            assert abs(n-w).max()<1e-11
            _,y = signal(stimulus,z,target)
            opts = dict(old=1.,full=full,small=small,known=1. if name=='fl' else g)
            pred = {a:x@model.matrix(nominal,w,w,factor).T for a,factor in opts.items()}
            scores = values(core,pred,y,960,measure=True)
            for method,stat in scores.items():
                row[name+'Skin'+method.title()] = stat[0]
                row[name+'Colour'+method.title()] = stat[1]
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'scale_ambiguity.csv',list(run(args)),args.write is not None)
