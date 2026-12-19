"""Construct exact RAW collisions using published spectra and smooth test materials."""
import argparse
from collections import defaultdict
import numpy as np
from day_inputs import common,external,load,td0,unit
from day_trials import arguments
from chroma_overlap import overlap
from simulate import DATA,table


def run(args):
    data = common(args.spectra)
    sky,led = external(args.lights,data)[:2]
    dayK,lampK = [td0(x@data[1])[0] for x in (sky,led)]
    rows,cols = np.where((abs(dayK[:,None]-lampK)<50)&(dayK[:,None]>=5000)&
                         (dayK[:,None]<=7000)&(lampK>=5000)&(lampK<=7000))
    assert len(rows)==18
    counts = defaultdict(int)
    for bank,_,s in load(args.spectra)[0].values():
        counts[bank] += 1
        errors = []
        for i,j in zip(rows,cols):
            left = sky[i,:,None]*s
            left /= left.sum(0).max()
            b = led[j,:,None]*s
            ratio = left.sum(0)/b.sum(0)
            d = unit(ratio)
            assert abs(np.log(d)).max()<=.36
            # Green is folded into exposure. Each pair uses one reflectance set
            # for both sources. Its elements are bounded smooth test functions.
            right = b*ratio
            r = overlap(data[0],left,right)
            a,b = r@left,r@right
            err = abs(a-b).max()
            assert err<1e-10 and abs((left-right).sum(0)).max()<1e-10
            width = np.ptp(np.log(unit(a)),axis=0).max()
            # Minimum possible maximum relative error over both hypotheses.
            bound = abs((d-1)/(d+1))
            errors.append([err,width,bound.max(),bound[0],bound[2],abs(dayK[i]-lampK[j])])
        e = np.stack(errors)
        yield dict(bank=bank,model=counts[bank],pairs=len(e),materials=len(r),
                   gapK=e[:,5].max(),maxRawPico=e[:,0].max()*1e12,minColourSpan=e[:,1].min(),
                   incompatible=int((e[:,2]>.03).sum()),both=int((e[:,3:5].min(1)>.03).sum()),
                   medianFloorPct=100*np.median(e[:,2]),largestFloorPct=100*e[:,2].max())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    args = cli.parse_args()
    table((args.write or DATA)/'day_ambiguity.csv',list(run(args)),args.write is not None)
