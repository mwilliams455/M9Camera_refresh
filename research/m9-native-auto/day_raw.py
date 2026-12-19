"""Freeze each estimate from the additional DNG cohort before replaying older frames."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from day_phone import study,dates_fit
from day_align import alignment
from day_centre import centre
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from scale_raw import selected
from scale_native import Scale,scale_vector
from stable_inputs import common,extended
from stable_native import auto,matrix
from start_white import curve
from simulate import DATA,table


def run(args):
    idx,n,det,r = next(study(args))
    cm = next(selected(args))[0]
    assert idx==1 and n==55
    model = Scale(cm,common(args.spectra),extended(args.spectra))
    assert np.allclose(np.stack(model.lamp.curves),det.curves)
    path = curve(cm)
    options = {'off':np.ones(3)}
    options['joint'] = dates_fit(r['d'],r['dates'],r['joint']>=.5)[0]
    options['jointCommon'] = scale_vector(np.sqrt(options['joint'][::2].prod()))
    diag,prior = [],[]
    for name,mask in [('supported',r['supported']),('all',r['joint']>=0),('voted',r['joint']>=.5)]:
        days = r['dates'][mask]
        for width in (.02,.035,.06):
            q = alignment(det,r['white'][mask],days,width)
            d = q['d']
            diag.append(dict(selection=name,width=width,n=len(days),dates=len(np.unique(days)),
                             red=d[0],blue=d[2],support=q['score'],span=q['span'],edge=int(q['edge']),
                             jack=q['change'],safe=int(q['safe'])))
            if width==.035:
                options[name] = d
                test = centre(det,r['white'][mask],days,q)
                if test is None:
                    raise ValueError('Expected six candidate dates for this archive')
                v = test.pop('d')
                test['guard'] = int(test['guard'])
                prior.append(dict(selection=name,red=v[0],blue=v[2],**test))
                if name=='supported':
                    options['median'] = v
                    options['common'] = scale_vector(np.sqrt(d[::2].prod()))
    yield 'fits',diag
    yield 'prior',prior
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    nominal = inputs(args.archive)[0]['current'][::-1]
    out = defaultdict(list)
    frames = 0
    for left,right in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,source = left
        check,n,raw,bv,patch = right
        assert np.array_equal(check,model.cm) and np.array_equal(cm,check)
        frames += 1
        for name,d in options.items():
            pre,f,_,limited,labels,_ = auto(cm,path,source,raw,bv,d,'nearest',False)
            if name=='off':
                assert abs(f-states['nearest']).max()<1e-10
                baseline = labels
            for mode,final in [('locked',states['nearest']),('pre',pre),('auto',f)]:
                m = matrix(model,nominal,n,final,d)
                for area,pixels in tiles.items():
                    linear = (pixels.reshape(-1,3)/final)@m.T
                    rgb,result,_ = std.pack(linear)
                    assert np.array_equal(look(rgb,0),result)
                    lab = score(core,result,pixels.shape)
                    out[area,name,mode].append([*lab,limited,100*(labels!=baseline).mean(),d[0],d[2]])
    assert frames==16
    rows = []
    for (area,name,mode),samples in sorted(out.items()):
        a = np.asarray(samples)
        base = np.array(out[area,'off',mode])
        skin = area.endswith('Skin')
        shift = core.wrap(a[:,3]-base[:,3]) if skin else a[:,2]-base[:,2]
        row = dict(area=area,method=name,mode=mode,n=len(a),red=a[0,6],blue=a[0,7],
                   b=a[:,2].mean(),absB=abs(a[:,2]).mean(),hue=a[:,3].mean() if skin else '',
                   limited=int(a[:,4].sum()) if mode!='locked' else '',
                   changedBlocksPct=a[:,5].mean() if mode!='locked' else '',
                   shift=shift.mean(),maxAbsShift=abs(shift).max())
        rows.append(row)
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
        table((args.write or DATA)/('day_'+name+'.csv'),rows,args.write is not None)
