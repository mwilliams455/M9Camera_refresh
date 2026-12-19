"""Public ratio test on the previous 33-light palette. No private files are needed."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from estimator import evaluate, target
from guard import gap
from relative_white import predict, prepare_relative
from simulate import DATA, layouts, sources, table


def earlier():
    a,b = np.random.default_rng(1216),np.random.default_rng(19464)
    rows = defaultdict(list)
    for bank,model,light,cm,n,u,x,y,x2,y2 in sources():
        if bank=='peers':
            prepared = prepare_relative(cm,n)
        for layout,variant,raw,ref in layouts(x,y,x2,y2,a,b):
            if bank!='peers':
                continue
            gains,_,_ = predict(prepared,raw*n,extra=True)
            gains['noChange'] = np.ones(3)
            expected = u/target(*evaluate(ref*u)[1])
            baseline = gap(gains['original'],expected)
            for method,pred in gains.items():
                error = gap(pred,expected)
                for name in ('all',model,variant if layout=='variable' else layout):
                    rows[name,method].append((baseline,error))
    for (name,method),values in sorted(rows.items()):
        old,new = np.array(values).T
        if name=='all':
            assert len(new)==2310
        yield dict(group=name,method=method,n=len(new),mean=new.mean(),median=np.median(new),
                   p90=np.percentile(new,90),worst=new.max(),better=int((new<old-1e-8).sum()),
                   worse=int((new>old+1e-8).sum()))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',type=Path)
    args = p.parse_args()
    table((args.write or DATA)/'relative_palette.csv',list(earlier()),args.write is not None)
