"""Fixed white, fixed exposure, candidates without H and privileged diagnostic controls."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from blue_inputs import common,validation,lights,signal
from blue_native import Response,proposals,relative_blue,lock_pair
from chart_test import load,anchors,matrices,SCENE,TEST,inputs,load_renderer
from estimator import evaluate,target
from simulate import ANCHORS,DATA,table
from start_white import choose,curve,projections,decide,reports


def labs(core,x):
    return core.lab8(core.render(x.reshape(-1,3),0.,False)).reshape(x.shape)


def values(core,pred,goal,size,scale=.5,measure=False):
    # Equal RGB pairs represent flat surfaces, verified against the firmware in ROUND.
    names = list(pred)
    p = np.array(list(pred.values()))
    assert p.shape==(len(names),len(goal),3) and np.isfinite(p).all()
    ref = labs(core,goal*scale)
    delta = labs(core,p*scale)-ref[None]
    ab = np.hypot(delta[...,1],delta[...,2])
    ratio = 100*((p[:,:size]/goal[:size])-1)
    rg = 100*((p[:,:size,2]/p[:,:size,1])/(goal[:size,2]/goal[:size,1])-1)
    assert (p[:,:size]>0).all()
    buf = np.column_stack([ab[:,:size].mean(1),ab[:,size:-1].mean(1),ab[:,-1],
                          delta[:,:size,1:].mean(1),ratio.mean(1),rg.mean(1),abs(rg).mean(1),
                          ((p[:,size:-1]*scale>1)|(p[:,size:-1]<0)).any(2).mean(1)])
    if measure:
        assert np.ptp(p[:,-1],axis=0).max()<1e-10
        assert (ab[:,-1]==0).all()
    return dict(zip(names,buf))


def oracle(src,goal):
    """Unavailable to a renderer. Only one linear output channel changes per test."""
    out = {}
    for j,k in enumerate('RGB'):
        q = src.copy()
        q[:,j] = goal[:,j]
        out['true'+k] = q
    t = src.copy()
    t[:,2] = src[:,1]*goal[:,2]/goal[:,1]
    out['trueRatio'] = t
    return out


def summary(group):
    fields = 'skin colours grey a b redPct greenPct bluePct bgPct absBgPct clipColours'.split()
    for keys,records in sorted(group.items()):
        keys = dict(zip(('bank','set','white','group','ev','model'),keys))
        names = list(records[0])
        data = np.array([[d[k] for k in names] for d in records])
        base = data[:,names.index('off')]
        h = data[:,names.index('H')]
        for i,k in enumerate(names):
            z = data[:,i]
            row = dict(**keys,method=k,n=len(records))
            row.update(zip(fields,z.mean(0)))
            for label,other in [('Off',base),('H',h)]:
                diff = z[:,:2]-other[:,:2]
                for j,what in enumerate(('skin','colours')):
                    row[what+'Better'+label] = int((diff[:,j]<-1e-7).sum())
                    row[what+'Worse'+label] = int((diff[:,j]>1e-7).sum())
                row['bothBetter'+label] = int((diff.max(1)<-1e-7).sum())
            yield row


def run(args):
    core = load_renderer(args.gain_archive,args.firmware)
    meta = inputs(args.gain_archive)
    dat = common(args.spectra)
    cameras,refs,signals = load(args.spectra)
    fresh = validation(args.spectra)
    extra = list(lights(args.spectra,dat[1]))
    assert len(extra)==18
    predictions = {k:Response(cm,dat) for k,(_,cm,_) in cameras.items()}
    generics = {k:Response(cm,(*dat[:-1],None)) for k,(_,cm,_) in cameras.items()}
    acc,details = defaultdict(list),defaultdict(list)
    order = defaultdict(int)
    main = ('H','off','relative','native','ratioFit')
    def record(setname,white,category,bank,idx,ev,vals):
        acc[bank,setname,white,'all',ev,0].append(vals)
        if ev==0 and white in ('neutral','auto','sharedGain'):
            acc[bank,setname,white,category,ev,0].append({k:vals[k] for k in main})
            if white=='neutral':
                details[bank,setname,white,'all',ev,idx].append({k:vals[k] for k in main})
    for name,(bank,cm,s) in cameras.items():
        order[bank] += 1
        idx = order[bank]
        fits = anchors(name,cm,signals,refs)
        lookup = curve(cm)
        def options(f):
            m = matrices(core,meta,cm,f,fits,bank=='primary')
            on,off = m['improved']
            t = predictions[name].predictions(f)
            alt = generics[name].predict(f)
            variants = proposals(off,m['fit'],m['old'][1],t,alt)
            variants['ratioFit'] = predictions[name].ratio_fit(f,off)
            # Reproduce previous H / no-H using the older CM-only fit as well.
            # Changing the archived H and fit F cannot change the fully rebuilt row.
            bare = m['old'][1]
            rebuilt = (2*t.mean(0)+bare)/3
            assert abs(relative_blue(rebuilt,t.mean(0))-variants['native']).max()<1e-12
            variants['oldNative'] = m['nativeFit'][1]
            variants['oldH'] = m['nativeFit'][0]
            # A negative control. Average all *other calibrations* at the same numeric white.
            unique = {cameras[k][1].tobytes():v for k,v in predictions.items()}
            wrong = [v.predict(f) for k,v in unique.items() if k!=cm.tobytes()]
            assert len(wrong)==7
            variants['otherCalibration'] = relative_blue(off,np.mean(wrong,axis=0))
            assert np.array_equal(variants['relative'][:2],off[:2])
            assert all(abs(v.sum(1)-1).max()<1e-9 for v in variants.values())
            return dict(H=on,**variants)
        for lamp,ref in refs.items():
            if lamp in ANCHORS:
                continue
            category = 'day' if lamp.startswith('D') else ('led' if lamp.startswith('LED') else 'fluorescent')
            n,x = signals[name,lamp]
            y = ref['kaf'][1][TEST]
            options_n = options(n)
            base = {k:x[TEST]@a.T for k,a in options_n.items()}
            # Change only the metadata used to look up the B-G response.
            for label,prior in reports(n).items():
                b = relative_blue(options_n['off'],predictions[name].predict(prior))
                if label=='clean':
                    assert np.allclose(b,options_n['relative'],atol=1e-10,rtol=0.)
                else:
                    base['prior'+label.title()] = x[TEST]@b.T
            base.update(oracle(base['off'],y))
            for ev in (-1,0,1):
                use = base if ev==0 else {k:base[k] for k in main}
                record('original','neutral',category,bank,idx,ev,
                       values(core,use,y,960,.5*2.**ev,True))
            # Vary the white once. All H and blue options then use that exact white.
            raw = x[SCENE]*n
            chosen = choose(cm,n,raw)['broad']
            p,w,_ = projections(cm,chosen,lookup,True)['nearest']
            f = decide(raw,358,p,w)[1]
            locked = options(f)
            response = predictions[name]
            locked['lookupSource'] = relative_blue(locked['off'],response.predict(chosen))
            locked['twoWhites'] = lock_pair(locked['off'],response.predict(chosen),chosen,f)
            locked['nativeSource'] = relative_blue(locked['rebuilt'],response.predict(chosen))
            locked['lookupDelta'] = locked['off']+(options_n['relative']-options_n['off'])
            assert np.allclose(chosen,n,rtol=0,atol=1e-12)
            auto = {k:(x[TEST]*n/f)@a.T for k,a in locked.items() if k in (*main,'lookupSource','lookupDelta','twoWhites','nativeSource')}
            for label in ('kaf','qeWhite'):
                u,j = ref[label]
                g = u/target(*evaluate(j[SCENE]*u)[1])
                assert np.max(abs(auto['twoWhites'][-1]-auto['off'][-1]))<1e-10
                label2 = 'auto' if label=='kaf' else 'altAuto'
                record('original',label2,category,bank,idx,0,values(core,auto,y*g,960))
                if label=='kaf':
                    paired = {k:base[k]*g for k in main}
                    record('original','sharedGain',category,bank,idx,0,
                           values(core,paired,y*g,960,measure=True))
        for lamp,category,light in extra:
            n,x = signal(fresh,light,s)
            _,y = signal(fresh,light,dat[3])
            variants = {k:x@a.T for k,a in options(n).items() if k in (
                        *main,'half','absolute','oldNative','oldH','otherCalibration','generic','rebuilt')}
            record('extra','neutral',category,bank,idx,0,
                   values(core,variants,y,3194,measure=True))
        print('Checked',bank,idx,flush=True)
    assert order=={'primary':5,'peers':7}
    return list(summary(acc)),list(summary(details))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+key,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for label,rows in zip(('virtual','models'),run(args)):
        table((args.write or DATA)/('blue_'+label+'.csv'),rows,args.write is not None)
