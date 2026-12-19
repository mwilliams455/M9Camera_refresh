"""Recount arithmetic controls and verify the published, non-identifying evidence."""
from collections import defaultdict
import numpy as np
from check_start import read,index,close,summaries


def recount(row):
    # Independent floor division, without C++ or the private firmware. Each sum tuple
    # receives unit weight even though the number of RGB pairs per tuple differs.
    g,b = np.ogrid[:511,:511]
    g,b = g.astype('i4'),b.astype('i4')
    tally = defaultdict(int)
    for r in range(511):
        u = (1-2765*r)//2-(5427*g)//2+4096*b
        v = 4096*r-3430*g-666*b
        cb,cr = u//16384,v//16384
        assert min(cb.min(),cr.min())>=-128 and max(cb.max(),cr.max())<=127
        cu,cv = u-16384*cb,v-16384*cr
        du,dv = cu>=8192,cv>=8192
        tally['nearestCbDiff'] += np.count_nonzero(du)
        tally['nearestCrDiff'] += np.count_nonzero(dv)
        tally['nearestEitherDiff'] += np.count_nonzero(du|dv)
        tally['truncCbDiff'] += np.count_nonzero((u<0)&(cu!=0))
        tally['truncCrDiff'] += np.count_nonzero((v<0)&(cv!=0))
        tally['singleShiftCbDiff'] += np.count_nonzero(cb!=(-2765*r-5427*g+8192*b)//32768)
        tally['missingOneCbDiff'] += np.count_nonzero((cu==0)&(r%2==1))
    for key,value in tally.items():
        assert value==int(row[key])
    assert int(row['sumTriples'])==511**3
    for key in ('yByteDiff','cbDiff','crDiff','eitherDiff','nearestOutside01'):
        assert int(row[key])==0


def rawcheck(tables):
    for name in ('rawcheck','virtualcheck'):
        stats, = tables[name]
        assert int(stats['pixels'])==2*int(stats['pairs'])>0
        assert all(int(v)==0 for k,v in stats.items() if k.endswith('diff'))
    raw = index(tables['raw'],'area mask white ev stage')
    packed = index(tables['chroma'],'area mask white ev')
    before = index(read('start_pairs'),'ev method')
    for group,fields in [('raw',('L','a','b','hue')),('chroma',('cb','cr'))]:
        for row in tables[group]:
            for name in fields:
                if not row[name+'On']:
                    assert name=='hue' and not row['area'].endswith('Skin')
                    continue
                step = float(row[name+'Step'])
                close(step,float(row[name+'Off'])-float(row[name+'On']))
                assert float(row[name+'Min'])<=step<=float(row[name+'Max'])
    for ev in ('-1','0','1'):
        for new,old in [('rgb','rgb'),('firmware','pair'),('nearestInteger','roundBoth')]:
            a = raw['lampSkin','control','patch',ev,new]
            b = before[ev,old]
            for name in ('aOn','bOn','hueOn','aOff','bOff','hueOff'):
                close(a[name],b[name.replace('hue','h')])
            close(a['hueStep'],b['delta'])
        for stage in ('rgb','firmware','nearestInteger','gold35','gold7'):
            total = count = 0
            for area,n in [('lampSkin',3),('otherSkin',6),('windowSkin',2)]:
                key = (area,'withheld','nearest',ev)
                v = raw[(*key,stage)]
                assert float(v['hueMin'])>0 and int(v['n'])==n
                assert float(packed[key]['cbMax'])<0
                total += n*float(v['hueStep'])
                count += n
            print(f'{ev:>2} EV {stage:>14}   {count} regions   {total/count:+.4f} deg')
    for area,n in [('grey',7),('light',1)]:
        assert int(raw[area,'withheld','nearest','0','firmware']['n'])==n


def virtualcheck(tables):
    terms = 'skinOn skinOff coloursOn coloursOff greyOn greyOff firstOn firstOff secondOn secondOff'
    counts = 'skinBetter skinWorse coloursBetter coloursWorse greyBetter greyWorse bothBetter bothWorse'
    baseline = index(read('start_native'),'bank group offset mode conversion reference')
    results = index(tables['virtual'],'bank group white conversion reference space')
    summaries(tables['virtual'],'bank white conversion reference space','group','all23',terms,counts)
    summaries(tables['finish'],'bank stage reference','group','all23',terms,counts)
    for name in ('virtual','light','model','finish'):
        for z in tables[name]:
            for field in ('skin','colours','grey'):
                assert int(z[field+'Better'])+int(z[field+'Worse'])<=int(z['n'])
            for suffix in ('Better','Worse'):
                assert int(z['both'+suffix])<=min(int(z[k+suffix]) for k in ('skin','colours'))
    for (bank,group,mode,conversion,ref,space),row in results.items():
        if space!='ab' or mode not in ('direct','nearest','neutral'):
            continue
        base = baseline[bank,group,'clean',mode,conversion,'kaf' if ref=='neutral' else ref]
        for name in ('skinOn','skinOff','coloursOn','coloursOff','firstOn','firstOff','secondOn','secondOff','n'):
            close(row[name],base[name.replace('first','a').replace('second','b')])
    for x in tables['finish']:
        if x['stage']=='firmware':
            target = results[x['bank'],x['group'],'nearest','improved',x['reference'],'ab']
            for k in (terms+' '+counts+' n').split():
                close(x[k],target[k])
    for bank,n in [('primary',5),('peers',7)]:
        for ref in ('kaf','qeWhite'):
            z = results[bank,'all23','nearest','improved',ref,'ab']
            assert int(z['n'])==n*23
            for key,size in [('light',23),('model',n)]:
                group = [r for r in tables[key] if r['bank']==bank and r['reference']==ref]
                assert len(group)==size
                summaries([*group,{**z,key:'total'}],'bank reference',key,'total',terms,counts)
            for space in ('ab','cbcr'):
                z = results[bank,'all23','nearest','improved',ref,space]
                assert (float(z['skinOff'])<float(z['skinOn']))==(ref=='kaf')
                assert float(z['coloursOff'])<float(z['coloursOn'])
                shared = results[bank,'all23','sharedGain','improved',ref,space]
                assert float(shared['greyOn'])==float(shared['greyOff'])==0


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    names = 'packing raw rawcheck chroma virtual virtualcheck light model finish'.split()
    tables = {k:read('round_'+k) for k in names}
    sweep, = tables['packing']
    recount(sweep)
    rawcheck(tables)
    virtualcheck(tables)
    print('Verified',sum(map(len,tables.values())),'rows in',len(tables),'tables')
