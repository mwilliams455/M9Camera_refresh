"""Public invariance and evidence checks. No photographs or ROM required."""
import numpy as np
from check_start import read,index,close,summaries
from stable_native import fit,predict,daylight,allowed
from scale_native import scale_vector

COUNTS = dict(logs=7,transfer=40,raw=300,packing=1,support=36,axis=6,axis_test=42,
              stress=120,virtual=432)


def trials():
    rng = np.random.default_rng(17619)
    k = np.array([2500.,2750.,3200.,3600.,4700.,5600.,6200.,7100.,8800.])
    dates = np.arange(len(k))
    assert allowed(k,dates) and not allowed(k,dates*0)
    for _ in range(200):
        offset = rng.uniform(-.10,.05)
        scale = rng.uniform(.65,1.3)
        signal = np.log(scale)+daylight(k)*offset
        measured = fit(k,signal,dates,offset)
        assert abs(predict(measured['fixed'],k)-scale).max()<1e-12
        assert abs(predict(measured['slope'],k)-scale).max()<1e-12
        # Duplicating an entire occasion must not reweight the fixed fit.
        signal += rng.normal(0,.04,len(k))
        duplicate = np.r_[dates,np.repeat(dates[0],70)]
        a = fit(k,signal,dates,offset)
        b = fit(k[duplicate],signal[duplicate],duplicate,offset)
        assert np.allclose(list(a.values()),list(b.values()),rtol=0,atol=1e-10)
        raw = rng.uniform(.001,1.,(100,3))
        neutral = rng.uniform(.3,1.,3)
        d = scale_vector(scale)
        assert np.max(abs(raw/neutral-(raw/d)/(neutral/d)))<1e-12


def check():
    data = {name:read('stable_'+name) for name in COUNTS}
    assert {k:len(v) for k,v in data.items()}==COUNTS
    groups = index(data['logs'],'stream')
    assert sum(int(r['n']) for r in data['logs'])==176
    for (i,),r in groups.items():
        assert sum(int(r[x+'Count']) for x in ('warm','middle','cool'))==int(r['n'])
        assert int(r['covered'])==(i in ('1','2'))
        if r['covered']=='1':
            close(r['fixedWarm'],r['fixedCool'])
            assert float(r['low'])<=float(r['fixedWarm'])<=float(r['high'])
        else:
            assert not r['fixedWarm']
    fits = index(data['transfer'],'stream holdout method')
    for (i,fold,method),r in fits.items():
        assert int(r['qualified'])<=int(r['folds'])
        if fold=='date':
            assert r['folds']==groups[i,]['dates'] and r['n']==groups[i,]['n']
        if fold in ('warm','cool','middle'):
            assert r['n']==groups[i,][fold+'Count']
        if method in ('fixed','smooth') and fold!='date':
            close(r['minScale'],r['maxScale'])
        assert abs(float(r['biasPct']))<=float(r['meanAbsPct'])+1e-6
    for r in data['support']:
        assert 0<=float(r['atUnity'])<=float(r['best'])<=1
        assert 0<=float(r['atFixed'])<=float(r['best'])
        if int(r['pieces']):
            assert 0<float(r['minScale'])<=float(r['maxScale'])
        else:
            assert float(r['best'])<float(r['coverage'])
    for r in data['axis']:
        close(np.log(float(r['red'])/float(r['blue'])),r['delta'])
        assert float(r['fittedLoss'])<=float(r['fixedLoss'])
        if r['stream']=='1':
            assert r['boundary']=='1'
    for r in data['axis_test']:
        assert float(r['errorPct'])<=float(r['maxErrorPct'])
    audit = data['packing'][0]
    assert int(audit['frames'])==16 and int(audit['pixels'])==2*int(audit['pairs'])
    assert int(audit['standardRGBdiff'])==int(audit['reconstructedRGBdiff'])==0
    prior = index(read('scale_raw'),'area route method')
    raw = index(data['raw'],'source area mode method')
    for (source,area,mode,method),r in raw.items():
        if source=='broad' and mode in ('locked','nearest','direct') and method in ('off','frame'):
            old = prior[area,mode,dict(off='unchanged',frame='planck')[method]]
            for field in ('L','a','b','scale','n'):
                close(old[field],r[field])
        if method=='fixed':
            close(r['scale'],groups['1',]['fixedWarm'])
        assert float(r['absB'])>=abs(float(r['b']))-1e-6
        assert float(r['minB'])<=float(r['b'])<=float(r['maxB'])
        assert float(r['minStep'])<=float(r['fromOff'])<=float(r['maxStep'])
        if mode in ('direct','nearest') and int(r['limited'])==0:
            pre = raw[source,area,mode+'Pre',method]
            for key in ('L','a','b'):
                close(r[key],pre[key])
    stress = index(data['stress'],'bank training truth method')
    for (bank,source,truth,method),r in stress.items():
        if method=='gate' and r['accepted']=='0' and truth=='clean':
            close(r['errorPct'],0.)
        assert int(r['accepted'])<=int(r['covered'])<=int(r['n'])
    v = data['virtual']
    summaries(v,'bank truth mode method','group','all',
              'scaleErrPct skin colours grey skinB greyB startGapPct gainGapPct limitFraction '
              'classDiffPct lockedSkin lockedColours','outside skinBetter skinWorse')
    sims = index(v,'bank truth mode method group')
    for (bank,truth,mode,method,group),r in sims.items():
        if group=='all':
            assert int(r['n'])==43*dict(primary=5,peers=7)[bank]
            if method in ('fixed','known'):
                k = 'fixed' if method=='fixed' else 'anchors'
                close(r['scaleErrPct'],stress[bank,'mixed',truth,k]['errorPct'])
        assert int(r['skinBetter'])+int(r['skinWorse'])<=int(r['n'])
        for field in ('lockedSkin','lockedColours'):
            close(r[field],sims[bank,truth,'nearest',method,group][field])
        if method=='ideal' or (method in ('fixed','slope') and truth=='common'):
            for field in ('skin','colours','grey','lockedSkin','classDiffPct'):
                close(r[field],sims[bank,'clean',mode,method,group][field])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    trials()
    check()
    print('Verified',sum(COUNTS.values()),'rows, earlier baselines and 200 scale and date-weight checks.')
