"""Can the locus of a collection of unlabelled photos identify the sensor divisors?"""
from collections import defaultdict
import argparse
import numpy as np
from day_inputs import common,load,external,library,surfaces,SCENE_SKIN,materials,unit
from day_native import synth,stats,Lights
from day_trials import arguments,TILT
from day_reference import interpolate_white
from warm_native import planck
from h_cal import cases
from locus_fit import curve,solve
from simulate import DATA,table

DRAWS = 12


def trials(groups):
    for j in range(DRAWS):
        rng = np.random.default_rng(14920+j)
        w,a,l,c = [rng.permutation(groups[k])[:6] for k in ('warm','day','warmLED','coolLED')]
        yield dict(broad=np.array([w,a]), repeat=np.array([w,a])[:,:1].repeat(6,axis=1),
                   singleLED=np.array([np.vstack([l[:1],w[1:]]),a]),
                   warmLED=np.array([l,a]), bothLED=np.array([l,c]))


def run(args):
    data = common(args.spectra)
    nm,xyz = data[:2]
    days,leds = library(args.spectra,data)
    palette = external(args.lights,data)[-1]
    skin = surfaces(args.spectra)[np.setdiff1d(np.arange(1140),SCENE_SKIN)]
    groups = cases(args.spectra,args.lights,data)
    sources = [interpolate_white(days,xyz,np.linspace(5000.,7500.,351)),
               planck(nm,np.linspace(2200.,4400.,451))]
    out = defaultdict(list)
    for model,(bank,cm,s) in load(args.spectra)[0].items():
        det = Lights(cm,data,days,leds)
        curves = [curve(det.expected(z)) for z in sources]
        for j,deck in enumerate(trials(groups)):
            z = np.stack(list(deck.values())).reshape(len(deck),12,len(nm))
            neutral = np.log(unit(z@s))[...,[0,2]]
            tiles = defaultdict(list)
            for i in range(12):
                scenes = materials(palette,skin,j*12+i)
                for family in ('varied','portrait','dominant'):
                    rng = np.random.default_rng(73100+j*12+i)
                    x = synth(s,z[:,i],scenes[family],np.ones((len(deck),3)),rng)
                    tiles[family].append(stats(x)[0])
            observations = {name:np.stack(values,axis=1) for name,values in tiles.items()}
            observations['neutral'] = neutral
            for i,light in enumerate(deck):
                for family,whites in observations.items():
                    for pairs in (1,3,6):
                        q = whites[i].reshape(2,6,2)[:,:pairs].reshape(-1,2)
                        d = TILT[[0,2]]
                        # The simulated readout change is a fixed rescaling of
                        # both signal and its noise after exposure and selection.
                        for trim in ([False,True] if pairs>=3 else [False]):
                            ab,e,span,split,ok,drop = solve(q+np.log(d),curves,trim)
                            ref = solve(q,curves,trim)[0]
                            assert np.allclose(ref,ab/d,rtol=0,atol=1.e-9),(model,j,pairs,trim,light,family,ref,ab/d)
                            r,b = (ab/d-1)*100
                            key = bank,light,family,pairs,('trim' if trim else 'all')
                            out[key].append((r,b,e,span,split==pairs,ok,light=='singleLED' and drop==0))
    for key,values in sorted(out.items()):
        r,b,loss,span,balanced,passed,hit = np.array(values).T
        error = np.maximum(abs(r),abs(b))
        good = error<=3.
        choose = passed>0
        yield dict(zip('bank light scene pairs rule'.split(),key),n=len(r),
                   droppedLED=int(hit.sum()),equalSize=int(balanced.sum()),within3=int(good.sum()),
                   accept=int(choose.sum()),right=int((choose&good).sum()),
                   wrong=int((choose&~good).sum()),median=np.median(error),
                   p90=np.percentile(error,90),medianR=np.median(r),medianB=np.median(b),
                   medianLoss=np.median(loss),medianSpan=np.median(span))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    arguments(cmd)
    args = cmd.parse_args()
    table((args.write or DATA)/'locus_series.csv',list(run(args)),args.write is not None)
