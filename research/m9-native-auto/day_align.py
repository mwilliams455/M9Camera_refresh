"""Can one stable sensor translation solve the classification problem across scenes?"""
from collections import defaultdict
import argparse
import numpy as np
from scipy.spatial import cKDTree
from day_inputs import external,load,common,library,materials,surfaces,SCENE_SKIN,td0
from blue_inputs import validation
from day_native import Lights,neutral,synth,stats
from day_trials import arguments,TILT
from simulate import DATA,table


def alignment(model,w,dates,spread=.035):
    """Each day gets equal weight. Combine unlabelled white estimates using a
    bounded two-dimensional search. Keep alternative near-tied solutions."""
    q = np.log(w[:,[0,2]])
    seq = np.linspace(-.36,.36,61)
    grid = np.stack(np.meshgrid(seq,seq),axis=-1).reshape(-1,2)
    tree = cKDTree(np.vstack(model.refs))
    dist = tree.query(q[:,None]-grid)[0]
    votes = np.exp(-.5*(dist/spread)**2)
    per = np.stack([votes[dates==k].mean(0) for k in np.unique(dates)])
    score = per.mean(0)
    best = score.argmax()
    winner = grid[best]
    rivals = grid[score>=score[best]-.02]
    edge = abs(winner).max()>=.35999
    span = np.ptp(rivals,axis=0).max()
    if len(per)>1:
        jack = grid[(per.sum(0)-per).argmax(1)]
        change = abs(jack-winner).max()
    else:
        change = np.inf
    safe = len(per)>=6 and not edge and span<=.06 and change<=.03601 and score[best]>=.5
    return dict(d=neutral(winner[None])[0],span=span,change=change,edge=edge,score=score[best],safe=safe)


def classify(model,w,d):
    q = np.log((w/d)[:,[0,2]])
    a,b = [cKDTree(x).query(q)[0] for x in model.refs]
    return a<b


def setup(args):
    data = common(args.spectra)
    sky,led,flu,glass,mat = external(args.lights,data)
    # A date contributes to one side only, even if several spectra were taken.
    dates = np.array([p.name.split('-')[0] for p in sorted(args.lights.glob('*K.csv'))])
    use = np.isin(dates,np.unique(dates)[::2])
    dayA,dayB = sky[use],sky[~use]
    assert len(dayA)>=6 and len(dayB)>=6
    rng = np.random.default_rng(1733)
    ledA,ledB = np.split(led[rng.permutation(len(led))],[68])
    tests = dict(day=dayB,led=ledB,skyGlass=glass[~use],mixed=(ledB[:len(dayB)]+dayB)*.5)
    train = library(args.spectra,data)
    skin = surfaces(args.spectra)[np.setdiff1d(np.arange(1140),SCENE_SKIN)]
    return data,train,(dayA,ledA,flu),tests,mat,skin


def observe(lights,s,actual,palette,skin,seed,contaminated=False):
    w,ok = [],[]
    rng = np.random.default_rng(seed)
    choices = ['varied','portrait','dominant'] if contaminated else ['varied','portrait']
    for i,z in enumerate(lights):
        r = materials(palette,skin,seed*1000+i)[choices[i%len(choices)]]
        x = synth(s,z[None],r,actual[None],rng)
        white,_,support,width = stats(x)
        w.append(neutral(white)[0])
        ok.append(support[0]>=.2 and width[0]>=.06)
    return np.array(w),np.array(ok)


def experiment(args,repeats=6):
    build_skin = validation(args.spectra)[:-25]
    data,train,(sky,led,flu),tests,palette,skin = setup(args)
    registry = {}
    for idx,(bank,cm,s) in enumerate(load(args.spectra)[0].values()):
        if cm.tobytes() not in registry:
            registry[cm.tobytes()] = Lights(cm,data,*train)
        model = registry[cm.tobytes()]
        for truth,d in [('tilted',TILT),('clean',np.ones(3))]:
            held = {k:observe(x,s,d,palette,skin,992)[0] for k,x in tests.items()}
            for k in ('day','led'):
                t = td0(tests[k]@data[1])[0]
                held[k+'Band'] = held[k][(t>=5000)&(t<=7000)]
            for seed in range(repeats):
                rng = np.random.default_rng(4465+seed)
                a = sky[rng.choice(len(sky),12,replace=len(sky)<12)]
                b = led[rng.choice(len(led),12,replace=False)]
                both = np.vstack([a,b])
                rough = np.vstack([both,flu[:6],.5*(a[:6]+b[:6])])
                options = {'off':np.ones(3),'ideal':d}
                for tag,lights in [('balanced',both),('dayOnly',a),('ledOnly',b),('distractors',rough)]:
                    w,keep = observe(lights,s,d,palette,build_skin,600+seed,tag=='distractors')
                    # Distinct simulated visits. This does not assert a new
                    # physical recording date for each published spectrum.
                    prof = alignment(model,w[keep],np.arange(keep.sum()))
                    options[tag] = prof['d']
                    if tag=='balanced':
                        options['guard'] = prof['d'] if prof['safe'] else np.ones(3)
                yield idx,bank,truth,d,model,held,options,seed
        print('Aligned model',idx+1,flush=True)


def run(args):
    acc = defaultdict(list)
    for idx,bank,truth,d,model,held,options,seed in experiment(args):
        for name,v in options.items():
            e = 100*abs(v/d-1)
            rates = [classify(model,w,v).mean() for w in held.values()]
            acc[bank,truth,name].append([e.max(),e[0],e[2],np.any(abs(v-1)>1e-5),*rates])
    for (bank,truth,name),values in sorted(acc.items()):
        a = np.stack(values)
        row = dict(bank=bank,truth=truth,source=name,n=len(a),within3=int((a[:,0]<=3).sum()),
                   adjusted=int(a[:,3].sum()),p90Pct=np.percentile(a[:,0],90))
        row.update(zip(['meanPct','redPct','bluePct'],a[:,:3].mean(0)))
        row.update(zip(held.keys(),a[:,4:].mean(0)))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    arguments(cmd)
    args = cmd.parse_args()
    table((args.write or DATA)/'day_align.csv',list(run(args)),args.write is not None)
