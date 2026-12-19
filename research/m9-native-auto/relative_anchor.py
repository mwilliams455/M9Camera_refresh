"""Test a candidate neutral in the unlabelled RAW grid and a halfway sensitivity control."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from chart_test import SCENE, TEST, anchors, inputs, load, load_renderer, matrices
from estimator import target, evaluate
from guard import gap
from native_cal import unit
from relative_test import metrics, paired
from relative_white import prepare_relative
from simulate import ANCHORS, DATA, table, sources, layouts
from transfer import pull


def candidate(raw,n):
    """Seek a repeated chromaticity across brightness levels near the reported neutral."""
    x = raw[(raw.min(axis=1)>.01)&(raw.max(axis=1)<.8)]
    if len(x)<60:
        return None
    uv = np.log(unit(x)[:,[0,2]]/n[[0,2]])
    keep = abs(uv).max(1)<=.25
    uv,x = uv[keep],x[keep]
    if len(x)<60:
        return None
    # Pick the best populated 0.06 by 0.06 neighbourhood. Break ties by
    # distance to the reported white, never by the reference or scene label.
    u,v = uv.T
    counts = ((abs(u[:,None]-u)<=.03)&(abs(v[:,None]-v)<=.03)).sum(1)
    if counts.max()<60:
        return None
    j = np.argmin(np.where(counts==counts.max(),u*u+v*v,np.inf))
    members = abs(uv-uv[j]).max(1)<=.03
    dark,bright = np.percentile(x[members,1],[10,90])
    if bright<2*dark:
        return None
    return unit(np.median(unit(x[members]),axis=0))


def variants(cm,n,raw,bv=358,history=None,normalise=True):
    _,p,w,maps = prepare_relative(cm,n,history,normalise)
    t = target(*evaluate(raw@maps[2].T,bv)[1])
    f = pull(p,t)
    a = candidate(raw,n)
    choices = dict(full=f,half=pull(p,np.sqrt(w*t)))
    if a is None:
        choices.update(patch=f,patchHalf=f,restart=f)
        return choices,p,None
    v = unit(p@a)
    choices.update(patch=a,patchHalf=pull(p,np.sqrt(v*t)))
    _,p2,_,maps2 = prepare_relative(cm,a,history,normalise)
    t2 = target(*evaluate(raw@maps2[2].T,bv)[1])
    choices['restart'] = pull(p2,t2)
    return choices,p,a


def stress():
    a,b = np.random.default_rng(1216),np.random.default_rng(19464)
    groups = defaultdict(list)
    for bank,model,source,cm,n,u,x,y,x2,y2 in sources():
        for layout,variant,z,ref in layouts(x,y,x2,y2,a,b):
            if bank!='peers':
                continue
            for label,r in [('clean',n),('warm',n*np.exp([-.15,0.,.15]))]:
                raw = z*n
                c = candidate(raw,r)
                valid = c is not None
                d = gap(n,c) if valid else np.nan
                groups[label,variant if layout=='variable' else layout].append((valid,d))
    for (label,layout),rows in sorted(groups.items()):
        valid,d = np.array(rows).T
        hit = np.isfinite(d)
        yield dict(report=label,scene=layout,n=len(rows),accepted=int(valid.sum()),
                   overFive=int((d>5).sum()),meanIfAccepted=d[hit].mean() if hit.any() else '')


def run(core,meta,root):
    cameras,refs,signals = load(root)
    groups = defaultdict(list)
    for model,(bank,cm,_) in cameras.items():
        fits = anchors(model,cm,signals,refs)
        for light in refs:
            if light in ANCHORS:
                continue
            n,x = signals[model,light]
            u,y = refs[light]['kaf']
            raw = x[SCENE]*n
            truth = u/target(*evaluate(y[SCENE]*u)[1])
            for label,bias in [('clean',0.),('warm',-.15),('cool',.15)]:
                assumed = n*np.exp([bias,0.,-bias])
                choices,p,a = variants(cm,assumed,raw)
                transforms = {k:matrices(core,meta,cm,f,fits,bank=='primary')['improved']
                              for k,f in choices.items()}
                for k,e in metrics(core,transforms,y[TEST]*truth,x,n,choices):
                    target_grey = unit(transforms[k]@(n/choices[k]))
                    values = [gap(v,truth) for v in target_grey]
                    groups[bank,label,k].append((e,a is not None,*values))
        print('Checked anchor',model,flush=True)
    for key,rows in sorted(groups.items()):
        vals,ok,on,off = zip(*rows)
        r = paired(('bank','report','method'),key,vals)
        r.update(accepted=sum(ok),realisedOn=np.mean(on),realisedOff=np.mean(off))
        yield r


def phone(core,root):
    import study
    from method import locus_history
    from native_cal import bind
    from private_replay import read
    folder = root/'inputs'
    def unpack(k):
        with np.load(folder/(k+'.npz'),allow_pickle=False) as z:
            return dict(z)
    meta = inputs(root)
    spec,tiles,blocks = map(unpack,('native_pair','means','blocks'))
    cm = bind(spec['ids'],spec['cm'],spec['cc'],spec['ab'])
    bv = {r['key']:int(r['Bv']) for r in read(folder/'scene.csv')}
    h = locus_history(cm,np.load(folder/'history.npy',allow_pickle=False))
    data = defaultdict(list)
    for r in read(folder/'captures.csv'):
        key = r['key']
        n = np.array([float(r['nR']),1.,float(r['nB'])])
        for name,hist in [('native',None),('history',h)]:
            methods,_,a = variants(cm,n,blocks[key],bv[key],hist,False)
            for method,f in methods.items():
                m = core.matrix(f,*meta)[0]
                for area in ('grey','skin','light'):
                    if key+'_'+area not in tiles:
                        continue
                    x = tiles[key+'_'+area]
                    if area=='light':
                        x = x.reshape(1,-1,3)
                    label = area
                    if area=='skin':
                        label = 'lampSkin' if r['group']=='lamp' else 'otherSkin'
                    values = [study.score(x/f,m[k],0.,False,0)[3 if area=='skin' else 2]
                              for k in ('sensor','noChart')]
                    data[name,method,label].append((a is not None,*values))
    for (path,k,area),rows in sorted(data.items()):
        ok,a,b = np.array(rows).T
        yield dict(path=path,method=k,area=area,n=len(rows),accepted=int(ok.sum()),
                   on=a.mean(),off=b.mean(),change=(b-a).mean())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    for opt in ('gain-archive','archive','firmware','spectra','write'):
        cli.add_argument('--'+opt,type=Path)
    args = cli.parse_args()
    def save(name,values):
        table((args.write or DATA)/('relative_'+name+'.csv'),list(values),args.write is not None)
    save('support',stress())
    if args.archive:
        core = load_renderer(args.archive,args.firmware)
        save('anchor_phone',phone(core,args.archive))
    if args.gain_archive:
        core = load_renderer(args.gain_archive,args.firmware)
        save('anchor',run(core,inputs(args.gain_archive),args.spectra))
