"""Test per-frame scale from unscored pixels at frozen gains and with Auto rerun."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from start_raw import coordinates,block_mask
from start_white import choose,curve,projections,decide
from start_phone import phone,sampled
from private_replay import read
from scale_native import Scale,scale_vector,consensus
from scale_inputs import inputs_for_scale,extended
from simulate import DATA,table


def selected(args):
    masks = np.load(args.skin_archive/'evidence'/'masks.npz',allow_pickle=False)
    records = read(args.archive/'inputs'/'captures.csv')
    for rec,(cm,n,r,bv,reg) in zip(records,phone(args.archive),strict=True):
        if not reg:
            continue
        hidden = r.copy()
        for area in reg:
            coord = coordinates(masks,rec['key'],'skin' if area.endswith('Skin') else area)
            hidden[block_mask(coord)] = 0.
        yield cm,n,hidden,bv,sampled(reg)


def run(args):
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    meta = inputs(args.archive)
    nominal = meta[0]['current'][::-1]
    shared = inputs_for_scale(args.spectra)
    other = extended(args.spectra)
    out,cache,tests = defaultdict(list),{},defaultdict(list)
    for a,b in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,source = a
        check,n,raw,bv,patch = b
        assert np.array_equal(check,cm) and np.array_equal(n,states['reported'])
        assert np.array_equal(source,choose(cm,n,raw)['broad'])
        if cm.tobytes() not in cache:
            cache[cm.tobytes()] = Scale(cm,*shared),curve(cm),Scale(cm,shared[0],other)
        model,path,wide = cache[cm.tobytes()]
        f = states['nearest']
        k,g,interval,e = model.estimate(source)
        _,g0,_,e0 = model.estimate(n)
        factors = dict(unchanged=1.,planck=g,minimum=e,reportedFull=g0,reportedMin=e0,
                       guarded=consensus(wide,source,n))
        for name,factor in factors.items():
            d = scale_vector(factor)
            def forward(mode):
                p,w,_ = projections(cm,source/d,path,False)[mode]
                return decide(raw/d,bv,p,w)[1]*d
            auto = forward('nearest')
            if name=='unchanged':
                assert abs(auto-f).max()<1e-10
            results = dict(locked=f,nearest=auto,direct=forward('direct'))
            if patch is not None:
                kg,sg = model.estimate(patch)[:2]
                tests['grey' if 'grey' in tiles else 'light',name].append([factor,sg/factor,kg])
            for route,final in results.items():
                m = model.matrix(nominal,n,final,factor)
                for area,pixels in tiles.items():
                    v = pixels.reshape(-1,3)
                    scaled = v/final
                    assert abs(scaled-(v/d)/(final/d)).max()<1e-11
                    linear = scaled@m.T
                    rgb,result,_ = std.pack(linear)
                    assert np.array_equal(look(rgb,0),result)
                    lab = score(core,result,pixels.shape)
                    out[area,route,name].append([*lab,100*((linear>1)|(linear<0)).any(1).mean(),
                                                factor,100*np.max(abs(final/f-1))])
    yield 'rawcheck',[dict(**std.counts(),calibrations=len(cache))]
    rows = []
    for (area,name),v in sorted(tests.items()):
        factor,ratio,k = np.array(v).T
        rows.append(dict(area=area,method=name,n=len(v),scale=factor.mean(),patchAfter=ratio.mean(),
                         meanAbsLog=abs(np.log(ratio)).mean(),modelK=k.mean()))
    yield 'withheld',rows
    rows = []
    for (area,route,name),v in sorted(out.items()):
        row = dict(area=area,route=route,method=name,n=len(v))
        row.update(zip('L a b hue clipPct scale gainShiftPct'.split(),np.mean(v,axis=0)))
        if area.endswith('Skin'):
            diff = core.wrap(np.array(v)[:,3]-np.array(out[area,route,'unchanged'])[:,3])
            row.update(hueStep=diff.mean(),minStep=diff.min(),maxStep=diff.max())
        else:
            row.update(hue='',hueStep='',minStep='',maxStep='')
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
    for name,data in run(args):
        table((args.write or DATA)/('scale_'+name+'.csv'),data,args.write is not None)
