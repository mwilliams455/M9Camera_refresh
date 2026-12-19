"""Aggregate checks for H removal, using only the public research tables and NumPy."""
import numpy as np
from check_start import read,close,index,summaries


def check():
    main,raw,source,cal = (read('h_'+n) for n in ('pairs','raw','light','cal'))
    assert list(map(len,(main,raw,source,cal)))==[96,128,48,12]
    index(main,'bank model light target wb')
    terms = 'skinOn skinOff colourOn colourOff greyOn greyOff skinBOn skinBOff'
    counts = 'skinBetter skinWorse colourBetter colourWorse bothBetter bothWorse'
    for col,other in [('model','light'),('light','model')]:
        summaries([r for r in main if r[other]=='all'],'bank target wb',col,'all',terms,counts)
    size = dict(peers=7,primary=5)
    lights = dict(all=238,day=44,LED=137,FL=39,warm=10,mixed=8)
    for r in main:
        n = int(r['n'])
        assert n==lights[r['light']]*(size[r['bank']] if r['model']=='all' else 1)
        if r['wb']=='lock':
            close(r['greyOn'],0)
            close(r['greyOff'],0)
        for term in ('skin','colour'):
            assert int(r[term+'Better'])+int(r[term+'Worse'])<=n
            for what in ('Better','Worse'):
                assert 0<=int(r['both'+what])<=int(r[term+what])<=n
    for bank in size:
        rows = [r for r in main if r['model']!='all' and r['wb']=='auto'
                and r['target']=='KAF' and r['bank']==bank]
        assert len(rows)==size[bank]
        assert all(float(r['colourOff'])<float(r['colourOn']) for r in rows)
        assert sum(float(r['skinOff'])>float(r['skinOn']) for r in rows)==(6 if bank=='peers' else 5)

    past = index(read('fix_raw'),'mode area ev look white colour')
    index(raw,'cal area ev look sat con')
    for r in raw:
        area = r['area']
        assert int(r['n'])==dict(lampSkin=3,otherSkin=6,windowSkin=2,grey=7,light=1)[area]
        if area.endswith('Skin'):
            close(r['hueDiff'],float(r['hueOff'])-float(r['hueOn']))
            assert 0<float(r['minHue'])<=float(r['hueDiff'])<=float(r['maxHue'])
            assert r['positive']==r['n']
        assert 0<=int(r['limitHits'])<=int(r['n'])
        if r['cal']=='base':
            close(r['classChangePct'],0)
            if r['sat']==r['con']=='2':
                look = 'standard' if r['look']=='plain' else 'app'
                for suffix,label in [('On','current'),('Off','removeH')]:
                    p = past['masked',area,r['ev'],look,'forced',label]
                    for k in ('L','a','b','hue','chroma'):
                        if p[k]:
                            close(r[k+suffix],p[k])

    ref = index(source,'bank target wb control area')
    for (bank,target,wb,control,area),r in ref.items():
        n = int(r['n'])
        assert n==80*size[bank]
        for k in ('led','broad'):
            close(r[k+'Change'],float(r[k+'Off'])-float(r[k+'On']))
        for k in ('ledOn','ledOff','ledBetter'):
            close(r[k],ref[bank,target,wb,'xyz',area][k])
        assert int(r['onlyLed'])<=int(r['ledBetter'])<=n
        assert int(r['onlyBroad'])<=int(r['broadBetter'])<=n
        close(int(r['ledBetter'])-int(r['onlyLed'])-int(r['ledBetterBroadTie']),r['bothBetter'])
        close(int(r['broadBetter'])-int(r['onlyBroad'])-int(r['broadBetterLedTie']),r['bothBetter'])
    index(cal,'bank method first last')
    for r in cal:
        m = dict(warm=6,day=31,warmLED=80,coolLED=16)
        n = size[r['bank']]*m[r['first']]*m[r['last']]
        assert n==int(r['n'])
        assert 0<=int(r['agreeGood'])<=int(r['bothGood'])<=n
        assert int(r['agreeGood'])+int(r['agreeBad'])==int(r['agree'])<=n
        assert int(r['bothGood'])+int(r['agreeBad'])<=n
        assert 0<=float(r['median'])<=float(r['p90'])
    print('Verified 284 aggregate rows, including the masked RAW replay against FIX.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    check()
