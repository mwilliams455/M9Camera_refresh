"""Does a useful starting white also give a reliable permanent sensor offset?"""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from day_phone import features
from twin_dng import header,files,grid,raw_digest
from stable_logs import records
from day_inputs import common,library
from day_native import Lights
from day_reference import interpolate_white
from warm_native import planck
from locus_fit import curve,solve
from fix_route import reference
from start_white import choose
from start_phone import phone,sampled
from scale_raw import selected
from simulate import DATA,table


def held(args):
    # Check the dense estimator and the actual starting white on the original
    # complete grids and with all measured regions removed, before projection.
    groups = defaultdict(list)
    kept = [v for v in phone(args.archive) if v[-1]]
    assert len(kept)==16
    for original,hidden in zip(kept,selected(args),strict=True):
        cm,n,full,bv,region = original
        assert np.array_equal(cm,hidden[0]) and np.array_equal(n,hidden[1]) and bv==hidden[3]
        target = sampled(region)
        if target is None:
            continue
        area = 'grey' if 'grey' in region else 'card'
        for mode,z in [('full',full),('hidden',hidden[2])]:
            dense = features(z)[0][0][0]
            start,final,ok,limited = reference(cm,n,z,bv)
            assert ok
            values = dict(dense=np.exp(dense),reported=n[::2],broad=start[::2],auto=final[::2])
            for method,x in values.items():
                red,blue = 100*(x/target[::2]-1.)
                groups[area,mode,method].append((red,blue,np.max(abs(x-n[::2]))>1.e-7))
    for key,v in sorted(groups.items()):
        r,b,changed = np.asarray(v).T
        err = np.maximum(abs(r),abs(b))
        yield dict(zip('area grid white'.split(),key),n=len(err),within=int((err<=3).sum()),
                   changed=int(changed.sum()),median=np.median(err),worst=err.max(),
                   r=np.mean(r),b=np.mean(b))


def pooled(args):
    # DNG AsShotNeutral is available as an imperfect anchor. Recording it
    # cannot establish which light was present or whether Auto WB was used.
    cm = next(records(args.logs))[-1]
    data = common(args.spectra)
    days,leds = library(args.spectra,data)
    det = Lights(cm,data,days,leds)
    curves = [curve(det.expected(z)) for z in
              (interpolate_white(days,data[1],np.linspace(5000.,7500.,351)),
               planck(data[0],np.linspace(2200.,4400.,451)))]
    excl = {raw_digest(p,header(p)) for folder in args.raw for p in folder.glob('*.[dD][nN][gG]')}
    assert len(excl)==20
    rows = []
    for path,d,m in files(args.pool,excl):
        if not np.array_equal(m,cm) or abs(d[50728]*1024-np.round(d[50728]*1024)).max()>=1.e-4:
            continue
        g = grid(path,d)
        obs = features(g)
        if obs is None:
            continue
        q,_,support,width = obs[0]
        n = d[50728]/d[50728][1]
        start = choose(cm,n,g)['broad']
        rows.append((d[306][:10],q[0],np.log(n[::2]),np.log(start[::2]),
                     support[0]>=.2 and width[0]>=.06,np.max(abs(n-start))>1.e-6))
    dates,mode,reported,broad,support,moved = map(np.array,zip(*rows))
    assert (len(rows),len(set(dates)),support.sum(),moved.sum())==(51,19,31,16)
    all_rows = np.ones(len(rows),bool)
    for method,q,keep in [('supported',mode,support),('asShot',reported,all_rows),
                          ('broad',broad,all_rows),('moved',broad,moved)]:
        x = np.stack([np.median(q[(dates==date)&keep],axis=0) for date in np.unique(dates[keep])])
        for trim in (False,True):
            value,loss,span,split,ok,_ = solve(x,curves,trim)
            yield dict(method=method,trim=int(trim),n=int(keep.sum()),dates=len(x),left=split,
                       red=value[0],blue=value[1],loss=loss,span=span,passFit=int(ok))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('archive','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    for name in ('raw','pool','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for key,method in [('regions',held),('starts',pooled)]:
        table((args.write or DATA)/('locus_'+key+'.csv'),list(method(args)),args.write is not None)
