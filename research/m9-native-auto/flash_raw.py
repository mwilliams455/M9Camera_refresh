"""Sensitivity of private ambient images to simulated calibration residuals.
No real flash frame or measured sensor bias is assumed in this test.
"""
from collections import defaultdict
from pathlib import Path
import argparse
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from start_white import curve
from scale_raw import selected
from scale_native import Scale
from stable_native import auto,matrix
from stable_inputs import common,extended
from spectral_inputs import load
from flash_inputs import fixed_profiles,lamps
from flash_native import recover,known_white
from simulate import DATA,table


def run(args):
    data = common(args.spectra)
    extra = extended(args.spectra)
    lights = lamps(args.spectra)
    cams = [x for x in load(args.spectra)[0].values() if x[0]=='primary']
    model = Scale(cams[0][1],data,extra)
    path = curve(model.cm)
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    nominal = inputs(args.archive)[0]['current'][::-1]
    cases = [('off',0,np.ones(3))]
    for idx,(_,cm,s) in enumerate(cams,1):
        assert np.array_equal(cm,model.cm)
        residuals = fixed_profiles(model,s,np.ones(3),lights,data)
        residuals['D55CalledD65'] = recover(lights['D55']@s,known_white(model,lights['D65']))
        for key,d in residuals.items():
            if key not in ('off','ideal'):
                cases.append((key,idx,d))
    out = defaultdict(list)
    frames = 0
    for left,right in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,source = left
        check,n,raw,bv,patch = right
        assert np.array_equal(check,model.cm) and np.array_equal(cm,check)
        frames += 1
        for name,idx,d in cases:
            pre,f,_,limited,labels,_ = auto(cm,path,source,raw,bv,d,'nearest',False)
            if name=='off':
                assert abs(f-states['nearest']).max()<1e-10
                baseline = labels
            m = matrix(model,nominal,n,f,d)
            for area,pixels in tiles.items():
                linear = (pixels.reshape(-1,3)/f)@m.T
                rgb,result,_ = std.pack(linear)
                assert np.array_equal(look(rgb,0),result)
                lab = score(core,result,pixels.shape)
                out[area,name,idx].append([*lab,limited,100*(labels!=baseline).mean(),d[0],d[2]])
    assert frames==16
    rows = []
    for (area,name,idx),samples in sorted(out.items()):
        a = np.asarray(samples)
        base = np.array(out[area,'off',0])
        skin = area.endswith('Skin')
        shift = core.wrap(a[:,3]-base[:,3]) if skin else a[:,2]-base[:,2]
        row = dict(area=area,method=name,variant=idx,n=len(a),red=a[0,6],blue=a[0,7],
                   b=a[:,2].mean(),absB=abs(a[:,2]).mean(),hue=a[:,3].mean() if skin else '',
                   limited=int(a[:,4].sum()),changedBlocksPct=a[:,5].mean(),
                   shift=shift.mean(),maxAbsShift=abs(shift).max())
        rows.append(row)
    yield 'raw',rows
    yield 'packing',[dict(frames=frames,**std.counts())]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('flash_'+name+'.csv'),rows,args.write is not None)
