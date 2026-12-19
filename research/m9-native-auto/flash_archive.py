"""Exploratory time adjacency only. No assumption of shared scene or neutral."""
from collections import defaultdict
from datetime import datetime
from itertools import combinations
from pathlib import Path
import json
import argparse
import numpy as np
from stable_logs import records
from scale_logs import pair
from native_cal import bind
from scale_native import Scale
from scale_inputs import common,extended
from flash_native import relative,known_white
from flash_relative import closest
from simulate import DATA,table


def run(args):
    data,extra = common(args.spectra),extended(args.spectra)
    grid = np.vstack([data[2],extra])
    book,ref = {},{}
    for i,dates,white,cm in records(args.logs):
        book[cm.tobytes()] = i
        ref[i] = known_white(Scale(cm,data,extra),grid)
    samples = []
    for root in args.logs:
        for path in root.rglob('*_M9_*.json'):
            if path.name.endswith('_M9_PRIMARY.json'):
                v = json.loads(path.read_bytes())['renderer']
                r,a = v['sourceCalibrationAudit1A'],v['rawShadingAudit1A']
            elif path.name.endswith('_M9_SOURCECAL1A.json'):
                r = json.loads(path.read_bytes())
                a = json.loads(path.with_name(path.name.replace('SOURCECAL1A','RAWSHADING1A')).read_bytes())
            else:
                continue
            if a['captureColorCorrectionMode']!=1:
                continue
            cm = bind(pair(r,'nativeReferenceIlluminant').tolist(),pair(r,'nativeColorMatrix'),
                      pair(r,'nativeCalibrationTransform'))
            samples.append((datetime.strptime(path.name[4:19],'%Y%m%d_%H%M%S'),
                            book[cm.tobytes()],np.array(r['nativeSensorNeutralColorPoint'])))
    assert len(samples)==176
    acc = defaultdict(list)
    for first,second in combinations(sorted(samples,key=lambda x:x[0]),2):
        if (second[0]-first[0]).total_seconds()>=90 or first[1]==second[1]:
            continue
        (_,i,u),(_,j,v) = sorted([first,second],key=lambda x:x[1])
        # Project the larger stream index as a hypothetical reference. There is
        # no evidence that it has the right absolute calibration.
        for method,k in [('D65',0),('nearest',closest(ref[j],v))]:
            dv = relative(np.array([u,v]),np.array([ref[i][k],ref[j][k]]),1)[0]
            acc[i,j,method].append(dv)
    for (i,j,method),values in sorted(acc.items()):
        z = np.stack(values)
        yield dict(first=i,second=j,method=method,n=len(z),
                   rMin=z[:,0].min(),rMax=z[:,0].max(),bMin=z[:,2].min(),bMax=z[:,2].max(),
                   spreadPct=100*(z.max(0)/z.min(0)-1).max())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spectra',type=Path,required=True)
    cli.add_argument('--logs',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'flash_archive.csv',list(run(args)),args.write is not None)
