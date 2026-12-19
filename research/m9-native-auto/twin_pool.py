"""Fit on anonymous DNG groups. Keep all the older validation frames separate."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from stable_logs import records
from scale_native import Scale,project
from scale_inputs import common,extended
from twin_native import methods,template,observe,anchors,match
from twin_dng import files,grid,header,raw_digest
from simulate import DATA,table


def groups(args):
    # Compare the Bayer payload, even when metadata containers differ.
    exclude = {raw_digest(p,header(p)) for root in args.raw for p in root.glob('*.[dD][nN][gG]')}
    assert len(exclude)==20
    keys = {cm.tobytes():(i,cm) for i,dates,n,cm in records(args.logs)}
    pool = defaultdict(list)
    seen = 0
    for p,d,cm in files(args.pool,exclude):
        seen += 1
        if cm.tobytes() not in keys:
            continue
        n = d[50728]
        # Archive provenance check only. The matcher never tests a device's
        # white precision. Repeat with these two questionable whites included.
        original = abs(n*1024-np.round(n*1024)).max()<1e-4
        pool[cm.tobytes()].append((d[306][:10],n,grid(p,d),original))
    assert seen==79 and sum(map(len,pool.values()))==64
    data,extra = common(args.spectra),extended(args.spectra)
    for key,(idx,cm) in keys.items():
        if key not in pool:
            continue
        rows = pool[key]
        dates,n,raw,original = map(np.asarray,zip(*rows))
        model = Scale(cm,data,extra)
        shape = template(model,data)
        k,_,valid = project(*model.spectral,n)
        obs = [observe(w,x) for w,x in zip(n,raw)]
        yield idx,model,shape,dates,n,original,k,valid,obs


def subset(obs,days,sel):
    return [obs[i] for i in np.flatnonzero(sel)],days[sel]


def run(args):
    counts,rows,folds = [],[],[]
    for idx,model,shape,days,n,original,k,valid,obs in groups(args):
        for setname,sel in [('base',original),('coolSide',original & (k>5300)),
                            ('allWhites',np.ones(len(days),bool))]:
            if setname!='base' and idx!=1:
                continue
            samples,dates = subset(obs,days,sel)
            counts.append(dict(stream=idx,subset=setname,n=len(samples),dates=len(np.unique(dates)),
                               warm=int((k[sel]<3800).sum()),cool=int((k[sel]>=5500).sum()),
                               outside=int((~valid[sel]).sum()),supported=sum(o['supported'] for o in samples),
                               broad=sum(o['supported'] and o['width']>.06 for o in samples)))
            if len(samples)<2:
                continue
            ref = anchors(model.cm)
            for tol in (.01,.03,.05):
                for mode,item in methods(model.cm,samples,dates,shape,tol).items():
                    if item is None:
                        continue
                    d = item['d']
                    span = item['span']
                    a,b = item['pair']
                    rows.append(dict(stream=idx,subset=setname,mode=mode,tol=tol,
                                     pairs=item['count'],gap=item['gap'],armA=item['armA'],armD=item['armD'],
                                     spread='' if np.isnan(span) else span,ready=int(item['ready']),
                                     red=d[0],blue=d[2],common=np.sqrt(d[0]*d[2]),
                                     rawEnds=int(samples[a]['supported'])+int(samples[b]['supported'])))
                    if idx!=1 or tol!=.03 or setname!='base':
                        continue
                    partial = [match(ref,*subset(samples,dates,dates!=date),mode,shape,tol)
                               for date in np.unique(dates)]
                    partial = [v for v in partial if v is not None]
                    estimates = np.array([v['d'] for v in partial])
                    changes = 100*abs(estimates/d-1).max(1)
                    folds.append(dict(mode=mode,folds=len(partial),accepted=sum(v['ready'] for v in partial),
                                      redMin=estimates[:,0].min(),redMax=estimates[:,0].max(),
                                      blueMin=estimates[:,2].min(),blueMax=estimates[:,2].max(),
                                      worstPct=changes.max(),over3=int((changes>3).sum())))
    for name,parts in [('pool',counts),('matches',rows),('dates',folds)]:
        table((args.write or DATA)/('twin_'+name+'.csv'),parts,args.write is not None)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('pool','raw','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    run(cli.parse_args())
