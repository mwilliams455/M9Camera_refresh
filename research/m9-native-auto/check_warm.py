"""No private inputs. Cross-check the tungsten evidence, earlier baselines and maths."""
import numpy as np
from check_start import read,index,close
from warm_native import point,nearest,confidence,planck,relative_blue,rebuild
from native_cal import unit

TOTALS = dict(summary=384,models=288,causes=154,stress=44,controls=156,lamps=264,
              other=372,raw=154,rawcheck=1,gates=22)
METRICS = 'skin colours grey a b redPct greenPct bluePct bgPct absBgPct clipColours'.split()


def maths():
    assert confidence(2700,.01)==1 and confidence(2700,.03)==0
    assert confidence(2000,0)==confidence(3250,0)==0
    close(confidence(2700,.02),.5)
    for z in ([1,0,1],[1,-1,1],[1,np.inf,1],[0,1]):
        try:
            point(z)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted invalid neutral')
    nm = np.arange(360.,741.,10.)
    curves = np.exp(-.5*((nm[:,None]-[610,545,450])/33)**2)
    m = np.arange(100.,551.)
    grid = planck(nm,1e6/m)
    path = np.log(unit(grid@curves)[:,[0,2]])
    for i,n in enumerate(grid@curves):
        k,d = nearest(path,m,point(7*n))
        close(k,1e6/m[i])
        close(d,0.)
    # Recreate a pair of same-white lights on this public analytic sensor.
    warm = planck(nm,2700.)
    bands = np.exp(-.5*((nm[None]-np.array([440.,545.,630.])[:,None])/10.)**2)
    weights = np.linalg.solve((bands@curves).T,warm@curves)
    assert weights.min()>0
    other = weights@bands
    assert np.allclose(other@curves,warm@curves,atol=1e-14,rtol=1e-12)
    assert np.linalg.norm(((other-warm)*(nm>585))@curves)>1e-6
    rng = np.random.default_rng(725)
    for _ in range(100):
        a,b,c = rng.normal(size=(3,3,3))
        for x in (a,b,c):
            x[:,1] += 1-x.sum(1)
        old,new = relative_blue(a,b),relative_blue(a,c)
        d = new[2]-old[2]
        p = rng.uniform(0,1,(19,3))
        close(np.max(abs(p@d-(p[:,0]-p[:,1])*d[0]-(p[:,2]-p[:,1])*d[2])),0)
        assert np.array_equal(old[:2],new[:2])
        test = rebuild(a,b,c)
        assert np.allclose(test.sum(axis=1),1)
        assert np.allclose(test[2]-test[1],c[2]-c[1])


def compare(r,s):
    close(r['n'],s['n'])
    for k in METRICS:
        close(r[k],s[k])


def mean(rows,key):
    return np.mean([float(r[key]) for r in rows])


def aggregate(rows,full):
    n = sum(int(r['n']) for r in rows)
    close(n,full['n'])
    for k in METRICS:
        close(sum(int(r['n'])*float(r[k]) for r in rows)/n,full[k])
    for k in full:
        if 'Win' in k or ('Loss' in k and not k.startswith('max')):
            close(sum(int(r[k]) for r in rows),full[k])


