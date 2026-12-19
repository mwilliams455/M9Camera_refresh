"""Test same-target transfers between physical streams. Every scored scene is flash off."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import argparse
import numpy as np
from stable_inputs import common,extended,sources
from scale_native import Scale
from spectral_inputs import load
from flash_native import known_white,relative
from flash_inputs import TILT
from flash_pairs import summarize
from native_cal import unit
from simulate import DATA,table


def closest(whites,anchor):
    # Pick an ordinary training illuminant using the designated reference lens only.
    return np.argmin(abs(np.log(whites/anchor)).max(1))


def tests(root):
    data = common(root)
    extra = extended(root)
    train = np.vstack([data[2],extra])
    unseen = sources(root,data)[1]
    cams = load(root)[0]
    # The five primary variants share a camera and cannot serve as five peers.
    anchors = [(cm,s) for bank,cm,s in cams.values() if bank=='peers']
    primaries = [(cm,s) for bank,cm,s in cams.values() if bank=='primary']
    allcams = anchors+primaries
    models = [Scale(cm,data,extra) for cm,s in allcams]
    bank = np.array([known_white(m,train) for m in models])
    acc = defaultdict(list)
    for family,z in unseen:
        light = np.stack([known_white(m,z) for m in models])
        truth = np.stack([unit(z@s) for cm,s in allcams])
        for ref in range(7):
            near = closest(bank[ref],truth[ref])
            nearBiased = closest(bank[ref],truth[ref]*TILT)
            for member in range(len(allcams)):
                if ref==member:
                    continue
                group = 'peer' if member<7 else 'primary'
                pair = [ref,member]
                signal = truth[pair].copy()
                signal[1] *= TILT
                cases = dict(knownLight=(signal,light[pair]),guessD65=(signal,bank[pair,0]),
                             trusted=(signal,bank[pair,near]),
                             biasedRef=(signal*[TILT,np.ones(3)],bank[pair,nearBiased]),
                             mismatch=(signal*[[1,1,1],[1.04,1,.96]],bank[pair,near]))
                for label,(x,nominal) in cases.items():
                    v = relative(x,nominal,0)[1]
                    for name in (family,'all'):
                        acc[group,name,label].append(v/TILT)
    return list(summarize(acc,'target lights method'))


def consensus(root):
    # What if there is no trusted anchor? Use one unknown main lens and two
    # peers. This tests an additional majority-is-correct assumption explicitly.
    data = common(root)
    extra = extended(root)
    train = np.vstack([data[2],extra])
    unseen = sources(root,data)[1]
    cams = load(root)[0]
    sensors = [(cm,s) for label in ('peers','primary') for bank,cm,s in cams.values() if bank==label]
    models = [Scale(cm,data,extra) for cm,s in sensors]
    bank = np.array([known_white(m,train) for m in models])
    acc = defaultdict(list)
    for family,z in unseen:
        truth = np.stack([unit(z@s) for cm,s in sensors])
        for member in range(7,12):
            for a,b in combinations(range(7),2):
                idx = [member,a,b]
                for name,d in [('one',np.array([TILT,np.ones(3),np.ones(3)])),
                               ('common',np.tile(TILT,(3,1))),('none',np.ones((3,3)))]:
                    x = truth[idx]*d
                    q = np.log(x[:,None,:]/bank[idx])
                    k = np.argmin(np.median(abs(q).max(2),axis=0))
                    inferred = np.exp(q[0,k]-np.median(q[:,k],axis=0))
                    acc[name,].append(inferred/d[0])
    return list(summarize(acc,'disturbed'))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,func in [('relative',tests),('consensus',consensus)]:
        table((args.write or DATA)/('flash_'+name+'.csv'),func(args.spectra),args.write is not None)
