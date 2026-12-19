"""Freeze one calibration per sensor and score only no-flash M9 Auto scenes."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from stable_native import auto,matrix
from stable_inputs import sources,common,extended
from scale_native import Scale
from start_white import curve
from blue_inputs import signal
from blue_virtual import inputs,load_renderer,labs
from spectral_inputs import load,surfaces
from chart_test import TEST,UNSEEN
from native_cal import unit
from method import mat,td0
from estimator import evaluate,target,M9
from guard import gap
from simulate import DATA,table
from stable_virtual import scores
from day_align import experiment,setup


def run(args):
    data = common(args.spectra)
    _,test = sources(args.spectra,data)
    _,_,(sky,led,_),_,_,_ = setup(args)
    fit = np.vstack([sky,led])
    hold = np.stack([z for group,z in test])
    assert np.min(np.linalg.norm((fit/fit.sum(1,keepdims=True))[:,None]-
                                 hold/hold.sum(1,keepdims=True),axis=2))>1e-6
    extra = extended(args.spectra)
    cams = load(args.spectra)[0]
    core = load_renderer(args.gain_archive,args.firmware)
    nominal = inputs(args.gain_archive)[0]['current'][::-1]
    stimuli = surfaces(args.spectra)
    refs = []
    for group,z in test:
        xyz = z@data[1]
        u = unit(mat(M9,td0(xyz)[0])@xyz)
        _,y = signal(stimuli,z,data[3])
        _,end,classes = evaluate(y[UNSEEN]*u,358)
        h = u/target(*end)
        refs.append((u,h,classes,labs(core,y[TEST]*h*.5)))
    acc = defaultdict(list)
    trials = defaultdict(list)
    # Pair guarded and unguarded studies for every one of the six draws.
    for i,bank,truth,d,_,_,options,seed in experiment(args):
        trials[i].append((truth,d,{k:options[k] for k in ('off','ideal','balanced','guard')}))

    for idx,(bank,cm,s) in enumerate(cams.values()):
        model = Scale(cm,data,extra)
        path = curve(cm)
        configs = trials[idx]
        assert len(configs)==12
        for (group,z),(u,h,classes,goal) in zip(test,refs,strict=True):
            neutral,x = signal(stimuli,z,s)
            cache = {}
            for label,d,choices in configs:
                n = neutral*d
                raw = x[UNSEEN]*n
                for name,v in choices.items():
                    token = (n/v).tobytes()
                    if token not in cache:
                        _,f,w,limited,labels,rel = auto(cm,path,n,raw,358,v,'nearest',True)
                        pred = (x[TEST]*(n/f))@matrix(model,nominal,n,f,v).T
                        score = scores(core,[pred],goal)[0]
                        cache[token] = np.r_[score,gap(w,u),gap(rel,h),limited,100*(labels!=classes).mean()]
                    value = np.r_[100*max(abs(v/d-1)),cache[token]]
                    for family in (group,'all'):
                        acc[bank,label,name,family].append(value)
        print('Checked model',idx+1,flush=True)
    for (bank,label,name,family),values in sorted(acc.items()):
        a = np.array(values)
        ref = np.array(acc[bank,label,'off',family])
        row = dict(bank=bank,truth=label,method=name,group=family,n=len(a))
        row.update(zip(('scaleErrPct skin colours grey skinB greyB startGapPct gainGapPct '
                        'limitFraction classDiffPct').split(),a.mean(0)))
        row.update(skinBetter=int((a[:,1]<ref[:,1]-1e-7).sum()),
                   skinWorse=int((a[:,1]>ref[:,1]+1e-7).sum()))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra','lights'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'day_virtual.csv',list(run(args)),args.write is not None)
