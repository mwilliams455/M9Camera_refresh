"""How precise would a separate daylight reference have to be? Oracle tests only."""
from collections import defaultdict
import argparse
import numpy as np
from day_inputs import common,load,external,library,surfaces,SCENE_SKIN,td0,unit,materials
from day_native import synth,stats,neutral,estimate
from day_trials import arguments,TILT,DRAWS
from method import mv,mat
from simulate import DATA,table


def interpolate_white(days,xyz,k):
    # Approximate a daylight spectrum with its two adjacent standards in mireds.
    anchors = -1e6/td0(days@xyz)[0]
    assert np.all(np.diff(anchors)>0)
    return np.stack([np.interp(-1e6/k,anchors,col) for col in days.T],axis=1)


def run(args):
    data = common(args.spectra)
    nm,xyz,lights = data[:3]
    sky,led,_,glass,palette = external(args.lights,data)
    days = library(args.spectra,data)[0]
    skin = surfaces(args.spectra)[np.setdiff1d(np.arange(1140),SCENE_SKIN)]
    samples = [r for j in range(DRAWS) for tag,r in materials(palette,skin,j).items()
               if tag in ('varied','portrait')]
    results = defaultdict(list)
    for bank,cm,s in load(args.spectra)[0].values():
        curves = [estimate(cm,xyz,lights[:2],nm,p) for p in (.15,.60)]
        def expected(light):
            return np.exp(np.mean([np.log(unit(light@curve)) for curve in curves],axis=0))
        for source,z in [('sky',sky),('led',led),('glass',glass)]:
            k = td0(z@xyz)[0]
            use = (k>=5000)&(k<=7000)
            z,k = z[use],k[use]
            q = dict(D65=expected(days[3:4]),matrixXYZ=unit(mv(mat(cm,k),z@xyz)),
                     spectrum=expected(z))
            for offset in (0,-200,200,-500,500):
                q['dayK'+str(offset)] = expected(interpolate_white(days,xyz,k+offset))
            # Use the same simulated blocks for every candidate reference.
            for j,r in enumerate(samples):
                x = synth(s,z,r,np.broadcast_to(TILT,(len(z),3)),np.random.default_rng(92841+j))
                w = neutral(stats(x)[0])
                for name,pred in q.items():
                    err = 100*abs(w/pred/TILT-1)
                    results[bank,source,name].append(err)
    for (bank,source,name),cases in sorted(results.items()):
        x = np.vstack(cases)
        e = x.max(1)
        yield dict(bank=bank,light=source,reference=name,n=len(e),within3=int((e<=3).sum()),
                   redPct=x[:,0].mean(),bluePct=x[:,2].mean(),p90Pct=np.percentile(e,90))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    args = cli.parse_args()
    table((args.write or DATA)/'day_reference.csv',list(run(args)),args.write is not None)
