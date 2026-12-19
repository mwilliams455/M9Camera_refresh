"""Counterfactual Auto controls. Never use a reference endpoint in camera code."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np

from chart_test import (AREAS, inputs, load, load_renderer, matrices, anchors,
                        SCENE, TEST, render)
from colour_support import prepare, probe
from estimator import target
from native_cal import unit
from simulate import ANCHORS, DATA, table
from transfer import pull
from zone_weights import snapshot


def compare(core,meta,root):
    cameras,refs,signals = load(root)
    tally = defaultdict(list)
    for model,(bank,cm,_) in cameras.items():
        fits = anchors(model,cm,signals,refs)
        for light,r in refs.items():
            if light in ANCHORS:
                continue
            n,x = signals[model,light]
            u,y = r['kaf']
            raw = x[SCENE]*n
            info,_ = probe(raw,358,prepare(cm,n)[0])
            p = info['base']['V']
            end,classes,weight,_,_ = snapshot(raw@p.T)
            ref,zones,refweight,_,_ = snapshot(y[SCENE]*u)
            assert end==info['base']['end']
            t = target(*ref)
            goal = render(core,.5*y[TEST]*(u/t))
            # First keep the inverse, then also remove the projected starting-white
            # offset. A fourth path moves the known target gain to after conversion.
            for name,f,g in [('auto',pull(p,target(*end)),np.ones(3)),
                             ('referenceEnd',pull(p,t),np.ones(3)),
                             ('referenceRatio',pull(p,unit(p@n)*t/u),np.ones(3)),
                             ('referencePost',n,u/t)]:
                m = matrices(core,meta,cm,f,fits,bank=='primary')['improved']
                out = render(core,.5*((x[TEST]*n/f)@m.transpose(0,2,1))*g)
                errors = np.linalg.norm((out-goal)[:,:,1:],axis=2)
                if name=='referencePost':
                    assert errors[:,-1].max()==0.
                for area,ids in AREAS.items():
                    for group in ('all23',light):
                        tally[bank,group,name,area].append(np.r_[
                            errors[:,ids].mean(1),end!=ref,np.mean(classes!=zones),
                            weight==0,refweight==0,end,ref])
    prior = {}
    for filename,key in [('chart_summary','group'),('chart_detail','name')]:
        with (DATA/(filename+'.csv')).open() as stream:
            for r in csv.DictReader(stream):
                if r['white']=='auto' and r['test']=='improved':
                    prior[r['bank'],r[key],r['sample']] = r
    for (bank,group,name,sample),rows in sorted(tally.items()):
        a = np.stack(rows)
        on,off,moved,err,none,refnone,ex,ey,rx,ry = a.mean(0)
        if name=='auto':
            old = prior[bank,group,sample]
            assert abs(on-float(old['on']))<1e-6 and abs(off-float(old['off']))<1e-6
        yield dict(bank=bank,group=group,white=name,sample=sample,n=len(a),
                   on=on,off=off,change=off-on,differentEnds=int(a[:,2].sum()),
                   classDiffPct=100*err,zeroVotes=int(a[:,4].sum()),refZeroVotes=int(a[:,5].sum()),
                   autoX=ex,autoY=ey,refX=rx,refY=ry)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ('gain-archive','firmware','spectra'):
        parser.add_argument('--'+opt,type=Path,required=True)
    parser.add_argument('--write',type=Path)
    args = parser.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    rows = list(compare(core,inputs(args.gain_archive),args.spectra))
    table((args.write or DATA)/'chart_endpoints.csv',rows,args.write is not None)
