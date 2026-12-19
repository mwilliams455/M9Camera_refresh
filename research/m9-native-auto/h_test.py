"""Check the FULL historical matrix, changing no other stage within each pair."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from stable_native import auto
from stable_inputs import common,sources
from day_inputs import external
from blue_inputs import signal
from blue_virtual import inputs,load_renderer,labs
from spectral_inputs import load,surfaces,OMITTED
from chart_test import UNSEEN
from estimator import M9,evaluate,target
from native_cal import unit
from method import mat,td0
from warm_native import inverse_base
from start_white import curve
from simulate import DATA,table


def scenarios(args,data):
    sky,led,flu,_,palette = external(args.lights,data)
    lights = [(name,z) for name,pool in [('day',sky),('LED',led),('FL',flu)] for z in pool]
    lights += [(g,z) for g,z in sources(args.spectra,data)[1] if g in ('warm','mixed')]
    assert len(lights)==238 and palette.shape==(99,39)
    return lights,palette


def references(data,r,z,core):
    xyz = z@data[1]
    m = mat(M9,td0(xyz)[0])
    u = unit(m@xyz)
    _,y = signal(r,z,data[3])
    a = m@(z[:,None]*data[1]).T
    alt = r@(a/a.sum(1,keepdims=True)).T
    for name,colour in [('KAF',y),('matrix',alt)]:
        end = evaluate(colour[:600]*u,358)[1]
        for wb,factor in [('lock',1.),('auto',u/target(*end))]:
            yield (name,wb),labs(core,colour[600:]*factor*.5)[:,1:]


def summary(key,rows):
    a = np.array(rows)
    diff = a[:,1]-a[:,0]
    improve,worse = diff<-1e-7,diff>1e-7
    row = dict(zip('bank model light target wb'.split(),key),n=len(a))
    for i,label in enumerate(('skin','colour','grey','skinB')):
        row[label+'On'],row[label+'Off'] = a[:,:,i].mean(0)
        if i<2:
            row[label+'Better'] = int(improve[:,i].sum())
            row[label+'Worse'] = int(worse[:,i].sum())
            row[label+'P90Change'] = np.percentile(diff[:,i],90)
    row['bothBetter'] = int((improve[:,0]&improve[:,1]).sum())
    row['bothWorse'] = int((worse[:,0]&worse[:,1]).sum())
    return row


def trials(args,data,lights,palette):
    core = load_renderer(args.gain_archive,args.firmware)
    meta = inputs(args.gain_archive)
    h = meta[0]['chart']
    assert np.max(abs(h.sum(1)-1))<1e-10
    stim = surfaces(args.spectra)
    r = np.vstack([stim[UNSEEN],stim[OMITTED],palette,np.full((1,len(data[0])),.2)])
    assert r.shape==(1660,39) and not np.intersect1d(UNSEEN,OMITTED).size
    refs = [dict(references(data,r,z,core)) for _,z in lights]
    for model,(bank,cm,s) in load(args.spectra)[0].items():
        path = curve(cm)
        for (group,z),ref in zip(lights,refs,strict=True):
            n,x = signal(r,z,s)
            final = auto(cm,path,n,x[:600]*n,358,np.ones(3),'nearest',True)[1]
            for wb,f in [('lock',n),('auto',final)]:
                if bank=='primary':
                    b = core.matrix(f,*meta)[0]['bare']
                else:
                    b = inverse_base(cm,meta[0]['current'][::-1],f)
                pred = x[600:]*(n/f)
                lab = labs(core,np.stack([pred@(h@b).T,pred@b.T])*.5)[:,:,1:]
                for name in ('KAF','matrix'):
                    delta = lab-ref[name,wb]
                    e = np.linalg.norm(delta,axis=2)
                    if wb=='lock':
                        assert np.all(e[:,-1]==0)
                    a = np.stack([e[:,:960].mean(1),e[:,960:-1].mean(1),
                                  e[:,-1],delta[:,:960,1].mean(1)],axis=1)
                    assert np.isfinite(a).all()
                    yield bank,model,group,name,wb,a
        print('Checked',model,flush=True)


def run(args):
    data = common(args.spectra)
    acc = defaultdict(list)
    for bank,model,group,name,wb,a in trials(args,data,*scenarios(args,data)):
        for key in [(model,'all'),('all',group),('all','all')]:
            acc[bank,*key,name,wb].append(a)
    return [summary(key,rows) for key,rows in sorted(acc.items())]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra','lights'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'h_pairs.csv',run(args),args.write is not None)
