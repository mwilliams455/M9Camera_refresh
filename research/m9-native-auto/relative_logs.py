"""Optional local check of the original lamp captures. No images or identifiers are exported."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import struct
from zipfile import ZipFile


def raw_neutral(data):
    # The seven archived files use little-endian classic TIFF with one native IFD.
    assert data[:4]==b'II*\0'
    start = struct.unpack_from('<I',data,4)[0]
    size = struct.unpack_from('<H',data,start)[0]
    for i in range(size):
        tag,kind,count,offset = struct.unpack_from('<HHII',data,start+2+12*i)
        if tag==50728:
            assert kind==5 and count==3
            return [a/b for a,b in struct.iter_unpack('<II',data[offset:offset+24])]
    raise ValueError('Missing AsShotNeutral')


def check(root,archive):
    with (root/'inputs'/'captures.csv').open() as f:
        expected = {r['sha'] for r in csv.DictReader(f) if r['group']=='lamp'}
    seen = set()
    with ZipFile(archive) as z:
        for name in z.namelist():
            if not name.endswith('_M9.json'):
                continue
            meta = json.loads(z.read(name))
            data = z.read(name[:-8]+'.dng')
            digest = sha256(data).hexdigest()
            assert digest in expected and digest not in seen
            seen.add(digest)
            capture,render = meta['captureResult'],meta['m9Renderer']
            assert capture['awbMode']==1
            assert capture['neutralColorPoint']==raw_neutral(data)==[render['neutral'+k] for k in 'RGB']
    assert len(seen)==7 and seen==expected
    print('All seven lamp records report AWB mode 1 and identical capture, DNG and renderer neutrals.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--lamp-zip',type=Path,required=True)
    args = p.parse_args()
    check(args.archive,args.lamp_zip)
