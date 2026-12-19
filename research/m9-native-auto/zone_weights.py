"""Check the consequences of a change of zone using the older 2,310 peer scenes."""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from colour_support import prepare,probe
from estimator import ENGINE,evaluate,target
from simulate import DATA, layouts, sources, table
from split_return import lab,load_renderer
from transfer import balanced,pull,swap_matrices


def snapshot(values):
    _,end,labels = evaluate(values)
    stats = ENGINE.statistics
    return end,labels,sum(stats['weight'].values()),stats['blend'],dict(stats['weight'])


def compute(core):
    prior,fresh = np.random.default_rng(1216),np.random.default_rng(19464)
    rows,examples = defaultdict(list),[]
    for bank,model,light,cm,n,u,x,y,ax,ay in sources():
        if bank=='peers':
            settings = prepare(cm,n)[0]
        for layout,variant,a,b in layouts(x,y,ax,ay,prior,fresh):
            if bank!='peers':
                continue
            raw = a*n
            info,_ = probe(raw,358,settings)
            p = info['base']['V']
            c = dict(swap_matrices(n,p,info['mid_both']['V']))['colourOnly']
            start,changed = [snapshot(raw@m.T) for m in (p,c)]
            # Diagnostic veto. Never use the target, sensor label or lamp to decide.
            lost = start[2]>0 and changed[2]==0
            gained = start[2]==0 and changed[2]>0
            ref = snapshot(b*u)
            f = np.stack([pull(m,target(*d[0])) for d,m in ((start,p),(changed,p),(changed,c))])
            predicted = (x*n/f[:,None,:])@balanced(p,n).T
            aim = y*u/target(*ref[0])
            out = lab(core,np.concatenate([predicted,aim[None]])*.5)
            old,est,joint = np.linalg.norm(out[:-1,:,1:]-out[-1,:,1:],axis=2).mean(axis=1)
            for key in ('all',model,layout,'rose4000' if light=='Rose4000' else 'other32',
                        'lost' if lost else 'gained' if gained else 'sameSupportState'):
                rows[key].append([lost,gained,old,est,joint,old if lost else est,old if lost else joint])
            if layout!='balanced' or (model,light) not in {
                ('Samsung Galaxy-S20','BB3500'),('iPhone 11','BB3500'),('iPhone 8','Rose4000')}:
                continue
            ix = np.flatnonzero(start[1]!=changed[1])
            assert len(ix)==66 and ix.min()>=270
            weights = ('weight1','weight6','weight8')
            for name,(end,labels,total,blend,w) in zip(('original','colour','reference'),(start,changed,ref)):
                assert np.unique(labels[ix]).size==1
                examples.append(dict(model=model,light=light,method=name,blocks=len(ix),
                                     firstIndex=int(ix.min()),zone=int(labels[ix[0]]),
                                     x=end[0],y=end[1],totalWeight=total,outsideBlend=blend,
                                     **dict(zip(weights,[w[k] for k in (1,6,8)]))))
    assert len(examples)==9
    summary = []
    for key,values in sorted(rows.items()):
        a = np.asarray(values)
        if key=='all':
            assert len(a)==2310 and np.max(abs(a.mean(axis=0)[2:5]-[6.2698966,6.6832875,6.8033440]))<1e-6
        summary.append(dict(group=key,n=len(a),lost=int(a[:,0].sum()),gained=int(a[:,1].sum()),
                            **dict(zip(('base','estimate','joint','guardEstimate','guardJoint'),
                                       a[:,2:].mean(axis=0)))))
    return summary,examples


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--gain-archive',required=True,type=Path)
    cli.add_argument('--firmware',required=True,type=Path)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    for name,values in zip(('support_veto','zone_examples'),compute(core)):
        table((args.write or DATA)/(name+'.csv'),values,args.write is not None)
