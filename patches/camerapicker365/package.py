"""Package a camera UI build with the verified native libraries from its signed parent."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_STORED

PARENT = '93eb589324ce0be1b61b6d919bd9841164a55f4fac378566fbc0a2750e575590'
MANUAL_RAIL_PARENT = '0093f2f4cf09b69184cf1932cc7113405895ec9bc187ea8ccd136ed740bccbb3'
ZOOM_PANE_PARENT = 'cbc89bb1ebe2a48c29b499a04063631fe072a05b0f42caa4bdd373595c486fbb'
CERT = '255cb09eaddd26a9cc680786e4985372cf24d0e54bb120fc44d48f3273ff3956'
ART = {'assets/dexopt/baseline.prof', 'assets/dexopt/baseline.profm'}

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def names(apk, prefix):
    return {n for n in apk.namelist() if n.startswith(prefix) and not n.endswith('/')}

def signing(name):
    return name == 'META-INF/MANIFEST.MF' or (name.startswith('META-INF/') and
            name.endswith(('.RSA', '.EC', '.DSA', '.SF')))

def package(args):
    parent, built, tools, out = args.parent, args.built, args.tools, args.output
    if args.zoom_pane:
        parent_hash, version, code, filename = ZOOM_PANE_PARENT, '3.67-zoompane', 27367, 'M9Cam_3.67_ZOOMPANE.apk'
    elif args.manual_rail:
        parent_hash, version, code, filename = MANUAL_RAIL_PARENT, '3.66-manualrail', 27366, 'M9Cam_3.66_MANUALRAIL.apk'
    else:
        parent_hash, version, code, filename = PARENT, '3.65-camerapicker', 27365, 'M9Cam_3.65_CAMERAPICKER.apk'
    assert digest(parent) == parent_hash, 'Unexpected parent installer'
    out.mkdir(parents=True, exist_ok=True)
    final = out / filename
    with TemporaryDirectory(dir=out) as scratch:
        raw, aligned = (Path(scratch) / name for name in ('raw.apk', 'aligned.apk'))
        with ZipFile(parent) as old, ZipFile(built) as new, ZipFile(raw, 'w') as merged:
            assert len(new.namelist()) == len(set(new.namelist()))
            libs = names(old, 'lib/')
            assets = names(old, 'assets/') - ART
            assert names(new, 'lib/') <= libs
            assert names(new, 'assets/') - ART == assets
            for name in assets:
                assert new.read(name) == old.read(name), f'Camera asset changed: {name}'
            for info in new.infolist():
                if signing(info.filename) or info.filename in libs:
                    continue
                merged.writestr(copy.copy(info), new.read(info))
            for name in sorted(libs):
                merged.writestr(copy.copy(old.getinfo(name)), old.read(name), compress_type=ZIP_STORED)
        subprocess.run([tools/'zipalign', '-f', '-P', '16', '4', raw, aligned], check=True)
        cmd = [tools/'apksigner', 'sign', '--ks', args.keystore, '--ks-key-alias', 'key0']
        if 'M9_SIGNING_PASSWORD' in os.environ:
            cmd.extend(['--ks-pass', 'env:M9_SIGNING_PASSWORD', '--key-pass', 'env:M9_SIGNING_PASSWORD'])
        subprocess.run([*cmd, '--out', final, aligned], check=True)
    subprocess.run([tools/'zipalign', '-c', '-P', '16', '4', final], check=True)
    cert = subprocess.check_output([tools/'apksigner', 'verify', '--verbose', '--print-certs', final], text=True)
    assert 'Signer #1 certificate SHA-256 digest: ' + CERT in cert
    info = subprocess.check_output([tools/'aapt2', 'dump', 'badging', final], text=True)
    assert f"name='com.m9project.m9cam.photon' versionCode='{code}' versionName='{version}'" in info
    assert 'application-debuggable' not in info
    resources = subprocess.check_output([tools/'aapt2', 'dump', 'resources', final], text=True)
    for resource in ('drawable/m9_picker_sample', 'font/m9_instrument', 'id/m9_overlay_renderer', 'id/m9_picker_rail'):
        assert resource in resources, resource
    with ZipFile(parent) as old, ZipFile(final) as apk:
        assert apk.testzip() is None
        assert names(apk, 'lib/') == libs
        assert names(apk, 'assets/') - ART == assets
        for name in libs | assets:
            assert apk.read(name) == old.read(name), name
    sha = digest(final)
    (out/'SHA256SUMS.txt').write_text(f'{sha}  {final.name}\n')
    print(json.dumps({'file': final.name, 'sha256': sha, 'bytes': final.stat().st_size,
                      'identicalNativeLibraries': len(libs), 'identicalCameraAssets': len(assets),
                      'parentSha256': parent_hash, 'certificateSha256': CERT}, indent=2))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument('--zoom-pane', action='store_true', help='Package 3.67 over the signed 3.66 parent')
    stage.add_argument('--manual-rail', action='store_true', help='Package 3.66 over the signed 3.65 parent')
    for arg in ('parent', 'built', 'tools', 'keystore', 'output'):
        parser.add_argument(arg, type=Path)
    package(parser.parse_args())
