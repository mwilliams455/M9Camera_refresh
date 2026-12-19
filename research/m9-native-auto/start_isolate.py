"""Factor the Auto decision and trace colour changes on the existing linear samples."""
import argparse
from pathlib import Path
from collections import defaultdict
from itertools import permutations
import numpy as np
from common_test import inputs
from estimator import evaluate, target
from guard import gap
from native_cal import unit
from simulate import DATA,table
from split_return import load_renderer
from start_phone import phone,sampled
from start_white import curve,choose,projections


def contributions(z):
    """Average marginal effects over all six orders on an eight-cell factorial."""
    z = np.asarray(z,dtype=float)
    result = np.zeros((3,)+z.shape[1:])
    for order in permutations(range(3)):
        mask = 0
        for j in order:
            after = mask | (1<<j)
            result[j] += (z[after]-z[mask])/6
            mask = after
    assert abs(result.sum(0)-(z[7]-z[0])).max()<1e-9
    return result


def auto(core,meta,cm,raw,bv,s,region,label,acc):
    import study
    paths = projections(cm,s,curve(cm),False)
    a,b = [paths[k][0] for k in ('direct','nearest')]
    for scene,r in [('original',raw),('neutral',raw[:,1:2]*s)]:
        for mask in range(8):
            anchor = b if mask&1 else a
            colour = b if mask&2 else a
            inverse = b if mask&4 else a
            p = colour*((anchor@s)/(colour@s))[:,None]
            assert np.max(abs(p@s-anchor@s))<1e-10
            pre,end,groups = evaluate(r@p.T,bv)
            for step,pos in [('pre',pre),('auto',end)]:
                g = unit(p@s)/target(*pos)
                f = unit(np.linalg.solve(inverse,unit(inverse@s)/g))
                if mask in (0,7):
                    assert abs(f-unit(np.linalg.solve(p,target(*pos)))).max()<1e-10
                m = core.matrix(f,*meta)[0]['sensor']
                for area,x in region.items():
                    z = study.score(x/f,m,0.,False,0)
                    acc['path'][label,scene,step,area,mask].append(
                        [pre!=end,(groups>=0).sum(),gap(s,f),*z[1:]])


def stage(core,x,m):
    import study
    rgb = (x.reshape(-1,3)@m.T)
    fw = core.fw(rgb)
    ycc = core.ycc(fw)
    def measure(result):
        means = core.S[result.reshape(x.shape)].mean(1)
        return np.array(list(core.stat(core.lab(means@core.M.T)).values()))
    stages = [measure(fw),measure(core.finish(ycc,0.,False)),
              measure(core.finish(ycc,3.5,False)),measure(core.finish(ycc,3.5,True))]
    assert np.max(abs(stages[1]-study.score(x,m,0.,False,0)))<1e-10
    return np.array(stages),rgb


def skin(core,meta,x,f,label,ev,acc):
    components = core.matrix(f,*meta)[0]
    a,b = components['sensor'],components['noChart']
    h = meta[0]['chart']
    assert np.max(abs(3*(b-a)-(np.eye(3)-h)@components['bare']))<1e-10
    z = x/f*2.**ev
    values,rgbs = [],[]
    for mask in range(8):
        m = np.where(((mask>>np.arange(3))&1)[:,None],b,a)
        parts,response = stage(core,z,m)
        values.append(parts)
        rgbs.append(response)
    out = np.asarray(values)
    assert np.ptp(out[:,:,3])<150
    parts = contributions(out)
    for j,step in enumerate(('firmware','standard','gold','orange')):
        acc['skin'][label,ev,step].append([out[0,j,3],out[7,j,3],*parts[:,j,3],
                                               *(out[7,j,1:3]-out[0,j,1:3])])
    # Channel ratios before the M9 Standard matrices or the tone curve.
    before,after = rgbs[0],rgbs[7]
    base = z.reshape(-1,3)@components['bare'].T
    direct = (base-base@h.T)/3
    assert abs((after-before)-direct).max()<1e-10
    blueFromRed = -h[2,0]*(base[:,0]-base[:,2])/3
    blueFromGreen = -h[2,1]*(base[:,1]-base[:,2])/3
    assert abs(blueFromRed+blueFromGreen-direct[:,2]).max()<1e-10
    rel = 100*(after.mean(0)/before.mean(0)-1)
    blue = 100*np.array([blueFromRed.mean(),blueFromGreen.mean()])/before[:,2].mean()
    switched = (np.rint(before*16383)[:,0]>=np.rint(before*16383)[:,1]) != (
                np.rint(after*16383)[:,0]>=np.rint(after*16383)[:,1])
    acc['linear'][label,ev].append([*rel,*blue,switched.mean(),
                                   ((before<0)|(before>1)|(after<0)|(after>1)).any(1).mean()])


def replay(core,root):
    import study
    meta = inputs(root)
    acc = defaultdict(lambda:defaultdict(list))
    for cm,n,raw,bv,region in phone(root):
        patch = sampled(region)
        if patch is None:
            continue
        s = choose(cm,n,raw)['broad']
        for label,initial in [('patch',patch),('broad',s)]:
            auto(core,meta,cm,raw,bv,initial,region,label,acc)
        if 'lampSkin' not in region:
            continue
        x = region['lampSkin']
        states = dict(reported=n,patch=patch,broad=s)
        p = projections(cm,s,curve(cm),False)
        for name in ('direct','nearest','fixedK'):
            m = p[name][0]
            end = evaluate(raw@m.T,bv)[1]
            states[name] = unit(np.linalg.solve(m,target(*end)))
        for label,f in states.items():
            for ev in (-1,0,1):
                skin(core,meta,x,f,label,ev,acc)
            # Separate the change in RGB division, matrix selection and H.
            rows = []
            for mask in range(8):
                divisor = f if mask&1 else patch
                matrixWhite = f if mask&2 else patch
                key = 'noChart' if mask&4 else 'sensor'
                m = core.matrix(matrixWhite,*meta)[0][key]
                rows.append(study.score(x/divisor,m,0.,False,0)[3])
            acc['factor'][label,].append([rows[0],rows[-1],*contributions(rows)])
    fields = {
        'path':('limited,eligible,step,a,b,hue','choice,scene,stage,area,mask'),
        'linear':('redPct,greenPct,bluePct,fromRedPct,fromGreenPct,switchFraction,clipFraction','choice,ev'),
        'skin':('hOn,hOff,red,green,blue,da,db','choice,ev,stage'),
        'factor':('start,finish,division,matrix,removal','choice')}
    for name,groups in acc.items():
        fields1,labels = [s.split(',') for s in fields[name]]
        for index,items in sorted(groups.items()):
            row = dict(zip(labels,index),n=len(items))
            row.update(zip(fields1,np.mean(items,axis=0)))
            if name=='path' and row['area']!='lampSkin':
                row['hue']=''
            if name=='skin':
                diff = np.array(items)[:,1]-np.array(items)[:,0]
                row.update(signed=diff.mean(),low=diff.min(),high=diff.max())
            yield name,row


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('archive','firmware'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    core = load_renderer(args.archive,args.firmware)
    groups = defaultdict(list)
    for name,row in replay(core,args.archive):
        groups[name].append(row)
    for name,rows in groups.items():
        table((args.write or DATA)/('start_'+name+'.csv'),rows,args.write is not None)
