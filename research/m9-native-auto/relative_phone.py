"""Aggregate the paired response of private phone regions at fixed exposure."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from common_test import inputs
from method import locus_history
from native_cal import bind, unit
from private_replay import read
from relative_white import historical_tint, predict, prepare_relative, preset
from simulate import DATA, table
from split_return import load_renderer


def run(core,root):
    import study
    data = root/'inputs'
    def unpack(name):
        with np.load(data/(name+'.npz'),allow_pickle=False) as z:
            return dict(z)
    spec,blocks,tiles = map(unpack,('native_pair','blocks','means'))
    cm = bind(spec['ids'],spec['cm'],spec['cc'],spec['ab'])
    previous = np.load(data/'history.npy',allow_pickle=False)
    h = locus_history(cm,previous)
    assert len(previous)==24 and h is not None
    scenes = {r['key']:r for r in read(data/'scene.csv')}
    meta = inputs(root)
    frames = read(data/'captures.csv')
    assert len(frames)==20 and all(float(r['m9Weight'])==0 for r in frames)
    rows = defaultdict(list)
    reported = []
    for rec in frames:
        key = rec['key']
        s = scenes[key]
        n = np.array([float(rec['nR']),1.,float(rec['nB'])])
        raw,bv = blocks[key],int(s['Bv'])
        regions = {}
        for name in ('skin','grey','light'):
            if key+'_'+name in tiles:
                x = tiles[key+'_'+name]
                if name=='skin':
                    name = 'lampSkin' if rec['group']=='lamp' else 'otherSkin'
                regions[name] = x.reshape(1,-1,3) if name=='light' else x
        choices = {('archived','selector'):np.array([float(s['autoR']),1.,float(s['autoB'])]),
                   ('archived','asShot'):n}
        for kind in ('Tungsten','Sunlight'):
            choices['preset',kind] = preset(cm,kind)
            choices['presetTint',kind] = preset(cm,kind,historical_tint(cm,previous,kind))
        if 'grey' in regions or 'light' in regions:
            patch = regions['grey' if 'grey' in regions else 'light']
            choices['control','patch'] = unit(np.median(patch.reshape(-1,3),axis=0))
            if rec['group']=='lamp' and 'grey' in regions:
                reported.append(100*(n/choices['control','patch']-1))
        for label,history in [('native',None),('history',h)]:
            prepared = prepare_relative(cm,n,history,normalise=False)
            gains,whites,ends = predict(prepared,raw,bv,extra=True)
            for method,f in whites.items():
                choices[label,method] = f
        for (mode,meth),f in choices.items():
            m = core.matrix(f,*meta)[0]
            for gold in (0.,3.5):
                for area,x in regions.items():
                    if mode.startswith('preset') and area=='otherSkin':
                        continue
                    result = [study.score(x/f,m[name],gold,gold>0,0) for name in ('sensor','noChart')]
                    rows[mode,meth,gold,area].append(result)
    old = {(r['white'],float(r['gold']),r['area']):r for r in read(DATA/'chart_regions.csv')
           if r['conversion']=='improved'}
    cross = {('history','original'):'base',('history','inputOnly'):'colour',
             ('archived','asShot'):'asShot',('archived','selector'):'selector'}
    checked = 0
    for (mode,meth,gold,area),pairs in sorted(rows.items()):
        a,b = np.stack(pairs).transpose(1,0,2)
        assert len(a)==dict(lampSkin=3,otherSkin=8,grey=7,light=1)[area]
        skin = area.endswith('Skin')
        if (mode,meth) in cross:
            r = old[cross[mode,meth],gold,area]
            for label,z in [('On',a),('Off',b)]:
                for j,k in enumerate(['a','b','hue'],1):
                    if j<3 or skin:
                        assert abs(float(r[k+label])-z[:,j].mean())<1e-6
            checked+=1
        shift = core.wrap(b[:,3]-a[:,3]) if skin else b[:,2]-a[:,2]
        panel = ''
        if mode.startswith('preset'):
            other = np.stack(rows[mode,'Tungsten',gold,area])
            panel = np.min(a[:,2]-other[:,0,2])
        yield dict(mode=mode,method=meth,gold=gold,area=area,n=len(a),
                   aOn=a[:,1].mean(),aOff=b[:,1].mean(),bOn=a[:,2].mean(),bOff=b[:,2].mean(),
                   hOn=a[:,3].mean() if skin else '',hOff=b[:,3].mean() if skin else '',
                   change=shift.mean(),higher=int((shift>1e-8).sum()),minBvsTungsten=panel)
    assert checked==32 and len(reported)==7
    r,_,b = np.median(reported,axis=0)
    print(f'Median reported ratios relative to the lamp patches: R/G {r:+.2f}% and B/G {b:+.2f}%.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('archive','firmware'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--write',type=Path)
    args = p.parse_args()
    core = load_renderer(args.archive,args.firmware)
    table((args.write or DATA)/'relative_phone.csv',list(run(core,args.archive)),args.write is not None)
