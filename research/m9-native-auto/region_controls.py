"""Paired directional shifts on the earlier private phone grids. Never report frame IDs."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from colour_support import prepare,probe
from common_test import inputs
from method import locus_history
from native_cal import bind
from private_replay import read
from simulate import DATA,table
from split_return import cases,IDX,load_renderer

SELECT = [('base','base'),('white','white'),('colour','colour'),('both','both'),
          ('white','base'),('colour','base'),('base','white'),('base','colour')]


def measure(core,root):
    import study
    meta = inputs(root)
    def fetch(key):
        with np.load(root/'inputs'/(key+'.npz'),allow_pickle=False) as data:
            return dict(data)
    spec,raw,samples = [fetch(name) for name in ('native_pair','blocks','means')]
    cm = bind(spec['ids'],spec['cm'],spec['cc'],spec['ab'])
    history = locus_history(cm,np.load(root/'inputs'/'history.npy',allow_pickle=False))
    assert history is not None
    bv = {r['key']:int(r['Bv']) for r in read(root/'inputs'/'scene.csv')}
    frames = read(root/'inputs'/'captures.csv')
    assert len(frames)==20
    rows = defaultdict(list)
    for policy,h in [('history',history),('asShot',None)]:
        for frame in frames:
            key = frame['key']
            n = np.array([float(frame['nR']),1.,float(frame['nB'])])
            info,_ = probe(raw[key],bv[key],prepare(cm,n,h)[0],simulated=False)
            _,_,whites = cases(n,info,raw[key],bv[key])
            for i,j in SELECT:
                f = whites[IDX[i,j]]
                m = core.matrix(f,*meta)[0]
                for patch in ('skin','grey','light'):
                    tag = key+'_'+patch
                    if tag not in samples:
                        continue
                    label = patch
                    x = samples[tag]
                    if patch=='skin':
                        label = 'lampSkin' if frame['group']=='lamp' else 'otherSkin'
                    if patch=='light':
                        x = x.reshape(1,-1,3)
                    for conversion in ('current','bare'):
                        values = study.score(x/f,m[conversion],0,False,0)
                        rows[policy,conversion,label,i,j].append(values)
    previous = {(r['white'],r['group'],r['method']):r for r in read(DATA/'transfer_regions.csv')
                if r['lookup']=='usual'}
    checks = 0
    for (policy,conversion,label,i,j),values in sorted(rows.items()):
        a = np.array(values)
        assert len(a)==dict(lampSkin=3,otherSkin=8,grey=7,light=1)[label]
        base = np.array(rows[policy,conversion,label,'base','base'])
        skin = label.endswith('Skin')
        delta = core.wrap(a[:,3]-base[:,3]) if skin else a[:,2]-base[:,2]
        l,red,yellow,hue = a.mean(axis=0)
        if conversion=='current' and i==j:
            method = dict(base='original',white='whiteOnlyPhone',colour='colourOnlyPhone',both='direct')[i]
            ref = previous[policy,label,method]
            assert abs(yellow-float(ref['b']))<1e-6 and abs(red-float(ref['a']))<1e-6
            if skin:
                assert abs(hue-float(ref['hue']))<1e-6
            checks+=1
        yield dict(policy=policy,matrix=conversion,area=label,estimator=i,inverse=j,n=len(a),
                   meanL=l,meanA=red,meanB=yellow,hue=hue if skin else '',
                   change=delta.mean(),meanAbs=abs(delta).mean(),maxAbs=abs(delta).max(),
                   lower=int((delta < -1e-8).sum()),higher=int((delta > 1e-8).sum()))
    assert checks==32


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',required=True,type=Path)
    parser.add_argument('--firmware',required=True,type=Path)
    parser.add_argument('--write',type=Path)
    args = parser.parse_args()
    core = load_renderer(args.archive,args.firmware)
    table((args.write or DATA)/'region_controls.csv',list(measure(core,args.archive)),
          args.write is not None)
