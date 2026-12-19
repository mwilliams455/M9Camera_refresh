"""Stress-test the forced pair solutions before any decision to accept a calibration."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from start_white import curve
from scale_raw import selected
from scale_native import scale_vector
from stable_raw import training as previous
from twin_native import methods
from twin_pool import groups,subset
from stable_native import auto,matrix
from simulate import DATA,table


def training(args):
    earlier = previous(args)
    result = {}
    for i,model,shape,days,n,original,k,valid,obs in groups(args):
        key = model.cm.tobytes()
        cand = methods(model.cm,*subset(obs,days,original),shape)
        if not cand['repeat'] or key not in earlier:
            continue
        _,_,coeff,past = earlier[key]
        options = dict(off=np.ones(3),fixed=scale_vector(np.exp(coeff['fixed'][0])))
        options.update({name:v['d'] for name,v in cand.items() if v is not None})
        q = options['repeat']
        options['pairedCommon'] = scale_vector(np.sqrt(q[0]*q[2]))
        result[key] = model,curve(model.cm),options,np.vstack([past,n])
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
        model,path,options,train_n = profiles_by_cm[cm.tobytes()]
        assert abs(n-train_n).max(axis=1).min()>1e-6
        frames += 1
        choice,s = 'broad',source
        for name,d in options.items():
            routes = {'locked':(states['nearest'],False),'neutral':(s,False)}
            for mode in ('direct','nearest'):
                pre,post,w,limit,_,ratio = auto(cm,path,s,raw,bv,d,mode,False)
                routes[mode+'Pre'] = pre,limit
                routes[mode] = post,limit
                if mode=='nearest' and name=='off':
                    assert abs(post-states['nearest']).max()<1e-10
            for mode,(f,limited) in routes.items():
                m = matrix(model,nominal,n,f,d)
                for area,pixels in tiles.items():
                    v = pixels.reshape(-1,3)
                    assert abs(v/f-(v/d)/(f/d)).max()<1e-11
                    linear = (v/f)@m.T
                    rgb,result,_ = std.pack(linear)
                    assert np.array_equal(look(rgb,0),result)
                    lab = score(core,result,pixels.shape)
                    clip = ((linear>1)|(linear<0)).any(1).mean()
                    out[choice,area,mode,name].append([*lab,d[0],d[2],limited,100*clip])
    assert frames==16
    rows = []
    for (choice,area,mode,name),samples in sorted(out.items()):
        a = np.asarray(samples)
        row = dict(source=choice,area=area,mode=mode,method=name,n=len(a))
        row.update(zip('L a b hue red blue'.split(),a[:,:6].mean(0)))
        row.update(limited=int(a[:,6].sum()),clipPct=a[:,7].mean(),
                   absB=abs(a[:,2]).mean(),minB=a[:,2].min(),maxB=a[:,2].max(),
                   absA=abs(a[:,1]).mean(),absAB=np.linalg.norm(a[:,1:3],axis=1).mean())
        field = 3 if area.endswith('Skin') else 2
        for key,ref in [('fromOff',(choice,area,mode,'off')),
                        ('fromNeutral',(choice,area,'neutral',name)),
                        ('fromNearestOff',('broad',area,'nearest','off'))]:
            delta = a[:,field]-np.array(out[ref])[:,field]
            delta = core.wrap(delta) if field==3 else delta
            row[key] = delta.mean()
            if key=='fromOff':
                row.update(minStep=delta.min(),maxStep=delta.max())
        if field!=3:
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
    for name in ('logs','raw','pool'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('twin_'+name+'.csv'),rows,args.write is not None)
