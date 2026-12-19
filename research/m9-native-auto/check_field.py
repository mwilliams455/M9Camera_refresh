"""Validate the anonymised 4.66 evidence without photographs, firmware or third-party packages."""
from pathlib import Path
from statistics import median
import csv


def read(name):
    path = Path(__file__).parent / 'evidence' / ('field_' + name + '.csv')
    with path.open(encoding='utf-8') as f:
        return [{k: v if k in ('patch', 'case', 'area', 'profile') else float(v)
                 for k, v in row.items()} for row in csv.DictReader(f)]


def across(rows, key):
    return median(r[key] for r in rows)


def check():
    pairs, replay, exposure = [read(name) for name in ('pair', 'replay', 'exposure')]
    for table in (pairs, replay, exposure):
        assert [r['id'] for r in table] == list(range(1, 19))
    assert max(x['maxFinalPct'] for x in replay) < .48
    assert all(x['maxPosition'] <= 1 and x['limit'] == 0 and abs(x['validDiff']) <= 1 for x in replay)
    assert all(0 < r['lamp'] < 1 and r['m9'] == 0 for r in pairs[:2])
    assert all(r['lamp'] == 0 for r in pairs[2:])
    assert round(pairs[0]['wbRBpct'], 2) == -42.36
    assert round(pairs[0]['abmed'], 2) == 14.56 and round(pairs[1]['abmed'], 2) == 3.06
    assert round(across(pairs[2:], 'abmed'), 2) == .92
    assert round(across(pairs[2:], 'bcmed'), 2) == 1.30
    assert max(abs(r['bcdL']) for r in pairs[2:]) < .20

    indoor = {(r['id'], r['patch']): r for r in read('indoor')}
    samples = {(r['id'], r['patch']): r for r in read('samples')}
    assert samples.keys() == indoor.keys() and len(samples) == 14
    errors = [abs(a[k+'b'] - samples[p][k+'b']) for p, a in indoor.items() for k in 'ABC']
    assert round(median(errors), 2) == .33 and sum(e < 1 for e in errors) == 37
    assert round(max(errors), 2) == 5.94
    assert indoor[1, 'paper']['Cb'] < indoor[1, 'paper']['Bb'] < -12
    assert -.5 < samples[1, 'paper']['halfb'] < .5
    assert abs(samples[1, 'door']['omitb']) < 1.2
    assert samples[1, 'radiator']['omitb'] > 5
    influence = {r['case']: r for r in read('influence')}
    assert round(influence['omitToyBox']['gainRB'], 2) == 3.91
    assert round(influence['omitZone1']['gainRB'], 1) == 26.6
    pack, = read('packing')
    assert pack['standardRGBdiff'] == pack['reconstructedRGBdiff'] == 0
    assert pack['pixels'] == 2 * pack['pairs'] == 7 * sum(r['n'] for r in samples.values())

    for area, n, hue, chroma in [('sky', 16, 6.40, 1.28), ('green', 10, -2.06, 1.74)]:
        zones = [r for r in read('colour') if r['area'] == area]
        assert len({r['id'] for r in zones}) == len(zones) == n
        assert all(r['cDiff'] > 0 and r['hDiff'] * hue > 0 and r['n'] >= 1500 for r in zones)
        assert round(across(zones, 'hDiff'), 2) == hue
        assert round(across(zones, 'cDiff'), 2) == chroma
    stock, gamut = read('stock'), read('gamut')
    for table in (stock, gamut):
        assert [r['id'] for r in table] == list(range(11, 19))
    for a, b in zip(stock, gamut):
        assert a['profile'] == b['profile']
        assert a['Xscenec90'] == b['original'] and a['Cscenec90'] == b['noChart']
        assert b['bins'] > 0 and b['blueGap'] > 0
    for zone, val in [('top', 11.3), ('low', 11.4), ('scene', 16.3)]:
        diff = [r['X'+zone+'L'] - r['A'+zone+'L'] for r in stock]
        assert min(diff) > 0 and round(median(diff), 1) == val
    assert sum(r['deltaEv'] < 0 for r in stock) == 5
    compressed = [r['original'] - r['limited'] for r in gamut if r['profile'] == 'P3']
    assert len(compressed) == 7 and round(median(compressed), 2) == .35
    assert round(across(gamut, 'blueGap'), 1) == 13.4
    assert round(median(r['limited'] - r['noChart'] for r in gamut), 2) == 17.34

    assert all(r['match'] and 0 <= r['rawNow'] <= r['rawThird'] <= r['rawTwoThirds']
               <= r['rawOne'] <= 100 and 0 <= r['bright3'] <= r['brightAny'] <= 100
               for r in exposure)
    assert [(r['id'], round(3*r['userEV'])) for r in exposure if r['userEV']] == [(11,3),(17,2),(18,8)]
    assert round(exposure[15]['rawOne'], 3) == .002
    assert round(exposure[17]['rawNow'], 2) == 5.87
    assert round(exposure[17]['rawOne'], 2) == 10.28
    lower = read('lower')
    assert [r['id'] for r in lower] == list(range(3, 19))
    assert all(r['tiles'] == 432 and r['baseL'] < r['halfL'] < r['oneL'] for r in lower)
    err = [abs(r['baseL'] - r['jpegL']) for r in lower]
    assert round(median(err), 2) == .20 and max(err) < .71
    print('4.66 checks passed for 18 RAW sets, 42 indoor region checks and 8 reference pairs.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    check()
