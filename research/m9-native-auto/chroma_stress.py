"""Withhold new mixtures of materials, subsample channels, add simulated tile noise.

This checks the earlier two-explanation experiment under changed scene assumptions.
The diversity rule was proposed after looking at the first material experiment.
"""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from chroma_native import Library,spread,nearest
from chroma_virtual import reported
from scale_inputs import common,extended
from scale_native import Scale,planck,scale_vector
from scale_ambiguity import twin
from spectral_inputs import load,literal,sample
from blue_inputs import validation
from simulate import DATA,table


def new_scenes(nm,materials):
    rng = np.random.default_rng(8301)
    dims = (32,120,1)
    def u(a,b):
        return rng.uniform(a,b,dims)
    # Interpolated independent knot heights, smoothed over adjacent knots.
    kernel = np.exp(-.5*((np.arange(360,761,50)[:,None]-nm)/31.)**2)
    kernel /= kernel.sum(0)
    varied = rng.uniform(.04,.92,(*dims[:2],len(kernel)))@kernel
    skin = materials[rng.integers(0,len(materials),dims[:2])]
    portrait = np.where(u(0,1)<.85,skin,varied)
    wall = u(.1,.75)+.025*varied
    limited = .04+u(.2,.9)*np.exp(-.5*((nm-u(520,570))/u(26,72))**2)
    return dict(varied=varied,portrait=portrait,skin=skin,wall=wall,limited=limited)


def run(args):
    data = common(args.spectra)
    nm,xyz = data[:2]
    extra = extended(args.spectra)
    cams,_,_ = load(args.spectra)
    unseen = validation(args.spectra)
    draws = new_scenes(nm,unseen[:-25])
    fl = sample(literal(args.spectra/'light.py','DATA_ILLUMINANTS_CIE')['FL4'])
    acc = defaultdict(lambda:np.zeros(9))
    for bank,cm,s in cams.values():
        lib = Library(Scale(cm,data,extra),data,extra)
        k,g,w,left,right = twin(nm,s,fl)
        bb = planck(nm,lib.locate(w)[0])
        t,r = map(np.stack,zip(lib.at(left),lib.at(bb)))
        for value,z,sensor in [(0,left,s),(1,right,s*scale_vector(g))]:
            rng = np.random.default_rng(8956)
            m = reported(sensor,z,xyz,unseen[-25:-1])
            i = nearest(m,t)
            for name,patch in draws.items():
                raw = patch@(z[:,None]*sensor)
                raw *= rng.uniform(.15,1.,(*raw.shape[:2],1))
                raw /= max(w)
                noise = rng.normal(size=raw.shape)
                for level in (1.,.125):
                    expected = level*raw
                    # Unit white, 959 effective codes, 64 sites per tile per channel.
                    # The read and shot terms are stress assumptions, not a device fit.
                    std = np.sqrt((2/959.)**2+expected/4000.)/8
                    measured = np.rint((expected+noise*std)*959*64)/(959*64)
                    for x in measured:
                        x = x[(x.min(1)>.008)&(x.max(1)<.98)]
                        ok = len(x)>=24
                        j,wide = -1,False
                        if ok:
                            shape,width = spread(x)
                            j = nearest(shape,r)
                            wide = width>=.15 and np.linalg.eigvalsh(shape)[0]>=.1
                        vote = wide and i==j
                        acc[bank,name,level,('light','scale')[value]] += [
                            1,ok,j==value,wide,wide and j==value,vote,vote and j==value,
                            vote and j==1,wide and j==1]
    for (bank,scene,level,truth),a in sorted(acc.items()):
        row = dict(bank=bank,scene=scene,level=level,truth=truth)
        row.update(zip('n valid rawRight wide wideRight agreed agreedRight changed rawChanged'.split(),a.astype(int)))
        yield row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--spectra',type=Path,required=True)
    cmd.add_argument('--write',type=Path)
    args = cmd.parse_args()
    table((args.write or DATA)/'chroma_stress.csv',list(run(args)),args.write is not None)
