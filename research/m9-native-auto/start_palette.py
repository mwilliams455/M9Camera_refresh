"""Independent public check on earlier layouts. All regions and lights stay in the results."""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from estimator import evaluate,target
from guard import gap
from simulate import DATA,table,sources,layouts
from start_white import reports,curve,projections,choose,decide


def run():
    a,b = np.random.default_rng(1216),np.random.default_rng(19464)
    acc = defaultdict(list)
    for bank,model,lamp,cm,n,u,x,y,x2,y2 in sources():
        if bank=='peers':
            lookup = curve(cm)
        for layout,variant,grid,ref in layouts(x,y,x2,y2,a,b):
            if bank!='peers':
                continue
            scene = variant if layout=='variable' else layout
            g = u/target(*evaluate(ref*u)[1])
            raw = grid*n
            saved = {}
            for label,row in reports(n).items():
                if label not in ('clean','warm'):
                    continue
                estimates = choose(cm,row,raw)
                for key in ('reported','diverse','broad'):
                    s = estimates[key]
                    if tuple(s) not in saved:
                        values = {}
                        for method,(p,w,t) in projections(cm,s,lookup,True).items():
                            if method not in ('direct','nearest','fixedK'):
                                continue
                            pre,f,h,limited = decide(raw,358,p,w)
                            actual = (p@n)/(p@f)
                            actual /= actual[1]
                            values[method] = gap(s,n),gap(w,u),gap(h,g),gap(actual,g)
                        saved[tuple(s)] = values
                    for name,v in saved[tuple(s)].items():
                        for k in ('all',scene):
                            acc[label,k,key,name].append(v)
    for (label,scene,key,name),items in sorted(acc.items()):
        base = np.array(acc[label,scene,'reported','direct'])
        data = np.array(items)
        if scene=='all':
            assert len(data)==2310
        if label=='clean' and key=='reported':
            assert abs(data[:,2]-data[:,3]).max()<1e-8
        row = dict(offset=label,scene=scene,choice=key,projection=name,n=len(items))
        row.update(zip(('source','virtual','gain','projected'),data.mean(0)))
        diff = data[:,3]-base[:,3]
        yield dict(row,median=np.median(data[:,3]),p90=np.percentile(data[:,3],90),
                   better=int((diff < -1e-7).sum()),worse=int((diff>1e-7).sum()))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'start_palette.csv',list(run()),args.write is not None)
