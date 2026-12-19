"""Does the Auto result survive a native-only output fit and an alternative reference?"""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from chart_test import SCENE,TEST,load,anchors,matrices,render,inputs,load_renderer
from estimator import evaluate,target
from simulate import ANCHORS,DATA,table
from start_white import choose,reports,curve,decide,projections


def run(core,meta,root):
    cameras,refs,signals = load(root)
    acc = defaultdict(list)
    for sensor,(bank,cm,_) in cameras.items():
        fits = anchors(sensor,cm,signals,refs)
        lookup = curve(cm)
        for lamp,ref in refs.items():
            if lamp in ANCHORS:
                continue
            n,x = signals[sensor,lamp]
            raw = x[SCENE]*n
            aims = {}
            for label,(u,y) in ref.items():
                g = u/target(*evaluate(y[SCENE]*u)[1])
                aims[label,'auto'] = render(core,y[TEST]*g*.5)
                aims[label,'neutral'] = render(core,y[TEST]*.5)
            whites = {('clean','neutral'):n}
            for case,reported in reports(n).items():
                if case not in ('warm','clean'):
                    continue
                s = choose(cm,reported,raw)['broad']
                for mode,q in [('direct',reported),('nearest',s)]:
                    p,w,_ = projections(cm,q,lookup,True)[mode]
                    whites[case,mode] = decide(raw,358,p,w)[1]
            for (case,mode),f in whites.items():
                pairs = matrices(core,meta,cm,f,fits,bank=='primary')
                for key in ('improved','nativeFit'):
                    actual = render(core,.5*((x[TEST]*n/f)@pairs[key].transpose(0,2,1)))
                    for label in ref:
                        goal = aims[label,'neutral' if mode=='neutral' else 'auto']
                        delta = actual[:,:,1:]-goal[:,1:]
                        error = np.linalg.norm(delta,axis=-1)
                        values = [*error[:,:960].mean(1),*error[:,960:970].mean(1),
                                  *delta[:,:960,0].mean(1),*delta[:,:960,1].mean(1)]
                        group = 'day' if lamp.startswith('D') else ('led' if lamp.startswith('LED') else 'fluorescent')
                        for lights in ('all23',group):
                            acc[bank,lights,case,mode,key,label].append(values)
    for k,v in sorted(acc.items()):
        row = dict(zip(('bank','group','offset','mode','conversion','reference'),k),n=len(v))
        fields = ('skinOn','skinOff','coloursOn','coloursOff','aOn','aOff','bOn','bOff')
        row.update(zip(fields,np.mean(v,axis=0)))
        yield row


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('gain-archive','firmware','spectra'):
        cli.add_argument('--'+arg,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    data = run(core,inputs(args.gain_archive),args.spectra)
    table((args.write or DATA)/'start_native.csv',list(data),args.write is not None)
