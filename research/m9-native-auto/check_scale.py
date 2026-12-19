"""Public checks of mixture bounds, scale identifiability and the saved comparisons."""
import numpy as np
from scale_native import split,project,bounds,smallest,scale_vector
from check_start import index,close,read,summaries

COUNTS = dict(ambiguity=12,bayer=40,challenge=168,files=1,logs=6,raw=90,rawcheck=1,
              virtual=144,withheld=12)


def maths():
    points = np.array([[1,1,2],[2,1,1],[3,1,3]],float)
    lo,hi = bounds(points,[1,1,1])
    close(lo,1/3)
    close(hi,2/3)
    assert bounds(points,[3,1,1]) is None
    assert smallest(None)==1 and smallest((.8,1.1))==1
    close(smallest((.6,.8),0.),.8)
    close(smallest((1.3,1.6),0.),1.3)
    rng = np.random.default_rng(1185)
    axis = np.linspace(-1.,1.,21)
    level = -.5+.1*axis
    ref = np.column_stack([np.exp(level+axis/2),np.ones(len(axis)),np.exp(level-axis/2)])
    m = np.arange(200.,221.)
    for _ in range(200):
        g = np.exp(rng.uniform(-.4,.4))
        v = ref[rng.integers(len(ref))]
        k,ratio,_ = project(axis,level,m,v*scale_vector(g))
        close(ratio,g)
        close(project(axis,level,m,v)[0],k)
        # At fixed R/B both residuals are necessarily equal.
        r,b = rng.uniform(.1,2.,2)
        x,y = split([r,1.,b])
        close(np.log(r)-(.25+x/2),np.log(b)-(.25-x/2))
        # A true mixture's multiplier cannot lie outside its exact interval.
        responses = rng.uniform(.1,1.2,(8,3))
        w = (rng.random(8)@responses)*scale_vector(g)
        lo,hi = bounds(responses,w)
        assert lo-1e-10<=g<=hi+1e-10
        raw = rng.uniform(1,5,(4,3))
        assert np.allclose(raw/v,(raw/scale_vector(g))/(v/scale_vector(g)))


def actual(d):
    files = d['files'][0]
    assert [int(files[k]) for k in ('originals','tenBit','expanded','logMatches','rejectedLogs')]==[20,16,4,16,1]
    logs = index(d['logs'],'stream subset')
    assert sum(int(logs[str(i),'all']['n']) for i in (1,2,3))==89
    assert sum(int(logs[str(i),'gains']['n']) for i in (1,2,3))==57
    assert max(float(r['maxGainErrorPct']) for r in d['logs'] if r['subset']=='gains')<.18
    assert all(int(logs[i,'all']['low'])==n for i,n in [('1',82),('2',0),('3',0)])
    gates = index(read('warm_gates'),'area white')
    for (area,t),r in index(d['bayer'],'area test').items():
        assert float(r['low'])<=float(r['mean'])<=float(r['high'])
        if t=='replay':
            close(r['mean'],gates[area,'patch']['meanScale'])
        if t=='whiteClip':
            close(r['high'],0.)
        if t=='greenDiffPct':
            assert float(r['high'])<1.
    old = index(read('warm_raw'),'area ev method')
    raw = index(d['raw'],'area route method')
    for (area,mode,t),r in raw.items():
        if mode=='locked':
            close(r['gainShiftPct'],0.)
        if mode in ('locked','nearest') and t=='unchanged':
            for k in ('n','L','a','b','hue'):
                if r[k]:
                    close(r[k],old[area,'0','limited'][k])
        if r['hue']:
            close(float(r['hue'])-float(raw[area,mode,'unchanged']['hue']),r['hueStep'])
    for (area,t),r in index(d['withheld'],'area method').items():
        for mode in ('locked','nearest','direct'):
            close(r['scale'],raw[area,mode,t]['scale'])
        if t=='unchanged':
            close(r['patchAfter'],gates[area,'patch']['meanScale'])
    count = d['rawcheck'][0]
    assert int(count['pixels'])==2*int(count['pairs']) and int(count['standardRGBdiff'])==0
    assert int(count['reconstructedRGBdiff'])==0


def spectra(d):
    for name in ('virtual','challenge'):
        rows = d[name]
        summaries(rows,'bank injected method','group','all','scaleErrorPct skin colours grey',
                  'changed unsupported skinBetter coloursBetter skinWorse coloursWorse')
        lookup = index(rows,'bank injected group method')
        for (b,g,group,t),r in lookup.items():
            close(r['grey'],0.)
            if t=='oracle' or (t=='unchanged' and float(g)==1.):
                close(r['scaleErrorPct'],0.)
                for k in ('skin','colours'):
                    close(r[k],lookup[b,'1.0000000',group,'unchanged'][k])
            if t=='reference':
                assert float(r['scaleErrorPct'])<.2
            for k in ('skin','colours'):
                assert int(r[k+'Better'])+int(r[k+'Worse'])<=int(r['n'])
    for r in d['ambiguity']:
        assert .79<float(r['planted'])<.84
        close(r['flSkinKnown'],r['flSkinOld'])
        close(r['flColourKnown'],r['flColourOld'])
        assert abs(float(r['planck'])-float(r['planted']))<.005


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    data = {k:read('scale_'+k) for k in COUNTS}
    assert {k:len(v) for k,v in data.items()}==COUNTS
    maths()
    actual(data)
    spectra(data)
    print(sum(COUNTS.values()),'rows checked, plus 200 mixture and scale tests')
