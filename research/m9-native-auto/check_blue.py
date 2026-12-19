"""Public algebra, baseline checks and weighted summary checks. No private inputs."""
from collections import defaultdict
import numpy as np
from blue_native import relative_blue,lock_pair,constrained,proposals
from check_start import read,index,close,summaries


def matrix_checks():
    rng = np.random.default_rng(419)
    def balanced():
        raw = rng.uniform(.01,1.,(3,3))
        return raw/raw.sum(1)[:,None]
    for _ in range(100):
        a,t,fit,bare,spare = [balanced() for _ in range(5)]
        white = rng.uniform(.25,1.5,3)
        f = rng.uniform(.25,1.5,3)
        x = rng.uniform(.05,1.,(32,3))
        n = relative_blue(a,t)
        assert np.array_equal(n[:2],a[:2])
        assert abs((n[2]-n[1])-(t[2]-t[1])).max()<1e-12
        assert np.allclose(n@np.ones(3),1.)
        assert np.array_equal(relative_blue(a,t,0.),a)
        assert np.allclose(lock_pair(a,t,white,white),n)
        b = lock_pair(a,t,white,f)
        assert np.allclose(b.sum(1),1.) and np.array_equal(b[:2],a[:2])
        assert abs((b-a)@(white/f)).max()<1e-12
        assert np.allclose(t,constrained(x,x@t.T,np.ones(len(x))))
        # The rebuilt route is independent of the original fit and the old base mix.
        versions = [proposals(z,m,bare,np.stack([t,spare]),a) for z,m in [(a,fit),(t,bare)]]
        for name in ('native','response','rebuilt'):
            assert np.array_equal(versions[0][name],versions[1][name])
    for bad in [np.eye(2),np.eye(3)*2,np.zeros((3,3)),np.full((3,3),np.nan)]:
        try:
            relative_blue(np.eye(3),bad)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted invalid transform')


def phone(rows):
    original = index(read('round_raw'),'area mask white ev stage')
    records = index(rows['raw'],'area white ev stage method')
    for (area,white,ev,stage,method),r in records.items():
        b = records[area,white,ev,stage,'off']
        if method not in ('H','native','rebuilt','nativeReported','nativeSource'):
            close(r['redPct'],0)
            close(r['greenPct'],0)
        if r['hue']:
            close(r['hueStep'],float(r['hue'])-float(b['hue']))
            assert float(r['minStep'])<=float(r['hueStep'])<=float(r['maxStep'])
            assert 0<=int(r['redder'])<=int(r['n'])
        if white in ('nearest','patch') and method in ('off','H') and (white!='patch' or stage=='standard'):
            base = original[area,'control' if white=='patch' else 'withheld',white,ev,
                            'firmware' if stage=='standard' else stage]
            for k in ('L','a','b','hue'):
                if r[k]:
                    close(r[k],base[k+('Off' if method=='off' else 'On')])
    for r in rows['rows']:
        key = (r['area'],r['white'],'0','standard')
        close(sum(float(r[t+'Degrees']) for t in 'rgb'),r['totalDegrees'])
        close(-float(records[(*key,'H')]['hueStep']),r['totalDegrees'])
        rel = records[(*key,'relative')]
        close(float(r['rgPct'])+float(r['bgPct']),rel['bluePct'])
        close(r['relativeDegrees'],rel['hueStep'])
    for stage in ('standard','gold7'):
        for ev in ('-1','0','1'):
            z = [records[area,'nearest',ev,stage,'lookupReported']
                 for area in ('lampSkin','otherSkin','windowSkin')]
            assert sum(int(r['redder']) for r in z)==sum(int(r['n']) for r in z)==11
            assert max(float(r['maxStep']) for r in z)<0
            print(stage,ev,'mean hue step',round(sum(int(r['n'])*float(r['hueStep']) for r in z)/11,4))
    stats, = rows['rawcheck']
    assert int(stats['pairs'])*2==int(stats['pixels'])>0
    assert int(stats['standardRGBdiff'])==int(stats['reconstructedRGBdiff'])==0
    assert int(stats['calibrations'])==1


def virtual(rows):
    v = index(rows['virtual'],'bank set white group ev method')
    older = index(read('round_virtual'),'bank group white conversion reference space')
    for (bank,setname,white,group,ev,method),r in v.items():
        if white in ('neutral','sharedGain'):
            close(r['grey'],0)
        if method in ('relative','absolute','ratioFit','lookupSource','lookupDelta','twoWhites','otherCalibration'):
            for k in ('redPct','greenPct'):
                close(r[k],v[bank,setname,white,group,ev,'off'][k])
        if method=='twoWhites':
            close(r['grey'],v[bank,setname,white,group,ev,'off']['grey'])
        if setname!='original' or ev!='0' or method not in ('H','off'):
            continue
        oldmode = 'nearest' if white in ('auto','altAuto') else white
        ref = {'neutral':'neutral','altAuto':'qeWhite'}.get(white,'kaf')
        prior = older[bank,'all23' if group=='all' else group,oldmode,'improved',ref,'ab']
        for k in ('skin','colours','grey','a','b'):
            field = {'a':'first','b':'second'}.get(k,k)
            close(r[k],prior[field+('On' if method=='H' else 'Off')])
    fields = list(rows['virtual'][0])
    terms = ' '.join(fields[8:19])
    counts = ' '.join(fields[19:])
    grouped = defaultdict(list)
    for r in rows['models']:
        grouped[r['bank'],r['set'],r['method']].append(r)
    for (bank,setname,method),cases in grouped.items():
        assert len(cases)==(5 if bank=='primary' else 7)
        total = v[bank,setname,'neutral','all','0',method]
        summaries([*cases,total],'bank set method','model','0',terms,counts)
    for r in rows['models']+rows['virtual']:
        n = int(r['n'])
        for base in ('H','Off'):
            for field in ('skin','colours'):
                assert int(r[field+'Better'+base])+int(r[field+'Worse'+base])<=n
                assert 0<=int(r['bothBetter'+base])<=int(r[field+'Better'+base])
    main = ('H','off','relative','native','ratioFit')
    cases = [r for r in rows['virtual'] if r['method'] in main and r['ev']=='0' and r['white']!='altAuto']
    summaries(cases,'bank set white method','group','all',terms,counts)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    data = {k:read('blue_'+k) for k in ('raw','rawcheck','rows','models','virtual')}
    matrix_checks()
    phone(data)
    virtual(data)
    print('Verified',sum(map(len,data.values())),'rows, plus 100 matrix trials')
