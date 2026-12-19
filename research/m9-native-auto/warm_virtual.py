"""Test a current-frame blue response, keeping all pixel gains and exposure paired."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from blue_inputs import common,validation,lights,signal
from blue_virtual import values,anchors,matrices,load_renderer,inputs,load,TEST
from blue_native import relative_blue
from warm_native import NativeLamp,point,planck,fit,inverse_base,rebuild,limited,ratio_trial
from spectral_inputs import surfaces
from simulate import DATA,table,ANCHORS

FIELDS = 'skin colours grey a b redPct greenPct bluePct bgPct absBgPct clipColours'.split()
SECOND = (2200,2425,2600,2775,2856,3025,3175,3375,3625,3875,4125)
BASE = ('H','off','previous','auto','nativeOld','native','strictOld','strict')


def twin(nm,s):
    """A different nonnegative spectrum that is exactly indistinguishable on white."""
    bands = np.exp(-.5*((nm[None]-np.array([440.,545.,630.])[:,None])/10.)**2)
    given = planck(nm,2700)@s
    levels = np.linalg.solve((bands@s).T,given)
    assert levels.min()>0
    z = levels@bands
    assert abs(z@s/given-1).max()<1e-12
    return z


def ablate(lamp,n):
    # Remove only LED-B1 from the old method. Also check A alone, and A + D65.
    t,parts = [],[]
    for loc,m in lamp.previous.fits:
        w = 1./(((loc-point(n))**2).sum(axis=1)+1e-15)
        parts.append(w/w.sum())
        t.append([np.average(m,axis=0,weights=w*mask) for mask in
                  ([1,1,0,1],[1,1,0,0],[0,1,0,0],[0,0,1,0])])
    return np.mean(t,axis=0),np.mean(parts,axis=0)


def cases(dat,v,v2,key,s,refs,signals,extra):
    for label,ref in refs.items():
        if label in ANCHORS:
            continue
        typ = 'day' if label.startswith('D') else ('led' if label.startswith('LED') else 'fluorescent')
        n,x = signals[key,label]
        yield typ,label,n,x[TEST],ref['kaf'][1][TEST],960,None
    for label,typ,z in extra:
        n,x = signal(v,z,s)
        yield typ,label,n,x,signal(v,z,dat[3])[1],3194,z
    for k in (*SECOND,0):
        z = planck(dat[0],k) if k else twin(dat[0],s)
        n,x = signal(v2,z,s)
        yield 'intermediate' if k else 'twin','BB'+str(k) if k else 'bands',n,x,signal(v2,z,dat[3])[1],960,z


def aggregate(groups):
    for idx,series in sorted(groups.items()):
        group,bank,model,ev = idx
        names = list(series[0])
        data = np.array([[z[k] for k in names] for z in series])
        for i,k in enumerate(names):
            base = dict(native='nativeOld',strict='strictOld',limited='strictOld',flatThird='strictOld').get(k,'previous')
            if k.startswith('new'):
                base = 'old'+k[3:]
            d = data[:,i]
            row = dict(bank=bank,group=group,model=model,ev=ev,method=k,n=len(series))
            row.update(zip(FIELDS,d.mean(axis=0)))
            row['compare'] = base
            for title,ref in [('Prev',base),('Off','off')]:
                diff = d[:,:2]-data[:,names.index(ref),:2]
                for j,metric in enumerate(('skin','colours')):
                    row[metric+'Win'+title] = int((diff[:,j]<-1e-7).sum())
                    row[metric+'Loss'+title] = int((diff[:,j]>1e-7).sum())
                row['bothWin'+title] = int((diff.max(axis=1)<-1e-7).sum())
                row['maxSkinLoss'+title] = diff[:,0].max()
            yield row


def run(args):
    core = load_renderer(args.gain_archive,args.firmware)
    meta = inputs(args.gain_archive)
    target = meta[0]['current'][::-1]
    cams,refs,signals = load(args.spectra)
    dat = common(args.spectra)
    nm,xyz,lamps,q,r = dat
    v,v2 = validation(args.spectra),surfaces(args.spectra)[TEST]
    extra = list(lights(args.spectra,xyz))
    group,each,causes,stress = [defaultdict(list) for _ in range(4)]
    order = defaultdict(int)
    rows,other = [],[]
    control = defaultdict(list)
    for key,(bank,cm,s) in cams.items():
        order[bank] += 1
        idx = order[bank]
        lamp = NativeLamp(cm,dat)
        doubled = [NativeLamp(cm[[i,i]],dat) for i in (0,1)]
        fits = anchors(key,cm,signals,refs)
        for typ,label,n,x,y,size,z in cases(dat,v,v2,key,s,refs,signals,extra):
            thermal = typ in ('warm','intermediate')
            orig = typ in ('day','led','fluorescent')
            k,gap,w = lamp.locate(n)
            prior = lamp.previous.predict(n)
            current = lamp.predict(n)
            forced = lamp.under(planck(nm,k))
            assert abs(prior+w*(forced-prior)-current).max()<1e-12
            m = matrices(core,meta,cm,n,fits,bank=='primary')
            on,off = m['improved']
            bare = m['old'][1]
            strict = inverse_base(cm,target,n)
            if bank=='peers':
                assert abs(strict-bare).max()<1e-11
            def blue(t):
                a = relative_blue(off,t)
                assert np.array_equal(a[:2],off[:2])
                return a
            # Strict methods take no F, H or ForwardMatrix. The isolated test keeps R,G.
            methods = dict(H=on,off=off,previous=blue(prior),auto=blue(current),
                           nativeOld=rebuild(bare,prior,prior),native=rebuild(bare,current,current),
                           strictOld=rebuild(strict,prior,prior),strict=rebuild(strict,current,current),
                           forced=blue(forced))
            bounded,fraction = limited(lamp,n,strict)
            ratio,ratioK,_,rw = ratio_trial(lamp,n)
            methods['ratio'] = blue(ratio)
            methods['limited'] = rebuild(strict,current,bounded)
            methods['flatThird'] = rebuild(strict,current,current+w*(strict-forced)/3)
            step = methods['auto'][2]-methods['previous'][2]
            for j,channel in [(0,'onlyRG'),(2,'onlyBG')]:
                a = methods['previous'].copy()
                a[2,j] += step[j]
                a[2,1] -= step[j]
                methods[channel] = a
            assert abs(methods['onlyRG']+methods['onlyBG']-methods['previous']-methods['auto']).max()<1e-12
            if thermal:
                methods['doubleD65'],methods['doubleA'] = [blue(l.predict(n)) for l in doubled]
            if thermal or typ=='twin':
                alt,weight = ablate(lamp,n)
                methods.update(noB1=blue(alt[0]),two=blue(alt[1]),onlyA=blue(alt[2]),
                               onlyLED=blue(alt[3]),knownLamp=blue(lamp.under(z)),
                               knownSensor=blue(m['matched']),knownBoth=blue(fit(s,q,z,r)))
            if thermal:
                for name,offset in [('hotter',[-.05,0,.05]),('cooler',[.05,0,-.05]),
                                    ('green',[-.05,0,-.05]),('magenta',[.05,0,.05])]:
                    fake = n*np.exp(offset)
                    methods['old'+name] = blue(lamp.previous.predict(fake))
                    methods['new'+name] = blue(lamp.predict(fake))
            assert all(abs(a.sum(axis=1)-1).max()<1e-9 for a in methods.values())
            pred = {a:x@b.T for a,b in methods.items()}
            vals = values(core,pred,y,size,measure=True)
            controls = ['previous','off','auto','ratio','onlyRG','onlyBG','strictOld','strict','flatThird','limited']
            if thermal:
                controls += ['doubleD65','doubleA']
            check = {a:vals[a] for a in controls}
            control['original' if orig else typ,bank,0,0].append(check)
            if thermal and int(label[2:])<2856:
                control[typ+'below',bank,0,0].append(check)
            for ev in ((0,-1,1) if thermal else (0,)):
                stats = vals if not ev else values(core,{a:pred[a] for a in BASE},y,size,.5*2.**ev,True)
                sub = {a:stats[a] for a in BASE}
                group[typ,bank,0,ev].append(sub)
                if orig:
                    group['original',bank,0,ev].append(sub)
                if thermal:
                    band = 'below' if int(label[2:])<2856 else 'above'
                    group[typ+band,bank,0,ev].append(sub)
                if ev==0 and (thermal or orig):
                    each['original' if orig else typ,bank,idx,ev].append(sub)
            if thermal or typ=='twin':
                subset = {a:vals[a] for a in ('off','previous','auto','forced','noB1','two','onlyA','onlyLED',
                                              'knownLamp','knownSensor','knownBoth')}
                causes[typ,bank,0,0].append(subset)
                if thermal:
                    causes[typ+band,bank,0,0].append(subset)
                    sub = {a:vals[a] for a in vals if a.startswith(('old','new')) or a in ('off','previous','auto')}
                    stress[typ,bank,0,0].append(sub)
                if label=='BB2700':
                    twin_n = n.copy()
                if typ=='twin':
                    assert abs(twin_n-n).max()<1e-12
                # Exact split of B change. Relative blue fixes all neutral values.
                drow = methods['auto'][2]-methods['previous'][2]
                skin = x[:size]
                terms = 100*drow[[0,2]]*(skin[:,[0,2]]-skin[:,1:2])/y[:size,2:3]
                assert abs(terms.sum(1).mean()-(vals['auto'][7]-vals['previous'][7]))<1e-10
                row = dict(bank=bank,model=idx,group=typ,lamp=label,k=k,gap=gap,blend=w,
                           baseShare=fraction,weightA=weight[1],weightLED=weight[2],rg=terms[:,0].mean(),bg=terms[:,1].mean())
                for a in ('off','previous','auto','noB1','knownLamp','knownSensor','knownBoth','strict','limited'):
                    row[a+'Skin'],row[a+'B'] = vals[a][[0,4]]
                rows.append(row)
            else:
                other.append(dict(bank=bank,model=idx,group=typ,lamp=label,k=k,gap=gap,blend=w,ratioK=ratioK,ratioBlend=rw,ratio=vals['ratio'][0],
                                  old=vals['previous'][0],new=vals['auto'][0],forced=vals['forced'][0],
                                  coloursOld=vals['previous'][1],coloursNew=vals['auto'][1]))
        print('Replayed',bank,idx,flush=True)
    assert order==dict(primary=5,peers=7)
    for name,blocks in [('summary',group),('models',each),('causes',causes),('stress',stress),('controls',control)]:
        yield name,list(aggregate(blocks))
    yield 'lamps',rows
    yield 'other',other


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('firmware','gain-archive','spectra'):
        cli.add_argument('--'+key,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for label,rows in run(args):
        table((args.write or DATA)/('warm_'+label+'.csv'),rows,args.write is not None)
