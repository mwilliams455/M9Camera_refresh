"""Check the chart-removal tables and reproduce the headline means from the smaller groups."""
from collections import defaultdict
import csv
from math import isclose, isfinite
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent / 'evidence'


def read(label):
    with (ROOT / ('chart_'+label+'.csv')).open(encoding='utf-8',newline='') as fp:
        return list(csv.DictReader(fp))


def equal(x,y):
    assert isclose(float(x),float(y),rel_tol=0,abs_tol=1e-6),(x,y)


def check():
    rows = {s:read(s) for s in ('summary','detail','joint','patches','palette','regions','card','endpoints')}
    assert [len(x) for x in rows.values()]==[477,1026,6,60,52,240,8,576]
    for name in ('summary','detail','patches','palette','card','endpoints'):
        for r in rows[name]:
            equal(float(r['off'])-float(r['on']),r['change'])
            if 'better' in r:
                assert 0 <= int(r['better'])+int(r['worse']) <= int(r['n'])
    results = {(r['bank'],r['white'],r['test'],r['sample']):r
               for r in rows['summary'] if r['group']=='all23'}
    for (bank,white,trial,area),r in results.items():
        assert int(r['n'])==dict(primary=115,peers=161)[bank]
        if area=='grey' and (white=='neutral' or trial in ('postGain','matchGrey')):
            equal(r['on'],r['off'])
        if trial in ('dropR','dropG','dropB','keepR','keepG','keepB','half','fitOnly','matchGrey'):
            equal(r['on'],results[bank,white,'improved',area]['on'])
    grouped = defaultdict(list)
    for r in rows['detail']:
        grouped[r['bank'],r['white'],r['test'],r['sample'],r['kind']].append(r)
    for (bank,w,t,s,kind),group in grouped.items():
        base = results[bank,w,t,s]
        assert len(set(r['name'] for r in group))==len(group)==(23 if kind=='lamp' else int(base['n'])//23)
        for name in ('on','off','aOn','aOff','bOn','bOff','move','change'):
            equal(mean(float(r[name]) for r in group),base[name])
        for k in ('better','worse','n'):
            assert sum(int(r[k]) for r in group)==int(base[k])
    for r in rows['joint']:
        bank,w = r['bank'],r['white']
        a,b,c,d,t = [int(r[k]) for k in ('bothBetter','skinOnly','coloursOnly','bothWorse','tie')]
        assert a+b+c+d==int(r['n']) and t==0
        assert a+b==int(results[bank,w,'improved','skin']['better'])
        assert a+c==int(results[bank,w,'improved','colours']['better'])
        patches = [p for p in rows['patches'] if (p['bank'],p['white'])==(bank,w)]
        assert sorted(int(p['patch']) for p in patches)==list(range(3,13))
        for k in ('on','off'):
            equal(mean(float(p[k]) for p in patches),results[bank,w,'improved','colours'][k])
    for all_lamps in (x for x in rows['palette'] if x['group']=='all33'):
        sel = [x for x in rows['palette'] if x['white']==all_lamps['white'] and
               x['sample']==all_lamps['sample'] and x['group'] in ('balanced','variable','alternate','blended')]
        assert len(sel)==4 and sum(int(x['n']) for x in sel)==2310
        for k in ('on','off'):
            equal(sum(int(x['n'])*float(x[k]) for x in sel)/2310,all_lamps[k])
    endpoints = defaultdict(list)
    for r in rows['endpoints']:
        if r['group']!='all23':
            endpoints[r['bank'],r['white'],r['sample']].append(r)
    for r in rows['endpoints']:
        if r['group']!='all23':
            continue
        subset = endpoints[r['bank'],r['white'],r['sample']]
        assert len(subset)==23
        for field in ('on','off','classDiffPct'):
            equal(r[field],mean(float(x[field]) for x in subset))
        for field in ('differentEnds','zeroVotes','refZeroVotes','n'):
            equal(r[field],sum(int(x[field]) for x in subset))
        if r['white']=='auto':
            for field in ('on','off'):
                equal(r[field],results[r['bank'],'auto','improved',r['sample']][field])
        if r['white']=='referencePost' and r['sample']=='grey':
            equal(r['on'],0)
            equal(r['off'],0)
    for r in rows['regions']:
        key = 'hue' if r['area'].endswith('Skin') else 'b'
        equal(float(r[key+'Off'])-float(r[key+'On']),r['shift'])
        assert int(r['n'])>=int(r['higher'])+int(r['lower'])
        if r['redRow']:
            equal(sum(float(r[k+'Row']) for k in ('red','green','blue')),r['shift'])
        assert isfinite(float(r['meanDistance']))
    print('Verified',sum(map(len,rows.values())),'rows across eight tables.')
    for bank in ('primary','peers'):
        for w in ('neutral','auto','inputOnly'):
            r = [results[bank,w,'improved',k] for k in ('skin','colours','grey')]
            print(bank,w,*(f"{float(x['on']):.3f} → {float(x['off']):.3f}" for x in r))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    check()
