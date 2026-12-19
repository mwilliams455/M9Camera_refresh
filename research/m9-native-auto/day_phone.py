"""Archive diagnostic. No scene labels are assumed for private photographs."""
from pathlib import Path
from collections import defaultdict
import argparse
import numpy as np
from twin_dng import files,grid,header,raw_digest
from stable_logs import records
from day_inputs import common,training
from day_native import Detector,stats,unit
from simulate import DATA,table


def dates_fit(d,days,select):
    if not select.any():
        return None
    v = np.log(d)
    x = np.stack([np.median(v[select & (days==t)],axis=0) for t in np.unique(days[select])])
    centre = np.median(x,axis=0)
    return np.exp(centre),len(x),np.percentile(abs(x-centre).max(1),90)


def features(rgb):
    y,x = np.mgrid[:20,:30].reshape(2,-1)
    ok = (rgb.min(1)>.01)&(rgb.max(1)<.80)
    quad = 2*(y>=10)+(x>=15)
    rows = []
    for k in (-1,0,1,2,3):
        sample = rgb[ok & (quad!=k)]
        if len(sample)<60:
            return None
        if len(sample)>144:
            sample = sample[np.linspace(0,len(sample)-1,144,dtype=int)]
        rows.append(stats(sample[None]))
    return rows


def diagnostic(det,rows):
    vectors = [v for obs in rows for v in obs]
    inputs = [np.concatenate(t) for t in zip(*vectors)]
    p,q,ok,w = det.apply(*inputs)
    vote = p['joint'].reshape(-1,5)
    ok = ok.reshape(-1,5)
    d = q['joint'].reshape(-1,5,3)
    confident = (vote>=.8)&ok
    spread = np.ptp(np.log(d),axis=1).max(1)
    qualified = confident.all(1)&(spread<=.03)&(abs(np.log(d[:,0])).max(1)<=.36)
    return dict(joint=vote[:,0],shape=p['shape'][::5],nearest=p['nearest'][::5],
                stable=((vote>=.5)==(vote[:,:1]>=.5)).all(1),supported=ok[:,0],
                confident=confident[:,0],strict=qualified,d=d[:,0],white=w[::5])


def study(args):
    excl = {raw_digest(p,header(p)) for folder in args.raw for p in folder.glob('*.[dD][nN][gG]')}
    keys = {cm.tobytes():i for i,_,_,cm in records(args.logs)}
    matched = defaultdict(list)
    for path,d,cm in files(args.pool,excl):
        # Same provenance cohort as the prior two-white study. This is never
        # a detection rule and does not set gains or identify illumination.
        if cm.tobytes() not in keys or abs(d[50728]*1024-np.round(d[50728]*1024)).max()>=1e-4:
            continue
        matched[keys[cm.tobytes()]].append((cm,d[306][:10],features(grid(path,d))))
    assert len(excl)==20 and sum(map(len,matched.values()))==62
    data = common(args.spectra)
    training_set = training(args.spectra,data)
    for idx,items in sorted(matched.items()):
        cm = items[0][0]
        det = Detector(cm,data,*training_set)
        usable = [(date,obs) for m,date,obs in items if obs is not None]
        result = None
        if usable:
            ds,obs = zip(*usable)
            ds = np.array(ds)
            result = diagnostic(det,obs)
            result['dates'] = ds
        yield idx,len(items),det,result


def report(args):
    for idx,n,det,r in study(args):
        row = dict(stream=idx,n=n,usable=0,joint=0,shape=0,nearest=0,supported=0,
                   stable=0,confident=0,strict=0)
        if r is not None:
            row.update(usable=len(r['dates']))
            for k in list(row)[3:]:
                row[k] = int((r[k]>=.5).sum())
        for method in ('joint','confident','strict'):
            fit = None if r is None else dates_fit(r['d'],r['dates'],r[method]>=.5)
            row[method+'Days'] = fit[1] if fit else 0
            for name,j in [('Red',0),('Blue',2)]:
                row[method+name] = fit[0][j] if fit else ''
            row[method+'Spread'] = fit[2] if fit else ''
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('raw','pool','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'day_phone.csv',list(report(args)),args.write is not None)
