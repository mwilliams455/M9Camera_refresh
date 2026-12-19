"""Split movement of the projected white from rescaling the Auto input."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from twin_raw import training,panels,selected,inputs,load_renderer,score,Standard,matrix
from start_white import projections
from native_cal import unit
from estimator import evaluate,target
from simulate import DATA,table


def run(args):
    registry = training(args)
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    nominal = inputs(args.archive)[0]['current'][::-1]
    out = defaultdict(list)
    for left,right in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,s = left
        check,n,raw,bv,patch = right
        assert np.array_equal(cm,check)
        model,path,choices,_ = registry[cm.tobytes()]

        def basis(d):
            p,w,k = projections(cm,s/d,path,False)['nearest']
            return p/d,k, (p@(s/d))[1]

        ref,k0,y0 = basis(choices['off'])
        pre0,end0,labels = evaluate(raw@ref.T,bv)
        for name in ('off','pairedCommon','repeat','raw'):
            d = choices[name]
            p,k,y = basis(d)
            routes = dict(full=(p,k,y))
            if name=='repeat':
                # Keep the candidate's downstream colour conversion in all arms.
                routes.update(originalInput=(ref,k0,y0),levelOnly=(ref*(y/y0),k0,y),
                              whiteOnly=(p*(y0/y),k,y0))
            for key,(proj,temp,level) in routes.items():
                pre,end,cls = evaluate(raw@proj.T,bv)
                stats = [temp,temp-k0,100*(level/y0-1),100*(cls!=labels).mean(),pre!=end]
                for stage,pos in [('pre',pre),('final',end)]:
                    f = unit(np.linalg.solve(proj,target(*pos)))
                    if key=='originalInput' or name=='off':
                        if stage=='final':
                            assert abs(f-states['nearest']).max()<1e-10
                    m = matrix(model,nominal,n,f,d)
                    for area,pixels in tiles.items():
                        linear = (pixels.reshape(-1,3)/f)@m.T
                        _,result,_ = std.pack(linear)
                        lab = score(core,result,pixels.shape)
                        out[area,name,key,stage].append([*stats,*lab])
    for (area,name,key,stage),values in sorted(out.items()):
        a = np.array(values)
        row = dict(area=area,method=name,input=key,stage=stage,n=len(a))
        row.update(zip('projectedK changeK levelPct changedBlocksPct'.split(),a[:,:4].mean(0)))
        row.update(limited=int(a[:,4].sum()),b=a[:,7].mean(),absB=abs(a[:,7]).mean(),
                   hue=a[:,8].mean() if area.endswith('Skin') else '')
        yield row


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
    table((args.write or DATA)/'twin_trace.csv',list(run(args)),args.write is not None)
