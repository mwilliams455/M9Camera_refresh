"""Anonymous calibration-level results. Use separate private primary and sidecar folders."""
from collections import defaultdict
import argparse
import json
from pathlib import Path
import numpy as np
from native_cal import bind
from scale_logs import pair
from scale_inputs import common,extended
from scale_native import Scale
from stable_native import fit,predict,white,daylight_offset,daylight,allowed,coverage,band
from simulate import DATA,table


def records(roots):
    seen = set()
    groups = defaultdict(list)
    for root in roots:
        for p in sorted(root.rglob('*_M9_*.json')):
            if p.name.endswith('_M9_PRIMARY.json'):
                r = json.loads(p.read_bytes())['renderer']
                c,a = r['sourceCalibrationAudit1A'],r['rawShadingAudit1A']
            elif p.name.endswith('_M9_SOURCECAL1A.json'):
                c = json.loads(p.read_bytes())
                a = json.loads(p.with_name(p.name.replace('SOURCECAL1A','RAWSHADING1A')).read_bytes())
            else:
                continue
            for key in ('dngPath','captureResultCameraId','iso','exposureTimeSeconds','focalLengthMm',
                        'whiteLevel','blackLevel','captureResultMatchesRequestedPhysicalCamera'):
                assert c[key]==a[key],key
            name = Path(c['dngPath']).stem
            assert name not in seen and p.name.startswith(name+'_M9_')
            assert c['captureResultMatchesRequestedPhysicalCamera']
            assert c['nativeDualIlluminantMetadataComplete']
            seen.add(name)
            assert a['captureColorCorrectionMode'] in (0,1)
            if a['captureColorCorrectionMode']!=1:
                continue
            cm = bind(pair(c,'nativeReferenceIlluminant').tolist(),pair(c,'nativeColorMatrix'),
                      pair(c,'nativeCalibrationTransform'))
            n = np.asarray(c['nativeSensorNeutralColorPoint'])
            groups[cm.tobytes()].append((name[4:12],n,cm,round(c['focalLengthMm'],2)))
    assert len(seen)==177 and sum(map(len,groups.values()))==176 and len(groups)==7
    for i,rows in enumerate(sorted(groups.values(),key=lambda a:(-len(a),a[0][3])),1):
        day,n,cm,fl = zip(*rows)
        assert len(set(fl))==1
        yield i,np.array(day),np.stack(n),cm[0]


def profiles(roots,spectra):
    data = common(spectra)
    extra = extended(spectra)
    for i,dates,n,cm in records(roots):
        model = Scale(cm,data,extra)
        k,r = white(model,n)
        adj = daylight_offset(model,data[2][0])
        yield i,dates,model,k,r,adj


def splits(dates,k):
    for ds in np.unique(dates):
        yield 'date',dates==ds,dates!=ds
    for idx,tag in enumerate(('warm','middle','cool')):
        test = band(k)==idx
        if test.any() and (~test).any():
            yield tag,test,~test
    split = np.unique(dates)[len(np.unique(dates))//2]
    yield 'later',dates>=split,dates<split


def run(args):
    summary,transfer = [],[]
    for i,dates,model,k,r,adj in profiles(args.logs,args.spectra):
        names = ('warm','middle','cool')
        row = dict(stream=i,n=len(k),dates=len(np.unique(dates)),covered=int(allowed(k,dates)),
                   d65Ratio=np.exp(adj))
        for j,(tag,count) in enumerate(zip(names,coverage(k,dates))):
            sel = band(k)==j
            row[tag+'Count'] = int(sel.sum())
            row[tag+'Dates'] = count
            row[tag+'Median'] = np.exp(np.median(r[sel])) if count else ''
        summary.append(row)
        if not row['covered']:
            continue
        coef = fit(k,r,dates,adj)
        for method in ('smooth','fixed','slope'):
            lo,hi = predict(coef[method],[3000.,6500.])
            row[method+'Warm'],row[method+'Cool'] = lo,hi
        # Bootstrap whole dates. Dispersion is conditional on this particular light mix.
        rng = np.random.default_rng(1812)
        days = np.unique(dates)
        daily = np.array([np.median((r-adj*daylight(k))[dates==d]) for d in days])
        boot = np.exp(np.median(rng.choice(daily,(5000,len(days))),axis=1))
        row['low'],row['high'] = np.percentile(boot,[2.5,97.5])
        acc = defaultdict(list)
        for name,test,train in splits(dates,k):
            assert not np.any(test&train)
            models = fit(k[train],r[train],dates[train],adj)
            for method,param in models.items():
                pred = predict(param,k[test])
                q = np.exp(r[test]-daylight(k[test])*adj)
                gap = 100*(q/pred-1)
                acc[name,method].append((pred,gap,len(np.unique(dates[train])),
                                         allowed(k[train],dates[train])))
        for (name,method),a in sorted(acc.items()):
            pred,gap,nd,ready = zip(*a)
            g,h = np.concatenate(pred),np.concatenate(gap)
            transfer.append(dict(stream=i,holdout=name,method=method,n=len(h),folds=len(a),
                  minDates=min(nd),qualified=sum(ready),minScale=min(g),maxScale=max(g),
                  meanScale=g.mean(),biasPct=h.mean(),meanAbsPct=abs(h).mean(),
                  p90AbsPct=np.percentile(abs(h),90),dayOrFoldMAE=np.mean([abs(z).mean() for z in gap])))
    # Keep the schema identical for the sparse rows.
    fields = list(summary[0])
    yield 'logs',[{k:r.get(k,'') for k in fields} for r in summary]
    yield 'transfer',transfer


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--logs',type=Path,nargs='+',required=True)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('stable_'+name+'.csv'),rows,args.write is not None)
