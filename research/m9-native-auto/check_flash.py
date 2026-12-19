"""Public consistency and linear subtraction checks. NumPy only."""
import numpy as np
from check_start import index,read,close,summaries
from flash_native import combine,isolate,relative,recover
from native_cal import unit

COUNTS = dict(ambient=96,archive=8,consensus=3,faults=52,inventory=3,packing=1,
              raw=130,relative=60,spectra=240,transfer=90,unknown=32,virtual=144)


def invariants():
    rng = np.random.default_rng(80371)
    for _ in range(200):
        d = rng.uniform(.62,1.22,3)
        d[1] = 1.
        amb = rng.uniform(.6,1.1,3)
        emit = rng.uniform(.6,1.1,3)
        ratio = rng.uniform(.8,1.2)
        off = rng.uniform(.04,.09,(64,1))*amb*d
        on = ratio*off+rng.uniform(.16,.35,(64,1))*emit*d
        v = isolate(off,on,ratio)
        assert v['good'] and v['radius']<1e-12
        assert np.max(abs(combine([v,v],unit(emit))-d))<1e-12
        assert combine([v,v],None) is None and combine([v],unit(emit)) is None
        assert isolate(off,off) is None and isolate(off,on+1) is None
        # A different illuminant and compensating channel factors preserve both frames.
        shift = rng.uniform(.78,1.22,3)
        shift[1] = 1.
        assert np.allclose((emit*shift)*(d/shift),emit*d,atol=1e-12)
        assert np.allclose((amb*shift)*(d/shift),amb*d,atol=1e-12)
        assert np.max(abs(recover(v['white'],emit*shift)-d/shift))<1e-12
        p = rng.uniform(.45,1.,(3,3))
        raw = p*np.stack([np.ones(3),d,shift])
        assert np.max(abs(relative(raw,p,0)[1]-d))<1e-12
        assert np.max(abs(relative(raw*shift,p,0)-relative(raw,p,0)))<1e-12


def check():
    data = {key:read('flash_'+key) for key in COUNTS}
    assert {key:len(rows) for key,rows in data.items()}==COUNTS
    dng = [r for r in data['inventory'] if r['fired']]
    assert sum(int(r['unknown']) for r in dng)==99 and all(r['fired']=='0' for r in dng)
    assert data['inventory'][-1]['offMode']=='37'
    assert sum(int(r['n']) for r in data['archive'] if r['method']=='nearest')==8
    for k in ('spectra','ambient','faults','consensus','relative'):
        for r in data[k]:
            assert int(r['accepted'])==int(r['within3'])+int(r['bad'])<=int(r['n'])
            if r['maxPct']:
                assert max(float(r['redAbsPct']),float(r['blueAbsPct']))<=float(r['meanPct'])+1e-6
                assert float(r['meanPct'])<=float(r['maxPct'])+1e-6
    summaries(data['spectra'],'bank truth method','light','all',
              'redAbsPct blueAbsPct meanPct','accepted within3 bad')
    summaries(data['relative'],'target method','lights','all',
              'redAbsPct blueAbsPct meanPct','accepted within3 bad')
    for r in data['unknown']:
        assert int(r['acceptedBad'])<=int(r['accepted'])<=int(r['n'])
        assert int(r['acceptedBad'])+int(r['within3'])<=int(r['n'])
    spectra = index(data['spectra'],'bank light truth method')
    for bank in ('primary','peers'):
        a = spectra[bank,'all','tilted','exactSensor']
        assert a['n']==a['within3'] and float(a['maxPct'])<.21
    for r in data['ambient']:
        if r['setup'] in ('knownD55','knownA','knownBB3200','transferA','transferBB3200'):
            assert r['n']==r['within3']
    pack = data['packing'][0]
    assert pack['frames']=='16' and int(pack['pixels'])==2*int(pack['pairs'])
    assert pack['standardRGBdiff']==pack['reconstructedRGBdiff']=='0'
    base = index(read('twin_raw'),'source area mode method')
    for r in data['raw']:
        assert abs(float(r['b']))<=float(r['absB'])+1e-6
        if r['method']=='off':
            prior = base['broad',r['area'],'nearest','off']
            for k in ('n','b','absB','limited','hue'):
                if r[k]:
                    close(r[k],prior[k])
    mets = 'scaleErrPct skin colours grey skinB greyB startGapPct gainGapPct limitFraction classDiffPct'
    summaries(data['virtual'],'bank truth method','group','all',mets,'skinBetter skinWorse')
    old = index(read('twin_virtual'),'bank truth mode method group')
    for r in data['virtual']:
        if r['method'] in ('off','ideal'):
            z = old[r['bank'],r['truth'],'nearest',r['method'],r['group']]
            for k in mets.split():
                close(r[k],z[k])
        if r['method']=='flashSpectrum':
            close(r['scaleErrPct'],spectra[r['bank'],'LED-B4',r['truth'],'spectrum']['meanPct'])
    transfers = index(data['transfer'],'bank case lamp method')
    for (b,c,l,m),r in transfers.items():
        if c=='reportedOnly' and m=='trueAtTest':
            for key in ('skin','colours','grey'):
                close(r[key],transfers[b,c,l,'off'][key])
        if c=='fixed' and m=='knownD55':
            close(r['scaleErrPct'],index(data['ambient'],'bank truth setup')[b,'tilted','knownD55']['meanPct'])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    invariants()
    check()
    print('Verified',sum(COUNTS.values()),'rows, prior controls and 200 subtraction and ambiguity trials.')
