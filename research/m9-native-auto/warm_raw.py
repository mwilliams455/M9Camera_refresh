"""Freeze M9 Auto in the original Bayer samples. Publish only aggregate changes."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_raw import panels,score,compile_look,Standard,common,inputs,load_renderer
from warm_native import NativeLamp,planck,relative_blue,inverse_base,rebuild,limited,ratio_trial
from simulate import DATA,table


def run(args):
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    meta = inputs(args.archive)
    look = compile_look()
    dat = common(args.spectra)
    cache = {}
    scores = defaultdict(list)
    tests = defaultdict(list)
    frame_count = 0
    for cm,tiles,states,source in panels(args):
        frame_count += 1
        assert abs(cm-meta[0]['calibratedCM'][::-1]).max()<1e-10
        if cm.tobytes() not in cache:
            cache[cm.tobytes()] = NativeLamp(cm,dat)
        lamp = cache[cm.tobytes()]
        n,f = states['reported'],states['nearest']
        for label,z in dict(**states,source=source).items():
            result = (*lamp.locate(z),*ratio_trial(lamp,z)[1:])
            tests['frames',label].append(result)
            for area in tiles:
                tests[area,label].append(result)
        m = core.matrix(f,*meta)[0]
        off = m['noChart']
        k,_,_ = lamp.locate(n)
        force = lamp.under(planck(dat[0],k))
        original = lamp.previous.predict(n)
        response = lamp.predict(n)
        prior = lamp.previous.predict(f)
        updated = lamp.predict(f)
        strict = inverse_base(cm,meta[0]['current'][::-1],f)
        methods = dict(H=m['sensor'],off=off,previous=relative_blue(off,original),
                       priorSource=relative_blue(off,lamp.previous.predict(source)),
                       ratioSource=relative_blue(off,ratio_trial(lamp,source)[0]),
                       ratio=relative_blue(off,ratio_trial(lamp,n)[0]),
                       auto=relative_blue(off,response),forced=relative_blue(off,force),
                       forceSource=relative_blue(off,lamp.under(planck(dat[0],lamp.locate(source)[0]))),
                       nativeOld=rebuild(m['bare'],prior,original),
                       native=rebuild(m['bare'],updated,response),
                       strictOld=rebuild(strict,prior,original),
                       strict=rebuild(strict,updated,response),
                       limited=rebuild(strict,updated,limited(lamp,n,strict)[0]))
        for area,pixels in tiles.items():
            for ev in ((-1,0,1) if area.endswith('Skin') else (0,)):
                x = pixels.reshape(-1,3)/f*2.**ev
                prev = x@methods['previous'].T
                ref = {}
                for label,a in methods.items():
                    z = x@a.T
                    if label in ('off','previous','auto','ratio','priorSource','ratioSource','forced','forceSource'):
                        assert np.array_equal(z[:,:2],prev[:,:2])
                    assert abs(a.sum(1)-1).max()<1e-9
                    rgb,out,_ = std.pack(z)
                    assert np.array_equal(look(rgb,0),out)
                    if label in ('previous','nativeOld','strictOld'):
                        ref[label] = out
                    base = dict(auto='previous',native='nativeOld',strict='strictOld',limited='strictOld').get(label,'previous')
                    if label in ('auto','native','strict','limited') and np.array_equal(a,methods[base]):
                        assert np.array_equal(ref[base],out)
                    lab = score(core,out,pixels.shape)
                    scores[area,ev,label].append([*lab,100*(z[:,2].mean()/prev[:,2].mean()-1),
                                                 ((z<0)|(z>1)).any(axis=1).mean()])
    assert frame_count==16 and len(cache)==1
    yield 'rawcheck',[dict(frames=frame_count,calibrations=len(cache),**std.counts())]
    rows = []
    for (area,label),data in sorted(tests.items()):
        est,gap,w,ratioK,scale,ratioW = np.array(data).T
        rows.append(dict(area=area,white=label,n=len(data),minK=est.min(),meanK=est.mean(),maxK=est.max(),
                         minGap=gap.min(),meanGap=gap.mean(),maxGap=gap.max(),activated=int((w>0).sum()),
                         ratioK=ratioK.mean(),ratioActivated=int((ratioW>0).sum()),
                         minScale=scale.min(),meanScale=scale.mean(),maxScale=scale.max()))
    yield 'gates',rows
    rows = []
    for (area,ev,label),data in sorted(scores.items()):
        skin = area.endswith('Skin')
        row = dict(area=area,ev=ev,method=label,n=len(data))
        row.update(zip('L a b hue blueVsPreviousPct clipped'.split(),np.mean(data,axis=0)))
        if skin:
            hue = np.array(data)[:,3]
            diff = core.wrap(hue-np.array(scores[area,ev,'previous'])[:,3])
            row.update(stepVsPrevious=diff.mean(),lessYellow=int((diff<0).sum()),moreYellow=int((diff>0).sum()))
        else:
            row.update(hue='',stepVsPrevious='',lessYellow='',moreYellow='')
        rows.append(row)
    yield 'raw',rows


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for label,rows in run(args):
        table((args.write or DATA)/('warm_'+label+'.csv'),rows,args.write is not None)
