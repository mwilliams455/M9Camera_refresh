"""Unlabelled neutral tests on the public grids and additional surface controls."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from guard import gap
from method import solve,mat,light
from simulate import ANCHORS, DATA, sources, layouts, table
from start_white import cluster, select, reports
from native_cal import unit


def summarise(acc):
    for (bank,scene,offset,choice),pairs in sorted(acc.items()):
        a,b,q = np.array(pairs).T
        changed = q>1e-7
        yield dict(bank=bank,scene=scene,offset=offset,choice=choice,n=len(a),
                   changed=int(changed.sum()),improved=int((b<a-1e-7).sum()),
                   harmed=int((b>a+1e-7).sum()),over5=int((b>5).sum()),
                   introduced5=int(((b>5)&(a<=5)).sum()),mean=b.mean(),
                   median=np.median(b),p90=np.percentile(b,90),worst=b.max())


def collect(acc,cm,bank,entries):
    if not entries:
        return
    pairs = np.array([[reported,group[1],group[0]] for scene,truth,reported,offset,group in entries])
    def batch(v):
        try:
            return solve(cm,v)[1]
        except (ValueError,np.linalg.LinAlgError):
            if len(v)==1:
                return np.full((1,3),np.nan)
            return np.concatenate([batch(x) for x in np.array_split(v,2)])
    ds = batch(pairs)
    for (scene,truth,reported,offset,group),d in zip(entries,ds):
        changes = select(reported,group,d[1:]-d[0])
        for choice,z in changes.items():
            if not np.isfinite(d).all():
                z = reported
            vals = gap(reported,truth),gap(z,truth),gap(z,reported)
            for k in (scene,'all'):
                acc[bank,k,offset,choice].append(vals)


def public():
    a,b = np.random.default_rng(1216),np.random.default_rng(19464)
    acc = defaultdict(list)
    for bank,model,light,cm,n,u,x,y,x2,y2 in sources():
        entries = []
        for layout,variant,raw,ref in layouts(x,y,x2,y2,a,b):
            if bank!='peers':
                continue
            scene = variant if layout=='variable' else layout
            for label,v in reports(n).items():
                entries.append((scene,n,v,label,cluster(raw*n,v)))
        collect(acc,cm,'peers',entries)
    yield from summarise(acc)


def stress(root):
    from spectral_inputs import load,SCENE_SKIN
    from common_test import SCENE
    cameras,refs,signals = load(root)
    acc = defaultdict(list)
    level = np.tile(np.linspace(.1,.65,100),6)[:,None]
    for name,(bank,cm,_) in cameras.items():
        entries = []
        for lamp in refs:
            if lamp in ANCHORS:
                continue
            n,x = signals[name,lamp]
            tests = [('balanced',x[SCENE]*n),
                     ('onlySkin',x[np.resize(SCENE_SKIN,600)]*n*level)]
            # A single coloured material over a range of lightness. All ten
            # held-out test colours plus the first two portrait patches.
            for j in range(1140,1152):
                tests.append(('oneMaterial',x[j]*n*level))
                idx = np.where(np.arange(600)%5==0,1152+(j%6),j)
                tests.append(('twoMaterials',x[idx]*n*level))
            for scene,raw in tests:
                for label,v in reports(n).items():
                    entries.append((scene,n,v,label,cluster(raw,v)))
            # Same RAW and reported white can be a neutral under a different
            # illuminant or a coloured surface. Model a smooth colour cast in
            # sensor space along the native constant-Duv curve as a hard control.
            t,d,_ = solve(cm,n)
            tt = 1e6/(1e6/t+35.)
            q = unit(mat(cm,tt)@light(tt,d))
            v = level*q
            v[::5] *= np.array([.5,.8,.3])
            # Both entries have identical observations. Only the expected answer changes.
            group = cluster(v,n)
            entries.append(('tintedSurface',n,n,'identical',group))
            entries.append(('differentWhite',q,n,'identical',group))
        collect(acc,cm,bank,entries)
    yield from summarise(acc)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    def save(name,rows):
        table((args.write or DATA)/('start_'+name+'.csv'),list(rows),args.write is not None)
    save('control',public())
    if args.spectra:
        save('stress',stress(args.spectra))
