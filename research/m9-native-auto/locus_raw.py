"""Freeze the two-locus estimates before testing projected Auto on disjoint RAWs."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from day_phone import features
from twin_dng import header,files,grid,raw_digest
from stable_logs import records
from day_inputs import common,library
from day_native import Lights
from day_reference import interpolate_white
from warm_native import planck
from locus_fit import curve,solve
from day_raw import (selected,Scale,extended,load_renderer,Standard,inputs,compile_look,
                      panels,auto,matrix,score,curve as wb_curve)
from simulate import DATA,table


def observe(args,cm):
    excl = {raw_digest(p,header(p)) for folder in args.raw for p in folder.glob('*.[dD][nN][gG]')}
    keys = {k.tobytes():i for i,_,_,k in records(args.logs)}
    matched = defaultdict(list)
    for path,d,m in files(args.pool,excl):
        if m.tobytes() not in keys or abs(d[50728]*1024-np.round(d[50728]*1024)).max()>=1.e-4:
            continue
        matched[keys[m.tobytes()]].append((d[306][:10],features(grid(path,d))))
    assert len(excl)==20 and keys[cm.tobytes()]==1
    assert {i:len(rows) for i,rows in matched.items()}=={1:55,2:4,3:2,6:1}
    dates,q,mask=[],[],[]
    for dt,obs in matched[1]:
        if obs is not None:
            u,_,support,width = obs[0]
            dates.append(dt)
            q.append(u[0])
            mask.append(support[0]>=.2 and width[0]>=.06)
    assert len(dates)==51 and sum(mask)==31
    return np.array(dates),np.stack(q),np.array(mask)


def run(args):
    cm = next(selected(args))[0]
    data = common(args.spectra)
    days,leds = library(args.spectra,data)
    det = Lights(cm,data,days,leds)
    curves = [curve(det.expected(z)) for z in
              (interpolate_white(days,data[1],np.linspace(5000.,7500.,351)),
               planck(data[0],np.linspace(2200.,4400.,451)))]
    dates,q,mask = observe(args,cm)
    options = {'off':np.ones(3)}
    diag = []
    for selection,keep in [('all',np.ones(len(q),bool)),('supported',mask)]:
        # Give each capture date one vote. The median can itself mix sources.
        x = np.stack([np.median(q[(dates==date)&keep],axis=0) for date in np.unique(dates[keep])])
        for trim in (False,True):
            method = selection+('Trim' if trim else 'Full')
            value,loss,span,split,ok,_ = solve(x,curves,trim)
            jack = np.stack([solve(np.delete(x,k,0),curves,trim)[0] for k in range(len(x))])
            change = np.max(np.abs(np.log(jack/value)))
            diag.append(dict(method=method,n=int(keep.sum()),dates=len(x),left=split,
                             red=value[0],blue=value[1],loss=loss,span=span,
                             passFit=int(ok),maxDateChange=change))
            options[method] = np.array([value[0],1.,value[1]])
    yield 'fits',diag

    # Force each result even when it failed. This is an offline stress test.
    model = Scale(cm,data,extended(args.spectra))
    assert np.allclose(np.stack(model.lamp.curves),det.curves)
    path = wb_curve(cm)
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    nominal = inputs(args.archive)[0]['current'][::-1]
    out = defaultdict(list)
    frames = 0
    for left,right in zip(panels(args),selected(args),strict=True):
        check,tiles,states,source = left
        other,n,raw,bv,patch = right
        assert np.array_equal(check,cm) and np.array_equal(other,cm)
        frames += 1
        for method,d in options.items():
            _,final,_,limited,_,_ = auto(cm,path,source,raw,bv,d,'nearest',False)
            if method=='off':
                assert abs(final-states['nearest']).max()<1.e-10
            m = matrix(model,nominal,n,final,d)
            for area,pixels in tiles.items():
                rgb,result,_ = std.pack((pixels.reshape(-1,3)/final)@m.T)
                assert np.array_equal(look(rgb,0),result)
                out[area,method].append([*score(core,result,pixels.shape),limited])
    assert frames==16
    rows = []
    for (area,method),samples in sorted(out.items()):
        a = np.asarray(samples)
        rows.append(dict(area=area,method=method,n=len(a),b=a[:,2].mean(),absB=abs(a[:,2]).mean(),
                         hue=a[:,3].mean() if area.endswith('Skin') else '',limited=int(a[:,4].sum())))
    yield 'raw',rows
    yield 'packing',[dict(frames=frames,**std.counts())]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    for name in ('raw','pool','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('locus_'+name+'.csv'),rows,args.write is not None)
