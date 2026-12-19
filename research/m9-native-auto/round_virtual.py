"""Measure chart removal before and after the RGB inverse on the same firmware bytes."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from chart_test import SCENE,TEST,load,anchors,matrices,inputs,load_renderer
from estimator import evaluate,target
from round_render import Standard
from round_look import compile_look
from simulate import ANCHORS,DATA,table
from start_white import choose,curve,decide,projections
from transfer import pull


def distances(actual,goal):
    delta = actual-goal[None]
    norm = np.hypot(delta[...,0],delta[...,1])
    return np.array([norm[:,:960].mean(axis=1),norm[:,960:970].mean(axis=1),norm[:,970],
                     delta[:,:960,0].mean(axis=1),delta[:,:960,1].mean(axis=1)])


def metrics(row,items):
    z = np.array(items)
    row['n'] = len(z)
    for j,field in enumerate(('skin','colours','grey','first','second')):
        a,b = z[:,j].T
        row[field+'On'],row[field+'Off'] = a.mean(),b.mean()
        if j<3:
            row[field+'Better'] = int((b<a-1e-7).sum())
            row[field+'Worse'] = int((b>a+1e-7).sum())
    skin,chart = (z[:,j,1]-z[:,j,0] for j in (0,1))
    row['bothBetter'] = int(((skin < -1e-7)&(chart < -1e-7)).sum())
    row['bothWorse'] = int(((skin > 1e-7)&(chart > 1e-7)).sum())
    return row


def run(args):
    core = load_renderer(args.gain_archive,args.firmware)
    std = Standard(core,args.replay)
    meta = inputs(args.gain_archive)
    cameras,refs,signals = load(args.spectra)
    look = compile_look()
    finish = defaultdict(list)
    goals = {}
    for lamp,ref in refs.items():
        if lamp in ANCHORS:
            continue
        for label in ('kaf','qeWhite'):
            u,y = ref[label]
            g = u/target(*evaluate(y[SCENE]*u)[1])
            goals[lamp,label] = g,std.flat(y[TEST]*g*.5)
        goals[lamp,'neutral'] = np.ones(3),std.flat(ref['kaf'][1][TEST]*.5)
    acc,bylight,bymodel = (defaultdict(list) for _ in range(3))
    index = defaultdict(int)
    for model,(bank,cm,_) in cameras.items():
        fits = anchors(model,cm,signals,refs)
        lookup = curve(cm)
        index[bank] += 1
        for lamp in refs:
            if lamp in ANCHORS:
                continue
            group = 'day' if lamp.startswith('D') else ('led' if lamp.startswith('LED') else 'fluorescent')
            n,x = signals[model,lamp]
            raw = x[SCENE]*n
            s = choose(cm,n,raw)['broad']
            p,w,_ = projections(cm,s,lookup,True)['nearest']
            r,q,_ = projections(cm,n,lookup,True)['direct']
            nearest = decide(raw,358,p,w)[1]
            direct = decide(raw,358,r,q)[1]
            cache,extra = {},{}
            for label in ('kaf','qeWhite','neutral'):
                g,goal = goals[lamp,label]
                # Keep the estimated white fixed when changing the reference alone.
                modes = [('nearest',nearest)] if label!='neutral' else [('neutral',n)]
                if label=='kaf':
                    modes.append(('direct',direct))
                if label!='neutral':
                    # Diagnostics with the true virtual decision, unavailable to an app.
                    modes += [('referencePull',pull(p,w/g)),('sharedGain',n)]
                for mode,f in modes:
                    for conversion in ('improved','nativeFit'):
                        token = (mode,conversion,label if mode in ('sharedGain','referencePull') else None)
                        if token not in cache:
                            pair = matrices(core,meta,cm,f,fits,bank=='primary')[conversion]
                            src = .5*((x[TEST]*n/f)@pair.transpose(0,2,1))
                            if mode=='sharedGain':
                                src *= g
                            control = mode=='nearest' and conversion=='improved'
                            cache[token] = std.flat(src,look if control else None)
                            if control:
                                extra[token] = std.alternatives
                        if token in extra:
                            controls = dict(firmware=cache[token][0],**extra[token])
                            for stage,output in controls.items():
                                for lights in ('all23',group):
                                    finish[bank,lights,label,stage].append(distances(output,goal[0]))
                        for space,a,b in zip(('ab','cbcr'),cache[token],goal):
                            values = distances(a,b)
                            for lights in ('all23',group):
                                acc[bank,lights,mode,conversion,label,space].append(values)
                            if mode=='nearest' and conversion=='improved' and space=='ab':
                                bylight[bank,lamp,label].append(values)
                                bymodel[bank,index[bank],label].append(values)
        print('Tested',bank,index[bank],flush=True)
    assert index=={'primary':5,'peers':7}
    yield 'virtualcheck',std.counts()
    for key,items in sorted(finish.items()):
        yield 'finish',metrics(dict(zip(('bank','group','reference','stage'),key)),items)
    for key,items in sorted(acc.items()):
        yield 'virtual',metrics(dict(zip(('bank','group','white','conversion','reference','space'),key)),items)
    for name,group in [('light',bylight),('model',bymodel)]:
        for key,items in sorted(group.items()):
            yield name,metrics(dict(zip(('bank',name,'reference'),key)),items)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    cli = argparse.ArgumentParser(description=__doc__)
    for option in ('replay','gain-archive','firmware','spectra'):
        cli.add_argument('--'+option,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    rows = defaultdict(list)
    for key,row in run(args):
        rows[key].append(row)
    for key,records in rows.items():
        table((args.write or DATA)/('round_'+key+'.csv'),records,args.write is not None)
