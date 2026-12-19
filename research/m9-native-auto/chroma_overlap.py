"""Same reflectances, two illuminants, identical three-channel RAW and a shared CCM.

Deliberate mathematical counterexamples. The reflectances are bounded smooth
functions constructed separately for each sensor, not measured skin or a frequency
estimate. This test never enters the candidate detector.
"""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from scale_native import scale_vector
from chroma_native import spread,normal,ccm
from simulate import DATA,table


def overlap(nm,left,right):
    # Search inside a smooth 13-dimensional reflectance family. Every vector
    # orthogonal to the three response differences gives matching RAW triples.
    basis = np.exp(-.5*((nm-np.linspace(nm.min(),nm.max(),13)[:,None])/32.)**2)
    difference = basis@(left-right)
    null = np.eye(len(basis))-difference@np.linalg.pinv(difference)
    shapes = null@basis
    shapes -= shapes.mean(axis=1,keepdims=True)
    shapes /= abs(shapes).max(axis=1,keepdims=True)
    materials = .50+.40*np.vstack([shapes,-shapes])
    assert materials.min()>=.0999999 and materials.max()<=.9000001
    assert abs(materials@(left-right)).max()<1e-10
    return materials


def run(args):
    from blue_inputs import common,sample,literal
    from blue_native import project
    from blue_virtual import labs,load_renderer
    from spectral_inputs import load
    from scale_ambiguity import twin
    nm,xyz,_,target,_ = common(args.spectra)
    cams,_,_ = load(args.spectra)
    core = load_renderer(args.gain_archive,args.firmware)
    fl = sample(literal(args.spectra/'light.py','DATA_ILLUMINANTS_CIE')['FL4'])
    counts = defaultdict(int)
    for bank,cm,s in cams.values():
        counts[bank] += 1
        k,g,w,left,right = twin(nm,s,fl)
        a,b = left[:,None]*s,right[:,None]*s*scale_vector(g)
        reflectance = overlap(nm,a,b)
        x,y = reflectance@a,reflectance@b
        assert abs(x-y).max()<1e-10
        # A deterministic white-indexed reporting path may return the same matrix.
        # Use only the common R/B-matched blackbody as a witness for that path.
        training = np.exp(-.5*((nm-nm[:,None])/45.)**2)
        c = normal(np.rint(ccm(s,right,xyz,training)*128.)/128.)
        output = (x/w)@c.T
        assert abs(output-(y/w)@c.T).max()<1e-10
        shape,radius = spread(x)
        goal = np.stack([reflectance@project(target,z) for z in (left,right)])
        lab = labs(core,.5*goal)
        err = np.linalg.norm((lab[0]-lab[1])[:,1:],axis=1)
        yield dict(bank=bank,model=counts[bank],n=len(x),trueScale=g,
                   whiteError=abs((a-b).sum(axis=0)).max(),rawError=abs(x-y).max(),
                   sameCCMError=abs(output-(y/w)@c.T).max(),radius=radius,
                   minShapeEigen=np.linalg.eigvalsh(shape)[0],span=abs(np.diff(reflectance)).max(),
                   targetMean=err.mean(),targetMax=err.max(),over2=int((err>2).sum()),
                   lowerBound=err.mean()/2)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','gain-archive','spectra'):
        cmd.add_argument('--'+name,type=Path,required=True)
    cmd.add_argument('--write',type=Path)
    args = cmd.parse_args()
    table((args.write or DATA)/'chroma_overlap.csv',list(run(args)),args.write is not None)
