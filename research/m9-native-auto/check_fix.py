"""Check the new routing comparison and the prior no-history control with NumPy."""
from check_start import read,index,close


def check():
    rows=read('fix_raw')
    assert len(rows)==748
    tab=index(rows,'mode area ev look white colour')
    prior=index(read('day_raw'),'area method mode')
    for (mode,area,ev,look,white,colour),r in tab.items():
        n=int(r['n'])
        assert 0<=int(r['lowerChroma'])<=int(r['changed'])<=n
        assert 0<=int(r['lessYellow'])<=int(r['changed'])
        assert abs(float(r['b']))<=float(r['absB'])+1e-6
        assert float(r['absB'])<=float(r['chroma'])+1e-6
        assert float(r['chroma'])<=float(r['maxChroma'])+1e-6
        assert float(r['delta'])<=float(r['maxDelta'])+1e-6
        if r['hue']:
            assert float(r['minHueShift'])<=float(r['hueShift'])<=float(r['maxHueShift'])
        if white=='current' and colour=='current':
            assert r['changed']=='0'
        if area=='windowSkin' and (colour=='scoped' or colour=='selective'):
            assert r['changed']=='0'
        if mode=='full' and area=='otherSkin' and colour=='selective':
            assert r['changed']=='0'
        if (mode,ev,look,white,colour)==('masked','0','standard','forced','native'):
            other=prior[area,'off','auto']
            for k in ('n','b','absB','hue'):
                if r[k]:
                    close(r[k],other[k])
        if area in ('grey','lampSkin','light') and colour=='scoped':
            a=tab[mode,area,ev,look,'forced','native']
            for k in ('L','a','b','chroma','delta'):
                close(r[k],a[k])
    for mode in ('full','masked'):
        grey=lambda w,c:tab[mode,'grey','0','app',w,c]
        assert grey('noWarmth','current')['lowerChroma']=='7'
        assert grey('fullLamp','current')['lowerChroma']=='7'
        assert grey('current','native')['lowerChroma']=='0'
        assert grey('supported','selective')['lowerChroma']=='6'
        assert grey('supported','selective')['changed']=='6'
        assert tab[mode,'light','0','app','supported','selective']['lowerChroma']=='0'
    java=index(read('fix_java'),'group')
    for group,n,skips in [('full',20,0),('masked',16,0),('primary',215,2),('peers',301,0)]:
        r=java[group,]
        assert int(r['n'])==n and int(r['skipped'])==skips
        for k in set(r)-{'group','n','skipped'}:
            close(r[k],0)
    decisions=read('fix_choices')
    assert len(decisions)==4 and sum(int(r['n']) for r in decisions)==20
    assert sum(int(r['eligible']) for r in decisions)==7
    p,=read('fix_packing')
    assert p['frames']=='16' and int(p['pixels'])==2*int(p['pairs'])
    assert p['standardRGBdiff']==p['reconstructedRGBdiff']=='0'


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    check()
    print('Verified 757 rows, independent replay, unchanged controls and Java comparisons.')
