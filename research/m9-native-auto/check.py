"""Offline checks. Requires Python 3.10+ and NumPy with the repo directory structure intact."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def integrity():
    for line in (ROOT / 'fixtures.sha256').read_text().splitlines():
        expected, path = line.split('  ', 1)
        raw = (ROOT/path).read_bytes()
        if path.endswith('.patch'):
            raw = raw.replace(b'\r\n',b'\n')
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f'Check input revision for {path}')
    with (ROOT/'evidence/region_summary.csv').open() as f:
        samples = {r['group']:r for r in csv.DictReader(f)}
    assert int(samples['allSkin']['n']) == 11
    for r in samples.values():
        measured = float(r['both']) - float(r['base'])
        components = sum(float(r[k]) for k in ('eligibility','classes','coordinates','inverse'))
        assert abs(measured - components) < 1e-6
    print("Simulation fixtures, application patch and regional arithmetic verified.", flush=True)


def main():
    if not __debug__:
        raise SystemExit("Run without -O.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--quick', action='store_true', help='Skip the 4,160 scenes and 1,664 perturbations')
    cli.add_argument('--archive', type=Path, help='Optional extracted M9_Native_Auto_Tests folder')
    cli.add_argument('--firmware', type=Path, help='Existing local 1.216 image for optional colour scoring')
    cli.add_argument('--gain-archive', type=Path, help='Optional extracted M9_Gain_Order_Tests folder')
    args = cli.parse_args()
    if args.gain_archive and not args.firmware:
        cli.error('--gain-archive also requires --archive and --firmware')
    if args.firmware and not args.archive:
        cli.error('--firmware also requires --archive')
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')

    def run(name, *options):
        subprocess.run([sys.executable, '-B', str(ROOT/name), *map(str,options)], env=env, check=True)

    integrity()
    from check_isolation import verify_tables
    verify_tables()
    run('matched.py')
    run('pairs.py')
    run('split_classes.py')
    if args.archive:
        run('private_replay.py', args.archive)
    local = ['--archive', args.archive, '--firmware', args.firmware] if args.firmware else []
    run('effects.py', *local)
    if args.firmware:
        run('return_regions.py', *local)
    if args.gain_archive:
        run('body_transfer.py', *local, '--gain-archive', args.gain_archive)
        run('skin_transfer.py', '--gain-archive', args.gain_archive, '--firmware', args.firmware)
    run('return_bench.py', *(['--quick'] if args.quick else local))
    print("Requested checks passed.")


if __name__ == "__main__":
    main()
