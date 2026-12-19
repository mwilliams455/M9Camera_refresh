"""Identical samples, reference model, grid, gains and scoring for every sensor."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np
from colour_support import prepare, probe
from estimator import evaluate, target
from guard import gap
from method import fraction
from native_cal import unit
from return_bench import fit, colour_gap
from simulate import ANCHORS, DATA, table
from spectral_inputs import load, CHART, HELD, OMITTED, SCENE_SKIN
from split_return import cases, lab, load_renderer, MAPS, PAIRS, IDX, summary
from transfer import balanced

PATCH = np.arange(1142,1152)
SCENE = np.r_[np.tile(np.arange(1164,1167),90),SCENE_SKIN,np.tile(PATCH,15)]
NO_SKIN = np.r_[SCENE[:270],np.tile(PATCH,33)]
SCORED = np.r_[OMITTED,CHART,1165]
SEGMENTS = dict(skin=slice(0,960),chart=slice(960,966),grey=slice(966,967))
assert len(SCENE)==len(NO_SKIN)==600 and len(SCORED)==967
assert not np.intersect1d(SCORED[:-1],np.r_[SCENE,NO_SKIN]).size


def inputs(root):
    with np.load(root/'inputs'/'metadata.npz',allow_pickle=False) as meta:
        metadata = dict(meta)
    with np.load(root/'inputs'/'fit.npz',allow_pickle=False) as fitbank:
        fits = dict(fitbank)
    return metadata,fits


def matrices(core,meta,n,maps,whites,mode,chart=None):
    if mode=='native':
        return balanced(maps['base'],n)[None]
    if mode=='chart':
        return chart[None]
    if mode=='frozen':
        return core.matrix(n,*meta)[0]['current'][None]
    assert mode=='current'
    return np.stack([core.matrix(f,*meta)[0]['current'] for f in whites])


def errors(core,x,y,n,u,end,whites,matrix,level=.5):
    # One common render of every visit to the 16 estimator/inverse combinations.
    z = (x[SCORED]*n/whites[:,None,:]) @ matrix.transpose(0,2,1)
    goal = y[SCORED]*(u/target(*end))
    l = lab(core,np.concatenate((z,goal[None]))*level)
    d = np.linalg.norm(l[:-1,:,1:]-l[-1,:,1:],axis=2)
    return {k:d[:,s].mean(axis=1) for k,s in SEGMENTS.items()}


def earlier(core,meta,root):
    """First replay the previously reported 15 conditions with their own grid scaling."""
    output = defaultdict(list)
    anchors = {}
    with (root/'measure'/'decisions.csv').open() as f:
        for row in csv.DictReader(f):
            if row['source'] in HELD and row['layout']=='balanced' and row['bv']=='358' and row['white']=='CM':
                anchors[row['sensor'],row['source']] = row
    assert len(anchors)==15
    with np.load(root/'inputs'/'spectra.npz',allow_pickle=False) as saved:
        for (model,source),r in anchors.items():
            k = source+'_'+model+'_'
            n,x,y = [saved[k+key] for key in ('neutral','raw','reference')]
            u = np.array([float(r['targetR']),1.,float(r['targetB'])])
            cm = meta[0]['calibratedCM'][::-1]
            raw = x[SCENE]*n
            info,_ = probe(raw,358,prepare(cm,n)[0],simulated=False)
            maps,d,f = cases(n,info,raw)
            ref = evaluate(y[SCENE]*u)[1]
            assert ref==(int(r['limX']),int(r['limY']))
            assert d['base'][1]==(int(r['endX']),int(r['endY']))
            for mode in ('current','frozen','native'):
                result = errors(core,x,y,n,u,ref,f,matrices(core,meta,n,maps,f,mode))
                for which,vals in result.items():
                    for group in ('held3',source):
                        output[mode,group,which].append(vals)
    with (DATA/'skin_transfer.csv').open() as stream:
        old = {r['method']:float(r['omittedAB']) for r in csv.DictReader(stream)
               if r['group']=='held3' and r['mode']=='estimated' and float(r['level'])==.5}
    for key,method in zip(MAPS,['original','whiteOnlyPhone','colourOnlyPhone','direct']):
        assert abs(np.mean(output['current','held3','skin'],axis=0)[IDX[key,key]]-old[method])<1e-6
    return [dict(matrix=m,group=g,sample=k,part=part,**summary(v,part))
            for (m,g,k),v in sorted(output.items()) for part in MAPS[1:]]


def chart_fit(model,refs,signals):
    # Secondary control, disjoint from the scored skin and six chart colours.
    train = PATCH[:6]
    return [fit(signals[model,t][1][train],refs[t]['kaf'][1][train]) for t in ('A','D65')]


def sets(light):
    if light in ANCHORS:
        return [light]
    return ['all23','held3' if light in HELD else 'other20']


def path_evidence(maps,d,n,x,ideal,u,y):
    """How much did the inputs and the endpoint move, prior to applying any inverse?"""
    _,end,truth = ideal
    for key in MAPS:
        _,last,classes = d[key]
        diff = classes!=truth
        b = balanced(maps[key],n)
        predicted = x[SCORED]@b.T
        mismatch = colour_gap(predicted,y[SCORED])
        refdist = gap(target(*last),target(*end))
        white = unit(maps[key]@n)
        yield key,np.array([gap(white,u),mismatch[:960].mean(),mismatch[960:966].mean(),
                            diff[:270].mean()*100,diff[270:450].mean()*100,
                            diff[450:].mean()*100,diff.mean()*100,refdist,
                            gap(white/target(*last),u/target(*end))])


def main_study(core,meta,source,archive):
    cameras,refs,signals = load(source)
    groups,by_model,by_light,diagnostics = [defaultdict(list) for _ in range(4)]
    checked = 0
    # Reconstruct earlier KAF-target and primary sensor inputs independently.
    with np.load(archive/'inputs'/'spectra.npz',allow_pickle=False) as saved:
        for (model,light),(n,x) in signals.items():
            tag = light+'_'+model+'_'
            if tag+'raw' in saved:
                assert np.max(abs(x-saved[tag+'raw']))<2e-6
                assert np.max(abs(refs[light]['kaf'][1]-saved[tag+'reference']))<2e-6
                assert np.max(abs(n-saved[tag+'neutral']))<1e-10
                checked+=1
    assert checked==35
    print('Rebuilt 324 neutral responses and checked 35 archived spectral cases.',flush=True)
    targets = {}
    for light,r in refs.items():
        for label,(u,y) in r.items():
            for scene,ids in [('mixed',SCENE),('noSkin',NO_SKIN)]:
                targets[light,label,scene] = evaluate(y[ids]*u)

    for model,(bank,cm,_) in cameras.items():
        warm,cool = chart_fit(model,refs,signals)
        for light,r in refs.items():
            n,x = signals[model,light]
            prepared = prepare(cm,n)[0]
            for scene,ids in [('mixed',SCENE),('noSkin',NO_SKIN)]:
                raw = x[ids]*n
                info,_ = probe(raw,358,prepared)
                maps,d,f = cases(n,info,raw)
                a = fraction(info['base']['K'])
                chart = warm*a+cool*(1-a)
                modes = ['native']
                if scene=='mixed':
                    modes.append('chart')
                    if bank=='primary':
                        modes.append('current')
                matrix = {m:matrices(core,meta,n,maps,f,m,chart) for m in modes}
                for label,(u,y) in r.items():
                    if scene=='noSkin' and label=='qeWhite':
                        continue
                    ref = targets[light,label,scene]
                    if scene=='mixed':
                        for name,tally in path_evidence(maps,d,n,x,ref,u,y):
                            for group in sets(light):
                                diagnostics[bank,group,label,name].append(tally)
                    for m in modes:
                        if label!='kaf' and m!='native':
                            continue
                        levels = (.25,.5,1.) if scene=='mixed' and label=='kaf' and m=='native' else (.5,)
                        for level in levels:
                            result = errors(core,x,y,n,u,ref[1],f,matrix[m],level)
                            for patch,v in result.items():
                                for group in sets(light):
                                    groups[bank,group,scene,label,m,level,patch].append(v)
                                if (scene,label,m,level)==('mixed','kaf','native',.5):
                                    if light not in ANCHORS:
                                        by_model[bank,model,patch].append(v)
                                    by_light[bank,light,patch].append(v)
    total,details,stages,interactions = [],[],[],[]
    for (bank,group,scene,ref,m,level,patch),scores in sorted(groups.items()):
        count = {'all23':23,'held3':3,'other20':20}.get(group,1)
        assert len(scores)==count*(5 if bank=='primary' else 7)
        for part in MAPS[1:]:
            total.append(dict(bank=bank,group=group,scene=scene,reference=ref,matrix=m,
                         level=level,sample=patch,part=part,**summary(scores,part)))
        if scene=='mixed' and ref=='kaf' and m=='native' and level==.5 and group in ('held3','other20','all23'):
            for (est,inv),avg in zip(PAIRS,np.mean(scores,axis=0)):
                interactions.append(dict(bank=bank,group=group,sample=patch,
                                         estimator=est,inverse=inv,n=len(scores),mean=avg))
    for axis,subset in [('model',by_model),('light',by_light)]:
        for (bank,label,patch),scores in sorted(subset.items()):
            details.append(dict(split=axis,bank=bank,label=label,sample=patch,
                                **summary(scores,'colour')))
    names = ('whitePct','skinLinear','chartLinear','greyClassPct','skinClassPct',
             'chartClassPct','allClassPct','finalPct','castPct')
    for (bank,group,label,key),stats in sorted(diagnostics.items()):
        out = dict(bank=bank,group=group,reference=label,method=key,n=len(stats))
        out.update(zip(names,np.mean(stats,axis=0)))
        stages.append(out)
    return [('common_results',total),('common_details',details),('common_stages',stages),
            ('common_cross',interactions)]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--gain-archive',required=True,type=Path)
    p.add_argument('--firmware',required=True,type=Path)
    p.add_argument('--spectra',type=Path)
    p.add_argument('--write',type=Path)
    args = p.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    meta = inputs(args.gain_archive)
    def save(name,rows):
        table((args.write or DATA)/(name+'.csv'),rows,args.write is not None)
    save('split_skin',earlier(core,meta,args.gain_archive))
    if args.spectra:
        for name,rows in main_study(core,meta,args.spectra,args.gain_archive):
            save(name,rows)
