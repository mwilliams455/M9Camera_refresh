"""Public checks for unlabelled sensor calibration, with no RAWs or private libraries."""
import numpy as np
from check_start import read,index,close
from locus_fit import curve,solve


def check():
    rows,fits,raw,packed = [read('locus_'+part) for part in ('series','fits','raw','packing')]
    assert list(map(len,(rows,fits,raw,packed)))==[200,4,25,1]
    index(rows,'bank light scene pairs rule')
    for r in rows:
        n = int(r['n'])
        assert n==dict(primary=60,peers=84)[r['bank']]
        assert 0<=int(r['equalSize'])<=n
        assert 0<=int(r['right'])<=int(r['within3'])<=n
        assert 0<=int(r['wrong'])<=n-int(r['within3'])
        assert int(r['accept'])==int(r['right'])+int(r['wrong'])
        assert 0<=float(r['median'])<=float(r['p90'])
        if r['light']!='singleLED' or r['rule']!='trim':
            assert not int(r['droppedLED'])
        if r['pairs']=='1':
            assert r['rule']=='all' and int(r['accept'])==0
    def counts(light,scene,rule='all',n=6):
        selected = [r for r in rows if (r['light'],r['scene'],r['rule'],r['pairs'])==(light,scene,rule,str(n))]
        assert len(selected)==2
        return tuple(sum(int(r[k]) for r in selected) for k in ('within3','right','wrong','droppedLED'))
    assert counts('broad','neutral',n=1)[0]==65 and counts('broad','neutral',n=3)[0]==102
    assert counts('broad','neutral')[0]==100 and counts('repeat','neutral')[0]==65
    assert counts('singleLED','portrait')==(11,0,1,0)
    assert counts('singleLED','portrait','trim')==(94,2,3,136)
    assert counts('bothLED','portrait','trim')==(0,0,0,0)
    assert counts('repeat','portrait','trim')==(63,11,15,0)
    assert counts('warmLED','portrait','trim')[0]==1
    assert counts('broad','portrait','trim')[0]==113
    regions = index(read('locus_regions'),'area grid white')
    starts = index(read('locus_starts'),'method trim')
    assert len(regions)==16 and len(starts)==8
    for mode,counts in [('full',[0,2,6,4]),('hidden',[0,2,5,5])]:
        for name,n in zip(('reported','dense','broad','auto'),counts):
            x = regions['grey',mode,name]
            y = regions['card',mode,name]
            assert int(x['n'])==7 and int(x['within'])==n
            assert int(y['n'])==1 and int(y['within'])==0
            close(y['worst'],max(abs(float(y['r'])),abs(float(y['b']))))
            if name=='broad':
                close(x['worst'],regions['grey',mode,'reported']['worst'])
    for (name,trim),r in starts.items():
        assert int(r['passFit'])==0 and float(r['loss'])>.010
        if name=='supported':
            study = next(t for t in fits if t['method']=='supported'+('Trim' if int(trim) else 'Full'))
            for k in ('n','dates','loss','span','left','red','blue'):
                close(r[k],study[k])
    results = index(raw,'area method')
    old = index(read('day_raw'),'area method mode')
    for area in {r['area'] for r in raw}:
        a,b = results[area,'off'],old[area,'off','auto']
        for k in 'b absB n limited'.split():
            close(a[k],b[k])
        if area.endswith('Skin'):
            close(a['hue'],b['hue'])
    for r in fits:
        assert 0==int(r['passFit']) and float(r['loss'])>.010 and float(r['span'])>.06
        count = (31,13) if r['method'].startswith('supported') else (51,19)
        assert (int(r['n']),int(r['dates']))==count
        a = results['grey',r['method']]
        assert int(a['limited'])==7 and float(a['b'])>12
    assert int(packed[0]['pixels'])==2*int(packed[0]['pairs'])==2206720
    for k in ('standardRGBdiff','reconstructedRGBdiff'):
        assert int(packed[0][k])==0
    # Arbitrary affine axes with unequal slopes. Channel translation should
    # leave relative errors unchanged, even in the one-point contamination test.
    rng = np.random.default_rng(144662)
    def points(x,slope):
        return np.column_stack([x*(slope+.5),x*(slope-.5)])
    paths = [curve(points(np.linspace(lo,hi,128),slope)) for lo,hi,slope in ((-1,-.2,-.2),(.2,1,.18))]
    for _ in range(100):
        q = np.vstack([points(rng.uniform(-.95,-.3,6),-.2),points(rng.uniform(.3,.95,6),.18)])
        shift = rng.uniform(-.4,.4,2)
        for trim in (False,True):
            if trim:
                q[8]+=.12
            clean = solve(q,paths,trim)
            moved = solve(q+shift,paths,trim)
            assert np.max(abs(clean[0]-1))<.001
            assert np.allclose(moved[0]/clean[0],np.exp(shift),rtol=0,atol=1.e-9)
            assert moved[3:]==clean[3:]
            assert moved[5]==(8 if trim else -1)
    print('Verified 254 rows, disjoint replay controls and 200 channel translation trials')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    check()
