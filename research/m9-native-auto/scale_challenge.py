"""Second light set for the wider mixture check. Reuse the earlier sensor models."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_inputs import common,signal,literal,sample
from blue_virtual import values,inputs,load_renderer
from scale_native import Scale,scale_vector,consensus,reference,planck
from scale_inputs import extended
from spectral_inputs import load,surfaces
from chart_test import TEST
from simulate import DATA,table


def extra_lights(root):
    s = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    for group,labels in [('fluorescent',['FL3.'+str(i) for i in range(1,16)]),
                         ('discharge',['HP'+str(i) for i in range(1,6)]),
                         ('other',['B','C','E','ID50','ID65'])]:
        for key in labels:
            yield group,sample(s[key])


def run(args):
    data = common(args.spectra)
    extra = extended(args.spectra)
    cams,_,_ = load(args.spectra)
    stimuli = surfaces(args.spectra)[TEST]
    lamps = list(extra_lights(args.spectra))
    core = load_renderer(args.gain_archive,args.firmware)
    nominal = inputs(args.gain_archive)[0]['current'][::-1]
    ref_light = planck(data[0],3000.)
    observed = dict(reference=ref_light,
                    ledMistake=sample(literal(args.spectra/'light.py','DATA_ILLUMINANTS_CIE')['LED-B2']))
    acc = defaultdict(list)
    for i,(bank,cm,s) in enumerate(cams.values()):
        model = Scale(cm,data,extra)
        anchors = {k:reference(model,a@s,ref_light) for k,a in observed.items()}
        for label,z in lamps:
            n,x = signal(stimuli,z,s)
            _,y = signal(stimuli,z,data[3])
            for truth in (.8,1.,1.25):
                v = n*scale_vector(truth)
                # The exact sensor neutral is available. No estimation noise.
                _,full,interval,g = model.estimate(v)
                methods = dict(unchanged=1.,planck=full,minimum=g,
                               guarded=consensus(model,v,v),oracle=truth)
                for name,(expected,difference) in anchors.items():
                    scale,cross = reference(model,(observed[name]@s)*scale_vector(truth),ref_light)
                    assert abs(scale-expected*truth)<1e-12 and abs(cross-difference)<1e-12
                    methods[name] = scale
                mats = {m:model.matrix(nominal,v,v,h) for m,h in methods.items()}
                scores = values(core,{a:x@b.T for a,b in mats.items()},y,960,measure=True)
                for method,h in methods.items():
                    result = scores[method]
                    change = result[:2]-scores['unchanged'][:2]
                    entry = [100*abs(h/truth-1),*result[:3],h!=1.,interval is None,
                             *(change < -1e-7),*(change > 1e-7)]
                    for key in ('all',label):
                        acc[bank,truth,key,method].append(entry)
        print('Challenged',i+1,flush=True)
    for (bank,truth,group,method),v in sorted(acc.items()):
        row = dict(bank=bank,injected=truth,group=group,method=method,n=len(v))
        a = np.array(v)
        row.update(zip('scaleErrorPct skin colours grey'.split(),a[:,:4].mean(0)))
        row.update(zip('changed unsupported skinBetter coloursBetter skinWorse coloursWorse'.split(),
                       a[:,4:].sum(0).astype(int)))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'scale_challenge.csv',list(run(args)),args.write is not None)
