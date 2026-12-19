"""Prior private M9 frames. Only RAW voting is available here, no substitute CCM."""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from scale_raw import selected
from start_white import projections,decide,curve
from scale_native import Scale,scale_vector
from scale_inputs import common,extended
from chroma_native import Library,spread,nearest
from simulate import table,DATA


def run(args):
    data = common(args.spectra)
    extra = extended(args.spectra)
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    nominal = inputs(args.archive)[0]['current'][::-1]
    out,cache = defaultdict(list),{}
    for left,right in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,source = left
        check,n,raw,bv,patch = right
        assert np.array_equal(check,cm) and np.array_equal(n,states['reported'])
        if cm.tobytes() not in cache:
            cache[cm.tobytes()] = Library(Scale(cm,data,extra),data,extra),curve(cm)
        lib,path = cache[cm.tobytes()]
        f = states['nearest']
        selected_blocks = raw[(raw.min(1)>.008)&(raw.max(1)<.98)]
        assert len(selected_blocks)>=24
        shape,width = spread(selected_blocks)
        g,_,r,inside = lib.options(source)
        j = nearest(shape,r)
        factor = g[j] if inside and width>.06 and g[j]<.9 else 1.
        proposed = dict(unchanged=1.,raw=factor,contrast=factor if g.max()>=max(.9,1.1*factor) else 1.)
        for name,scale in proposed.items():
            d = scale_vector(scale)
            p,w,_ = projections(cm,source/d,path,False)['nearest']
            auto = decide(raw/d,bv,p,w)[1]*d
            if scale==1:
                assert abs(auto-f).max()<1e-10
            for mode,white in [('locked',f),('nearest',auto)]:
                m = lib.model.matrix(nominal,n,white,scale)
                for area,pixels in tiles.items():
                    linear = (pixels.reshape(-1,3)/white)@m.T
                    rgb,result,_ = std.pack(linear)
                    assert np.array_equal(look(rgb,0),result)
                    lab = score(core,result,pixels.shape)
                    ratio = lib.locate(patch)[1]/scale if area in ('grey','light') else 0.
                    out[area,mode,name].append([*lab,scale,scale!=1,len(g)>1,j!=0,
                                               len(selected_blocks),width,ratio])
    for (area,mode,method),values in sorted(out.items()):
        a = np.array(values)
        row = dict(area=area,mode=mode,method=method,n=len(a))
        row.update(zip('L a b hue scale'.split(),a[:,:5].mean(0)))
        row.update(zip('changed alternatives prefersOther blocks'.split(),a[:,5:9].sum(0).astype(int)))
        row.update(width=a[:,9].mean(),patchAfter=a[:,10].mean())
        if area.endswith('Skin'):
            row.update(patchAfter='',hueStep=core.wrap(a[:,3]-np.array(out[area,mode,'unchanged'])[:,3]).mean())
        else:
            row.update(hue='',hueStep='')
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cmd.add_argument('--'+name,type=Path,required=True)
    cmd.add_argument('--raw',type=Path,nargs='+',required=True)
    cmd.add_argument('--write',type=Path)
    args = cmd.parse_args()
    table((args.write or DATA)/'chroma_indoor.csv',list(run(args)),args.write is not None)
