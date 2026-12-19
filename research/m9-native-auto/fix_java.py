"""Cross-check the offline Java projection with the independent Python study."""
import argparse
from pathlib import Path
import shutil
import subprocess
import struct
import tempfile
from hashlib import sha256
import numpy as np
from blue_inputs import signal
from chart_test import UNSEEN
from spectral_inputs import load,surfaces
from stable_inputs import common,sources
from start_phone import phone
from start_white import choose,curve,projections,decide
from estimator import evaluate
from scale_raw import selected
from simulate import DATA,table

ROOT = Path(__file__).resolve().parent
PINS = dict(M9AutoHistory464='59ca69384da728ebb15bc57b1056ce81d79dc4c5637a2bf7ec58b696eef6addd',
            M9AutoWhite424='bee9ab6322c969fcda535ad098f24c5b5bfdf343f882ed7b2668695ac0700b73',
            M9HistoryTrial464='79e46059f3d9b6a04d6eb20bc6ebc07ebdb42f24474d11279228ed14e9d2daa8')


def cases(args):
    for cm,n,x,bv,_ in phone(args.archive):
        yield 'full',cm,n,x,bv
    for cm,n,x,bv,_ in selected(args):
        yield 'masked',cm,n,x,bv
    _,lights = sources(args.spectra,common(args.spectra))
    stimuli = surfaces(args.spectra)[UNSEEN]
    for bank,cm,s in load(args.spectra)[0].values():
        for _,z in lights:
            n,balanced = signal(stimuli,z,s)
            yield bank,cm,n,balanced*n,358


def run(args):
    labels,expected,wire = [],[],bytearray()
    for name,cm,n,grid,bv in cases(args):
        s = choose(cm,n,grid)['broad']
        p,w,k = projections(cm,s,curve(cm),False)['nearest']
        pre,end,c = evaluate(grid@p.T,bv)
        f = decide(grid,bv,p,w)[1]
        valid = int((c>=0).sum())
        active = int(valid>0 and np.linalg.norm(np.log(f/n))<=.6)
        labels.append(name)
        expected.append([s[0],s[2],k,*pre,*end,f[0],f[2],valid,active])
        wire += struct.pack('>i',bv)
        for a in (cm,n,grid):
            wire += np.asarray(a,dtype='>f8').tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp)
        for key,h in PINS.items():
            assert sha256((args.host/'new'/(key+'.java')).read_bytes()).hexdigest()==h
        for name in ('new','host'):
            shutil.copytree(args.host/name,dst/name)
        (dst/'tools').mkdir()
        for name in ('compile','tools/stubs.py'):
            shutil.copy(args.host/name,dst/name)
        subprocess.run(['git','apply','--whitespace=error',ROOT/'fix_nearest.patch'],cwd=tmp,check=True)
        subprocess.run(['bash','compile',ROOT/'FixTrial.java'],cwd=tmp,check=True)
        result = subprocess.run(['java','-cp','classes','com.particlesdevs.photoncamera.m9.render.FixTrial'],
                                input=struct.pack('>i',len(labels))+wire,cwd=tmp,capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode()[:1000])
        actual = np.array([line.split() for line in result.stdout.splitlines()],float)
    assert actual.shape==(len(expected),11) and np.isfinite(actual).all()
    diff = abs(actual-np.asarray(expected))
    for name in dict.fromkeys(labels):
        mask = np.array(labels)==name
        x = diff[mask & (actual[:,10]>=0)]
        assert len(x)>0
        yield dict(group=name,n=int(mask.sum()),skipped=int(mask.sum()-len(x)),startMismatch=int((x[:,:2].max(1)>1e-8).sum()),
                   kelvinMax=x[:,2].max(),preMismatch=int(x[:,3:5].any(1).sum()),
                   postMismatch=int(x[:,5:7].any(1).sum()),whiteMax=x[:,7:9].max(),
                   whiteMismatch=int((x[:,7:9].max(1)>1e-6).sum()),validMismatch=int((x[:,9]!=0).sum()),
                   decisionMismatch=int((x[:,10]!=0).sum()))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('host','archive','skin-archive','spectra'):
        cli.add_argument('--'+k,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args=cli.parse_args()
    table((args.write or DATA)/'fix_java.csv',list(run(args)),args.write is not None)
