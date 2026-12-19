"""Change H alone on matched phone RAW regions at each white, exposure and setting."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from scale_raw import selected
from start_white import curve
from stable_native import auto
from simulate import DATA,table


def pack(engine,x,sat,con):
    if (sat,con)==(2,2):
        return engine.pack(x)[:2]
    # Follow the same fixed point input and call the firmware's other tables.
    n = len(x)
    assert n%2==0 and np.isfinite(x).all()
    h = 8*((n+2047)//2048)
    r = engine.cache[h]  # Standard was evaluated first on the same area.
    q = np.clip(np.rint(np.maximum(x,0)*16383),0,16383).astype('u2')
    for plane,channel in zip(r.imgs[:3],q.T):
        plane.ravel()[:n] = channel
        plane.ravel()[n:] = 0
    rgb = r.colour(r.imgs[:3],sat=sat,contrast=con)
    mcu = r.ycc()
    assert np.array_equal(mcu,engine.fw.ycccheck(rgb))
    packed = engine.fw.unpack(mcu).reshape(-1,3)[:n].astype('i4')-[0,128,128]
    return rgb.reshape(-1,3)[:n].copy(),engine.core.finish(packed,0.,False)


def run(args):
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    look = compile_look()
    meta = inputs(args.archive)
    trials = dict(base=[1,1,1],rLow=[.97,1,1],rHigh=[1.03,1,1],
                  bLow=[1,1,.97],bHigh=[1,1,1.03])
    acc = defaultdict(list)
    frames = 0
    for left,right in zip(panels(args),selected(args),strict=True):
        cm,tiles,states,source = left
        check,n,raw,bv,_ = right
        assert np.array_equal(check,cm) and np.array_equal(n,states['reported'])
        frames += 1
        path = curve(cm)
        for name,d in trials.items():
            d = np.array(d)
            _,f,_,hit,labels,_ = auto(cm,path,source,raw,bv,d,'nearest',False)
            if name=='base':
                assert abs(f-states['nearest']).max()<1e-10
                baseline = labels
            # Divide RAW and final white in the same basis. Their ratio cancels d.
            matrices = core.matrix(f/d,*meta)[0]
            assert np.allclose(meta[0]['chart']@matrices['bare'],matrices['current'])
            for area,pixels in tiles.items():
                skin = area.endswith('Skin')
                for ev in ((-1,0,1) if skin and name=='base' else (0,)):
                    x = pixels.reshape(-1,3)/f*2.**ev
                    for sat,con in ([(2,2),(3,2),(2,3),(3,3)] if name=='base' else [(2,2)]):
                        out = defaultdict(list)
                        for k in ('current','bare'):
                            rgb,result = pack(std,x@matrices[k].T,sat,con)
                            assert np.array_equal(look(rgb,0),result)
                            for style,image in [('plain',result),('app',look(rgb,2))]:
                                a = score(core,image,pixels.shape)
                                out[style].append(np.r_[a,np.linalg.norm(a[1:3])])
                        for style,(on,off) in out.items():
                            acc[name,area,ev,style,sat,con].append(
                                np.r_[on,off,core.wrap(off[3]-on[3]),hit,100*(labels!=baseline).mean()])
    assert frames==16
    for key,items in sorted(acc.items()):
        a = np.stack(items)
        skin = key[1].endswith('Skin')
        row = dict(zip('cal area ev look sat con'.split(),key),n=len(a))
        for i,label in enumerate(('L','a','b','hue','chroma')):
            for term,idx in [('On',i),('Off',i+5)]:
                row[label+term] = a[:,idx].mean() if i!=3 or skin else ''
        row.update(hueDiff=a[:,10].mean() if skin else '',minHue=a[:,10].min() if skin else '',
                   maxHue=a[:,10].max() if skin else '',positive=int((a[:,10]>0).sum()) if skin else '',
                   limitHits=int(a[:,11].sum()),classChangePct=a[:,12].mean())
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'h_raw.csv',list(run(args)),args.write is not None)
