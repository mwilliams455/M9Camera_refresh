"""Vary flash spectrum, scene and subtraction defects before allowing a correction."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from scale_native import Scale,planck
from stable_inputs import common,extended
from spectral_inputs import load
from method import td0,mat
from native_cal import unit
from flash_inputs import lamps,readings,LEDS,TILT
from flash_native import isolate,combine,known_white
from simulate import DATA,table


def summarize(acc,keys):
    for idx,values in sorted(acc.items()):
        a = np.stack(values)
        worst,r,b = (100*abs(a-1)).max(1),100*(a[:,0]-1),100*(a[:,2]-1)
        valid = np.isfinite(worst)
        row = dict(zip(keys.split(),idx))
        row.update(n=len(a),accepted=int(valid.sum()),within3=int((worst<=3).sum()),
                   bad=int((worst[valid]>3).sum()))
        for k,v in [('redAbsPct',abs(r)),('blueAbsPct',abs(b)),('meanPct',worst),
                    ('p90Pct',worst),('maxPct',worst)]:
            fn = dict(p90Pct=lambda x:np.percentile(x,90),maxPct=np.max).get(k,np.mean)
            row[k] = fn(v[valid]) if valid.any() else ''
        yield row


def fault(kind,data):
    nm = data[0]
    variants = dict(ideal={},weak=dict(h=.025),strong=dict(h=.82),
                    meterShift=dict(ratio=1.1),normalised=dict(ratio=1.1),
                    flickerUp=dict(change=1.05),flickerMixed=dict(change=[1.03,1.,.97]),
                    motion=dict(move=.2),shading=dict(gradient=.08),
                    tinted=dict(material=1.+.12*(nm-550.)/170.),
                    mildTint=dict(material=1.+.04*(nm-550.)/170.),
                    partial=dict(h=.08,gradient=.15),fewPhotons=dict(noise=8.))
    return variants[kind]


def run(args):
    data = common(args.spectra)
    lights = lamps(args.spectra)
    cams = load(args.spectra)[0]
    extra = extended(args.spectra)
    cases = 'ideal weak strong meterShift normalised flickerUp flickerMixed motion shading tinted mildTint partial fewPhotons'
    acc = defaultdict(list)
    stress = defaultdict(list)
    for bank,cm,s in cams.values():
        model = Scale(cm,data,extra)
        for led in LEDS:
            z = lights[led]
            xyz = z@data[1]
            temp = td0(xyz)[0]
            refs = dict(spectrum=known_white(model,z),xyz=unit(mat(cm,temp)@xyz),
                        cctOnly=known_white(model,planck(data[0],temp)),
                        assumeD65=known_white(model,lights['D65']),
                        assumeB4=known_white(model,lights['LED-B4']),
                        exactSensor=unit(z@s))
            for name,d in [('tilted',TILT),('clean',np.ones(3))]:
                pairs = [isolate(*readings(s,d,lights[a],z,j)) for j,a in enumerate(('A','D50'))]
                for key,ref in refs.items():
                    v = combine(pairs,ref)
                    for group in (led,'all'):
                        acc[bank,group,name,key].append(v/d if v is not None else np.full(3,np.nan))
            if led not in ('LED-B3','LED-B4','LED-B5'):
                continue
            for kind in cases.split():
                for test,(a,b) in [('same',('A','A')),('different',('A','D50'))]:
                    params = fault(kind,data)
                    for seed in range(6):
                        pairs = []
                        for j,x in enumerate((a,b)):
                            off,on = readings(s,TILT,lights[x],z,seed*2+j,**params)
                            pairs.append(isolate(off,on,params['ratio'] if kind=='normalised' else 1.))
                        v = combine(pairs,refs['spectrum'])
                        stress[bank,test,kind].append(v/TILT if v is not None else np.full(3,np.nan))
    yield 'spectra',list(summarize(acc,'bank light truth method'))
    yield 'faults',list(summarize(stress,'bank ambient issue'))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('flash_'+name+'.csv'),rows,args.write is not None)
