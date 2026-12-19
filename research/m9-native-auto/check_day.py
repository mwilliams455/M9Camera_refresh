"""NumPy-only consistency checks for the daylight and LED study."""
import numpy as np
from check_start import read,index,close,summaries
from day_native import stats,neutral

COUNTS = dict(align=28,ambiguity=12,centre=144,**{'class':144},error=168,fits=9,
              packing=1,phone=4,prior=3,raw=120,reference=48,virtual=96)


def invariants():
    rng = np.random.default_rng(57863)
    for _ in range(200):
        x = rng.uniform(.03,.53,(3,144,3))
        d = neutral(rng.uniform(-.36,.36,(3,2)))
        mid,w,u,v = stats(x)
        head,z,a,b = stats(x*d[:,None]*rng.uniform(.10,1.,(3,144,1)))
        assert np.max(abs(neutral(mid)*d-neutral(head)))<1e-12
        assert np.max(abs(z-w))<1e-12 and np.array_equal(a,u)
        assert np.max(abs(b-v))<1e-12
        # The minimax decision for 1 and d equalises absolute relative losses.
        choice = 2*d/(1+d)
        bound = abs(d-1)/(d+1)
        assert np.max(abs(abs(choice-1)-bound))<1e-12
        assert np.max(abs(abs(choice/d-1)-bound))<1e-12
    try:
        stats(np.ones((1,59,3)))
    except ValueError:
        pass
    else:
        raise AssertionError('Too few eligible blocks')
    x = np.ones((1,88,3))*[.071,.14,.053]
    w,s,p,q = stats(x)
    assert p[0]==1 and q[0]<1e-12
    assert np.max(abs(neutral(w)-x[:,0]/.14))<1e-12


def check():
    data = {key:read('day_'+key) for key in COUNTS}
    assert {k:len(rows) for k,rows in data.items()}==COUNTS
    classes = index(data['class'],'bank truth scene light')
    for (bank,truth,scene,light),r in classes.items():
        n = int(r['n'])
        assert 0<=int(r['accepted'])<=min(int(r['supported']),int(r['joint']))<=n
        for k in ('nearest','white','shape','joint','supported'):
            assert 0<=int(r[k])<=n
        if light=='matchedLED':
            sky = classes[bank,truth,scene,'matchedSky']
            assert sky['n']==r['n']
            if scene=='grey':
                for k in ('nearest','white','shape','joint','accepted'):
                    assert sky[k]==r[k]
    for r in data['error']:
        key = tuple(r[k] for k in ('bank','truth','scene','light'))
        assert r['n']==classes[key]['n'] and r['accepted']==classes[key]['accepted']
        assert int(r['acceptedGood'])<=min(int(r['within3']),int(r['accepted']))<=int(r['n'])
        assert max(float(r['redPct']),float(r['bluePct']))<=float(r['meanPct'])+1e-6
    def total(tag,field,**params):
        return sum(int(r[field]) for r in data[tag] if all(r[k] in v.split() for k,v in params.items()))
    subset = dict(truth='tilted',scene='varied portrait')
    assert total('class','n',light='matchedLED',**subset)==2472
    assert total('class','joint',light='matchedLED',**subset)==1818
    assert total('class','joint',light='matchedSky',**subset)==1897
    assert total('error','within3',light='skyBand',method='joint',**subset)==1283
    for light,method,expected in [('sky','dayK0',4390),('sky','matrixXYZ',4400),
                                  ('led','dayK0',0),('sky','dayK-500',0),('sky','dayK500',103)]:
        assert total('reference','within3',light=light,reference=method)==expected
    for r in data['ambiguity']:
        assert float(r['maxRawPico'])<.1 and float(r['minColourSpan'])>1
        assert int(r['both'])<=int(r['incompatible'])<=int(r['pairs'])==18
        assert float(r['gapK'])<50 and int(r['materials'])==26
    assert total('ambiguity','incompatible')==190
    for r in data['centre']:
        assert int(r['success'])+int(r['bad'])==int(r['selected'])<=int(r['n'])
        assert int(r['success'])<=int(r['within3'])<=int(r['n'])-int(r['bad'])
        if r['truth']!='clean':
            assert r['success']==r['within3']
    for k,v in [('first',72),('second',59),('glass',44),('warm',0)]:
        assert total('centre','success',truth='tilted',pool=k,method='median')==v
    assert total('centre','bad',truth='tilted',pool='warm',method='guard')==71
    assert total('align','within3',truth='tilted',source='balanced')==7
    assert total('align','within3',truth='clean',source='guard')==52
    assert total('phone','usable')==58 and total('phone','strict')==0
    assert total('fits','safe')==total('prior','guard')==0
    pack = data['packing'][0]
    assert pack['frames']=='16' and int(pack['pixels'])==2*int(pack['pairs'])
    assert pack['standardRGBdiff']==pack['reconstructedRGBdiff']=='0'
    prior = index(read('twin_raw'),'source area mode method')
    raw = index(data['raw'],'area method mode')
    for (area,name,mode),r in raw.items():
        assert abs(float(r['b']))<=float(r['absB'])+1e-6
        if name=='off' and mode=='auto':
            old = prior['broad',area,'nearest','off']
            for k in ('n','b','absB','limited','hue'):
                if r[k]:
                    close(r[k],old[k])
        if mode=='locked':
            for k in ('red','blue','n'):
                close(r[k],raw[area,name,'auto'][k])
    assert raw['grey','supported','auto']['limited']==raw['grey','median','auto']['limited']=='7'
    assert raw['grey','off','auto']['limited']=='2'
    met = 'scaleErrPct skin colours grey skinB greyB startGapPct gainGapPct limitFraction classDiffPct'
    summaries(data['virtual'],'bank truth method','group','all',met,'skinBetter skinWorse')
    old = index(read('flash_virtual'),'bank truth method group')
    align = index(data['align'],'bank truth source')
    for r in data['virtual']:
        key = tuple(r[k] for k in ('bank','truth','method'))
        close(r['scaleErrPct'],align[key]['meanPct'])
        if r['method'] in ('off','ideal'):
            ctrl = old[key+(r['group'],)]
            assert int(r['n'])==int(ctrl['n'])*6
            for k in met.split():
                close(r[k],ctrl[k])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    invariants()
    check()
    print('Verified',sum(COUNTS.values()),'aggregate rows, prior controls and 200 invariance trials.')
