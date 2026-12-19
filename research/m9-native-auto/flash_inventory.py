"""Read only EXIF flash status and available Camera2 modes in the private archive."""
from collections import Counter
from pathlib import Path
import argparse
import json
import struct
from simulate import DATA,table
from twin_dng import header,raw_digest


def flag(path):
    # Study DNGs are little-endian. Follow the ExifIFD link, where present.
    with path.open('rb') as f:
        assert f.read(4)==b'II*\0'
        def tags(offset):
            f.seek(offset)
            count = struct.unpack('<H',f.read(2))[0]
            return {k:(t,n,p) for k,t,n,p in struct.iter_unpack('<HHII',f.read(12*count))}
        main = tags(struct.unpack('<I',f.read(4))[0])
        sub = tags(main[34665][2]) if 34665 in main else {}
        z = sub.get(37385,main.get(37385))
        if z is None:
            return 'unknown'
        assert z[:2]==(3,1)
        return 'fired' if z[2]&1 else 'didNotFire'


def run(args):
    seen = set()
    for label,roots in [('validationArchive',args.raw),('additional',args.pool)]:
        counts = Counter()
        for folder in roots:
            for p in sorted(folder.rglob('*.[dD][nN][gG]')):
                digest = raw_digest(p,header(p))
                if digest in seen:
                    continue
                seen.add(digest)
                counts[flag(p)] += 1
        yield dict(source=label,n=sum(counts.values()),fired=counts['fired'],didNotFire=counts['didNotFire'],
                   unknown=counts['unknown'],offMode='',otherMode='')
    counts = Counter()
    for root in args.logs:
        for path in sorted(root.rglob('*_M9_PRIMARY.json')):
            obj = json.loads(path.read_bytes())['renderer'].get('captureRequest1A',{})
            mode = obj.get('result',{}).get('android.flash.mode',{})
            if mode.get('status')=='present':
                counts[mode['value']] += 1
    yield dict(source='resultMode',n=sum(counts.values()),fired='',didNotFire='',unknown='',
               offMode=counts[0],otherMode=sum(counts.values())-counts[0])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('raw','pool','logs'):
        cli.add_argument('--'+name,type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    table((args.write or DATA)/'flash_inventory.csv',list(run(args)),args.write is not None)
