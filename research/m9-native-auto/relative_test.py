"""Compare native relative white predictions with a virtual M9 and cross the chart factor."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np

from chart_test import (AREAS, SCENE, TEST, UNSEEN, anchors, inputs,
                        load, load_renderer, matrices, render)
from common_test import NO_SKIN
from estimator import evaluate, target
from guard import gap
from relative_white import prepare_relative, predict, preset, KODAK
from simulate import ANCHORS, DATA, table


def paired(label,index,data):
    pair = np.stack(data)
    result = {}
    for j,k in enumerate(('skin','colours','grey')):
        x,y = pair[:,j,:].T
        result[k+'On'] = x.mean()
        result[k+'Off'] = y.mean()
        result[k+'Better'] = int((y<x-1e-9).sum())
        result[k+'Worse'] = int((y>x+1e-9).sum())
    return dict(zip(label,index),n=len(pair),**result)


def gain_summary(key,values):
    err,base,red,blue = np.array(values).T
    return dict(zip(('bank','group','scene','method'),key),n=len(err),
                mean=err.mean(),median=np.median(err),p90=np.percentile(err,90),worst=err.max(),
                better=int((err<base-1e-8).sum()),worse=int((err>base+1e-8).sum()),
                redLogPct=red.mean(),blueLogPct=blue.mean())


def metrics(core,matrices_by_method,goal,x,n,whites,scale=.5):
    names = list(matrices_by_method)
    source = x[TEST]*n/np.stack([whites[k] for k in names])[:,None,:]
    m = np.stack(list(matrices_by_method.values()))
    signals = source[:,None]@m.transpose(0,1,3,2)
    labs = render(core,signals*scale)
    err = np.linalg.norm((labs-render(core,goal*scale))[...,1:],axis=-1)
    for i,name in enumerate(names):
        yield name,np.array([err[i,:,ids].mean(1) for ids in AREAS.values()])


def run(core,meta,root):
    cameras,refs,signals = load(root)
    assert abs(KODAK-meta[0]['current'][::-1]).max()<1e-12
    shifts,scores,details = (defaultdict(list) for _ in range(3))
    priors = {}
    with (DATA/'chart_summary.csv').open() as fh:
        for r in csv.DictReader(fh):
            priors[r['bank'],r['group'],r['white'],r['test'],r['sample']] = r
    for name,(bank,cm,_) in cameras.items():
        fits = anchors(name,cm,signals,refs)
        for light in refs:
            n,x = signals[name,light]
            u,y = refs[light]['kaf']
            prepared = prepare_relative(cm,n)
            for scene,ids in [('mixed',SCENE),('hidden',UNSEEN),('noSkin',NO_SKIN)]:
                if light in ANCHORS and scene!='mixed':
                    continue
                # Observation stops here. No KAF evaluation spectra are passed in.
                gains,whites,ends = predict(prepared,x[ids]*n,extra=scene=='mixed')
                gains['noChange'] = np.ones(3)
                whites['noChange'] = n
                if light in ('A','D65'):
                    for setting in ('Sunlight','Tungsten'):
                        whites[setting] = preset(cm,setting)
                # Only the scoring side sees the virtual body's response.
                gain = u/target(*evaluate(y[ids]*u)[1])
                aim = y[TEST]*gain
                groups = [light] if light in ANCHORS else ['all23']
                if scene=='mixed' and light not in ANCHORS:
                    groups += ['day' if light.startswith('D') else ('led' if light.startswith('LED') else 'fluorescent')]
                for method,g in gains.items():
                    a,b = (100*np.log(g/gain))[[0,2]]
                    for group in groups:
                        shifts[bank,group,scene,method].append(
                            [gap(g,gain),gap(gains['original'],gain),a,b])
                if scene!='mixed':
                    continue
                maps = {key:matrices(core,meta,cm,f,fits,bank=='primary') for key,f in whites.items()}
                for conversion in ('improved','nativeFit'):
                    transforms = {k:m[conversion] for k,m in maps.items()}
                    for method,e in metrics(core,transforms,aim,x,n,whites):
                        for group in groups:
                            scores[bank,group,conversion,method].append(e)
                        if light not in ANCHORS and conversion=='improved':
                            details[bank,'sensor',name,method].append(e)
                            details[bank,'lamp',light,method].append(e)
        print('Replayed',name,flush=True)
    for (bank,g,c,k),vals in scores.items():
        if g=='all23' and k in ('original','inputOnly'):
            for j,s in enumerate(AREAS):
                old = priors[bank,g,'auto' if k=='original' else k,c,s]
                for idx,side in enumerate(('on','off')):
                    diff = np.array(vals)[:,j,idx].mean()-float(old[side])
                    if abs(diff)>1e-6:
                        print('check',bank,c,k,s,side,diff,flush=True)
                    assert abs(diff)<1e-6
    counts = {}
    for bank in ('primary','peers'):
        details_for_bank = {}
        for method in sorted({k[3] for k in details}):
            x = np.array(scores[bank,'all23','improved',method])
            assert len(x)==(115 if bank=='primary' else 161)
            # Count sensor/light pairs that improve all three means against retained baseline.
            old = np.array(scores[bank,'all23','improved','original'])[:,:,0]
            details_for_bank[method] = tuple(int(np.all(x[:,:,i]<old-1e-9,axis=1).sum()) for i in (0,1))
        counts[bank] = details_for_bank
    for key,v in list(details.items()):
        if key[1]=='lamp' and key[3] not in ('original','kodak','mean','median','kodakSweep'):
            del details[key]
    rows = []
    for key,v in sorted(scores.items()):
        row = paired(('bank','group','conversion','method'),key,v)
        cross = ('','')
        if key[1]=='all23' and key[2]=='improved':
            cross = counts[key[0]][key[3]]
        row.update(allBetterOn=cross[0],allBetterOff=cross[1])
        rows.append(row)
    return dict(relative_gain=[gain_summary(k,v) for k,v in sorted(shifts.items())],
                relative_scores=rows,
                relative_detail=[paired(('bank','kind','name','method'),k,v) for k,v in sorted(details.items())])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('gain-archive','firmware','spectra'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--write',type=Path)
    args = p.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    for name,rows in run(core,inputs(args.gain_archive),args.spectra).items():
        table((args.write or DATA)/(name+'.csv'),rows,args.write is not None)
