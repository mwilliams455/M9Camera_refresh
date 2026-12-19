"""Public consistency, ambiguity and no-history checks for the starting-white study."""
from collections import defaultdict
import csv
import numpy as np

from simulate import DATA
from start_white import choose,curve,projections
from native_cal import unit


def read(name):
    with (DATA/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def close(a,b):
    assert abs(float(a)-float(b))<1e-6,(a,b)


def index(rows,fields):
    z = {tuple(r[k] for k in fields.split()):r for r in rows}
    assert len(z)==len(rows)
    return z


def summaries(rows,keys,group,label,terms,counts):
    sets = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in keys.split())
        assert r[group] not in sets[key]
        sets[key][r[group]]=r
    for regions in sets.values():
        total = regions.pop(label)
        n = sum(int(r['n']) for r in regions.values())
        close(total['n'],n)
        for name in terms.split():
            close(total[name],sum(float(r[name])*int(r['n']) for r in regions.values())/n)
        for name in counts.split():
            close(total[name],sum(int(r[name]) for r in regions.values()))


def run():
    counts = dict(control=280,stress=392,source=16,phone=341,palette=144,virtual=800,
                  linear=18,skin=72,withheld=96,pairs=18,path=192,factor=6,native=240)
    data = {k:read('start_'+k) for k in counts}
    assert all(len(data[k])==v for k,v in counts.items())
    controls = index(data['control'],'bank scene offset choice')
    for k in ('control','stress'):
        summaries(data[k],'bank offset choice','scene','all','mean',
                  'changed improved harmed over5 introduced5')
        for r in data[k]:
            assert int(r['improved'])+int(r['harmed'])<=int(r['n'])
            assert int(r['introduced5'])<=int(r['over5'])<=int(r['n'])
    stress = index(data['stress'],'bank scene offset choice')
    for r in data['stress']:
        if r['scene']=='tintedSurface':
            twin = stress[r['bank'],'differentWhite','identical',r['choice']]
            close(r['changed'],twin['changed'])
            close(r['harmed'],twin['improved'])
            assert float(r['mean'])+float(twin['mean'])>10
    summaries(data['palette'],'offset choice projection','scene','all',
              'source virtual gain projected','better worse')
    old = {r['group']:r for r in read('relative_palette') if r['method']=='original'}
    for r in data['palette']:
        close(r['source'],controls['peers',r['scene'],r['offset'],r['choice']]['mean'])
        if (r['choice'],r['projection'],r['offset'])==('reported','direct','clean'):
            close(r['gain'],old[r['scene']]['mean'])
            close(r['projected'],r['gain'])
    summaries(data['virtual'],'bank offset choice projection','group','all23',
              'source virtual gain limitedFraction skinOn skinOff coloursOn coloursOff greyOn greyOff skinBOn skinBOff',
              'virtualBetter virtualWorse gainBetter gainWorse skinOnBetter skinOnWorse')
    old = {(r['bank'],r['report']):r for r in read('relative_bias')
           if r['method']=='original' and r['group']=='all23'}
    for r in data['virtual']:
        if r['group']!='all23':
            continue
        close(r['source'],stress[r['bank'],'balanced',r['offset'],r['choice']]['mean'])
        if (r['choice'],r['projection'])==('reported','direct'):
            x = old[r['bank'],r['offset']]
            close(r['gain'],x['requested'])
            for field in ('skinOn','skinOff','coloursOn','coloursOff','greyOn','greyOff'):
                close(r[field],x[field])
    summaries(data['native'],'bank offset mode conversion reference','group','all23',
              'skinOn skinOff coloursOn coloursOff aOn aOff bOn bOff','')
    old = {(r['bank'],r['test'],r['sample']):r for r in read('chart_summary')
           if r['group']=='all23' and r['white']=='neutral'}
    virtual = index(data['virtual'],'bank group offset choice projection')
    for r in data['native']:
        if r['reference']!='kaf':
            continue
        if r['mode']=='neutral':
            if r['group']=='all23':
                for field in ('skin','colours'):
                    previous = old[r['bank'],r['conversion'],field]
                    for side in ('on','off'):
                        close(r[field+side.title()],previous[side])
        elif r['conversion']=='improved':
            key = 'reported' if r['mode']=='direct' else 'broad'
            x = virtual[r['bank'],r['group'],r['offset'],key,r['mode']]
            for field in ('skinOn','skinOff','coloursOn','coloursOff','bOn','bOff'):
                close(r[field],x[field if not field.startswith('b') else 'skinB'+field[1:]])
    obs = index(data['phone'],'area choice projection stage')
    source = index(data['source'],'area choice')
    for r in data['source']:
        x = obs[r['area'],r['choice'],'input','start']
        close(r['changed'],x['changed'])
        assert 0<=float(r['mean'])<=float(r['worst'])
    names = {('native','original'):('reported','direct','auto'),
             ('archived','asShot'):('reported','input','start'),
             ('control','patch'):('patch','input','start')}
    for r in read('relative_phone'):
        key = (r['mode'],r['method'])
        if key in names and float(r['gold'])==0:
            x = obs[(r['area'],)+names[key]]
            for f in ('aOn','bOn','aOff','bOff','hOn','hOff'):
                if r[f]:
                    close(r[f],x[f])
    for r in data['path']:
        mask = int(r['mask'])
        if mask in (0,7) and r['scene']=='original':
            x = obs[r['area'],r['choice'],'direct' if mask==0 else 'nearest',r['stage']]
            for field in ('a','b','hue'):
                if r[field]:
                    close(r[field],x[field[0]+'On'])
        assert 0<=float(r['eligible'])<=600 and 0<=float(r['limited'])<=1
    for r in data['withheld']:
        if r['mode']=='full':
            p,step = ('input','start') if r['stage']=='start' else (r['stage'],'auto')
            x = obs[r['area'],r['choice'],p,step]
            close(r['a'],x['aOn'])
            close(r['b'],x['bOn'])
            if r['area']=='lampSkin':
                close(r['hue'],x['hOn'])
            else:
                close(r['sourceError'],source[r['area'],r['choice']]['mean'])
    for r in data['linear']:
        close(float(r['fromRedPct'])+float(r['fromGreenPct']),r['bluePct'])
    for r in data['skin']:
        close(sum(float(r[k]) for k in ('red','green','blue')),r['signed'])
        close(float(r['hOff'])-float(r['hOn']),r['signed'])
        assert float(r['low'])<=float(r['signed'])<=float(r['high'])
        if r['ev']=='0' and r['stage']=='standard':
            p = r['choice']
            route = (p,'input','start') if p in ('reported','patch','broad') else ('broad',p,'auto')
            close(r['hOn'],obs[('lampSkin',)+route]['hOn'])
            close(r['hOff'],obs[('lampSkin',)+route]['hOff'])
    for r in data['factor']:
        close(sum(float(r[k]) for k in ('start','division','matrix','removal')),r['finish'])
    for r in data['pairs']:
        close(float(r['hOff'])-float(r['hOn']),r['delta'])
    with np.load(DATA/'primary.npz',allow_pickle=False) as f:
        cm,n = f['cm'],f['n'][0,0]
    for raw in (np.zeros((600,3)),np.full((600,3),1.)):
        assert all(np.array_equal(v,n) for v in choose(cm,n,raw).values())
    for p,w,t in projections(cm,n,curve(cm),True).values():
        assert np.allclose(unit(p@n),w) and np.allclose(unit(np.linalg.solve(p,w)),n)
    print('Checked',sum(counts.values()),'rows in',len(counts),'tables, including previous baselines.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    run()
