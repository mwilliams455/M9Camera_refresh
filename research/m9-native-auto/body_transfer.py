"""Optional control with measured and Auto records from a physical M9.
There is no paired handset exposure. All conversions through the phone are hypothetical.
"""
import argparse
from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

import numpy as np

from colour_support import prepare
from method import locus_history
from native_cal import bind
from private_replay import read
from simulate import DATA, table
from transfer import controls, matched_gain, output_matrix


def body(native_folder, gain_folder, firmware):
    # Load only the owner's trusted archives outside the public checkout.
    sys.path.insert(0,str(gain_folder.resolve()))
    import physical as ph
    ph.loadfw(firmware)
    folder = native_folder/'inputs'
    with np.load(folder/'native_pair.npz',allow_pickle=False) as d:
        cm = bind(d['ids'], d['cm'], d['cc'], d['ab'])
    h = locus_history(cm, np.load(folder/'history.npy',allow_pickle=False))
    assert h is not None
    whites = [np.array([float(r['nR']),1.,float(r['nB'])])
              for r in read(folder/'captures.csv') if r['group']=='lamp']
    assert len(whites) == 7
    matrices = [prepare(cm,n,h)[0] for n in whites]
    records = defaultdict(list)
    for i, patch in product(range(4), ('neutralPanel','mannequin')):
        measured = ph.group('M',i)
        auto = ph.group('A',i)
        t0, t1 = 1./ph.stored(measured), 1./ph.stored(auto)
        start, endpoint = ph.patches[measured,patch], ph.patches[auto,patch]
        colour = np.median([ph.normal(r) for r in ph.raw if r['region']==patch],axis=0)
        # Match only the measured-white patch lightness. Then freeze exposure.
        first = ph.exposure(colour/t0,start[0],.04)
        first_lab = ph.evaluate(first)
        def record(path,lab):
            values = ph.diff(lab, first_lab, start, endpoint)
            records[path,patch].append([values['dh'] if patch=='mannequin' else values['db'],
                                        values['err_shift'], values['err_absolute']])
        records['observed',patch].append([ph.deg(endpoint,start) if patch=='mannequin'
                                          else endpoint[2]-start[2],0.,0.])
        reference = ph.evaluate(first*(t0/t1))
        record('virtual',reference)
        for n, paths in matrices:
            # Set the same measured starting white for both maps. All relative colour
            # responses are retained. There is no fitted endpoint or fitted skin value.
            p, q = [paths[key][0] for key in ('base','mid_both')]
            anchored = [matrix * (t0/(matrix@n))[:,None] for matrix in (p,q)]
            ops = controls(n,*anchored,t0,t1)
            common = ph.mats(n)['current']
            proxy = np.linalg.solve(common,first.T).T * n
            assert proxy.min() > 0 and proxy.max() < 1.
            assert np.max(abs(proxy @ output_matrix(ops['original'],common).T-first)) < 1e-10
            for key in ['decisionVirtual','gainRatio','fullVirtual']:
                rendered = ph.evaluate(proxy @ output_matrix(ops[key],common).T)
                assert np.max(abs(rendered-reference)) < 1e-6
            assert np.max(abs(np.array(ops['decisionPhone'])-np.array(ops['direct']))) < 1e-10
            for method in ['originalBasis','direct']:
                pair = ops[method]
                explicit = matched_gain(ops['fullVirtual'], pair[0], common)
                last = proxy @ output_matrix(explicit,common).T
                record(method+'_matched', ph.evaluate(last))
                for version, matrix in [('frozen',common),('usual',ph.mats(pair[0])['current'])]:
                    last = proxy @ output_matrix(pair,matrix).T
                    record(method+'_'+version, ph.evaluate(last))

    out = []
    for (path,patch), rows in sorted(records.items()):
        change, shift_error, absolute = np.median(rows,axis=0)
        if path=='virtual':
            assert abs(change - (5.92 if patch=='mannequin' else 8.14)) < .01
        out.append(dict(path=path, patch=patch, bodyPairs=4, simulatedWhites=7 if len(rows)==28 else 0,
                        measurement='degrees' if patch=='mannequin' else 'bStar',
                        medianChange=change, medianChangeGap=shift_error, medianEndGap=absolute))
    return out


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive',type=Path,required=True)
    cli.add_argument('--gain-archive',type=Path,required=True)
    cli.add_argument('--firmware',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    rows = body(args.archive,args.gain_archive,args.firmware)
    table((args.write or DATA)/'body_transfer.csv',rows,args.write is not None)
