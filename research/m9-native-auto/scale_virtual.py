"""Inject known changes of RAW scale and test recovery from a single neutral."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_virtual import values,load_renderer,inputs
from blue_inputs import signal,lights,validation
from scale_inputs import inputs_for_scale
from scale_native import Scale,scale_vector
from spectral_inputs import load
from chart_test import TEST
from simulate import DATA,table


def cases(common,refs,signals,key,s,additional,stimuli):
    for name,ref in refs.items():
        # Exclude all 12 standard light names used in the mixture envelope.
        if name in ('A','D65','LED-B1','LED-B5','D50','FL2','FL4','FL6','FL8','FL11','LED-RGB1','LED-V1'):
            continue
        typ = 'day' if name.startswith('D') else 'led' if name.startswith('LED') else 'fluorescent'
        n,x = signals[key,name]
        yield typ,n,x[TEST],ref['kaf'][1][TEST],960
    for _,typ,z in additional:
        n,x = signal(stimuli,z,s)
        yield typ,n,x,signal(stimuli,z,common[3])[1],3194


def run(args):
    core = load_renderer(args.gain_archive,args.firmware)
    target = inputs(args.gain_archive)[0]['current'][::-1]
    common,extra = inputs_for_scale(args.spectra)
    stimuli = validation(args.spectra)
    additional = list(lights(args.spectra,common[1]))
    cameras,refs,signals = load(args.spectra)
    groups = defaultdict(list)
    for j,(key,(bank,cm,s)) in enumerate(cameras.items()):
        model = Scale(cm,common,extra)
        for typ,n,x,y,num in cases(common,refs,signals,key,s,additional,stimuli):
            base = model.matrix(target,n,n)
            for truth in (.8,1.,1.25):
                # Sensor values and neutral change together. The published calibration
                # is unchanged. Rebalance at the exact observed white in every run.
                raw = x*n*scale_vector(truth)
                observed = n*scale_vector(truth)
                x2 = raw/observed
                assert np.allclose(x,x2,rtol=0,atol=1e-12)
                k,full,bounds,guard = model.estimate(observed)
                scales = dict(unchanged=1.,planck=full,minimum=guard,oracle=truth)
                predictions = {}
                for method,factor in scales.items():
                    a = model.matrix(target,observed,observed,factor)
                    if method=='oracle':
                        assert abs(a-base).max()<1e-10
                    predictions[method] = x2@a.T
                vals = values(core,predictions,y,num,measure=True)
                for method,g in scales.items():
                    stat = vals[method]
                    error = abs(np.log(g/truth))
                    step = stat[:2]-vals['unchanged'][:2]
                    datum = [error,abs(g/truth-1)*100,g,int(g!=1.),int(bounds is None),
                             *stat[[0,1,2,3,4]],*step,*(step < -1e-7),*(step > 1e-7)]
                    for cat in (typ,'all'):
                        groups[bank,truth,cat,method].append(datum)
        print('Tested',j+1,flush=True)
    for (bank,truth,typ,method),v in sorted(groups.items()):
        a = np.array(v)
        row = dict(bank=bank,injected=truth,group=typ,method=method,n=len(a))
        row.update(zip('logError scaleErrorPct meanScale'.split(),a[:,:3].mean(0)))
        row.update(changed=int(a[:,3].sum()),unsupported=int(a[:,4].sum()))
        row.update(zip('skin colours grey a b stepSkin stepColours'.split(),a[:,5:12].mean(0)))
        row.update(zip('skinBetter coloursBetter skinWorse coloursWorse'.split(),a[:,12:].sum(0).astype(int)))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'scale_virtual.csv',list(run(args)),args.write is not None)