def models(data):
    old = index(read('blue_virtual'),'bank set white group ev model method')
    total = index(data['summary'],'bank group ev method')
    ctrl = index(data['controls'],'bank group method')
    for name in ('summary','controls','models','causes','stress'):
        rows = index(data[name],'bank group model ev method')
        for (b,g,i,e,t),r in rows.items():
            assert int(r['n'])>0 and float(r['grey'])==0.
            for metric in ('skin','colours'):
                for comparator in ('Prev','Off'):
                    assert int(r[metric+'Win'+comparator])+int(r[metric+'Loss'+comparator])<=int(r['n'])
            if i=='0' and (b,g,e,t) in total:
                compare(r,total[b,g,e,t])
            if t in ('previous','auto','onlyRG','onlyBG','ratio','knownBoth'):
                for k in ('redPct','greenPct'):
                    close(r[k],rows[b,g,i,e,'off'][k])
    for (b,g,e,t),r in total.items():
        if g in ('warm','intermediate'):
            aggregate([total[b,g+s,e,t] for s in ('below','above')],r)
        if g=='original':
            aggregate([total[b,s,e,t] for s in ('day','led','fluorescent')],r)
        if g in ('warm','intermediate','original') and e=='0':
            aggregate([a for a in data['models'] if (a['bank'],a['group'],a['method'])==(b,g,t)],r)
        if e=='0' and g in ('original','warm','mixed') and t in ('H','off','previous','nativeOld'):
            s,label = ('original','all') if g=='original' else ('extra',g)
            compare(r,old[b,s,'neutral',label,e,'0',dict(previous='relative',nativeOld='native').get(t,t)])
        if b=='peers' and t=='strict':
            compare(r,total[b,g,e,'native'])
    samples = index(data['lamps'],'bank model lamp')
    for (b,i,label),r in samples.items():
        w = float(r['blend'])
        assert 0<=float(r['baseShare'])<=w/3+2e-7
        if label=='bands':
            for k in ('k','gap','blend','weightLED','weightA','baseShare'):
                close(r[k],samples[b,i,'BB2700'][k])
        if label=='BB2700' and b=='peers':
            assert .60<float(r['weightLED'])<.69
            assert abs(float(r['k'])-2700)<1
        if w==0:
            close(r['previousSkin'],r['autoSkin'])
            close(r['strictSkin'],r['limitedSkin'])
    causes = index(data['causes'],'bank group method')
    for b in ('primary','peers'):
        for g in ('warm','intermediate','twin'):
            subset = [r for r in samples.values() if (r['bank'],r['group'])==(b,g)]
            for suffix in ([''] if g=='twin' else ['','below']):
                z = [r for r in subset if not suffix or int(r['lamp'][2:])<2856]
                for t in ('auto','previous','off','noB1','knownLamp','knownSensor','knownBoth','strict','limited'):
                    r = (ctrl if t in ('strict','limited') else causes)[b,g+suffix,t]
                    close(r['n'],len(z))
                    close(r['skin'],mean(z,t+'Skin'))
                    close(r['b'],mean(z,t+'B'))
                close(mean(z,'rg')+mean(z,'bg'),float(ctrl[b,g+suffix,'auto']['bluePct'])-
                      float(ctrl[b,g+suffix,'previous']['bluePct']))
        other = [r for r in data['other'] if r['bank']==b and r['group']!='mixed']
        for col,t in [('old','previous'),('new','auto'),('ratio','ratio')]:
            close(mean(other,col),ctrl[b,'original',t]['skin'])
    assert all(float(r['blend'])==0 for r in data['other'] if r['group'] in ('mixed','day'))
    assert sum(float(r['blend'])>0 for r in data['other'])==11
    assert sum(float(r['ratioBlend'])>0 for r in data['other'])==96
    assert int(ctrl['peers','warmbelow','limited']['bothWinPrev'])==21
    assert int(ctrl['peers','twin','limited']['skinLossPrev'])==7


def phone(data):
    old = index(read('blue_raw'),'area white ev stage method')
    raw = index(data['raw'],'area ev method')
    for (area,ev,t),r in raw.items():
        if t in ('H','off','previous','nativeOld','priorSource'):
            name = dict(previous='lookupReported',nativeOld='nativeReported',priorSource='lookupSource').get(t,t)
            other = old[area,'nearest',ev,'standard',name]
        elif t in ('auto','native','strict','limited'):
            other = raw[area,ev,dict(auto='previous',native='nativeOld').get(t,'strictOld')]
        else:
            continue
        for k in ('n','L','a','b','hue'):
            if r[k]:
                close(r[k],other[k])
    info = data['rawcheck'][0]
    assert int(info['frames'])==16 and int(info['calibrations'])==1
    assert int(info['pixels'])==2*int(info['pairs'])
    assert int(info['standardRGBdiff'])==int(info['reconstructedRGBdiff'])==0
    assert all(int(r['activated'])==0 and float(r['minGap'])>.03 for r in data['gates'])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    data = {k:read('warm_'+k) for k in TOTALS}
    assert {k:len(v) for k,v in data.items()}==TOTALS
    maths()
    models(data)
    phone(data)
    print(sum(TOTALS.values()),'rows checked, with locus, blue row, same-white and prior evidence tests')
