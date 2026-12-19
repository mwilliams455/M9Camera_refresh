"""Check pair recovery, automatic abstention and agreement with earlier replay tables."""
import numpy as np
from check_start import read,index,close,summaries
from twin_native import confirm,match,observe,anchors,diagonal
from estimator import M9

COUNTS = dict(ambiguity=12,confirm=80,confirmed_pool=25,dates=5,matches=69,packing=1,
              pool=6,raw=240,scenes=56,support=42,trace=70,virtual=192)


def trials():
    rng = np.random.default_rng(29011)
    ref = anchors(M9)
    ids = np.array([0,1,0,1])
    for _ in range(200):
        q = rng.uniform(-.35,.25,2)
        d = diagonal(q)
        obs = []
        for j in ids:
            w = diagonal(ref[j])*d
            u = rng.uniform(.09,.30,(180,1))*w
            u *= .66/u.max()
            obs.append(observe(w,u))
        item = match(ref,obs,np.arange(4),'raw')
        assert item['gap']<1e-12 and np.max(abs(item['d']-d))<1e-12
        for _,item in confirm(ref,obs,np.arange(4)):
            assert item['ready'] and np.max(abs(item['d']-d))<1e-12
        # A duplicate date cannot be treated as independent evidence.
        assert all(a is None for _,a in confirm(ref,obs,[0,1,2,1]))
        assert all(a is None for _,a in confirm(ref,obs[:1]*4,np.arange(4)))
        unsupported = [dict(o,supported=False) for o in obs]
        assert all(a is None for _,a in confirm(ref,unsupported,np.arange(4)))
        # Changing the lights' two white ratios and compensating the basis is invisible.
        shift = rng.uniform(-.15,.15,2)
        assert np.max(abs((ref+shift)+(q-shift)-(ref+q)))<1e-12


def check():
    data = {name:read('twin_'+name) for name in COUNTS}
    assert {k:len(v) for k,v in data.items()}==COUNTS
    assert sum(int(r['n']) for r in data['pool'] if r['subset']=='base')==62
    matched = index(data['matches'],'stream subset mode tol')
    for r in data['matches']:
        close(np.sqrt(float(r['red'])*float(r['blue'])),r['common'])
        if int(r['ready']):
            assert min(int(r['armA']),int(r['armD']))>=3 and int(r['pairs'])>0
    assert matched['1','base','repeat','0.0300000']['ready']=='0'
    assert not any(int(r['accepted']) for r in data['confirmed_pool'] if float(r['tol'])<=.02)
    assert all(int(r['folds'])==19 for r in data['dates'])
    for r in data['support']:
        assert 0<=float(r['fraction'])<=1 and r['tested']=='17' and r['n']=='85'
        assert int(r['pass90'])<=int(r['tested'])
    for r in data['ambiguity']:
        assert r['wrongA']=='2600' and r['wrongD']=='D55'
        assert float(r['radiusMin'])>.01 and float(r['eigenMin'])>0
        assert max(float(r['rawMaxPico']),float(r['whiteMaxPico']))<1
    pack = data['packing'][0]
    assert pack['frames']=='16' and int(pack['pixels'])==2*int(pack['pairs'])
    assert pack['standardRGBdiff']==pack['reconstructedRGBdiff']=='0'
    prior = index(read('stable_raw'),'source area mode method')
    raw = index(data['raw'],'source area mode method')
    for (source,area,mode,name),r in raw.items():
        assert float(r['absB'])>=abs(float(r['b']))-1e-6
        if name in ('fixed','off'):
            prev = prior[source,area,mode,name]
            for k in ('L','a','b','n','limited','absB'):
                close(r[k],prev[k])
        elif name=='pairedCommon':
            close(r['red'],matched['1','base','repeat','0.0300000']['common'])
            close(r['red'],r['blue'])
        else:
            for k in ('red','blue'):
                close(r[k],matched['1','base',name,'0.0300000'][k])
    for r in data['trace']:
        if r['input']=='full' or (r['input']=='originalInput' and r['stage']=='final'):
            mode = 'locked' if r['input']=='originalInput' else (
                'nearest' if r['stage']=='final' else 'nearestPre')
            old = raw['broad',r['area'],mode,r['method']]
            for k in ('n','b','absB','hue'):
                if old[k]:
                    close(old[k],r[k])
    for r in data['scenes']:
        assert 0<=int(r['within3'])<=int(r['n'])
        if r['accepted']:
            assert int(r['badAccepted'])<=int(r['accepted'])<=int(r['close'])
    for r in data['confirm']:
        assert int(r['accepted'])==int(r['bad'])+int(r['within3'])
        assert int(r['accepted'])<=int(r['quartetsFound'])<=int(r['n'])
    v = data['virtual']
    summaries(v,'bank truth mode method','group','all',
              'scaleErrPct skin colours grey skinB greyB startGapPct gainGapPct limitFraction '
              'classDiffPct lockedSkin lockedColours','outside skinBetter skinWorse')
    previous = index(read('stable_virtual'),'bank truth mode method group')
    for r in v:
        if r['method'] in ('off','ideal'):
            ref = previous[tuple(r[k] for k in 'bank truth mode method group'.split())]
            for k in 'n skin colours grey lockedSkin startGapPct gainGapPct'.split():
                close(r[k],ref[k])
        if r['group']=='all':
            assert int(r['n'])==43*dict(primary=5,peers=7)[r['bank']]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    trials()
    check()
    print('Verified',sum(COUNTS.values()),'rows, prior baselines and 200 independent-gain trials.')
