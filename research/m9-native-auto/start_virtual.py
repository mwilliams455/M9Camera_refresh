"""Keep native source error, virtual starting-white error and final render separate."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from chart_test import SCENE,TEST,load,anchors,matrices,render,inputs,load_renderer
from estimator import evaluate,target
from guard import gap
from simulate import ANCHORS,DATA,table
from start_white import reports,curve,choose,projections,decide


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
            u,y = ref['kaf']
            raw = x[SCENE]*n
            g = u/target(*evaluate(y[SCENE]*u)[1])
            goal = render(core,y[TEST]*g*.5)
            seen = {}
            for perturb,reported in reports(n).items():
                candidates = choose(cm,reported,raw)
                for choice in ('reported','median','strict','broad'):
                    s = candidates[choice]
                    if tuple(s) not in seen:
                        results = {}
                        saved = {}
                        for method,(p,w,k) in projections(cm,s,lookup,True).items():
                            if p.tobytes() not in saved:
                                _,f,h,lim = decide(raw,358,p,w)
                                pair = matrices(core,meta,cm,f,fits,bank=='primary')['improved']
                                rgb = (x[TEST]*n/f)@pair.transpose(0,2,1)
                                lab = render(core,rgb*.5)
                                delta = lab[:,:,1:]-goal[:,1:]
                                errors = np.linalg.norm(delta,axis=-1)
                                row = [gap(s,n),gap(w,u),gap(h,g),int(lim),
                                       *errors[:,:960].mean(1),*errors[:,960:970].mean(1),
                                       *errors[:,970],*delta[:,:960,1].mean(1)]
                                saved[p.tobytes()] = row
                            results[method] = saved[p.tobytes()]
                        seen[tuple(s)] = results
                    for method,row in seen[tuple(s)].items():
                        group = 'day' if lamp.startswith('D') else ('led' if lamp.startswith('LED') else 'fluorescent')
                        for lights in ('all23',group):
                            acc[bank,lights,perturb,choice,method].append(row)
        print('Checked',sensor,flush=True)
    for (bank,lights,offset,choice,projection),pairs in sorted(acc.items()):
        base = np.array(acc[bank,lights,offset,'reported','direct'])
        values = np.array(pairs)
        row = dict(bank=bank,group=lights,offset=offset,choice=choice,projection=projection,n=len(values))
        fields = ('source','virtual','gain','limitedFraction','skinOn','skinOff','coloursOn','coloursOff',
                  'greyOn','greyOff','skinBOn','skinBOff')
        row.update(zip(fields,values.mean(0)))
        for i in (1,2,4):
            step = values[:,i]-base[:,i]
            row[fields[i]+'Better'] = int((step < -1e-7).sum())
            row[fields[i]+'Worse'] = int((step > 1e-7).sum())
        yield row


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('gain-archive','firmware','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    rows = run(core,inputs(args.gain_archive),args.spectra)
    table((args.write or DATA)/'start_virtual.csv',list(rows),args.write is not None)
