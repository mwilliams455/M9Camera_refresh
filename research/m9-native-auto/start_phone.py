"""Offline single-frame phone replay. Only aggregated changes leave this process."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from common_test import inputs
from guard import gap
from method import solve
from native_cal import unit,bind
from private_replay import read
from simulate import DATA,table
from split_return import load_renderer
from start_white import choose,curve,projections,decide


def phone(root):
    folder = root/'inputs'
    def archive(file):
        with np.load(folder/(file+'.npz'),allow_pickle=False) as data:
            return dict(data)
    spec = archive('native_pair')
    cm = bind(spec['ids'],spec['cm'],spec['cc'],spec['ab'])
    grids,measures = archive('blocks'),archive('means')
    scenes = {r['key']:r for r in read(folder/'scene.csv')}
    for r in read(folder/'captures.csv'):
        key = r['key']
        region = {}
        for area in ('skin','grey','light'):
            if key+'_'+area in measures:
                x = measures[key+'_'+area]
                if area=='skin':
                    area = 'lampSkin' if r['group']=='lamp' else 'otherSkin'
                region[area] = x.reshape(1,-1,3) if area=='light' else x
        n = np.array([float(r['nR']),1.,float(r['nB'])])
        yield cm,n,grids[key],int(scenes[key]['Bv']),region


def sampled(region):
    for field in ('grey','light'):
        if field in region:
            return unit(np.median(region[field].reshape(-1,3),axis=0))
    return None


def run(core,root):
    import study
    meta = inputs(root)
    acc,ratios = defaultdict(list),defaultdict(list)
    for cm,n,raw,bv,region in phone(root):
        lookup = curve(cm)
        sources = choose(cm,n,raw)
        patch = sampled(region)
        if patch is not None:
            sources['patch'] = patch
        cache = {}
        def score(f):
            token = tuple(f)
            if token not in cache:
                mat = core.matrix(f,*meta)[0]
                cache[token] = {area:np.array([study.score(x/f,mat[k],0.,False,0)
                                for k in ('sensor','noChart')]) for area,x in region.items()}
            return cache[token]
        for route,s in sources.items():
            if patch is not None:
                t,d,_ = solve(cm,np.stack([s,patch]))
                v = [gap(n,s)>1e-7,gap(s,patch),t[0]-t[1],d[0]-d[1],t[0],d[0]]
                ratios['grey' if 'grey' in region else 'light',route].append(v)
            modes = {('input','start'):(s,False)}
            for name,(p,w,temp) in projections(cm,s,lookup,False).items():
                pre,post,_,lim = decide(raw,bv,p,w)
                modes[name,'pre'] = pre,lim
                modes[name,'auto'] = post,lim
            for (name,stage),(f,limited) in modes.items():
                for area,z in score(f).items():
                    acc[area,route,name,stage].append([gap(n,s)>1e-7,limited,gap(s,f),
                                                     *z[0,1:],*z[1,1:]])
    for (area,route),v in sorted(ratios.items()):
        changed,err,tk,dv,temp,tint = np.array(v).T
        yield 'source',dict(area=area,choice=route,n=len(v),changed=int(changed.sum()),
              mean=err.mean(),median=np.median(err),worst=err.max(),meanK=temp.mean(),
              meanDuv=tint.mean(),signedK=tk.mean(),absK=np.abs(tk).mean(),
              signedDuv=dv.mean(),absDuv=np.abs(dv).mean())
    for (area,route,name,stage),v in sorted(acc.items()):
        changed,lim,shift,a,b,h,x,y,q = np.array(v).T
        skin = area.endswith('Skin')
        delta = core.wrap(q-h) if skin else y-b
        yield 'phone',dict(area=area,choice=route,projection=name,stage=stage,n=len(v),
              changed=int(changed.sum()),limited=int(lim.sum()),step=shift.mean(),
              aOn=a.mean(),bOn=b.mean(),hOn=h.mean() if skin else '',
              aOff=x.mean(),bOff=y.mean(),hOff=q.mean() if skin else '',
              signed=delta.mean(),higher=int((delta>1e-7).sum()),
              neutralDistance='' if skin else np.hypot(a,b).mean())


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('archive','firmware'):
        cli.add_argument('--'+arg,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args=cli.parse_args()
    core=load_renderer(args.archive,args.firmware)
    groups=defaultdict(list)
    for name,row in run(core,args.archive):
        groups[name].append(row)
    for name,values in groups.items():
        table((args.write or DATA)/('start_'+name+'.csv'),values,args.write is not None)
