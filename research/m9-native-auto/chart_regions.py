"""Hold each recorded or reconstructed phone white fixed and remove the old chart factor."""
import argparse
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import numpy as np

from colour_support import prepare, probe
from common_test import inputs
from estimator import target
from method import locus_history
from native_cal import bind, unit
from private_replay import read
from simulate import DATA, table
from split_return import cases, IDX, load_renderer


def regional(core, root):
    import study
    meta = inputs(root)
    def unpack(name):
        with np.load(root/'inputs'/(name+'.npz'), allow_pickle=False) as z:
            return dict(z)
    spec, raw, samples = map(unpack, ('native_pair','blocks','means'))
    cm = bind(spec['ids'], spec['cm'], spec['cc'], spec['ab'])
    history = locus_history(cm, np.load(root/'inputs'/'history.npy', allow_pickle=False))
    assert history is not None
    scenes = {r['key']:r for r in read(root/'inputs'/'scene.csv')}
    stream = {r['key']:r for r in read(root/'inputs'/'stream.csv')}
    frames = read(root/'inputs'/'captures.csv')
    assert len(frames)==len(scenes)==20 and all(float(r['m9Weight'])==0 for r in frames)
    previous = {(r['matrix'],r['area'],r['estimator']):r for r in read(DATA/'region_controls.csv')
                if r['policy']=='history' and r['inverse']=='base'}
    groups,parts = defaultdict(list),defaultdict(list)
    for r in frames:
        key = r['key']
        s = scenes[key]
        n = np.array([float(r['nR']),1.,float(r['nB'])])
        bv = int(s['Bv'])
        info,_ = probe(raw[key],bv,prepare(cm,n,history)[0],simulated=False)
        maps,ends,w = cases(n,info,raw[key],bv)
        row = stream[key]
        choices = dict(stream=np.array([float(row['postR']),1.,float(row['postB'])]),
                       selector=np.array([float(s['autoR']),1.,float(s['autoB'])]),
                       asShot=n, base=w[IDX['base','base']], colour=w[IDX['colour','base']],
                       basePost=n, colourPost=n)
        patches = {}
        for area in ('skin','grey','light'):
            tag = key+'_'+area
            if tag in samples:
                x = samples[tag]
                if area=='skin':
                    patches['lampSkin' if r['group']=='lamp' else 'otherSkin'] = x
                else:
                    patches[area] = x.reshape(1,-1,3) if area=='light' else x
        for keyname in ('selector','base','colour'):
            choices[keyname+'Match'] = choices[keyname]
        for source,f in choices.items():
            m = core.matrix(f,*meta)[0]
            if source.endswith('Post'):
                k = source[:-4]
                gain = unit(maps[k]@n)/target(*ends[k][1])
                m = {name:gain[:,None]*a for name,a in m.items()}
            for conversion,on,off in [('old','current','bare'),('improved','sensor','noChart')]:
                if source.endswith('Match'):
                    # Hold the rendered response to the reported RAW neutral.
                    # Real card and room greys can differ from that neutral.
                    ratio = n/f
                    m[off] = m[off]*((m[on]@ratio)/(m[off]@ratio))[:,None]
                    assert abs((m[on]-m[off])@ratio).max()<1e-10
                for gold,orange in [(0.,False),(3.5,True),(7.,True)]:
                    for area,x in patches.items():
                        pair = [study.score(x/f,m[k],gold,orange,0) for k in (on,off)]
                        groups[source,conversion,gold,area].append(pair)
                        if conversion=='improved' and gold==3.5:
                            ix = 3 if area.endswith('Skin') else 2
                            scores = {0:pair[0][ix],7:pair[1][ix]}
                            for mask in range(1,7):
                                use_off = (mask >> np.arange(3)) & 1
                                matrix = np.where(use_off[:,None],m[off],m[on])
                                scores[mask] = study.score(x/f,matrix,gold,orange,0)[ix]
                            delta = np.zeros(3)
                            for order in permutations(range(3)):
                                mask = 0
                                for channel in order:
                                    new = mask | (1<<channel)
                                    delta[channel] += (scores[new]-scores[mask])/6
                                    mask = new
                            assert abs(delta.sum()-(scores[7]-scores[0]))<1e-10
                            parts[source,area].append(delta)
    checked = 0
    for (source,conversion,gold,area),values in sorted(groups.items()):
        on,off = np.stack(values).transpose(1,0,2)
        skin = area.endswith('Skin')
        assert len(on)==dict(lampSkin=3,otherSkin=8,grey=7,light=1)[area]
        if conversion=='old' and gold==0 and source in ('base','colour'):
            for label,v in [('current',on),('bare',off)]:
                old = previous[label,area,source]
                for i,k in enumerate(('meanL','meanA','meanB','hue')):
                    if i<3 or skin:
                        assert abs(v[:,i].mean()-float(old[k]))<1e-6
                checked+=1
        delta = core.wrap(off[:,3]-on[:,3]) if skin else off[:,2]-on[:,2]
        terms = ['']*3
        if conversion=='improved' and gold==3.5:
            terms = np.mean(parts[source,area],axis=0)
            assert abs(sum(terms)-delta.mean())<1e-10
        yield dict(white=source,conversion=conversion,gold=gold,area=area,n=len(on),
                   aOn=on[:,1].mean(),aOff=off[:,1].mean(),bOn=on[:,2].mean(),bOff=off[:,2].mean(),
                   hueOn=on[:,3].mean() if skin else '',hueOff=off[:,3].mean() if skin else '',
                   shift=delta.mean(),median=np.median(delta),low=delta.min(),high=delta.max(),
                   lower=int((delta < -1e-8).sum()),higher=int((delta > 1e-8).sum()),
                   meanDistance=np.linalg.norm(off[:,1:3]-on[:,1:3],axis=1).mean(),
                   redRow=terms[0],greenRow=terms[1],blueRow=terms[2])
    assert checked==16


def card(core,root,archive):
    # Report only the paired JPEG measurements. Verify both matrices against
    # the same code used on the phone grids, without publishing private files.
    settings = {r['id']:r for r in read(root/'processing.csv')}
    measurements = {r['id']:r for r in read(root/'summary.csv')}
    for mode in ('Auto','CardWB'):
        pair = ['Improved_'+mode+s for s in ('','_NoMatrix')]
        for key,name in zip(pair,('sensor','noChart')):
            row = settings[key]
            assert all(row[k]==settings[pair[0]][k] for k in
                       ('R','G','B','WB','saturation','contrast','golden','oranges','guard'))
            assert [row[k] for k in ('saturation','contrast','golden','oranges','guard')]==[
                '2','2','3.5','True','0']
            f = np.array([float(row[k]) for k in 'RGB'])
            z = np.array([[float(row[f'z{i}{j}']) for j in range(3)] for i in range(3)])
            assert abs(core.matrix(f,*inputs(archive))[0][name]-z).max()<1e-12
        for field in ('grey_C','light_b','peach_h','brown_h'):
            a,b = [float(measurements[k][field]) for k in pair]
            yield dict(white=mode,sample=field,on=a,off=b,change=b-a)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--firmware',type=Path,required=True)
    parser.add_argument('--write',type=Path)
    parser.add_argument('--card',type=Path)
    args = parser.parse_args()
    core = load_renderer(args.archive,args.firmware)
    table((args.write or DATA)/'chart_regions.csv',list(regional(core,args.archive)),args.write is not None)
    if args.card:
        table((args.write or DATA)/'chart_card.csv',list(card(core,args.card,args.archive)),args.write is not None)
