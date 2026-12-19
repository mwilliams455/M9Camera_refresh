"""Read an isolated directory of the 89 private M9 capture logs. Publish group statistics."""
import argparse
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
from native_cal import bind,unit
from scale_native import Scale,project
from scale_inputs import inputs_for_scale
from simulate import DATA,table


def pair(desc,prefix):
    return np.array([desc[prefix+str(i)] for i in (1,2)])


def run(args):
    shared = inputs_for_scale(args.spectra)
    cache = {}
    groups = defaultdict(list)
    seen = set()
    for path in sorted(args.logs.rglob('*.json')):
        r = json.loads(path.read_bytes())['renderer']
        d,c = r['sensorDescriptor1A'],r['sourceCalibrationAudit1A']
        assert c['captureResultMatchesRequestedPhysicalCamera']
        assert c['dngPath'] not in seen
        seen.add(c['dngPath'])
        ids = pair(d,'referenceIlluminant')
        assert np.array_equal(ids,pair(c,'nativeReferenceIlluminant'))
        for a,b in [('colorMatrix','nativeColorMatrix'),('cameraCalibration','nativeCalibrationTransform')]:
            assert np.max(abs(pair(d,a)-pair(c,b)))<1e-6
        cm = bind(ids.tolist(),pair(d,'colorMatrix'),pair(d,'cameraCalibration'))
        key = cm.tobytes()
        if key not in cache:
            cache[key] = Scale(cm,*shared)
        model = cache[key]
        n = np.asarray(d['asShotNeutral'])
        delta = np.max(abs(n-c['nativeSensorNeutralColorPoint']))
        assert delta<1e-6
        k,g,limits,guard = model.estimate(n)
        direct = project(*model.native,n)[1]
        log = c.get('captureColorMetadata1A',{})
        gains = log.get('reportedColorCorrectionGainsRGeGoB')
        err = None
        if gains is not None:
            assert np.array_equal(n,log['sensorNeutralColorPoint']['values'])
            a,b,x,y = gains
            assert b==x
            err = 100*np.max(abs(unit(n)/unit(1/np.array([a,b,y]))-1))
        groups[d['focalLengthMm'],key].append((k,g,guard,direct,delta,err))
    assert len(cache)==len(groups)==3
    for i,key in enumerate(sorted(groups),1):
        records = groups[key]
        for tag,z in [('all',records),('gains',[v for v in records if v[-1] is not None])]:
            k,g,e,d,p,err = np.array(z,float).T
            yield dict(stream=i,subset=tag,n=len(z),minScale=min(g),medianScale=np.median(g),
                       maxScale=max(g),medianDirect=np.median(d),medianMinimum=np.median(e),
                       low=int((g<.9).sum()),high=int((g>1.1).sum()),adjusted=int((e!=1.).sum()),
                       maxTransfer=max(p),maxGainErrorPct=max(err) if tag=='gains' else '')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('logs','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'scale_logs.csv',list(run(args)),args.write is not None)
