"""Freeze the profile from metadata before replaying disjoint original Bayer files."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from start_white import curve
from scale_raw import selected
from scale_native import scale_vector
from stable_logs import profiles,records
from stable_native import allowed,fit,predict,auto,matrix,white
from simulate import DATA,table


def training(args):
    by_signature = {cm.tobytes():n for i,dates,n,cm in records(args.logs)}
    result = {}
    for i,dates,model,k,r,offset in profiles(args.logs,args.spectra):
        if not allowed(k,dates):
            continue
        key = model.cm.tobytes()
        result[key] = model,curve(model.cm),fit(k,r,dates,offset),by_signature[key]
    return result


def run(args):
    profiles_by_cm = training(args)
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    nominal = inputs(args.archive)[0]['current'][::-1]
    out = defaultdict(list)
    frames = 0
    for left,right in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,source = left
        check,n,raw,bv,patch = right
        assert np.array_equal(check,cm) and np.array_equal(n,states['reported'])
        model,path,coeff,train_n = profiles_by_cm[cm.tobytes()]
        assert abs(n-train_n).max(axis=1).min()>1e-6
        frames += 1
        for choice,s in [('broad',source),('reported',n)]:
            k,logg = white(model,s)
            scales = {m:predict(par,k) for m,par in coeff.items()}
            scales['frame'] = np.exp(logg)
            for name,g in scales.items():
                d = scale_vector(g)
                routes = {'locked':(states['nearest'],False),'neutral':(s,False)}
                for mode in ('direct','nearest'):
                    pre,post,w,limit,_,ratio = auto(cm,path,s,raw,bv,d,mode,False)
                    routes[mode+'Pre'] = pre,limit
                    routes[mode] = post,limit
                    if mode=='nearest' and choice=='broad' and name=='off':
                        assert abs(post-states['nearest']).max()<1e-10
                for mode,(f,limited) in routes.items():
                    m = matrix(model,nominal,n,f,d)
                    assert abs(m-model.matrix(nominal,n,f,g)).max()<1e-10
                    for area,pixels in tiles.items():
                        v = pixels.reshape(-1,3)
                        assert abs(v/f-(v/d)/(f/d)).max()<1e-11
                        linear = (v/f)@m.T
                        rgb,result,_ = std.pack(linear)
                        assert np.array_equal(look(rgb,0),result)
                        lab = score(core,result,pixels.shape)
                        clip = ((linear>1)|(linear<0)).any(1).mean()
                        residual = np.exp(white(model,patch)[1])/g if area in ('grey','light') else 0.
                        out[choice,area,mode,name].append([*lab,g,residual,limited,100*clip])
    assert frames==16
    rows = []
    for (choice,area,mode,name),samples in sorted(out.items()):
        a = np.asarray(samples)
        row = dict(source=choice,area=area,mode=mode,method=name,n=len(a))
        row.update(zip('L a b hue scale patchRatio'.split(),a[:,:6].mean(0)))
        row.update(limited=int(a[:,6].sum()),clipPct=a[:,7].mean(),
                   absB=abs(a[:,2]).mean(),minB=a[:,2].min(),maxB=a[:,2].max(),
                   absPatchPct=100*abs(a[:,5]-1).mean() if area in ('grey','light') else '')
        field = 3 if area.endswith('Skin') else 2
        for key,ref in [('fromOff',(choice,area,mode,'off')),
                        ('fromNeutral',(choice,area,'neutral',name)),
                        ('fromNearestOff',('broad',area,'nearest','off'))]:
            delta = a[:,field]-np.array(out[ref])[:,field]
            delta = core.wrap(delta) if field==3 else delta
            row[key] = delta.mean()
            if key=='fromOff':
                row.update(minStep=delta.min(),maxStep=delta.max())
        if field==3:
            row['patchRatio']=''
        else:
            row['hue']=''
        rows.append(row)
    yield 'raw',rows
    yield 'packing',[dict(frames=frames,**std.counts())]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    for name in ('logs','raw'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('stable_'+name+'.csv'),rows,args.write is not None)
