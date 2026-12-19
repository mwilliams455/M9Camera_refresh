"""Hold phone inputs fixed and compare reference colour and gain placement."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from chart_test import SCENE, TEST, anchors, inputs, load, load_renderer, matrices
from estimator import evaluate, target
from guard import gap
from transfer import pull
from relative_test import metrics, paired
from relative_white import predict, prepare_relative
from simulate import ANCHORS, DATA, table


def run(core,meta,root):
    cameras,refs,signals = load(root)
    scores = defaultdict(list)
    for name,(bank,cm,_) in cameras.items():
        fits = anchors(name,cm,signals,refs)
        for light,ref in refs.items():
            if light in ANCHORS:
                continue
            n,x = signals[name,light]
            prepared = prepare_relative(cm,n)
            _,p,w,_ = prepared
            gains,f,ends = predict(prepared,x[SCENE]*n,extra=True)
            methods = ('original','inputOnly','kodak','originalSweep','kodakSweep','noChange')
            gains['noChange'] = np.ones(3)
            f['noChange'] = n
            m = {k:matrices(core,meta,cm,f[k],fits,bank=='primary')['improved'] for k in methods}
            for label,(u,y) in ref.items():
                g = u/target(*evaluate(y[SCENE]*u)[1])
                # Positive controls use privileged truth for scoring only.
                gains['referenceRatio'] = g
                f['referenceRatio'] = pull(p,w/g)
                m['referenceRatio'] = matrices(core,meta,cm,f['referenceRatio'],fits,bank=='primary')['improved']
                for method in (*methods[:-1],'reference'):
                    key = method+'Post'
                    h = g if method=='reference' else gains[method]
                    gains[key],f[key] = h,n
                    m[key] = h[None,:,None]*m['noChange']
                    assert abs(m[key].sum(axis=2)-h).max()<1e-10
                for k,vals in metrics(core,m,y[TEST]*g,x,n,f):
                    scores[bank,label,k].append((gap(gains[k],g),vals))
    for key,rows in sorted(scores.items()):
        gains,values = zip(*rows)
        result = paired(('bank','reference','method'),key,values)
        result.update(meanGain=np.mean(gains),medianGain=np.median(gains))
        yield result


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('gain-archive','firmware','spectra'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--write',type=Path)
    args = parser.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    rows = list(run(core,inputs(args.gain_archive),args.spectra))
    table((args.write or DATA)/'relative_target.csv',rows,args.write is not None)
