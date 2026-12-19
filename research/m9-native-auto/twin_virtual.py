"""Freeze the first scene draw, then evaluate disjoint lights and colours."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from stable_native import auto,matrix,scale_vector
from stable_inputs import sources,common,extended
from twin_scenes import decks,benchmark,TILT,template,SCENE_SKIN
from scale_native import Scale,project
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


def run(args):
    data = common(args.spectra)
    _,test = sources(args.spectra,data)
    pools = decks(args.spectra,data)
    train = np.vstack(list(pools.values()))
    lamps = np.stack([z for group,z in test])
    assert np.min(np.linalg.norm((train/train.sum(1,keepdims=True))[:,None]-
                                 lamps/lamps.sum(1,keepdims=True),axis=2))>1e-6
    extra = extended(args.spectra)
    cams,_,_ = load(args.spectra)
    core = load_renderer(args.gain_archive,args.firmware)
    nominal = inputs(args.gain_archive)[0]['current'][::-1]
    stimuli = surfaces(args.spectra)
    refs = []
    for group,z in test:
        xyz = z@data[1]
        u = unit(mat(M9,td0(xyz)[0])@xyz)
        _,y = signal(stimuli,z,data[3])
        pre,end,classes = evaluate(y[UNSEEN]*u,358)
        h = u/target(*end)
        refs.append((u,h,classes,labs(core,y[TEST]*h*.5),labs(core,y[TEST]*.5)))
    acc = defaultdict(list)
    for idx,(bank,cm,s) in enumerate(cams.values()):
        model = Scale(cm,data,extra)
        path = curve(cm)
        shape = template(model,data)
        configs = []
        for label,d in [('tilted',TILT),('clean',np.ones(3))]:
            choices = dict(off=np.ones(3),ideal=d)
            for family,lights in pools.items():
                items,_ = benchmark(model,shape,data[0],stimuli[SCENE_SKIN],s,lights,d,0)
                if family=='present':
                    for key in ('raw','repeat','known','labelled'):
                        choices[key] = items[key]['d']
                    q = choices['repeat']
                    choices['pairedCommon'] = scale_vector(np.sqrt(q[0]*q[2]))
                else:
                    choices['missing'] = items['repeat']['d']
            configs.append((label,d,choices))
        for (group,z),(u,h,classes,goal,lock) in zip(test,refs,strict=True):
            neutral,x = signal(stimuli,z,s)
            cache = {}
            for label,d,choices in configs:
                n = neutral*d
                raw = x[UNSEEN]*n
                k,g,valid = project(*model.spectral,n)
                for name,v in choices.items():
                    # Cache only exactly repeated scaled starting signals.
                    token = (n/v).tobytes()
                    if token not in cache:
                        predictions,stats = [],[]
                        locked = x[TEST]@matrix(model,nominal,n,n,v).T
                        for mode in ('nearest',):
                            _,f,w,limited,labels,rel = auto(cm,path,n,raw,358,v,mode,True)
                            m = matrix(model,nominal,n,f,v)
                            predictions.append((x[TEST]*(n/f))@m.T)
                            stats.append([gap(w,u),gap(rel,h),limited,100*(labels!=classes).mean()])
                        score = scores(core,predictions,goal)
                        held = scores(core,[locked],lock)[0]
                        assert held[2]==0
                        cache[token] = np.column_stack([score,stats]),held
                    result,held = cache[token]
                    for mode,row in zip(('nearest',),result):
                        value = np.r_[100*max(abs(v/d-1)),*row,held[:2],not valid]
                        for family in (group,'all'):
                            acc[bank,label,mode,name,family].append(value)
        print('Checked model',idx+1,flush=True)
    for (bank,label,mode,name,family),values in sorted(acc.items()):
        a = np.array(values)
        ref = np.array(acc[bank,label,mode,'off',family])
        row = dict(bank=bank,truth=label,mode=mode,method=name,group=family,n=len(a))
        row.update(zip(('scaleErrPct skin colours grey skinB greyB startGapPct gainGapPct '
                        'limitFraction classDiffPct lockedSkin lockedColours').split(),a[:,:12].mean(0)))
        row.update(outside=int(a[:,12].sum()),skinBetter=int((a[:,1]<ref[:,1]-1e-7).sum()),
                   skinWorse=int((a[:,1]>ref[:,1]+1e-7).sum()))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'twin_virtual.csv',list(run(args)),args.write is not None)
