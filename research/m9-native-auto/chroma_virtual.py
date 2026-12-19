"""Test paired lights, alternative camera reporting behaviours and unseen illuminants."""
from pathlib import Path
from collections import defaultdict
import argparse
import numpy as np
from chroma_native import Library,ccm,normal,nearest,distance,spread,choose
from scale_native import Scale,planck,scale_vector
from scale_inputs import common,extended
from scale_ambiguity import twin
from scale_challenge import extra_lights
from blue_inputs import signal,validation,lights,literal,sample
from blue_virtual import values,inputs,load_renderer
from spectral_inputs import surfaces,load,SCENE_SKIN
from chart_test import TEST
from simulate import table,DATA


def scenes(nm,skin):
    """Fixed material draws for all lights. No test surface is scored as a detector input."""
    rng = np.random.default_rng(19219)
    dims = (24,64,1)
    def draw(lo,hi):
        return rng.uniform(lo,hi,dims)
    x = (nm-draw(410,700))/draw(15,85)
    colour = np.where(draw(0,1)<.5,np.exp(-.5*x*x),1/(1+np.exp(x)))
    colour = np.where(draw(0,1)<.5,colour,1-colour)
    colour = .07+draw(.25,.85)*colour
    faces = skin[rng.integers(len(skin),size=dims[:2])]
    # Narrow scenes use just two colours in various proportions, with intensity variation.
    u = draw(.02,.98)
    narrow = (u*colour[:,:1]+(1-u)*colour[:,1:2])*draw(.2,1)
    grey = draw(.1,.7)+.012*colour
    return dict(diverse=colour,skin=faces,two=narrow,grey=grey)


def reported(s,z,xyz,training,saturation=1.):
    m = ccm(s,z,xyz,training)
    luma = np.array([.2126,.7152,.0722])
    m = saturation*m+(1-saturation)*luma
    return normal(np.rint(m*128)/128)


def binary(bank,idx,s,lib,data,fl,draws,training):
    nm,xyz = data[:2]
    k,g,w,light,warm = twin(nm,s,fl)
    # Only two hypotheses here. Both classes see identical predicted templates.
    prior = planck(nm,lib.locate(w)[0])
    tc,tr = map(np.stack,zip(lib.at(light),lib.at(prior)))
    same = reported(s,prior,xyz,training)
    for value,z,sensor in [(0,light,s),(1,warm,s*scale_vector(g))]:
        assert abs(z@sensor-w).max()<1e-10
        proxy = reported(sensor,z,xyz,training)
        assert distance(proxy,reported(s,z,xyz,training))<1e-12
        sources = dict(spectral=proxy,shared=same,tuned=reported(sensor,z,xyz,training,1.15))
        for scene,palette in draws.items():
            x = palette@(z[:,None]*sensor)
            shape,width = spread(x)
            assert distance(shape,spread(x/w)[0]).max()<1e-10
            raw = nearest(shape,tr)
            for label,matrix in sources.items():
                choice = int(nearest(matrix,tc))
                accept = (choice==raw)&(width>.06)
                yield dict(bank=bank,model=idx,truth=('light','scale')[value],
                           source=label,scene=scene,n=len(x),ccmRight=int(choice==value)*len(x),
                           rawRight=int((raw==value).sum()),voted=int(accept.sum()),
                           bothRight=int((accept&(raw==value)).sum()),changed=int((accept&(raw==1)).sum()),
                           matrixGap=distance(*tc),matrixMiss=distance(matrix,tc[value]),
                           width=width.mean())


def trials(bank,s,lib,data,lamps,draws,training,render,acc):
    """Apply choices to identical held-out targets at a locked exposure and white."""
    nm,xyz,_,target,_ = data
    core,nominal,stimuli = render
    for label,z in lamps:
        n,x = signal(stimuli,z,s)
        _,goal = signal(stimuli,z,target)
        t = reported(s,z,xyz,training)
        null = reported(s,planck(nm,lib.locate(n)[0]),xyz,training)
        for truth in (.8,1.):
            v = n*scale_vector(truth)
            opts = lib.options(v)
            g,ts,_,inside = opts
            todo = {}
            for scene,draw in draws.items():
                if scene=='grey':
                    continue
                raw = draw@(z[:,None]*s)*scale_vector(truth)
                method = choose(opts,t,raw)[0]
                m0 = choose(opts,null,raw)[0]
                method.update(shared=m0['both'],off=1.,ideal=truth,
                              smooth=g[0] if inside and g[0]<.9 else 1.)
                for name,a in method.items():
                    todo[scene,name] = np.broadcast_to(a,(len(draw),))
            unique = np.unique(list(todo.values()))
            pred = {a:x@lib.model.matrix(nominal,v,v,a).T for a in unique}
            scores = values(core,pred,goal,960,measure=True)
            for (scene,name),a in todo.items():
                measures = np.stack([scores[h] for h in a])
                moved = measures[:,:2]-scores[1.][:2]
                entry = np.array([len(a),(a!=1.).sum(),100*abs(a/truth-1).sum(),
                                  *measures[:,:3].sum(0),*(moved<-1e-7).sum(0),
                                  *(moved>1e-7).sum(0),len(a)*(len(g)==1),
                                  len(a)*(distance(normal(t),ts).min())])
                acc[bank,label,truth,scene,name] += entry


def run(args):
    data = common(args.spectra)
    nm = data[0]
    extra = extended(args.spectra)
    fl = sample(literal(args.spectra/'light.py','DATA_ILLUMINANTS_CIE')['FL4'])
    mats = surfaces(args.spectra)
    training = validation(args.spectra)[-25:-1]
    assert not np.intersect1d(SCENE_SKIN,TEST).size
    draws = scenes(nm,mats[SCENE_SKIN])
    cams,_,_ = load(args.spectra)
    core = load_renderer(args.gain_archive,args.firmware)
    nominal = inputs(args.gain_archive)[0]['current'][::-1]
    lamps = list(extra_lights(args.spectra))
    lamps += [(label,z) for _,label,z in lights(args.spectra,data[1])]
    counts = defaultdict(int)
    paired = []
    acc = defaultdict(lambda:np.zeros(12))
    for bank,cm,s in cams.values():
        lib = Library(Scale(cm,data,extra),data,extra)
        counts[bank]+=1
        paired.extend(binary(bank,counts[bank],s,lib,data,fl,draws,training))
        trials(bank,s,lib,data,lamps,draws,training,(core,nominal,mats[TEST]),acc)
        print(bank,counts[bank],flush=True)
    rows = []
    for (bank,light,truth,scene,method),a in sorted(acc.items()):
        n = a[0]
        row = dict(bank=bank,light=light,truth=truth,scene=scene,method=method,n=int(n),changed=int(a[1]))
        row.update(zip('scaleErrorPct skin colours grey'.split(),a[2:6]/n))
        row.update(zip('skinBetter colourBetter skinWorse colourWorse single'.split(),a[6:11].astype(int)))
        rows.append(dict(**row,nearestDistance=a[11]/n))
    for name,batch in [('paired',paired),('virtual',rows)]:
        table((args.write or DATA)/('chroma_'+name+'.csv'),batch,args.write is not None)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cmd.add_argument('--'+name,type=Path,required=True)
    cmd.add_argument('--write',type=Path)
    run(cmd.parse_args())
