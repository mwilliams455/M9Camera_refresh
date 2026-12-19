"""Out-of-sample daylight discrimination, source collisions and divisor accuracy."""
from pathlib import Path
from collections import defaultdict
import argparse
import numpy as np
from day_inputs import common,load,surfaces,SCENE_SKIN,external,training,materials,match_white,td0
from day_native import Detector,synth,stats,unit,neutral
from flash_inputs import TILT
from simulate import DATA,table

DRAWS = 6
MODES = ('white','shape','joint','nearest')


def decks(data,ext,s):
    sky,led,flu,glass,_ = ext
    ids,metamer = match_white(sky,led,s)
    assert len(sky)==44 and len(led)==137
    # A daylight and a commercial LED at equal observer Y.
    mix = (sky+led[np.arange(len(sky))*23%len(led)])*.5
    return dict(sky=sky,led=led,glass=glass,fluorescent=flu,mixed=mix,
                matchedSky=sky[ids],matchedLED=metamer)


def observe(det,data,ext,s,skin,d,draws=DRAWS):
    deck = decks(data,ext,s)
    z = np.vstack(list(deck.values()))
    index = np.cumsum([0]+[len(x) for x in deck.values()])
    n = len(z)
    expected = det.expected(z)
    truth = unit(z@s)
    k = td0(z@data[1])[0]
    rows,names = [],[]
    for j in range(draws):
        for name,r in materials(ext[-1],skin,j).items():
            rng = np.random.default_rng(66300+j)
            # One set of materials per draw is shared by all sources. For the
            # sensor-white challenge use identical noise draws in each pair.
            x = synth(s,z,r,np.broadcast_to(d,(n,3)),rng)
            if len(deck['matchedLED']):
                for v,light in enumerate(('matchedSky','matchedLED')):
                    a,b = index[-3+v],index[-2+v]
                    x[a:b] = synth(s,z[a:b],r,np.broadcast_to(d,(b-a,3)),np.random.default_rng(1330+j))
            rows.append(stats(x))
            names.append((j,name))
    p,q,supported,white = det.apply(*[np.concatenate(t) for t in zip(*rows)])
    for i,(j,name) in enumerate(names):
        for a,b,label in zip(index[:-1],index[1:],deck):
            if b==a:
                continue
            v = slice(i*n+a,i*n+b)
            info = {key:value[v] for key,value in p.items()}
            vals = {key:value[v] for key,value in q.items()}
            # Oracle controls isolate the surface and sensitivity errors.
            vals.update(knownLamp=white[v]/neutral(expected[a:b]),
                        knownBoth=truth[a:b]*d/neutral(expected[a:b]))
            yield j,name,label,k[a:b],info,vals,supported[v],white[v]


def collect(model,d,data,ext,s,skin):
    for j,scene,label,k,p,q,ok,white in observe(model,data,ext,s,skin,d):
        yield j,scene,label,p,q,ok
        if label in ('sky','led'):
            sel = (k>=5000)&(k<=7000)
            yield j,scene,label+'Band',{i:a[sel] for i,a in p.items()},{i:a[sel] for i,a in q.items()},ok[sel]


def run(args):
    data = common(args.spectra)
    ext = external(args.lights,data)
    fixtures = training(args.spectra,data)
    mats = surfaces(args.spectra)
    skin = mats[np.setdiff1d(np.arange(1140),SCENE_SKIN)]
    counts,errors = defaultdict(list),defaultdict(list)
    dets = {}
    for i,(bank,cm,s) in enumerate(load(args.spectra)[0].values()):
        if cm.tobytes() not in dets:
            dets[cm.tobytes()] = Detector(cm,data,*fixtures)
        model = dets[cm.tobytes()]
        for truth,d in [('clean',np.ones(3)),('tilted',TILT)]:
            for j,scene,label,p,q,ok in collect(model,d,data,ext,s,skin):
                confident = ok & (p['joint']>=.8)
                votes = [(p[name]>=.5) for name in MODES]
                counts[bank,truth,scene,label].append(np.column_stack([*votes,ok,confident,p['joint']]))
                if label not in ('sky','skyBand','led','mixed','glass'):
                    continue
                if scene not in ('varied','portrait','dominant'):
                    continue
                for name,v in q.items():
                    if name in ('knownLamp','knownBoth') and label not in ('sky','skyBand'):
                        continue
                    e = (v/d-1)*100
                    errors[bank,truth,scene,label,name].append(np.column_stack(
                        [abs(e[:,0]),abs(e[:,2]),abs(e).max(1),confident]))
        print('Scored model',i+1,flush=True)
    classes = []
    for (bank,truth,scene,label),items in sorted(counts.items()):
        a = np.vstack(items)
        row = dict(bank=bank,truth=truth,scene=scene,light=label,n=len(a))
        row.update(zip(MODES+('supported','accepted'),a[:,:6].sum(0).astype(int)))
        row.update(meanVote=a[:,6].mean())
        classes.append(row)
    yield 'class',classes
    trials = []
    for (bank,truth,scene,label,name),items in sorted(errors.items()):
        x = np.vstack(items)
        r,b,e,ok = x.T
        ok = ok>0
        trials.append(dict(bank=bank,truth=truth,scene=scene,light=label,method=name,n=len(e),
                           redPct=r.mean(),bluePct=b.mean(),meanPct=e.mean(),p90Pct=np.percentile(e,90),
                           within3=int((e<=3).sum()),accepted=int(ok.sum()),
                           acceptedGood=int(((e<=3)&ok).sum()),
                           acceptedPct=e[ok].mean() if ok.any() else ''))
    yield 'error',trials


def arguments(cli):
    for name in ('spectra','lights'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    arguments(cmd)
    args = cmd.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('day_'+name+'.csv'),rows,args.write is not None)
