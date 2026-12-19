"""Check the controlled white/colour study. Additional local data are optional."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT/'evidence'/(name+'.csv')).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def verify_tables():
    def check(x,y):
        assert abs(x-y)<1e-6,(x,y)
    for t in ('split_return_lab','split_return_linear','split_skin','common_results','common_details'):
        for r in rows(t):
            check(float(r['joint'])-float(r['base']),float(r['estimatorTerm'])+float(r['inverseTerm']))
            check(float(r['joint'])+float(r['base'])-float(r['estimateOnly'])-float(r['inverseOnly']),
                  float(r['interaction']))
    for r in rows('colour_causes'):
        check(float(r['after'])-float(r['before']),
              sum(float(r[k]) for k in ('eligibility','class','coordinate','inverse')))
    for r in rows('gain_bias'):
        check(sum(float(r[k]) for k in ('greyAlignment','responseAlignment','stepSizeSquared')),
              float(r['changeMSE']))
    cross = {(r['bank'],r['group'],r['sample'],r['estimator'],r['inverse']):float(r['mean'])
             for r in rows('common_cross')}
    scores = {}
    for r in rows('common_results'):
        if r['matrix']!='native' or float(r['level'])!=.5 or r['group'] not in ('all23','held3','other20'):
            continue
        if r['scene']=='mixed' and r['reference']=='kaf':
            for name,i,j in [('base','base','base'),('estimateOnly',r['part'],'base'),
                             ('inverseOnly','base',r['part']),('joint',r['part'],r['part'])]:
                check(float(r[name]),cross[r['bank'],r['group'],r['sample'],i,j])
        if r['group']=='all23' and r['part']=='colour':
            for method,label in [('estimate','estimateOnly'),('joint','joint')]:
                scores[r['bank'],r['reference'],r['sample'],r['scene'],method] = float(r[label])-float(r['base'])
    for r in rows('scene_effects'):
        for grid in ('mixed','noSkin'):
            check(float(r[grid]),scores[r['bank'],r['reference'],r['sample'],grid,r['method']])
        check(float(r['noSkin'])-float(r['mixed']),float(r['phoneEffect'])+float(r['referenceEffect']))
    all_cases = next(r for r in rows('support_veto') if r['group']=='all')
    lost = next(r for r in rows('support_veto') if r['group']=='lost')
    check(float(all_cases['guardJoint']),float(all_cases['joint'])-
          int(lost['n'])*(float(lost['joint'])-float(lost['base']))/int(all_cases['n']))
    assert len(rows('zone_examples'))==9 and len(rows('region_controls'))==128
    print('Checked paired effects, all estimator/inverse combinations and scene contrasts.',flush=True)


def main():
    if not __debug__:
        raise SystemExit('Use Python without -O.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--quick',action='store_true',help='Check arithmetic only')
    cli.add_argument('--archive',type=Path,help='Extracted M9_Native_Auto_Tests')
    cli.add_argument('--gain-archive',type=Path,help='Extracted M9_Gain_Order_Tests')
    cli.add_argument('--firmware',type=Path,help='Local M9 1.216 renderer input')
    cli.add_argument('--spectra',type=Path,help='External spectra described in ISOLATION.md')
    cli.add_argument('--jobs',type=int,default=1,choices=range(1,7))
    args = cli.parse_args()
    if bool(args.archive or args.gain_archive)!=bool(args.firmware):
        cli.error('Supply --firmware together with --archive or --gain-archive.')
    if args.spectra and not args.gain_archive:
        cli.error('--spectra needs --gain-archive and --firmware.')
    verify_tables()
    if args.quick:
        return
    tasks = [('split_return.py',)]
    if args.archive:
        native = ('--archive',args.archive,'--firmware',args.firmware)
        tasks.extend([(name,*native) for name in ('split_return.py','region_controls.py')])
    if args.gain_archive:
        local = ('--gain-archive',args.gain_archive,'--firmware',args.firmware)
        tasks.extend([(name,*local) for name in ('gain_bias.py','colour_causes.py','zone_weights.py')])
        extra = ('--spectra',args.spectra) if args.spectra else ()
        tasks.append(('common_test.py',*local,*extra))
        if extra:
            tasks.append(('scene_test.py',*local,*extra))
    def run(task):
        name,*parameters = task
        env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
        subprocess.run([sys.executable,'-B',str(ROOT/name),*map(str,parameters)],env=env,check=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(run,tasks))
    print('All requested isolation checks passed.')


if __name__=='__main__':
    main()
