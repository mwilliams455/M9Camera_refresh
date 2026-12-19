"""Compare a narrow Auto routing change with the archived 4.63 lamp decision."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from blue_raw import panels,score,compile_look,Standard,inputs,load_renderer
from scale_raw import selected
from scale_native import Scale
from stable_inputs import common,extended
from start_phone import phone
from start_white import choose,curve,projections,decide
from estimator import evaluate
from private_replay import read
from simulate import DATA,table


def reference(cm,n,grid,bv):
    start = choose(cm,n,grid)['broad']
    p,w,k = projections(cm,start,curve(cm),False)['nearest']
    f = decide(grid,bv,p,w)[1]
    pre,end,labels = evaluate(grid@p.T,bv)
    distance = np.linalg.norm(np.log(f/n))
    valid = int((labels>=0).sum())
    return start,f,valid>0 and distance<=.60,pre!=end


def variants(cm,n,raw,bv,record,light):
    def rgb(key):
        return np.array([float(light[key+'R']),1.,float(light[key+'B'])])
    assert light['key']==record['key'] and float(record['m9Weight'])==0
    weight = float(record['lampWeight'])
    assert 0<=weight<=1
    current = rgb('auto')
    if not weight:
        assert np.allclose(n,current,atol=1e-7)
    bare = n**(1-weight)*rgb('e')**weight
    s,f,ok,hit = reference(cm,n,raw,bv)
    moved = np.max(abs(s-n))>1e-12
    # A conservative, testable rule. Keep partial lamp blends and daylight
    # untouched. Do not learn a gain, inspect a surface label or query history.
    full = weight==1 and ok
    eligible = full and moved
    # Continuous alternative for this zero-M9-share archive. Keep the exact
    # archived decision on a zero weight or when the new white is unavailable.
    weight = weight if ok else 0.
    blend = (f if weight==1 else n**(1-weight)*f**weight) if weight else current
    return dict(current=current,noWarmth=bare,forced=f,blend=blend,
                fullLamp=f if full else current,
                supported=f if eligible else current),[weight>0,full,moved,eligible,hit]


def run(args):
    rows = read(args.archive/'inputs'/'captures.csv')
    lights = read(args.archive/'inputs'/'scene.csv')
    all_frames = list(zip(rows,lights,phone(args.archive),strict=True))
    assert len(all_frames)==20
    groups = defaultdict(list)
    retained = []
    for record,light,(cm,n,raw,bv,reg) in all_frames:
        wb,info = variants(cm,n,raw,bv,record,light)
        groups[record['group']].append(info)
        if reg:
            retained.append((record,light,cm,n,raw,bv))
    assert len(retained)==16
    yield 'choices',[dict(group=k,n=len(v),**dict(zip(
        ['lampNonzero','fullValid','sourceChanged','eligible','forcedLimited'],
        np.sum(v,axis=0).astype(int)))) for k,v in sorted(groups.items())]
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    meta = inputs(args.archive)
    lookup = Scale(retained[0][2],common(args.spectra),extended(args.spectra))
    look = compile_look()
    data = defaultdict(list)
    for full,panel,hidden in zip(retained,panels(args),selected(args),strict=True):
        rec,light,cm,n,raw,bv = full
        cm2,tiles,old,source = panel
        assert np.array_equal(cm,cm2) and np.array_equal(cm,lookup.cm)
        assert np.array_equal(n,hidden[1]) and np.array_equal(n,old['reported'])
        seen = {}
        for mode,grid in [('full',raw),('masked',hidden[2])]:
            choices,info = variants(cm,n,grid,bv,rec,light)
            if mode=='masked':
                assert np.allclose(choices['forced'],old['nearest'],atol=1e-10,rtol=0)
            for wb,f in choices.items():
                matrices = core.matrix(f,*meta)[0]
                # Isolate the historical matrix H on the same nominal conversion.
                # The updated route also changes the response model.
                versions = dict(current=matrices['current'],removeH=matrices['bare'],
                                native=lookup.matrix(meta[0]['current'][::-1],n,f))
                if wb=='supported':
                    versions['selective'] = versions['native'] if info[3] else versions['current']
                if wb=='blend':
                    t = float(rec['lampWeight']) if info[0] else 0.
                    versions['scoped'] = (1-t)*versions['current']+t*versions['native']
                    # Baseline and fully native conversion are tested with the
                    # other white choices. Keep this table to a single extra route.
                    versions = dict(scoped=versions['scoped'])
                for name,m in versions.items():
                    for area,pixels in tiles.items():
                        for ev in [-1,0,1] if area.endswith('Skin') else [0]:
                            token = f.tobytes(),m.tobytes(),area,ev
                            if token not in seen:
                                linear = (pixels.reshape(-1,3)/f*2.**ev)@m.T
                                rgb,result,_ = std.pack(linear)
                                assert np.array_equal(look(rgb,0),result)
                                for style,output in [('standard',result),('app',look(rgb,2))]:
                                    lab = score(core,output,pixels.shape)
                                    seen.setdefault(token,{})[style] = np.r_[lab,np.linalg.norm(lab[1:3])]
                            for style,v in seen[token].items():
                                data[mode,area,ev,style,wb,name].append(v)
    yield 'packing',[dict(frames=len(retained),**std.counts())]
    results = []
    for key,items in sorted(data.items()):
        mode,area,ev,style,wb,name = key
        a = np.stack(items)
        # Keep style fixed to attribute the change to WB and conversion.
        ref = np.stack(data[mode,area,ev,style,'current','current'])
        hue = core.wrap(a[:,3]-ref[:,3])
        skin = area.endswith('Skin')
        delta = np.linalg.norm(a[:,1:3]-ref[:,1:3],axis=1)
        row = dict(mode=mode,area=area,ev=ev,look=style,white=wb,colour=name,n=len(items))
        row.update(zip(['L','a','b','hue','chroma'],a.mean(0)))
        row.update(absB=abs(a[:,2]).mean(),maxChroma=a[:,4].max(),delta=delta.mean(),maxDelta=delta.max(),
                   changed=int((delta>1e-7).sum()),lowerChroma=int((a[:,4]<ref[:,4]-1e-7).sum()),
                   lessYellow=int((a[:,2]<ref[:,2]-1e-7).sum()),negativeB=int((a[:,2]<0).sum()),
                   minHueShift=hue.min(),hueShift=hue.mean(),maxHueShift=hue.max())
        if not skin:
            for k in ('hue','minHueShift','hueShift','maxHueShift'):
                row[k]=''
        results.append(row)
    yield 'raw',results


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args=cli.parse_args()
    for name,rows in run(args):
        table((args.write or DATA)/('fix_'+name+'.csv'),rows,args.write is not None)
