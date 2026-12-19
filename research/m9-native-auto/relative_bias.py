"""Perturb only the reported source white, while holding scene RAW, truth and exposure fixed."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from chart_test import SCENE, TEST, anchors, inputs, load, load_renderer, matrices
from estimator import evaluate, target
from guard import gap
from native_cal import unit
from relative_test import metrics, paired
from relative_white import predict, prepare_relative, preset
from simulate import ANCHORS, DATA, table
from transfer import pull

# Changes in the phone's reported R/G and B/G in natural-log units.
SHIFTS = dict(clean=(0.,0.),warm=(-.15,.15),cool=(.15,-.15),
              green=(.05,.05),magenta=(-.05,-.05))


def run(core,meta,root):
    cameras,refs,signals = load(root)
    groups = defaultdict(list)
    for name,(bank,cm,_) in cameras.items():
        fits = anchors(name,cm,signals,refs)
        for light in refs:
            if light in ANCHORS and light not in ('A','D65'):
                continue
            n,x = signals[name,light]
            u,y = refs[light]['kaf']
            gain = u/target(*evaluate(y[SCENE]*u)[1])
            goal = y[TEST]*gain
            raw = x[SCENE]*n
            reports = {label:n*np.exp([r,0.,b]) for label,(r,b) in SHIFTS.items()}
            if light in ANCHORS:
                reports = dict(clean=n,Sunlight=preset(cm,'Sunlight'),Tungsten=preset(cm,'Tungsten'))
            for condition,reported in reports.items():
                prepared = prepare_relative(cm,reported)
                g,f,ends = predict(prepared,raw,extra=True)
                _,p,w,_ = prepared
                f = {k:f[k] for k in ('original','inputOnly','kodak','both','mean','originalSweep','kodakSweep')}
                f['noChange'] = reported
                g['noChange'] = np.ones(3)
                # Half of a log gain is a sensitivity test, not a firmware operation.
                g['half'] = np.sqrt(g['kodak'])
                f['half'] = pull(p,w/g['half'])
                transforms = {k:matrices(core,meta,cm,q,fits,bank=='primary')['improved']
                              for k,q in f.items()}
                for k,e in metrics(core,transforms,goal,x,n,f):
                    # The ratio requested from an assumed white differs from
                    # the gain realised on the actual flat grey after rendering.
                    projected = unit(p@n)/unit(p@f[k])
                    realised = unit(transforms[k]@(n/f[k]))
                    if condition=='clean':
                        assert abs(projected-g[k]).max()<1e-10
                    errors = [gap(z,gain) for z in (g[k],projected,*realised)]
                    group = light if light in ANCHORS else 'all23'
                    groups[bank,group,condition,k].append((e,errors))
        print('Checked white offsets',name,flush=True)
    for key,v in sorted(groups.items()):
        values,errors = zip(*v)
        row = paired(('bank','group','report','method'),key,values)
        row.update(zip(('requested','projected','realisedOn','realisedOff'),np.mean(errors,axis=0)))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('gain-archive','firmware','spectra'):
        p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--write',type=Path)
    args = p.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    rows = list(run(core,inputs(args.gain_archive),args.spectra))
    table((args.write or DATA)/'relative_bias.csv',rows,args.write is not None)
