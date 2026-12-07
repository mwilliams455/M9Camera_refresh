"""Verify both signed Android detail binaries against their freshly built machine code."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'exactperf1a'))
from native_provenance import sections, sha

# .text in the accepted, signed 4.06 APK; independent of compression and debug symbols.
PARENT_TEXT = {
    'arm64-v8a': '372084f6a80ee6f1238314be9dfcee10a739bf65eebf88b4c35f8bf4832a5e03',
    'armeabi-v7a': 'e7ccdbf14bec18f79625351f76591d8ebb7412b265e1a5d6b96f1a7281ddcfab',
}


def verify(apk_path, objects):
    rows = {}
    with ZipFile(apk_path) as apk:
        for abi, parent in PARENT_TEXT.items():
            name = 'libm10rjpeg170.so'
            packaged = apk.read(f'lib/{abi}/{name}')
            digest = sha(sections(packaged)['.text'])
            if digest == parent:
                raise ValueError(f'{abi}: packaged 4.06 detail code')
            matches = sorted(objects.glob(f'**/obj/{abi}/{name}'))
            if not any(sha(sections(p.read_bytes())['.text']) == digest for p in matches):
                raise ValueError(f'{abi}: signed APK differs from the native build')
            rows[abi] = {'apkLibrarySha256': sha(packaged), 'parent406TextSha256': parent,
                         'packagedTextSha256': digest, 'matchesFreshBuild': True}
    return rows


if __name__ == '__main__':
    apk, objects, output = map(Path, sys.argv[1:])
    rows = verify(apk, objects)
    output.write_text(json.dumps({'status': 'PASS', 'library': 'libm10rjpeg170.so',
                                  'architectures': rows}, indent=2) + '\n')
