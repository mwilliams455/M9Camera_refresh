"""Separate what changed in the estimated and reference white when the palette changed."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from colour_support import prepare,probe
from common_test import SCENE,NO_SKIN,SCORED,SEGMENTS
from estimator import evaluate,target
from simulate import ANCHORS,DATA,table
from spectral_inputs import load
from split_return import lab,load_renderer
from transfer import balanced,pull,swap_matrices


def run(core,source):
    cameras,refs,signals = load(source)
    rows = defaultdict(list)
    for model,(bank,cm,_) in cameras.items():
        for light,targets in refs.items():
            if light in ANCHORS:
                continue
            n,x = signals[model,light]
            info,_ = probe(x[SCENE]*n,358,prepare(cm,n)[0])
            p = info['base']['V']
            c = dict(swap_matrices(n,p,info['mid_both']['V']))['colourOnly']
            assert abs(c@n-p@n).max()<1e-10
            both = []
            for ids in (SCENE,NO_SKIN):
                grid = x[ids]*n
                old,new = grid@p.T,grid@c.T
                assert abs(old[:270]-new[:270]).max()<1e-10
                e0,e1 = [target(*evaluate(z)[1]) for z in (old,new)]
                both.extend([pull(p,e0),pull(p,e1),pull(c,e1)])
            predictions = (x[SCORED]*n/np.stack(both)[:,None,:])@balanced(p,n).T
            pred = lab(core,predictions*.5)
            for kind in ('kaf','matrix'):
                u,y = targets[kind]
                aim = np.stack([y[SCORED]*u/target(*evaluate(y[ids]*u)[1]) for ids in (SCENE,NO_SKIN)])
                goal = lab(core,aim*.5)
                # [reference palette, phone palette, method, patch]
                err = np.linalg.norm(pred[None,:,:,1:]-goal[:,None,:,1:],axis=-1).reshape(2,2,3,-1)
                for patch,ix in SEGMENTS.items():
                    score = err[:,:,:,ix].mean(axis=3)
                    for j,name in ((1,'estimate'),(2,'joint')):
                        delta = score[:,:,j]-score[:,:,0]
                        a,b = delta[0]
                        c0,d = delta[1]
                        phone = .5*((b-a)+(d-c0))
                        reference = .5*((c0-a)+(d-b))
                        assert abs(d-a-phone-reference)<1e-9
                        rows[bank,kind,patch,name].append([a,b,c0,d,phone,reference])
    keys = ('mixed','changePhoneGrid','changeReferenceGrid','noSkin','phoneEffect','referenceEffect')
    for (bank,kind,patch,name),stats in sorted(rows.items()):
        assert len(stats)==(115 if bank=='primary' else 161)
        yield dict(bank=bank,reference=kind,sample=patch,method=name,n=len(stats),
                   **dict(zip(keys,np.mean(stats,axis=0))))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--gain-archive',required=True,type=Path)
    p.add_argument('--firmware',required=True,type=Path)
    p.add_argument('--spectra',required=True,type=Path)
    p.add_argument('--write',type=Path)
    args = p.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    table((args.write or DATA)/'scene_effects.csv',list(run(core,args.spectra)),args.write is not None)
