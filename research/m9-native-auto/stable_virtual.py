"""Keep the estimated profile frozen for all 43 challenge spectra and replay M9 Auto."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from stable_native import predict,auto,matrix,scale_vector
from stable_inputs import sources,trials,common,extended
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


def scores(core,x,goal):
    delta = labs(core,np.asarray(x)*.5)[:,:,1:]-goal[None,:,1:]
    ab = np.linalg.norm(delta,axis=2)
    return np.stack([ab[:,:960].mean(1),ab[:,960:-1].mean(1),ab[:,-1],
                     delta[:,:960,1].mean(1),delta[:,-1,1]],axis=1)


def run(args):
    data = common(args.spectra)
    train,test = sources(args.spectra,data)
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
        configs = list(trials(model,data,s,train))
        assert all(t[-1] for t in configs)
        for (group,z),(u,h,classes,goal,lock) in zip(test,refs,strict=True):
            neutral,x = signal(stimuli,z,s)
            cache = {}
            for label,d,coef,measured,ready in configs:
                n = neutral*d
                raw = x[UNSEEN]*n
                k,g,valid = project(*model.spectral,n)
                choices = dict(off=np.ones(3),fixed=scale_vector(predict(coef['fixed'],k)),
                               slope=scale_vector(predict(coef['slope'],k)),
                               frame=scale_vector(g if valid else 1.),known=measured,ideal=d)
                for name,v in choices.items():
                    # At fixed true scale, common and clean trials must agree.
                    # Cache only exactly repeated scaled starting signals.
                    token = (n/v).tobytes()
                    if token not in cache:
                        predictions,stats = [],[]
                        locked = x[TEST]@matrix(model,nominal,n,n,v).T
                        for mode in ('direct','nearest'):
                            _,f,w,limited,labels,rel = auto(cm,path,n,raw,358,v,mode,True)
                            m = matrix(model,nominal,n,f,v)
                            predictions.append((x[TEST]*(n/f))@m.T)
                            stats.append([gap(w,u),gap(rel,h),limited,100*(labels!=classes).mean()])
                        score = scores(core,predictions,goal)
                        held = scores(core,[locked],lock)[0]
                        assert held[2]==0
                        cache[token] = np.column_stack([score,stats]),held
                    result,held = cache[token]
                    for mode,row in zip(('direct','nearest'),result):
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
    table((args.write or DATA)/'stable_virtual.csv',list(run(args)),args.write is not None)
