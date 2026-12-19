"""Optional local audit. Only aggregate counts are printed. No grids or files are written."""
import argparse
import csv
from pathlib import Path

import numpy as np

from colour_support import audit, prepare
from native_cal import bind
from method import locus_history


def read(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def main():
    if not __debug__:
        raise SystemExit('Run without -O to check the saved positions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, help='Path to the extracted M9_Native_Auto_Tests directory')
    root = cli.parse_args().folder
    data, results = root / 'inputs', root / 'results'
    with np.load(data / 'native_pair.npz', allow_pickle=False) as native:
        m = bind(native['ids'], native['cm'], native['cc'], native['ab'])
    history = locus_history(m, np.load(data / 'history.npy', allow_pickle=False))
    assert history is not None
    scenes = {row['key']: int(row['Bv']) for row in read(data / 'scene.csv')}
    previous = {(row['policy'], row['key']): int(row['allowStable'])
                for row in read(results / 'observed_stability.csv')}
    expected = {(r['policy'],r['key'],r['method']): (int(r['postX']), int(r['postY']))
                for r in read(results / 'observed.csv')}
    with np.load(data / 'blocks.npz', allow_pickle=False) as blocks:
        for mode, calibration in [('asShot', None), ('history', history)]:
            records = []
            for capture in read(data / 'captures.csv'):
                key = capture['key']
                n = np.array([float(capture['nR']), 1., float(capture['nB'])])
                probes = prepare(m, n, calibration)
                info, flags = audit(probes, blocks[key], scenes[key], simulated=False)
                for method, result in info.items():
                    assert expected[mode,key,method] == result['end']
                assert flags['stable'] == previous[mode,key]
                records.append(flags)
            assert len(records) == 20
            print(mode, len(records), 'frames, stable', sum(r['stable'] for r in records),
                  'with colour support', sum(r['colour'] for r in records),
                  'supporting blocks', sum(r['supported'] for r in records),
                  'with two sectors', sum(r['colour'] and r['sectors'] >= 2 for r in records))


if __name__ == '__main__':
    main()
