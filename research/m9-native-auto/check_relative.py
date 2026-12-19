"""Public checks for the native relative white experiment. No private files are read."""
from collections import defaultdict
import csv
import numpy as np
from estimator import evaluate, target
from relative_white import predict, prepare_relative
from simulate import DATA


def rows(name):
    with (DATA/(name+'.csv')).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def ambiguity():
    with np.load(DATA/'primary.npz',allow_pickle=False) as d:
        cm = d['cm']
    obs = rows('same_white')
    assert len(obs)==2
    expected,raw,actual = [],[],[]
    for r in obs:
        n = np.array([float(r['phoneR']),1.,float(r['phoneB'])])
        u = np.array([float(r['referenceR']),1.,float(r['referenceB'])])
        grid = np.tile(n*.25,(600,1))
        raw.append(grid)
        end = evaluate(np.tile(u*.25,(600,1)))[1]
        assert end==(int(r['x']),int(r['y']))
        expected.append(u/target(*end))
        gs,ns,ends = predict(prepare_relative(cm,n),grid,extra=True)
        actual.append(np.array([*gs.values(),*ns.values()]))
    assert np.array_equal(*raw) and np.array_equal(*actual)
    r,s = expected
    assert r[0]>1>s[0] and r[2]<1<s[2]
    lower_bound = 100*np.expm1(np.max(abs(np.log(r/s)))/2)
    assert 4.23<lower_bound<4.24
    print('Identical observed grid. Required gains',r,s,'worst-case lower bound %.3f%%'%lower_bound)


def close(x,y):
    assert abs(float(x)-float(y))<1e-6,(x,y)


def check():
    labels = ('gain','scores','detail','phone','bias','anchor','anchor_phone','support','palette','target')
    data = {k:rows('relative_'+k) for k in labels}
    assert [len(v) for v in data.values()]==[232,400,374,222,198,30,40,14,180,78]
    fields = [kind+side for kind in ('skin','colours','grey') for side in ('On','Off')]
    scores = {(r['bank'],r['method']):r for r in data['scores']
              if r['group']=='all23' and r['conversion']=='improved'}
    gain = {(r['bank'],r['method']):r for r in data['gain']
            if r['group']=='all23' and r['scene']=='mixed'}
    groups = defaultdict(list)
    for r in data['detail']:
        groups[r['bank'],r['method'],r['kind']].append(r)
    for (bank,key,kind),v in groups.items():
        row = scores[bank,key]
        assert sum(int(r['n']) for r in v)==int(row['n'])
        for k in fields:
            close(np.mean([float(r[k]) for r in v]),row[k])
        for name in ('skin','colours','grey'):
            for suffix in ('Better','Worse'):
                k = name+suffix
                close(sum(int(r[k]) for r in v),row[k])
    endpoints = {(r['bank'],r['white'],r['sample']):r for r in rows('chart_endpoints')
                 if r['group']=='all23'}
    post = {(r['bank'],r['white'],r['sample']):r for r in rows('chart_summary')
            if r['group']=='all23' and r['test']=='postGain'}
    targets = {(r['bank'],r['reference'],r['method']):r for r in data['target']}
    assert len(targets)==78
    for (bank,model,method),r in targets.items():
        if method in ('referencePost','referenceRatio'):
            close(r['meanGain'],0)
        if method.endswith('Post'):
            close(r['greyOn'],r['greyOff'])
            if method=='referencePost':
                close(r['greyOn'],0)
            else:
                initial = targets[bank,model,method[:-4]]
                close(initial['meanGain'],r['meanGain'])
                close(initial['medianGain'],r['medianGain'])
        if model!='kaf':
            continue
        if method in ('referencePost','referenceRatio','originalPost','inputOnlyPost'):
            key = {'originalPost':'auto','inputOnlyPost':'inputOnly'}.get(method,method)
            old = endpoints if key.startswith('reference') else post
            for area in ('skin','colours','grey'):
                for side in ('on','off'):
                    close(old[bank,key,area][side],r[area+side.title()])
        if not method.endswith('Post') and method!='referenceRatio':
            for k in fields:
                close(scores[bank,method][k],r[k])
            close(gain[bank,method]['mean'],r['meanGain'])
    bias = {(r['bank'],r['report'],r['method']):r for r in data['bias'] if r['group']=='all23'}
    for (bank,label,key),r in bias.items():
        if label=='clean':
            close(r['requested'],r['projected'])
            if key!='half':
                for k in fields:
                    close(scores[bank,key][k],r[k])
                close(gain[bank,key]['mean'],r['requested'])
    for r in data['anchor']:
        if r['method'] in ('full','half'):
            old = bias[r['bank'],r['report'],'kodak' if r['method']=='full' else 'half']
            for k in fields+['realisedOn','realisedOff']:
                close(old[k],r[k])
    for r in data['support']:
        assert 0<=int(r['overFive'])<=int(r['accepted'])<=int(r['n'])
    for r in data['palette']:
        if r['group']!='all':
            continue
        split = [x for x in data['palette'] if x['method']==r['method'] and x['group'] in
                 ('balanced','alternate','blended','mixed','empty','dominant','sparse')]
        assert sum(int(x['n']) for x in split)==int(r['n'])==2310
        close(r['mean'],sum(float(x['mean'])*int(x['n']) for x in split)/2310)
    controls = {(r['mode'],r['method'],r['area']):r for r in data['phone'] if float(r['gold'])==0}
    for r in data['anchor_phone']:
        if r['method']=='full':
            c = controls[r['path'],'kodak',r['area']]
            key = 'h' if r['area'].endswith('Skin') else 'b'
            close(r['on'],c[key+'On'])
            close(r['off'],c[key+'Off'])
    for k in ('preset','presetTint'):
        assert float(controls[k,'Sunlight','grey']['minBvsTungsten'])>0
    print('Cross-checked',sum(map(len,data.values())),'rows in ten tables.')
    for b in ('primary','peers'):
        for k in ('original','kodakSweep'):
            print(b,k,'gain error',gain[b,k]['mean'],'skin, colours, grey',
                  *(scores[b,k][f] for f in fields))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    ambiguity()
    check()
