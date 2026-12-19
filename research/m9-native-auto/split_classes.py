"""Isolate white changes and colour changes before Auto on the balanced layouts."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from colour_support import prepare, probe
from estimator import evaluate, target
from guard import gap
from simulate import DATA, balanced, sources, table
from transfer import swap_matrices


def run():
    totals = defaultdict(list)
    for bank,model,source,cm,n,u,x,y,_,_ in sources():
        raw = balanced(x)*n
        info,flags = probe(raw,358,prepare(cm,n)[0])
        original, revised = info['base'],info['mid_both']
        p,q = original['V'],revised['V']
        maps = dict(original=p, direct=q, **dict(swap_matrices(n,p,q)))
        results = {name:evaluate(raw @ m.T,358) for name,m in maps.items()}
        # Evaluation labels, conditions and the reference only enter after all four runs.
        _, ideal, labels = evaluate(balanced(y)*u,358)
        groups = ['all']
        if source in ('D55','LED-V2'):
            groups.append(source)
        if flags['allow']:
            groups.append('initialMajority')
        before = original['classes'] != labels
        for name,(_,end,classes) in results.items():
            if name in ('original','direct'):
                ref = original if name=='original' else revised
                assert np.array_equal(classes,ref['classes']) and end==ref['end']
            after = classes!=labels
            fixed, lost = before & ~after, ~before & after
            v = [int(after[:270].sum()),int(after[270:].sum()),
                 int(fixed[:270].sum()),int(lost[:270].sum()),
                 int(fixed[270:].sum()),int(lost[270:].sum()),
                 gap(target(*end),target(*ideal))]
            for group in groups:
                totals[bank,group,name].append(v)
    assert sum(len(rows) for (_,g,_),rows in totals.items() if g=='all') == 416*4
    for (bank,group,name),rows in sorted(totals.items()):
        v = np.asarray(rows)
        grey,colour,gfix,glost,cfix,clost = v[:,:6].sum(axis=0).astype(int)
        yield dict(bank=bank,group=group,method=name,scenes=len(v),
                   greyErrors=grey,colourErrors=colour,greyFixed=gfix,greyLost=glost,
                   colourFixed=cfix,colourLost=clost,errorPct=(grey+colour)/(6*len(v)),
                   decisionGapPct=v[:,6].mean())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'split_classes.csv',list(run()),args.write is not None)
