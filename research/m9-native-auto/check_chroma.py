"""Public invariant tests and reconciliation of the anonymous evidence tables."""
import numpy as np
from check_start import read,index,close
from chroma_native import spread,normal,choose,ccm,nearest,distance
from chroma_overlap import overlap

COUNTS = dict(logs=4,dng=2,indoor=30,paired=288,virtual=480,overlap=12,stress=40)


def math_checks():
    rng = np.random.default_rng(3091)
    nm = np.arange(360,741,10)
    s = np.exp(-.5*((nm[:,None]-[615.,535.,450.])/50)**2)
    x = rng.uniform(.1,.9,(48,len(nm)))
    a = rng.uniform(.3,1.7,len(nm))
    m = ccm(s,a,s,x)
    for _ in range(100):
        d = rng.uniform(.3,1.8,3)
        rgb = x@(s*a[:,None])
        # Arbitrary channel scales and per-site brightness cannot affect this statistic.
        left,w = spread(rgb)
        right,v = spread(rgb*d*rng.uniform(.1,1.2,(48,1)))
        assert distance(left,right)<1e-11 and abs(v-w)<1e-11
        assert distance(m,ccm(s*d,a,s,x))<1e-10
        assert distance(normal(d[:,None]*m),m)<1e-10
        p = s*a[:,None]
        z = s*rng.uniform(.2,1.9,(len(nm),1))
        z *= p.sum(0)/z.sum(0)
        q = overlap(nm,p,z)
        assert abs(q@p-q@z).max()<1e-10
    flat = np.full((60,3),.4)
    rgb = np.vstack([np.eye(3)*.8+.1]*20)
    opts = (np.array([.8,1.]),np.stack([np.eye(3),m]),np.stack([spread(rgb)[0],np.eye(2)]),True)
    assert choose(opts,np.eye(3),flat)[0]['both']==1.
    assert choose(opts,np.eye(3),rgb)[0]['contrast']==.8
    assert choose(opts,m,rgb)[0]['both']==1.
    assert choose((*opts[:3],False),np.eye(3),rgb)[0]['both']==1.
    assert nearest(m,opts[1])==1


def total(rows,k,**filters):
    return sum(int(r[k]) for r in rows if all(r[a]==v for a,v in filters.items()))


def data_checks():
    tab = {name:read('chroma_'+name) for name in COUNTS}
    assert {k:len(v) for k,v in tab.items()}==COUNTS
    logs = index(tab['logs'],'stream')
    assert [int(logs[(x,)]['n']) for x in ['main','short','long','secondary']]==[81,2,5,4]
    for r in tab['logs']:
        n = int(r['n'])
        assert int(r['pairs'])==n*(n-1)//2
        assert 0<=int(r['missAboveSpan'])<=int(r['alternatives'])<=n
        assert int(r['sameWhiteDifferentCCM'])==0
    raw = tab['dng']
    for k,count in dict(n=10,blocks=5885,alternatives=9,informativeMatch=4,anchoredMatch=4,
                        forwardMatch=3,shadingStable=10,quadrantStable=8,contrast=0).items():
        assert total(raw,k)==count
    prior = index(read('scale_raw'),'area route method')
    for r in tab['indoor']:
        if r['method']=='unchanged':
            base = prior[r['area'],r['mode'],'unchanged']
            for key in 'n L a b scale'.split():
                close(r[key],base[key])
            if r['hue']:
                close(r['hue'],base['hue'])
    pairs = tab['paired']
    index(pairs,'bank model truth source scene')
    for r in pairs:
        assert 0<=int(r['bothRight'])<=int(r['voted'])<=int(r['n'])==24
        assert int(r['changed'])==(int(r['bothRight']) if r['truth']=='scale' else
                                   int(r['voted'])-int(r['bothRight']))
    for scene,right in dict(diverse=553,skin=325,two=340,grey=519).items():
        assert total(pairs,'ccmRight',scene=scene,source='shared')==288
        for src in ('shared','spectral','tuned'):
            assert total(pairs,'rawRight',source=src,scene=scene)==right
    assert total(pairs,'rawRight',source='spectral',scene='skin',truth='light')==37
    prior = index(read('scale_ambiguity'),'bank model')
    for r in tab['overlap']:
        close(r['trueScale'],prior[r['bank'],r['model']]['planted'])
        for key in ('whiteError','rawError','sameCCMError'):
            close(r[key],0.)
        assert float(r['radius'])>.25 and float(r['minShapeEigen'])>.05
        close(float(r['targetMean'])/2,r['lowerBound'])
        assert 0<int(r['over2'])<=int(r['n'])==26
    cases = tab['virtual']
    v = index(cases,'bank light scene truth method')
    for key,r in v.items():
        bank,light,scene,truth,method = key
        n = int(r['n'])
        assert n==dict(primary=5,peers=7)[bank]*24*dict(
            warm=10,mixed=8,discharge=5,fluorescent=15,other=5)[light]
        close(r['grey'],0.)
        for field in ('skin','colour'):
            assert int(r[field+'Better'])+int(r[field+'Worse'])<=int(r['changed'])<=n
        if method=='contrast':
            assert int(r['changed'])<=int(v[(*key[:-1],'both')]['changed'])
        if method=='ideal':
            close(r['scaleErrorPct'],0.)
            for field in ('skin','colours'):
                close(r[field],v[bank,light,scene,'1.0000000','off'][field])
        if method=='off':
            close(r['scaleErrorPct'],25. if float(truth)==.8 else 0.)
    for method,count in dict(both=570,shared=575,contrast=16).items():
        assert total(cases,'changed',bank='peers',scene='diverse',truth='1.0000000',method=method)==count
    stress = tab['stress']
    index(stress,'scene bank level truth')
    for r in stress:
        assert 0<=int(r['agreedRight'])<=int(r['agreed'])<=int(r['wide'])<=int(r['valid'])<=int(r['n'])
        assert int(r['changed'])<=int(r['rawChanged'])
    for scene,good,bad in [('varied',374,0),('portrait',356,98),('limited',366,278),('skin',0,0)]:
        for truth,expected in [('light',bad),('scale',good)]:
            assert total(stress,'changed',scene=scene,level='1.0000000',truth=truth)==expected


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    math_checks()
    data_checks()
    print('Checked',sum(COUNTS.values()),'aggregate rows, prior baselines and 100 gain and overlap trials.')
