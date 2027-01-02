#!/usr/bin/env python3
"""Package 3.43 EXACTPERF1A: accepted 3.13 native libraries and assets, except the three
libraries this stage rebuilds (libm9color, libm9dngnoise, libdngCreator for both ABIs).

Usage: package.py SOURCE BUILT_APK BASELINE_DIR BUILD_TOOLS OUTPUT_DIR
OUTPUT_DIR must already hold SOURCE_VERIFICATION.json (the exactperf1a stage report) and a
passing NATIVE_PROVENANCE.json from native_provenance.py.
"""
from pathlib import Path
import copy, hashlib, json, subprocess, sys, tarfile, zipfile

root, built, baseline_dir, bt, out = (Path(s).resolve() for s in sys.argv[1:6])
here = Path(__file__).resolve().parent
patches = here.parent
sha = lambda data: hashlib.sha256(data).hexdigest()
certificate = '255cb09eaddd26a9cc680786e4985372cf24d0e54bb120fc44d48f3273ff3956'
scope = json.loads((out / 'SOURCE_VERIFICATION.json').read_text())
integrated = scope['version'] in ('3.45-performance', '3.46-jpegperf', '3.47-jpegperf', '3.48-jpegstore', '3.49-jpegperf',
                                  '3.50-amazesimd', '3.51-centremeter', '3.52-settlemeter',
                                  '3.53-metermemory', '3.54-steadysettle',
                                  '3.55-quickhold', '3.56-metertiming',
                                  '3.57-fastrecover', '3.58-monotiming', '3.59-autoisorule',
                                  '3.60-metercleanup', '3.61-digitalzoom', '3.62-zoomhold',
                                  '3.63-zoomwheel', '3.64-wheelpill')


def version_number(name):
    major, minor = name.split('-', 1)[0].split('.')
    if major == '4' and minor in ('46A', '46B'):
        return 446
    if major == '4' and minor in ('48A', '48B', '48C', '48D', '48E', '48F', '48G', '48H', '48I', '48J', '48K'):
        return 448
    return int(major) * 100 + int(minor)


# 3.65 onwards, packaged by the current-build workflow: every 3.64 gate still applies. The
# version, parent and stage come from the stage report; the installer is named after the APK.
later = not integrated and scope['version'] != '3.43-exactperf1a' and version_number(scope['version']) > 364
integrated = integrated or later
picker365 = later and version_number(scope['version']) >= 365
meta368 = later and version_number(scope['version']) >= 368
registry370 = later and version_number(scope['version']) >= 370
pill364 = later or scope['version'] == '3.64-wheelpill'
wheel363 = pill364 or scope['version'] == '3.63-zoomwheel'
hold362 = wheel363 or scope['version'] == '3.62-zoomhold'
zoom361 = hold362 or scope['version'] == '3.61-digitalzoom'
# 3.60 removes "Settle, then meter" (3.52-3.55); its markers must be gone from then on.
cleanup360 = zoom361 or scope['version'] == '3.60-metercleanup'
autoiso359 = cleanup360 or scope['version'] == '3.59-autoisorule'
mono358 = autoiso359 or scope['version'] == '3.58-monotiming'
recover357 = mono358 or scope['version'] == '3.57-fastrecover'
timing356 = recover357 or scope['version'] == '3.56-metertiming'
quick355 = timing356 or scope['version'] == '3.55-quickhold'
steady354 = quick355 or scope['version'] == '3.54-steadysettle'
memory353 = steady354 or scope['version'] == '3.53-metermemory'
settle352 = memory353 or scope['version'] == '3.52-settlemeter'
centre351 = settle352 or scope['version'] == '3.51-centremeter'
amaze350 = centre351 or scope['version'] == '3.50-amazesimd'
jpeg349 = amaze350 or scope['version'] == '3.49-jpegperf'
jpeg348 = jpeg349 or scope['version'] == '3.48-jpegstore'
jpeg347 = jpeg348 or scope['version'] == '3.47-jpegperf'
jpegperf = jpeg347 or scope['version'] == '3.46-jpegperf'
if later:
    version, parent = scope['version'], scope['parent']
    # The two 4.46 patch builds occupy 27447 and 27448.
    code = 27000 + version_number(version)
    if version.startswith('4.46B-') or version_number(version) > 446:
        code += 2
    elif version.startswith('4.46A-'):
        code += 1
    # 4.48A through 4.48K occupy 27451 through 27461.
    if version.startswith('4.48K-') or version_number(version) > 448:
        code += 11
    elif version.startswith('4.48J-'):
        code += 10
    elif version.startswith('4.48I-'):
        code += 9
    elif version.startswith('4.48H-'):
        code += 8
    elif version.startswith('4.48G-'):
        code += 7
    elif version.startswith('4.48F-'):
        code += 6
    elif version.startswith('4.48E-'):
        code += 5
    elif version.startswith('4.48D-'):
        code += 4
    elif version.startswith('4.48C-'):
        code += 3
    elif version.startswith('4.48B-'):
        code += 2
    elif version.startswith('4.48A-'):
        code += 1
    prefix = 'M9Cam_' + version.split('-', 1)[0] + '_'
    assert built.name.startswith(prefix) and built.name.endswith('-debug.apk'), built.name
    filename = built.name[:-len('-debug.apk')] + '.apk'
    stage = [d for d in sorted(patches.iterdir()) if (d / 'source-hashes.json').is_file()
             and json.loads((d / 'source-hashes.json').read_text()) == scope['sourceHashes']]
    assert len(stage) == 1, f'expected one stage with these source hashes: {[d.name for d in stage]}'
    stage = stage[0]
    pins = json.loads((stage / 'source-fingerprints.json').read_text())
    assert version in pins and parent in pins, (stage.name, sorted(pins))
    later_stage = stage.name
elif pill364:
    version, code, filename = '3.64-wheelpill', 27364, 'M9Cam_3.64_WHEELPILL.apk'
    stage, parent = patches / 'wheelpill364', '3.63-zoomwheel'
elif wheel363:
    version, code, filename = '3.63-zoomwheel', 27363, 'M9Cam_3.63_ZOOMWHEEL.apk'
    stage, parent = patches / 'zoomwheel363', '3.62-zoomhold'
elif hold362:
    version, code, filename = '3.62-zoomhold', 27362, 'M9Cam_3.62_ZOOMHOLD.apk'
    stage, parent = patches / 'zoomhold362', '3.61-digitalzoom'
elif zoom361:
    version, code, filename = '3.61-digitalzoom', 27361, 'M9Cam_3.61_DIGITALZOOM.apk'
    stage, parent = patches / 'digitalzoom361', '3.60-metercleanup'
elif cleanup360:
    version, code, filename = '3.60-metercleanup', 27360, 'M9Cam_3.60_METERCLEANUP.apk'
    stage, parent = patches / 'metercleanup360', '3.59-autoisorule'
elif autoiso359:
    version, code, filename = '3.59-autoisorule', 27359, 'M9Cam_3.59_AUTOISORULE.apk'
    stage, parent = patches / 'autoisorule359', '3.58-monotiming'
elif mono358:
    version, code, filename = '3.58-monotiming', 27358, 'M9Cam_3.58_MONOTIMING.apk'
    stage, parent = patches / 'monotiming358', '3.57-fastrecover'
elif recover357:
    version, code, filename = '3.57-fastrecover', 27357, 'M9Cam_3.57_FASTRECOVER.apk'
    stage, parent = patches / 'fastrecover357', '3.56-metertiming'
elif timing356:
    version, code, filename = '3.56-metertiming', 27356, 'M9Cam_3.56_METERTIMING.apk'
    stage, parent = patches / 'metertiming356', '3.55-quickhold'
elif quick355:
    version, code, filename = '3.55-quickhold', 27355, 'M9Cam_3.55_QUICKHOLD.apk'
    stage, parent = patches / 'quickhold355', '3.54-steadysettle'
elif steady354:
    version, code, filename = '3.54-steadysettle', 27354, 'M9Cam_3.54_STEADYSETTLE.apk'
    stage, parent = patches / 'steadysettle354', '3.53-metermemory'
elif memory353:
    version, code, filename = '3.53-metermemory', 27353, 'M9Cam_3.53_METERMEMORY.apk'
    stage, parent = patches / 'metermemory353', '3.52-settlemeter'
elif settle352:
    version, code, filename = '3.52-settlemeter', 27352, 'M9Cam_3.52_SETTLEMETER.apk'
    stage, parent = patches / 'settlemeter352', '3.51-centremeter'
elif centre351:
    version, code, filename = '3.51-centremeter', 27351, 'M9Cam_3.51_CENTREMETER.apk'
    stage, parent = patches / 'centremeter351', '3.50-amazesimd'
elif amaze350:
    version, code, filename = '3.50-amazesimd', 27350, 'M9Cam_3.50_AMAZESIMD.apk'
    stage, parent = patches / 'amazesimd350', '3.49-jpegperf'
elif jpeg349:
    version, code, filename = '3.49-jpegperf', 27349, 'M9Cam_3.49_JPEGPERF.apk'
    stage, parent = patches / 'jpegperf349', '3.48-jpegstore'
elif jpeg348:
    version, code, filename = '3.48-jpegstore', 27348, 'M9Cam_3.48_JPEGSTORE.apk'
    stage, parent = patches / 'jpegstore348', '3.47-jpegperf'
elif jpeg347:
    version, code, filename = '3.47-jpegperf', 27347, 'M9Cam_3.47_JPEGPERF.apk'
    stage, parent = patches / 'jpegperf347', '3.46-jpegperf'
elif jpegperf:
    version, code, filename = '3.46-jpegperf', 27346, 'M9Cam_3.46_JPEGPERF.apk'
    stage, parent = patches / 'jpegperf346', '3.45-performance'
elif integrated:
    version, code, filename = '3.45-performance', 27345, 'M9Cam_3.45_Performance.apk'
    stage, parent = patches / 'performance345', '3.44-lensfalloff'
else:
    version, code, filename = '3.43-exactperf1a', 27343, 'M9Cam_3.43_EXACTPERF1A.apk'
    stage, parent = here, '3.42-facehighlight1b'
rebuilt_libs = ('libm9color.so', 'libm9dngnoise.so', 'libdngCreator.so')
if version_number(version) >= 491:
    # MONORUNS491 is the first change to the Monochrom library since 3.13: ship the one just built.
    rebuilt_libs += ('libmonocolor.so',)

provenance = json.loads((out / 'NATIVE_PROVENANCE.json').read_text())
assert provenance['status'] == 'PASS', 'Native provenance gate has not passed'
assert scope['status'] == 'STAGED_FOR_ANDROID_BUILD' and scope['version'] == version
assert scope['parent'] == parent
assert scope['sourceHashes'] == json.loads((stage / 'source-hashes.json').read_text())
for path, hashes in scope['sourceHashes'].items():
    file = root / path
    if hashes['after'] is None:
        assert not file.exists(), path
    else:
        assert sha(file.read_bytes()) == hashes['after'], path
assert built.is_file() and (root / 'key/PcamLeak.jks').is_file()

manifest = json.loads((baseline_dir / 'sha256.json').read_text())
native_names = {n for n in manifest if n.startswith('lib/')}
asset_names = {n for n in manifest if n.startswith('assets/')}
assert len(native_names) == 37 and len(asset_names) == 301
rebuilt = {f'lib/{abi}/{lib}' for abi in ('arm64-v8a', 'armeabi-v7a') for lib in rebuilt_libs}
assert rebuilt <= native_names
native_overrides = {}
for abi in ('arm64-v8a', 'armeabi-v7a'):
    with tarfile.open(baseline_dir / (abi + '.tar.xz'), 'r:xz') as archive:
        for member in archive:
            assert member.isfile() and member.name in native_names
            payload = archive.extractfile(member).read()
            assert sha(payload) == manifest[member.name], member.name
            if member.name not in rebuilt:
                native_overrides[member.name] = payload
model = root / 'app/src/main/assets/rtm_animal_fp16.tflite'
expected_model = (patches / 'focusanimaleye1a/MODEL_SHA256.txt').read_text().split()[0]
assert sha(model.read_bytes()) == expected_model

signing = lambda n: n == 'META-INF/MANIFEST.MF' or n.startswith('META-INF/') and n.endswith(('.RSA', '.DSA', '.EC', '.SF'))
signer = ['java', '-jar', str(bt / 'lib/apksigner.jar')]
unsigned, aligned, final = out / 'unsigned.apk', out / 'aligned.apk', out / filename
expected, rebuilt_hashes = {}, {}
with zipfile.ZipFile(built) as new, zipfile.ZipFile(unsigned, 'w') as dst:
    assert new.testzip() is None
    new_names = set(new.namelist())
    assert len(new_names) == len(new.infolist()), 'Duplicate APK entries'
    assert rebuilt <= new_names, 'Gradle APK lacks a rebuilt library'
    extra_assets = {'assets/face_detection_yunet.onnx', 'assets/YUNET_LICENSE.txt'}
    scene_assets = {'assets/person_head.onnx', 'assets/PERSON_HEAD_MODEL.md'}
    species_assets = {'assets/pet_species_mobilenet_v2.tflite', 'assets/PET_SPECIES_LICENSE.txt', 'assets/PET_SPECIES_MODEL.md'}
    for stage, names in (('headpair1a', extra_assets), ('headcontinuity1a', scene_assets), ('petlabel1a', species_assets)):
        hashes = json.loads((patches / stage / 'source-hashes.json').read_text())
        for name in names:
            assert sha(new.read(name)) == hashes['app/src/main/' + name]['after'], name
    # A non-debuggable variant also packages the AndroidX ART baseline profile. It lets
    # Android precompile hot library code at install; it contains no app resources.
    profile_assets = {'assets/dexopt/baseline.prof', 'assets/dexopt/baseline.profm'}
    actual_assets = {n for n in new_names if n.startswith('assets/') and not n.endswith('/')}
    required_assets = asset_names | extra_assets | scene_assets | species_assets
    port_natives = set()
    if version_number(scope['version']) >= 373:
        # Verify the isolated M10-R port additions while retaining every existing camera/model gate.
        port_stage = json.loads((patches / 'm10rcamera373/source-hashes.json').read_text())
        if version_number(scope['version']) >= 481:
            # WHITEFIX481 adds the white fix's two red numbers to the lens table, WHITEFIX482 sets
            # them again, M10RPHONECOLOUR519 adds the lens's measured colours, and LENSMODEL525 its model. The stage being packaged pins the table when it changes it; otherwise the
            # last stage that did stands.
            table = 'app/src/main/assets/m10r_wbselector3y/peer_stream_profiles.json'
            last = ('evencorners545' if version_number(scope['version']) >= 545
                    else 'evencolour538' if version_number(scope['version']) >= 538
                    else 'lenscolour525' if version_number(scope['version']) >= 525
                    else 'lenscolour519' if version_number(scope['version']) >= 519
                    else 'm10rwhitedaylight482' if version_number(scope['version']) >= 482 else 'm10rwhitefix481')
            port_stage[table]['after'] = scope['sourceHashes'].get(table, json.loads(
                (patches / last / 'source-hashes.json').read_text())[table])['after']
        for path, pins in port_stage.items():
            if path.startswith('app/src/main/assets/') and pins['before'] is None:
                name = path.removeprefix('app/src/main/')
                assert sha(new.read(name)) == pins['after'], name
                required_assets.add(name)
        port_natives = {f'lib/{abi}/libm10r{name}.so'
                        for abi in ('arm64-v8a', 'armeabi-v7a')
                        for name in ('amaze','colour3h','colour3i','exposureprep','firmwareshadow',
                                     'jpeg170','perspective175','saturation159','tungsten3j')}
        assert port_natives <= new_names, sorted(port_natives - new_names)
        for abi in ('arm64-v8a', 'armeabi-v7a'):
            for library, symbol in (('jpeg170', b'M10RNativeRenderer_nativeProcessTile'),
                                    ('amaze', b'M10RAmaze'), ('perspective175', b'M10RPerspectiveJpeg')):
                assert symbol in new.read(f'lib/{abi}/libm10r{library}.so'), (abi, library, symbol)
            if version_number(version) >= 486:
                # M10RVECTOR486: the phone's arm64 library carries the vector AMaZE; 32-bit ARM keeps the scalar path.
                vector = b'M10RVECTOR486_PORTABLE_VECTOR' in new.read(f'lib/{abi}/libm10ramaze.so')
                assert vector == (abi == 'arm64-v8a'), (abi, 'libm10ramaze.so', vector)
            if version_number(version) >= 496:
                # M10RONEPASS496: without this entry every photo would silently take the slower band route.
                assert b'M10RAmaze1A_nativeDevelop496' in new.read(f'lib/{abi}/libm10ramaze.so'), abi
            if version_number(version) >= 506:
                # M10RSKINLOOK506: the one-pass photo with the look, and the step for everything else.
                assert b'M10RAmaze1A_nativeDevelop506' in new.read(f'lib/{abi}/libm10ramaze.so'), abi
                assert b'M10RSkinLook506_nativeApply' in new.read(f'lib/{abi}/libm10rjpeg170.so'), abi
            if version_number(version) >= 497:
                # M9ONEPASS497: likewise the M9 photo and its three separate steps.
                assert b'M9ColourTrial1C_renderWholeNative' in new.read(f'lib/{abi}/libm9color.so'), abi
            if version_number(version) >= 515:
                # COLOURSPECKLE515: each colour mode finds the step in the library it has loaded.
                for library in ('m9color', 'm10rjpeg170'):
                    assert b'ColourSpeckle515_nativeClean' in new.read(f'lib/{abi}/lib{library}.so'), (abi, library)
            if version_number(version) >= 516:
                # MONOGRAIN516: Monochrom mode finds the step in the library it has loaded.
                assert b'MonoGrain516_nativeSoften' in new.read(f'lib/{abi}/libmonocolor.so'), abi
    if version_number(version) >= 529:
        # SHAREDLENS529: the lens matches that come with the app. A stage that changes them pins them.
        name = 'assets/lenses/shared529.json'
        assert sha(new.read(name)) == scope['sourceHashes'].get('app/src/main/' + name, json.loads(
            (patches / 'sharedlens529/source-hashes.json').read_text())['app/src/main/' + name])['after'], name
        lenses = json.loads(new.read(name))
        assert lenses['format'] == 'm9cam-lens-matches' and lenses['version'] == 1 and isinstance(lenses['matches'], list)
        required_assets.add(name)
    unexpected, missing = actual_assets - required_assets - profile_assets, required_assets - actual_assets
    assert not unexpected and not missing, f'Asset set changed: unexpected={sorted(unexpected)} missing={sorted(missing)}'
    packaged_profile_assets = sorted(actual_assets & profile_assets)
    assert {n for n in new_names if n.startswith('lib/') and n.endswith('.so')} <= (native_names | port_natives)
    for info in new.infolist():
        name = info.filename
        if signing(name):
            continue
        payload = native_overrides[name] if name in native_overrides else new.read(name)
        expected[name] = sha(payload)
        if name in rebuilt:
            rebuilt_hashes[name] = expected[name]
            assert expected[name] == provenance['rebuiltCandidateSha256'][name], name
        dst.writestr(copy.copy(info), payload)
    for name in sorted(native_names - new_names):
        assert name not in rebuilt
        payload = native_overrides[name]
        expected[name] = sha(payload)
        dst.writestr(zipfile.ZipInfo(name), payload, compress_type=zipfile.ZIP_STORED)
    preview_shader = 'assets/shaders/preview/main_fs.glsl'
    if integrated:
        # The released 3.44 shader is the only optical asset changed since the native baseline.
        assert expected[preview_shader] == sha((root / 'app/src/main' / preview_shader).read_bytes())
        # 4.15 added the M9 white balance presets; 4.18 adds the optional golden browns turn;
        # 4.23 adds the optional oranges turn; 4.29 halves the golden browns turn;
        # 4.71 removes the preview's black floor on the display draw (uM9Floor471);
        # 4.74 adds the daylight yellow lift (uM9YellowLift468);
        # 5.21 lets that lift start earlier (uM9YellowReach521);
        # 5.24 takes the Tungsten guard out (uM9Tungsten2A);
        # 5.51 lifts the shadows in the M9+ viewfinder (uM9Lift551), 0 for every other camera.
        shader_hash = ('4476f46256e39ce5706ca1cc28c613999d3f51207670a1120a395a82c2d5579d'
                       if version_number(version) >= 551 else
                       '3b8b576027841bec41aa75e749916f5ff36282e1691566ed73ef35af1fe87d75'
                       if version_number(version) >= 524 else
                       'bc7907b9aca6baca14ed96c5a0c8924c38ebba4fb47daf6b84bc16c2d8e440fb'
                       if version_number(version) >= 521 else
                       '66c2823421fc096d9179b5ea57716a5b1987664fe2c9c650db1f83f38d9d37a8'
                       if version_number(version) >= 474 else
                       'd72f34d390b204176e21d72499419b899f8d724def84b106c7422f95e565b9b7'
                       if version_number(version) >= 471 else
                       'c801ba3dd0f5f5b636ae4bc726fe3f5079f9b6f8d7354763fce6d0b6c3695215'
                       if version_number(version) >= 429 else
                       '26454120f8e493c60ed74cf6ba14c4bfa8045e0cb309d719994e1274db6056b9'
                       if version_number(version) >= 423 else
                       '4c0ea2c2e2cefeec92cfe63c68a8aa55e40b3715e5496c047347320f514e378d'
                       if version_number(version) >= 418 else
                       '20aef985323eea03015506fef1f48ace444b2b2a60f34626340f05490fbbc43a'
                       if version_number(version) >= 415 else '40f0123d6cf5a00df07ef4c06154cdd0429d639d43b09286148c298c0dd79231')
        assert expected[preview_shader] == shader_hash
    # 5.11 adds the colour filter (uMonoFilterShift511) to the Monochrom viewfinder's stand-in grey.
    mono_shader = 'assets/shaders/preview/monochrom_fs.glsl'
    if version_number(version) >= 511:
        assert expected[mono_shader] == 'fbd49ee637087f018a72124db28205077f736679dc99a01a84636c5d8dc0fd73'
    for name, digest in manifest.items():
        if name in rebuilt:
            assert expected.get(name) not in (None, digest), f'Rebuilt library unchanged: {name}'
        elif not (integrated and name == preview_shader or version_number(version) >= 511 and name == mono_shader):
            assert expected.get(name) == digest, f'Accepted APK payload changed: {name}'
    dex = b''.join(new.read(n) for n in new_names if n.endswith('.dex'))
    if integrated:
        for marker in ('M9DngPublication', 'M9SubjectMeterFrames', 'M9TargetFalloff1A'):
            assert marker.encode() in dex, marker
        # M9NOGUARD524: the Tungsten guard is gone.
        assert (b'M9TungstenGuardSettings' in dex) == (version_number(version) < 524), 'M9TungstenGuardSettings'
    if jpegperf:
        for marker in ('M9JPEGPERF346_GATE_ROWBANDS_EXACT', 'M9JpegOverlap346', 'jpegOverlapMode',
                       'JPEGPERF346_dynamic_rows', ('JPEGPERF349_bounded_rows_work_queue_42_row_floor' if jpeg349 else 'JPEGPERF347_bounded_rows_work_queue' if jpeg347 else 'JPEGPERF346_up_to_64_preloaded_bands_work_queue'),
                       '.jpegperf346', 'postRenderDiagnosticsElapsedMs'):
            assert marker.encode() in dex, marker
    if jpeg347:
        for marker in ('M9PendingJpeg', 'edgeGridSkippedForLockedExposure', 'JPEG encoder returned false'):
            assert marker.encode() in dex, marker
    if jpeg348:
        assert b'Unable to reserve JPEG in MediaStore' in dex
    if amaze350:
        for marker in ('M9AMAZESIMD350', 'amazeSimdPath'):
            assert marker.encode() in dex, marker
    if centre351:
        for marker in ('M9STEADYGATE351', 'M9CENTREMETER351', 'pref_m9_centre_metering', 'centreMetering351'):
            assert marker.encode() in dex, marker
    if settle352 and not cleanup360:
        assert b'pref_m9_settle_meter' in dex
    if settle352 and not memory353:
        for marker in ('M9SETTLEMETER352', 'settleMeter352', 'refreshing_while_moving'):
            assert marker.encode() in dex, marker
    if memory353 and not cleanup360:
        for marker in ('meterMemory353', 'settled_after_pan', 'light_changed',
                       'refresh_during_pan', 'AE hold', 'settleAcquireCount'):
            assert marker.encode() in dex, marker
        # The memory's own revision; its settings and plan diagnostics keep M9METERMEMORY353.
        assert (b'M9STEADYSETTLE354' in dex) == (version == '3.54-steadysettle'), 'steady-settle revision'
        assert b'M9METERMEMORY353' in dex
    if steady354 and not cleanup360:
        for marker in ('settledTurnDeg', 'windowTurnDeg'):
            assert marker.encode() in dex, marker
        assert b'settledDegPerSec' not in dex, 'the 3.53 speed-based settle must be gone'
    if quick355 and not cleanup360:
        for marker in ('M9QUICKHOLD355', 'steady_aim', 'settled_reading', 'lastEngageReason'):
            assert marker.encode() in dex, marker
    if cleanup360:
        for gone in ('pref_m9_settle_meter', 'M9METERMEMORY353', 'M9SETTLEMETER352', 'M9QUICKHOLD355',
                     'meterMemory353', 'settled_after_pan', 'refresh_during_pan', 'settleAcquireCount',
                     'settledTurnDeg', 'steady_aim', 'AE hold'):
            assert gone.encode() not in dex, f'removed settle-then-meter marker still present: {gone}'
        for marker in ('M9STEADYGATE351', 'steadyGateEnabled', 'meterTiming356'):
            assert marker.encode() in dex, marker
    if zoom361:
        for marker in ('M9ZOOM361', 'pref_m9_digital_zoom', 'digitalZoom361', 'visible_centred_crop'):
            assert marker.encode() in dex, marker
    if hold362:
        for marker in ('dragToProgress', 'setHoldListener', 'onHoldStart', 'onHoldDrag', 'sameButtons'):
            assert marker.encode() in dex, marker
    if wheel363:
        for marker in ('M9ZoomWheelView', 'M9ZoomWheelScale', 'pref_m9_zoom_wheel', 'pref_m9_zoom_wheel_labels',
                       'zoomToPreset', 'm9-zoom-preset', 'setDigitalPreset'):
            assert marker.encode() in dex, marker
    if pill364:
        for marker in ('setZoomIndicatorSuppressed', 'isSuppressedByWheel', 'suppressZoomIndicator'):
            assert marker.encode() in dex, marker
    if picker365:
        for marker in ('M9CameraPicker', 'M9PickerState', 'M9PickerTones'):
            assert marker.encode() in dex, marker
    if meta368:
        # 3.68: zoomed photos record their framing in EXIF and in the colour DNG's DefaultCrop.
        for marker in ('M9ZoomMetadata368', 'embedDefaultCropInPlace', 'M9DNGCROP368', 'dngCrop368'):
            assert marker.encode() in dex, marker
    if registry370:
        # 3.70: the cameras are defined in one registry (M9 and Monochrom so far).
        for marker in ('CameraPorts', 'CameraPort', 'CAMREGISTRY370'):
            assert marker.encode() in dex, marker
    if timing356:
        for marker in ('pref_m9_meter_timing', 'meterTiming356', 'M9 meter', 'deadbandHolds', '4:2:1:1'):
            assert marker.encode() in dex, marker
        assert (b'M9METERTIMING356' in dex) == (version == '3.56-metertiming'), 'meter-timing revision'
    if recover357:
        for marker in ('bigChanges', 'alignHeldUnsettled', 'bigChangeEv'):
            assert marker.encode() in dex, marker
        assert (b'M9METERTIMING357' in dex) == (version == '3.57-fastrecover'), 'fast-recover revision'
        assert b'refreshing_while_moving' not in dex, 'the 3.52 motion hold must be gone'
    if mono358:
        for marker in ('M9METERTIMING358', 'meterTiming358', '+m9_meter_timing'):
            assert marker.encode() in dex, marker
    if autoiso359:
        for marker in ('M9AUTOISORULE359', 'pref_m9_auto_iso_rule', 'm9_auto_iso_rule:', 'autoIsoRule359',
                       'iso_raised_for_slowest_speed', 'slowest_speed_exceeded_at_iso_max', 'm9AutoIsoRule359'):
            assert marker.encode() in dex, marker
    if jpeg349:
        for marker in ('M9JPEGPERF349_UNSYNCHRONIZED_64K_READER', 'JPEGPERF349_jpeg_encode_thread',
                       'mediaStoreReserveElapsedMs', 'indexedByMediaStore'):
            assert marker.encode() in dex, marker
    if version_number(version) >= 395:
        for marker in (b'M9PHASENOISE395', b'M9CHROMAPREP395'):
            assert marker in dex, marker
    else:
        assert b'M9PHASENOISEPERF1D_DYNAMIC_EXACT' in dex
    if version_number(version) >= 396:
        assert b'm9cam.m10r.primary_timing.v1' in dex, 'M10-R timing exporter missing'
    if version_number(version) >= 413:
        # 4.13: M9 colour meter timing matches the plan once the phone's AE settles.
        for marker in (b'M9METERLEVEL413', b'settleRealigns', b'realignOnSettle'):
            assert marker in dex, marker
    if version_number(version) >= 414:
        # 4.14: the live M9 colour reading is moved into the photo renderer's terms.
        for marker in (b'M9LIVEBIAS414', b'liveBiasEv', b'photoMedianOffsetEv'):
            assert marker in dex, marker
    if version_number(version) >= 415:
        for marker in (b'pref_m9_white_balance', b'FLUORESCENT_1', b'FLUORESCENT_2', b'm9WhiteBalance'):
            assert marker in dex, marker
    if version_number(version) >= 416:
        # 4.16: optional M9 data-sheet sensor colour test, off by default.
        # 4.28 makes it always on and removes its switch.
        for marker in ((b'M9DATASHEET416', b'm9DataSheetColour416') if version_number(version) >= 428
                       else (b'pref_m9_datasheet_colour', b'M9DATASHEET416', b'm9DataSheetColour416')):
            assert marker in dex, marker
    if version_number(version) >= 417:
        # 4.17: optional M10-R chart colour test, off by default.
        # 4.30 makes it always on and removes its switch.
        for marker in ((b'M10RCHARTCOLOUR417', b'm10rChartColour417') if version_number(version) >= 430
                       else (b'pref_m10r_chart_colour', b'M10RCHARTCOLOUR417', b'm10rChartColour417')):
            assert marker in dex, marker
    if version_number(version) >= 418:
        # 4.18: optional M9 golden-browns test, off by default.
        # 4.28 makes it always on and removes its switch.
        for marker in ((b'M9GOLDENBROWNS418', b'm9GoldenBrowns418') if version_number(version) >= 428
                       else (b'pref_m9_golden_browns', b'M9GOLDENBROWNS418', b'm9GoldenBrowns418')):
            assert marker in dex, marker
    if version_number(version) >= 419:
        # 4.19: optional M9 lamp-white test, off by default. The live-view shader is unchanged.
        # 4.20 bumps the revision string to M9LAMPWHITE420 (checked below).
        for marker in ((b'pref_m9_lamp_white', b'M9LAMPWHITE419', b'm9LampWhite419') if version_number(version) == 419
                       else (b'pref_m9_lamp_white', b'm9LampWhite419')):
            assert marker in dex, marker
    if version_number(version) >= 420:
        # 4.20: the lamp white follows the M9's measured fade and keeps bright scenes on the phone's white.
        # M9WARMLIMIT540: the greys only judge the brightness and the green lean from 5.40 on.
        for marker in (b'M9LAMPWHITE420', b'sceneEv100'):
            assert marker in dex, marker
        assert (b'bright_scene_phone_white' in dex) == (version_number(version) < 540), 'bright_scene_phone_white'
    if version_number(version) >= 421:
        # 4.21: optional M9 Kelvin table for manual Kelvin white balance, off by default.
        for marker in (b'pref_m9_kelvin_table', b'M9KELVINTABLE421', b'm9KelvinTable421'):
            assert marker in dex, marker
    if version_number(version) >= 422:
        # 4.22: optional learned phone tint correction for presets and Kelvin values, off by default.
        # 4.27 removes its switch (the correction is always applied).
        for marker in ((b'M9PHONETINT422', b'm9PhoneTint422') if version_number(version) >= 427
                       else (b'pref_m9_phone_tint', b'M9PHONETINT422', b'm9PhoneTint422')):
            assert marker in dex, marker
    if version_number(version) >= 423:
        # 4.23: optional M9 oranges turn, off by default.
        # 4.28 makes it always on and removes its switch.
        for marker in ((b'M9ORANGES423', b'm9Oranges423') if version_number(version) >= 428
                       else (b'pref_m9_oranges', b'M9ORANGES423', b'm9Oranges423')):
            assert marker in dex, marker
    if version_number(version) >= 424:
        # 4.24: optional M9 auto white estimator (firmware 1.216), off by default.
        for marker in (b'pref_m9_auto_white', b'M9AUTOWHITE424', b'm9AutoWhite424'):
            assert marker in dex, marker
    if version_number(version) >= 425:
        # 4.25: lamp white self-check (up to 5.39), and a one-time return to auto white with the lamp white on.
        assert b'm9_auto_set425' in dex
        for marker in (b'M9LAMPCHECK425', b'estimate_cooler_than_phone', b'selfCheck425'):
            assert (marker in dex) == (version_number(version) < 540), marker
    if version_number(version) >= 426:
        # 4.26: auto white chosen by the scene (lamp white, M9 estimator, phone white); no switches.
        for marker in (b'M9SCENEWHITE426', b'm9SceneWhite426', b'm9Share'):
            assert marker in dex, marker
    if version_number(version) >= 427:
        # 4.27: phone tint always applied to presets and Kelvin values, from three readings; no switch.
        for marker in (b'M9PHONETINT427', b'minSamples'):
            assert marker in dex, marker
    if version_number(version) >= 428:
        # 4.28: M9 sensor colour, golden browns and oranges always on; their switches removed.
        for marker in (b'M9LOOKFIXED428', b'm9LookRevision'):
            assert marker in dex, marker
    if version_number(version) >= 429:
        # 4.29: golden browns at half strength (7 degrees) in the photo, fallback and live view.
        for marker in (b'M9GOLDENHALF429', b'm9GoldenBrownsStrength', b'm9GoldenBrownsDegrees'):
            assert marker in dex, marker
    if version_number(version) == 430:
        # 4.30: M10-R chart colour always on; its switch removed.
        for marker in (b'M10RLOOKFIXED430', b'm10rLookRevision'):
            assert marker in dex, marker
    if version_number(version) >= 431:
        # 4.31: M10-R chart colour never applied, no switch.
        for marker in (b'M10RCHARTOFF431', b'm10rLookRevision'):
            assert marker in dex, marker
    if version_number(version) >= 432:
        # 4.32: M9 lamp warmth refitted on neutral grey-card patches; up to 5.39.
        for marker in (b'M9LAMPWARMTH432', b'warmthRevision'):
            assert (marker in dex) == (version_number(version) < 540), marker
    if version_number(version) >= 433:
        # 4.33: Monochrom daylight grey weights fitted on two real M Monochrom charts.
        for marker in (b'MONOGREY433', b'monoGrey433'):
            assert marker in dex, marker
    if version_number(version) >= 434:
        # 4.34: Monochrom meter timing realigns to the plan when the phone's AE settles.
        for marker in (b'MONOMETERLEVEL434', b'levelRevision'):
            assert marker in dex, marker
    if version_number(version) >= 435:
        # 4.35: Monochrom meters centre-weighted like the M9 body.
        for marker in (b'MONOCENTREMETER435', b'centreMetering435'):
            assert marker in dex, marker
    if version_number(version) >= 437:
        for marker in (b'M10RSHADING437', b'lensShadingCrop437', b'applyDngParameters'):
            assert marker in dex, marker
    if version_number(version) >= 438:
        for marker in (b'PreviewZoom438', b'PinchZoom438', b'onWheelStep', b'nextStep'):
            assert marker in dex, marker
    if version_number(version) >= 440:
        for marker in (b'setStillTarget', b'nativeTarget', b'sweepZoom', b'needsZoomRedirect', b'selectNativeStop'):
            assert marker in dex, marker
    if version_number(version) >= 441:
        assert b'views/viewfinder/BlurTargetSize;' in dex, 'Missing shared viewfinder blur sizing'
    if version_number(version) >= 442:
        for marker in (b'gallery/compare/ComparisonSync;', b'followGesture', b'showCompareZoom'):
            assert marker in dex, marker
    if version_number(version) >= 443:
        for marker in (b'gallery/viewmodel/GalleryExif;', b'closeCameraForGallery', b'loadInitialMedia',
                       b'ExifDescriptionDecoder;', b'setLoadingPreview', b'preloadNeighbors'):
            assert marker in dex, marker
    if version_number(version) >= 444:
        for marker in (b'crash/CrashActivity;', b'crash/CrashReports;', b'crash/CrashFileProvider;',
                       b'M9RenderCrash1D;', b'CheckCrashReport', b'ShareCrashReport', b'lastNativeCrash'):
            assert marker in dex, marker
    if version_number(version) >= 445:
        for marker in (b'camera/M9Accent;', b'camera/M9AccentStrip;', b'setZoomAccent', b'setAccent'):
            assert marker in dex, marker
    if version_number(version) >= 446:
        for marker in (b'util/RecentLogBuffer;', b'util/log/LogBufferExport;', b'writeLogBuffer',
                       b'pref_share_recent_logs', b'shareRecentLogs'):
            assert marker in dex, marker
    if version.startswith(('4.46A-', '4.46B-')) or version_number(version) >= 448:
        assert b'Could not converge on interpolation factor' in dex
        for trace in (b'New interpolation factor: ', b'XYZ neutral color guess: ', b'CameraToXYZ chosen: '):
            assert trace not in dex, trace
    if version.startswith('4.46B-') or version_number(version) >= 448:
        assert b'com.particlesdevs.photoncamera.gallery.ui.GalleryActivityLauncher' in dex
        assert b'M9LIVEWYSIWYG1B_DISPLAYEDCAPTURELOCK exact displayed exposure' in dex
        for trace in (b'Dynamic AE Factor: ', b'ShutterPriorityCurve: energy='):
            assert trace not in dex, trace
    if version_number(version) >= 448:
        for marker in (b'capture/AdaptiveLensSwitch;', b'capture/LensSizeHints;', b'M9LENS448',
                       b'firstResultMs=', b'configuredMs='):
            assert marker in dex, marker
        assert b'Added custom resolution(' not in dex
    if version.startswith(('4.48A-', '4.48B-', '4.48C-', '4.48D-', '4.48E-', '4.48F-', '4.48G-', '4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'api/VendorRangeKeys;', b'capture/SessionAudit448A;', b'capture/PreviewRestore448A;',
                       b'M9LENS448A', b'configToSubmitMs=', b'submitToStartedMs=', b'startedToResultMs='):
            assert marker in dex, marker
    if version.startswith(('4.48B-', '4.48C-', '4.48D-', '4.48E-', '4.48F-', '4.48G-', '4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'capture/StillSweep448B;', b'capture/LensDraw448B;', b'm9/capture/LogicalRaw448B;',
                       b'M9LENS448B', b'firstDrawMs=', b'callbackLagMs=', b'multiRaw=', b'controlsMs='):
            assert marker in dex, marker
    if version.startswith(('4.48C-', '4.48D-', '4.48E-', '4.48F-', '4.48G-', '4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'M9LENS448C', b'directed=', b'afCancelMs=', b'idleRepeatMs=', b'configToDrawMs='):
            assert marker in dex, marker
    if version.startswith('4.48D-'):
        for marker in (b'M9LOGICAL448D', b'getStreamInfoForImageReader', b'pref_logical_raw_448d',
                       b'getPhysicalCameraTotalResults', b'ui/camera/LogicalRawDialog448D;', b'WRONG_RAW_LENS'):
            assert marker in dex, marker
    if version.startswith(('4.48E-', '4.48F-', '4.48G-', '4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        tag = ('M9PHYSICAL448' + version[4]).encode()
        for marker in (tag, b'ui/camera/PhysicalRawTrial448E;', b'ui/camera/PhysicalRawPlan448E;',
                       b'getPhysicalCameraTotalResults', b'setPhysicalCameraId', b'pref_logical_raw_448d',
                       b'NO_PHYSICAL_RESULT', b'WRONG_RAW_LENS', b'PREVIEW_UNCONFIRMED', b'bind physical='):
            assert marker in dex, marker
        assert b'ui/camera/LogicalRawTrial448D;' not in dex
    if version.startswith(('4.48F-', '4.48G-', '4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'ui/camera/SwitchCalibration448F;', b'calibrationStart', b'calibrationEnd',
                       b'switchFrom=', b'switchTo=', b'stepGapMs=', b'rawStop=', b'testZoom='):
            assert marker in dex, marker
    if version.startswith(('4.48G-', '4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'ui/camera/LiveZoom448G;', b'liveStart', b'liveSwitch', b'liveSettled', b'liveCheck',
                       b'liveSummary', b'liveLock', b'liveExit', b'firstMatchMs=', b'nativeMiss='):
            assert marker in dex, marker
    if version.startswith(('4.48H-', '4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'ui/camera/NativePreview448H;', b'directBind', b'directView', b'directFallback',
                       b'liveResume', b'inputToDrawMs=', b'overrideFrames=', b'physicalPair'):
            assert marker in dex, marker
    if version.startswith(('4.48I-', '4.48J-', '4.48K-')):
        for marker in (b'ui/camera/IndependentZoom448I;', b'getAvailablePhysicalCameraRequestKeys',
                       b'setPhysicalCameraKey', b'independentKeys', b'zoomRoute', b'independentRaw'):
            assert marker in dex, marker
    if version.startswith(('4.48J-', '4.48K-')):
        for marker in (b'M9RAW448J', b'M9LENS448J', b'crossingToDrawMs=', b'viewUpdates=', b'deferred50:'):
            assert marker in dex, marker
    if version.startswith('4.48K-'):
        for marker in (b'ui/camera/LiveFraming448K;', b'heldReturns=', b'M9RAW448K', b'sessionRestore=',
                       b'M9LENS448K', b'beforeTriggerMs=', b'triggerOnceMs=', b'afterTriggerMs='):
            assert marker in dex, marker
    if version_number(version) >= 457:
        for marker in (b'ui/camera/PreviewHandoff448L;', b'ui/camera/ZoomLayers448L;', b'outgoingCrop',
                       b'layerCommit', b'crossingToCommitMs=', b'issueToFirstStartMs=', b'issueToFirstResultMs=',
                       b'm10r/M10RDaylight456;', b'DAYLIGHT_BRIDGE_456', b'grid456', b'policy456', b'daylight456'):
            assert marker in dex, marker
    if version.startswith('4.57-'):
        assert b'M9PHYSICAL448L' in dex
    if version_number(version) >= 458:
        for marker in (b'm10r/M10RMixedLight458;', b'M10R_MIXEDLIGHT458', b'mixedLight458',
                       b'GRID_MIXED458 shift=', b' mixed458='):
            assert marker in dex, marker
    if version_number(version) >= 459:
        for marker in (b'm10r/M10RRange459;', b'M10R_RANGE459', b'rangeLimit459', b'INVALID_LIMIT'):
            assert marker in dex, marker
    if version_number(version) >= 460:
        for marker in (b'm10r/M10RCctDiagnostics;', b'M10R_CCT460', b'camera2CctProbe',
                       b'android.colorCorrection.colorTemperature', b'android.colorCorrection.colorTint',
                       b'PAIR_RECORDED', b'TINT_AT_LIMIT'):
            assert marker in dex, marker
    if version_number(version) >= 461:
        for marker in (b'm10r/M10RPreviewTrace461;', b'm10r/M10RPreviewTrial461;', b'M10R_PREVIEW461',
                       b'timing461', b'freshVotes', b'cubeBuilds', b'peakDifferenceStops'):
            assert marker in dex, marker
    if version_number(version) >= 462:
        for marker in (b'm10r/M10RCamera2C;', b'm10r/M10RRetryC;', b'm10r/M10ROptionC462;',
                       b'M10R_OPTION_C462', b'm10rOptionC462', b'retryDensity', b'retryDecision',
                       b'RAW_GRID_MISMATCH', b'retryDurationNs'):
            assert marker in dex, marker
    if version_number(version) >= 464:
        for marker in (b'm10r/M10RLeica464;', b'M10R_LEICA464', b'selectAcrossIrAll464',
                       b'presetOnlyIrStates', b'replacedStatus', b'DAYLIGHT_GAP_CENTRE'):
            assert marker in dex, marker
    if version_number(version) >= 486:
        assert b'amazePath486' in dex, 'amazePath486'
    if version_number(version) >= 487:
        # QUICKPREVIEW487 and JPEGSTRIPS487, with the OpenCV entry point the strips need.
        for marker in (b'm9/QuickPreview487;', b'M9_QUICKPREVIEW487', b'ui/camera/QuickPreviewController487;', b'quickPreview487',
                       b'processing/StripJpeg487;', b'JPEGSTRIPS487', b'jpegEncoder487', b'imencode_0'):
            assert marker in dex, marker
    if version_number(version) >= 488:
        # SWITCHSAVE488: both renderer queues take turns, and a settings restart waits for the photos.
        for marker in (b'capture/RenderTurn488;', b'SWITCHSAVE488', b'isStillCaptureActive', b'restartMustWait'):
            assert marker in dex, marker
    if version_number(version) >= 489:
        # COLOURRUNS489: the M9 photo's JSON names the code that rendered it.
        for marker in (b'nativeColourRuns', b'COLOURRUNS489'):
            assert marker in dex, marker
    if version_number(version) >= 490:
        # M10RRUNS490: the M10-R photo's JSON says how its rows were written.
        for marker in (b'nativeRuns490', b'M10RRUNS490', b'writeBand490'):
            assert marker in dex, marker
    if version_number(version) >= 491:
        # MONORUNS491: the Monochrom photo's JSON says that one pass rendered it.
        for marker in (b'monochrom/render/MonoRuns491;', b'renderMonochromeRuns491', b'MONORUNS491', b'onePassRender491',
                       b'monoDngStageElapsedMs'):
            assert marker in dex, marker
    if version_number(version) >= 492:
        # M9OVERLAP492 / M9STEPS492: the M9 photo's JSON says which route each step took.
        for marker in (b'm9/render/M9Steps492;', b'M9STEPS492', b'M9OVERLAP492', b'nativeSteps492', b'overlap492',
                       b'KMP_BLOCKTIME'):
            assert marker in dex, marker
    if version_number(version) >= 493:
        # DNGLOOK493: the M9 photo's JSON says how far its RAW opens to match the JPEG.
        for marker in (b'DNGLOOK493', b'openingPushEv'):
            assert marker in dex, marker
    if version_number(version) >= 494:
        # SHUTTER494: the photo's JSON says when each step between the press and the exposure finished.
        for marker in (b'capture/ShutterTiming494;', b'capture/StillPrep494;', b'SHUTTER494', b'shutter494',
                       b'preparedWhileFocusing', b'linearDngPublishing494'):
            assert marker in dex, marker
    if version_number(version) >= 495:
        # SAFPROBE495: one file name is asked for alone. PHONESTATE495: the photo's JSON says how warm and busy the phone was.
        for marker in (b'util/SafChildProbe495;', b'SAFPROBE495', b'publicConflictCheck495', b'one_name', b'whole_folder',
                       b'PHONESTATE495', b'phoneState495', b'lensPositionInPhoto'):
            assert marker in dex, marker
    if version_number(version) >= 496:
        # M10RONEPASS496: the photo in one pass over its tiles. M10RBESIDE496: RAW scaling and statistics beside the render.
        for marker in (b'm10r/M10RBeside496;', b'M10RBESIDE496', b'beside496', b'M10RONEPASS496', b'onePass496',
                       b'nativeDevelop496', b'eaEdgeStrips496'):
            assert marker in dex, marker
    if version_number(version) >= 497:
        # M9ONEPASS497: sharpening, colour preparation and colour of an M9 photo in one pass.
        for marker in (b'm9/render/M9SharpnessStage$Plan;', b'M9ONEPASS497', b'onePass497', b'renderWholeNative'):
            assert marker in dex, marker
    if version_number(version) >= 507:
        # M9GREENGREYS507: fewer greys are enough for the green cast switch in near darkness.
        for marker in (b'M9GREENGREYS507', b'greysRevision'):
            assert marker in dex, marker
    if version_number(version) >= 508:
        # M9VIEWFLOOR508: the viewfinder's black floor is found and taken out in near darkness too.
        for marker in (b'M9VIEWFLOOR508', b'previewBoostLastPanel', b'liveNearDark508'):
            assert marker in dex, marker
    if version_number(version) >= 509:
        # M9BESIDE509: M9's second noise step follows the demosaic down the photo.
        for marker in (b'M9BESIDE509', b'noiseStepFollowedTheDemosaic', b'besideDemosaic509'):
            assert marker in dex, marker
    if version_number(version) >= 510:
        # WHITE510: the M10-R's own white balance presets and colour temperatures.
        for marker in (b'm10r/M10RWhiteBalance510;', b'M10R_WHITE510_FIRMWARE_PRESETS', b'pref_m10r_white_balance',
                       b'leicaWhite510', b'LEICA_WHITE_510', b'FLUORESCENT_COOL', b'UNAVAILABLE_USED_AUTO'):
            assert marker in dex, marker
    if version_number(version) >= 511:
        # MONOFILTER511: colour filters in Monochrom mode, in place of the white balance dial.
        for marker in (b'monochrom/render/MonoFilter511;', b'MONOFILTER511', b'pref_mono_colour_filter', b'colourFilter511',
                       b'glassPassesFromNm'):
            assert marker in dex, marker
    if version_number(version) >= 512:
        # NEARDARK512: one brightness limit in near darkness, at every photo size.
        for marker in (b'm9/preview/NearDark512;', b'NEARDARK512', b'nearDark512', b'heldBackEv512', b'answerLimited512'):
            assert marker in dex, marker
    if version_number(version) >= 513:
        # LIVEWHITE513: the M10-R live view keeps its look when a camera record does not confirm Auto white balance.
        for marker in (b'm10r/M10RLiveRecords513;', b'M10R_LIVERECORDS513', b'liveRecords513', b'capture/FocusReadout513;', b'keeps513'):
            assert marker in dex, marker
    if version_number(version) >= 514:
        # PRESETLIGHT514: an M10-R preset converts the phone's RAW in the light that is there.
        for marker in (b'm10r/M10RPreviewColour1A$Light514;', b'M10R_PRESETLIGHT514_PHONE_WHITE', b'light514', b'underLight514',
                       b'NO_PHONE_WHITE', b'UNUSABLE_LIGHT', b'lightKelvin'):
            assert marker in dex, marker
    if version_number(version) >= 515:
        # COLOURSPECKLE515: M9 and M10-R photos without colour speckle, with a switch.
        for marker in (b'processing/ColourSpeckle515;', b'COLOURSPECKLE515', b'pref_colour_speckle515', b'colourSpeckle515'):
            assert marker in dex, marker
    if version_number(version) >= 516:
        # MONOGRAIN516: softer grain in Monochrom JPEGs, for those who switch it on.
        for marker in (b'monochrom/render/MonoGrain516;', b'MONOGRAIN516', b'pref_mono_soft_grain516', b'monoGrain516'):
            assert marker in dex, marker
    if version_number(version) >= 517:
        # LENS517: a lens nobody registered takes its M10-R translation from the light of each photo.
        for marker in (b'm10r/M10RLens517;', b'M10R_LENS517', b'this_frame_517', b'nearPhone517'):
            assert marker in dex, marker
    if version_number(version) >= 518:
        # M9PRESETLIGHT518 and M9LAMPCEILING518: M9 presets in the light that is there, and a limit on lamp readings.
        for marker in (b'm9/M9PresetLight518;', b'M9PRESETLIGHT518', b'm10r/M10RLensReading518;', b'MEASURED_LENS'):
            assert marker in dex, marker
        assert (b'M9LAMPCEILING518' in dex) == (version_number(version) < 540), 'M9LAMPCEILING518'
    if version_number(version) >= 519:
        # M10RPHONECOLOUR519: a measured lens's own colour error taken out of M10-R mode, with a switch that starts off up to 5.24.
        for marker in (b'm10r/M10RPhoneColour519;', b'M10RPHONECOLOUR519', b'measuredLens'):
            assert marker in dex, marker
        assert (b'pref_m10r_phone_colour519' in dex) == (version_number(version) < 525), 'pref_m10r_phone_colour519'
        registry = json.loads(new.read('assets/m10r_wbselector3y/peer_stream_profiles.json'))
        assert '"phoneColour519"' in json.dumps(registry), 'the lens registry has no measured colours'
    if version_number(version) >= 521:
        # M9PHONECOLOUR521: a measured lens's colour error and lamp reading in M9 mode, off unless switched on up to 5.22.
        assert b'pref_m9_phone_colour521' in dex and b'M9PHONECOLOUR521' in dex and b'setYellowReach521' in dex
    if version_number(version) >= 522:
        # M9TRUELIGHT522: with that switch on, the M9 steps get the light that is there in daylight too.
        assert b'M9TRUELIGHT522' in dex
    if version_number(version) >= 523:
        # M9TRUEDEFAULT523: that is on and the Tungsten guard off by default, under names that no phone has stored yet.
        assert b'pref_m9_phone_colour521_v523' in dex
        for marker in (b'M9LAMPDAYLIGHT523', b'daylight_by_measured_lens'):
            assert (marker in dex) == (version_number(version) < 540), marker
        assert (b'pref_m9_tungsten_guard' in dex) == (version_number(version) < 524), 'pref_m9_tungsten_guard'
    if version_number(version) >= 525:
        # LENSCOLOUR525: one correction for all three modes, for every phone of a measured model, and an estimate for other lenses.
        for marker in (b'lens/LensColour525;', b'LENSCOLOUR525', b'LENSMODEL525_V1', b'pref_lens_estimate525', b'SAME_MODEL'):
            assert marker in dex, marker
        assert all(entry.get('modelFingerprint') for entry in registry.values()), 'the lens registry has no model'
    if version_number(version) >= 526:
        # LENSMATCH526: a lens is matched to another one from two photos of the same thing, for all three modes.
        for marker in (b'lens/LensMatch526;', b'lens/LensMatchSession526;', b'lens/LensMatcher526;', b'lens/LensLineup526;', b'LENSMATCH526', b'pref_lens_match526',
                       b'MATCHED_LENS'):
            assert marker in dex, marker
    if version_number(version) >= 527:
        # LENSEVEN527: a match also evens out the lens's automatic white and what the M9 meter reads through it.
        for marker in (b'lens/LensEven527;', b'LENSEVEN527', b'lensOverReadEv527', b'whiteStep527'):
            assert marker in dex, marker
    if version_number(version) >= 528:
        # M10RMETER528: M10-R Auto on a meter of its own, settled by the photo's RAW.
        for marker in (b'm10r/M10RMeter528;', b'M10RMETER528', b'pref_m10r_meter528', b'wantedRawLevel'):
            assert marker in dex, marker
    if version_number(version) >= 529:
        # SHAREDLENS529: lens matches as files, from other owners or with the app.
        for marker in (b'lens/LensShared529;', b'lens/LensRoster529;', b'ui/settings/LensShareView529;', b'SHAREDLENS529', b'm9cam-lens-matches', b'whiteOff'):
            assert marker in dex, marker
    if version_number(version) >= 530:
        # LENSSETUP530: all lenses matched after one tap, from the settings.
        for marker in (b'lens/LensSetup530;', b'lens/LensSetupRunner530;', b'lens/LensSetupSettings530;', b'capture/LensSetupRig530;',
                       b'ui/camera/LensSetupScreen530;', b'ui/settings/LensesDialog530;', b'LENSSETUP530', b'pref_lenses530', b'lens_setup530_before'):
            assert marker in dex, marker
    if version_number(version) >= 531:
        # PLAINTHINGS531: patches of several colours count, and the answer names the colours to add.
        for marker in (b'TOO_LITTLE_ALIKE', b'LensMatchSession526$Family;', b'lens/LensMatcher526$Patches;'):
            assert marker in dex, marker
    if version_number(version) >= 532:
        # ONBOARDING532: a camera to pick, three tips and a help page, and permissions asked for where they are needed.
        for marker in (b'onboarding/Onboarding532;', b'onboarding/Permissions532;', b'onboarding/FolderAccess532;', b'ui/camera/PickCamera532;',
                       b'ui/camera/Tips532;', b'ui/settings/HelpDialog532;', b'ONBOARDING532', b'pref_help532'):
            assert marker in dex, marker
    if version_number(version) >= 533:
        # OWNWHITE533: a lens whose automatic white is off is matched, and only its white is left alone.
        for marker in (b'lens/LensMatchSession526$Compared;', b'whiteApart533', b'whiteEvened'):
            assert marker in dex, marker
    if version_number(version) >= 534:
        # ENOUGHLIGHT534: a photo with too little light is told from others, and the setup asks for more.
        for marker in (b'lens/LensLight534;', b'lens/LensPicture526$Noise;', b'TOO_DARK', b'clearness534'):
            assert marker in dex, marker
    if version_number(version) >= 535:
        # KEEPSLIGHT535: a matched telephoto keeps the light that a wider lens read just before.
        for marker in (b'lens/LensKeepsLight535;', b'KEEPSLIGHT535', b'FAR_FROM_ITS_OWN_READING', b'light535'):
            assert marker in dex, marker
    if version_number(version) >= 536:
        # METERANSWER536: M9 photos get what the M9's meter asks for. KEEPSWHITE536: a telephoto keeps the finished white, too.
        for marker in (b'METERANSWER536', b'followsMeterAnswer536', b'KEEPSWHITE536', b'lens/LensKeepsLight535$Finished;', b'kept536'):
            assert marker in dex, marker
    if version_number(version) >= 537:
        # SAMEVIEW537: a matched telephoto tells daylight from lamps by what both lenses show. TOGETHER537: a match weighs every colour, in both lights.
        for marker in (b'lens/LensSameView537;', b'SAMEVIEW537', b'sameView537', b'together537', b'numbersBefore537', b'lightKelvin537'):
            assert marker in dex, marker
    if version_number(version) >= 538:
        # EVENCOLOUR538: what a scene adds to the colours of the phone's lens shading map is taken out, by what that lens's maps have in common.
        for marker in (b'lens/LensShade538;', b'EVENCOLOUR538', b'lens_shade538', b'usualShade538', b'evenColour538'):
            assert marker in dex, marker
        assert b'"usualShade538"' in new.read('assets/m10r_wbselector3y/peer_stream_profiles.json'), 'usualShade538'
    if version_number(version) >= 539:
        # VIEWSHADE539: the viewfinder teaches a lens's usual map as well.
        for marker in (b'lens/LensShadeView539;', b'VIEWSHADE539', b'lens_shade_view539', b'viewfinder539'):
            assert marker in dex, marker
    if version_number(version) >= 540:
        # M9WARMLIMIT540: M9 Auto stays neutral up to the M9's own limit for warm light, on every lens; it replaces the lamp warmth above.
        for marker in (b'm9/render/M9WarmLimit540;', b'M9WARMLIMIT540', b'warmLimit540', b'held_at_the_limit', b'greys_read'):
            assert marker in dex, marker
    if version_number(version) >= 541:
        # WIDEKEEPS541: a matched lens of any length keeps the light another one read; only telephotos have the match's step of the white.
        assert b'telephoto541' in dex
    if version_number(version) >= 543:
        # ADDEDUP543: the tries of a lens add up. ASKLIGHT543: the owner says whether it is daylight or lamp light.
        assert b'LENSTRIES543' in dex
        assert b'daylight543' in dex
    if version_number(version) >= 544:
        # KEEPEXPOSURE544: a switch, off by default. BYCOLOUR544: the speckle step of both colour modes, named in the photo's record.
        assert b'KEEPEXPOSURE544' in dex
        assert b'pref_keep_exposure544' in dex
        assert b'BYCOLOUR544' in dex
    if version_number(version) >= 547:
        # ONELIGHT547: no switch. A lens matched in one light only works out the other one from it.
        assert b'lens/LensOneLight547;' in dex
        assert b'ONELIGHT547' in dex
        assert b'oneLight547' in dex
    if version_number(version) >= 548:
        # OTHERPHONES548: the front camera's own name, and what a phone may leave out of its calibration.
        assert b'api/CameraRoute548;' in dex and b'api/PhoneCalibration548;' in dex
        assert b'OTHERPHONES548' in dex
        assert b'opened_as548' in dex
    if version_number(version) >= 549:
        # NOBRANDS549: one RAW reader for every phone, and no shading map of another phone.
        assert b'capture/RawReader549;' in dex
        assert b'DETECTED FAKE GAINMAP' not in dex
    if version_number(version) >= 551:
        # M9PLUS551: a fourth camera, its range and white balance fine-tuning, and what its DNG says.
        assert dex.count(b'M9PLUS551') >= 1
        for text in (b'pref_m9plus_range', b'pref_m9plus_wb_warm', b'pref_m9plus_wb_pink', b'pref_m9plus_fine_tune', b'range551', b'rangeMapBytes551', b'cornerShare551'):
            assert text in dex, text
    if version_number(version) >= 550:
        # KEEPSWHITE550: no switch. What a photo's record says of it, and the viewfinder's.
        assert dex.count(b'KEEPSWHITE550') >= 1
        assert b'keepsWhite550' in dex and b'fromItsPhoto' in dex
    if version_number(version) >= 546:
        # SOONER546: no switch. What a photo's record says of it.
        assert b'sooner546' in dex
        assert b'brightness546' in dex
    if version_number(version) >= 545:
        # EVENCORNERS545: a switch, off by default, and the registered lens's full maps.
        assert b'EVENCORNERS545' in dex
        assert b'pref_even_corners545' in dex
        assert b'lens_corners545' in dex
        assert b'"fullShade545"' in new.read('assets/m10r_wbselector3y/peer_stream_profiles.json'), 'fullShade545'
    if version_number(version) >= 542:
        # OWNVIEW542: a viewfinder picture belongs to the lens that took it. FIRSTREADING542: a photograph waits for the meter's first reading.
        assert b'OWNVIEW542' in dex
        assert b'firstReadingWait542' in dex
    if version_number(version) >= 520:
        # SKINDEFAULT520: M10RSKINLOOK506 starts off, under a name that no phone has stored yet.
        assert b'pref_m10r_skin_look506_v520' in dex
    if version_number(version) >= 506:
        # M10RSKINLOOK506: skin, reds and greens as a real M10-R's sensor records them, with a switch.
        for marker in (b'm10r/M10RSkinLook506;', b'm10r/M10RSkinTable506;', b'M10RSKINLOOK506', b'pref_m10r_skin_look506',
                       b'skinLook506', b'nativeDevelop506'):
            assert marker in dex, marker
    if version_number(version) >= 505:
        # M9GREENDARK505: the same switch may take out more in near darkness.
        for marker in (b'M9GREENDARK505', b'darkRevision'):
            assert marker in dex, marker
    if version_number(version) >= 504:
        # M9GREENLEAN504: a small green lean taken out of M9's Auto white in dim light, a test switch.
        for marker in (b'm9/render/M9GreenLean504;', b'M9GREENLEAN504', b'pref_m9_green_lean504', b'greenLean504', b'wouldRemoveStops'):
            assert marker in dex, marker
    if version_number(version) >= 503:
        # MONOM9METER503: Monochrom on the M9's meter, a test switch. FRESHREADING503, VIEWFINDERPAUSE503: M10-R's reading, M9 and M10-R's shutter.
        for marker in (b'monochrom/exposure/MonoM9Meter503;', b'MONOM9METER503', b'pref_mono_m9_meter503', b'drawnWith503',
                       b'capture/ViewfinderPause503;', b'viewfinderPause503', b'viewfinderResumed'):
            assert marker in dex, marker
    if version_number(version) >= 502:
        # FOCUSSTEADY502: no wait for the focus answer when the lens stands still. M10RTILES502: the noise step in tiles.
        for marker in (b'capture/FocusSteady502;', b'FOCUSSTEADY502', b'focusSteady502', b'control/GyroTurn502;', b'tiles502'):
            assert marker in dex, marker
    if version_number(version) >= 501:
        # PHONEBOOST501: what the phone brightens after the sensor, beyond 2x, is exposed in M10-R and Monochrom photos.
        for marker in (b'processing/parameters/PhoneBoost501;', b'PHONEBOOST501', b'phoneBoost501', b'phoneBoostCountedEv501'):
            assert marker in dex, marker
    if version_number(version) >= 500:
        # M9WRITEONCE500: M9 JPEGs are written once, with their details. M9AHEAD500: the light is estimated two ways at
        # once, and the meter's check runs meanwhile. M9PROCESSORUSE500: what each step used of the processor.
        for marker in (b'm9/render/M9JpegWrite500;', b'jpegExifWrittenWithPhoto500', b'M9WRITEONCE500_payload_with_exif',
                       b'M9-shrink-check', b'estimatesSideBySide500', b'm9/render/M9ProcessorUse500;', b'processorUse500'):
            assert marker in dex, marker
    if version_number(version) >= 499:
        # RAWSAVE499: a RAW is written around the camera's samples, with its look sampled meanwhile.
        # JPEGDETAILS499: M10-R JPEGs are written once, with their details.
        for marker in (b'processing/DngAround499;', b'processing/JpegDetails499;', b'RAWSAVE499', b'around_samples',
                       b'dngWriter499', b'dngLook499', b'detailsWritten'):
            assert marker in dex, marker
    if version_number(version) >= 498:
        # JPEGGREY498: a grey photo is compressed straight from its Bitmap, with its metadata in the file.
        for marker in (b'processing/GreyStrips498;', b'JPEGGREY498', b'greyStrips', b'jpegExifWrittenWithPhoto498',
                       b'measuredWithJpeg498', b'afterJpegElapsedMs498'):
            assert marker in dex, marker
    if version in ('4.85-m10r-white-balance', '4.86-faster-fullres', '4.87-quick-preview', '4.88-switch-while-saving',
                   '4.89-faster-m9-colour', '4.90-faster-m10r', '4.91-faster-monochrom', '4.92-faster-m9',
                   '4.93-raw-look-fix', '4.94-quicker-shutter', '4.95-quicker-raw-save',
                   '4.96-m10r-one-pass', '4.97-m9-one-pass', '4.98-monochrom-jpeg',
                   '4.99-m10r-raw-save', '5.00-m9-less-waiting', '5.01-dark-scene-exposure',
                   '5.02-focus-and-noise', '5.03-meter-and-shutter',
                   '5.04-green-cast', '5.05-green-in-the-dark', '5.06-m10r-skin',
                   '5.07-green-in-noise', '5.08-dark-viewfinder', '5.09-m9-side-by-side', '5.10-m10r-white-presets',
                   '5.11-mono-colour-filters', '5.12-near-dark-limit',
                   '5.13-steady-live-view', '5.14-preset-light', '5.15-colour-speckle',
                   '5.16-softer-grain', '5.17-other-phones-white',
                   '5.18-m9-white', '5.19-lens-colour', '5.20-skin-default', '5.21-m9-phone-colour',
                   '5.22-m9-true-light', '5.23-m9-true-default', '5.24-m9-no-guard',
                   '5.25-any-lens-colour', '5.26-match-a-lens', '5.27-lens-even', '5.28-m10r-meter', '5.29-shared-lens',
                   '5.30-lens-setup', '5.31-plain-things', '5.32-first-steps', '5.33-own-white', '5.34-enough-light', '5.35-keeps-light', '5.36-meter-answer', '5.37-same-light', '5.38-even-colour', '5.39-wide-colour', '5.40-warm-limit', '5.41-wide-light', '5.42-own-view', '5.43-added-up', '5.44-kept-exposure', '5.45-even-corners', '5.46-sooner-white', '5.47-one-light', '5.48-other-phones', '5.49-no-brands', '5.50-same-white', '5.51-m9-plus',
                   '5.52-sliders', '5.53-between', '5.54-corners',
                   '5.55-scene', '5.56-viewfinder'):
        # WHITE485: the white fix is the M10-R Auto white; its switch and second JPEG are gone. Everything else 4.84 kept stays.
        for marker in (b'm10r/M10RLatePair484;', b'M10R_LATEPAIR484', b'pref_m10r_fullres_meter484',
                       b'm10r/M10RDelivery484;', b'M10R_DELIVERY484', b'live_late_pair484', b'delivery484',
                       b'm10r/M10RBacklight483;', b'M10R_BACKLIGHT483', b'pref_m10r_backlight483',
                       b'm10r/M10RExposureRecord483;', b'M10R_EXPOSURERECORD483', b'exposure483',
                       b'brighteningDroppedForBlownArea', b'live_backlight483',
                       b'm10r/M10RWhiteFix481;', b'M10R_WHITE485', b'middleTargetRedBlue', b'singleKelvin',
                       b'NO_NUMBERS_FOR_THIS_LENS', b'whiteFix481', b'sourceScaleDaylight481', b'pickKelvinRedBlue',
                       b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473',
                       b'm10r/M10RLeica464;', b'M10R_LEICA464', b'M10R_MIXEDLIGHT458'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix',
                     b'pref_m10r_white_test480', b'M10R_WHITETEST480', b'B_PhoneTint', b'C_LampNeutral',
                     b'M10R_WHITEFIX481', b'meanTargetRedBlue', b'M10R_WHITEFIX482', b'B_WhiteFix',
                     b'pref_m10r_white_fix481'):
            assert gone not in dex, gone
    if version == '4.84-m10r-fullres-meter':
        # LATEPAIR484: the M10-R live meter at 50 MP and the delivery record. Everything 4.83 kept stays.
        for marker in (b'm10r/M10RLatePair484;', b'M10R_LATEPAIR484', b'pref_m10r_fullres_meter484',
                       b'm10r/M10RDelivery484;', b'M10R_DELIVERY484', b'live_late_pair484', b'delivery484',
                       b'm10r/M10RBacklight483;', b'M10R_BACKLIGHT483', b'pref_m10r_backlight483',
                       b'm10r/M10RExposureRecord483;', b'M10R_EXPOSURERECORD483', b'exposure483',
                       b'brighteningDroppedForBlownArea', b'live_backlight483',
                       b'm10r/M10RWhiteFix481;', b'M10R_WHITEFIX482', b'middleTargetRedBlue', b'pref_m10r_white_fix481',
                       b'B_WhiteFix', b'whiteFix481', b'sourceScaleDaylight481', b'pickKelvinRedBlue',
                       b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473',
                       b'm10r/M10RLeica464;', b'M10R_LEICA464', b'M10R_MIXEDLIGHT458'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix',
                     b'pref_m10r_white_test480', b'M10R_WHITETEST480', b'B_PhoneTint', b'C_LampNeutral',
                     b'M10R_WHITEFIX481', b'meanTargetRedBlue'):
            assert gone not in dex, gone
    if version == '4.83-m10r-backlight':
        # BACKLIGHT483: the optional M10-R backlit exposure and the exposure record. Everything 4.82 kept stays.
        for marker in (b'm10r/M10RBacklight483;', b'M10R_BACKLIGHT483', b'pref_m10r_backlight483',
                       b'm10r/M10RExposureRecord483;', b'M10R_EXPOSURERECORD483', b'exposure483',
                       b'brighteningDroppedForBlownArea', b'live_backlight483',
                       b'm10r/M10RWhiteFix481;', b'M10R_WHITEFIX482', b'middleTargetRedBlue', b'pref_m10r_white_fix481',
                       b'B_WhiteFix', b'whiteFix481', b'sourceScaleDaylight481', b'pickKelvinRedBlue',
                       b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473',
                       b'm10r/M10RLeica464;', b'M10R_LEICA464', b'M10R_MIXEDLIGHT458'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix',
                     b'pref_m10r_white_test480', b'M10R_WHITETEST480', b'B_PhoneTint', b'C_LampNeutral',
                     b'M10R_WHITEFIX481', b'meanTargetRedBlue'):
            assert gone not in dex, gone
    if version == '4.82-m10r-white-daylight':
        # WHITEFIX482: 4.81's comparison with the middle answer instead of the mean; the daylight number is in
        # the lens table. Everything 4.81 kept stays.
        for marker in (b'm10r/M10RWhiteFix481;', b'M10R_WHITEFIX482', b'middleTargetRedBlue', b'pref_m10r_white_fix481',
                       b'B_WhiteFix', b'whiteFix481', b'sourceScaleDaylight481', b'pickKelvinRedBlue',
                       b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473',
                       b'm10r/M10RLeica464;', b'M10R_LEICA464', b'M10R_MIXEDLIGHT458'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix',
                     b'pref_m10r_white_test480', b'M10R_WHITETEST480', b'B_PhoneTint', b'C_LampNeutral',
                     b'M10R_WHITEFIX481', b'meanTargetRedBlue'):
            assert gone not in dex, gone
    if version == '4.81-m10r-white-fix':
        # WHITEFIX481: the M10-R white balance fix comparison (switch on the M10-R screen), its B JPEG name
        # and the plan record replace 4.80's test; 4.79's queue keep-alive and everything it kept stay.
        for marker in (b'm10r/M10RWhiteFix481;', b'M10R_WHITEFIX481', b'pref_m10r_white_fix481',
                       b'B_WhiteFix', b'whiteFix481', b'sourceScaleDaylight481', b'pickKelvinRedBlue',
                       b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473',
                       b'm10r/M10RLeica464;', b'M10R_LEICA464', b'M10R_MIXEDLIGHT458'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix',
                     b'pref_m10r_white_test480', b'M10R_WHITETEST480', b'B_PhoneTint', b'C_LampNeutral'):
            assert gone not in dex, gone
    if version == '4.80-m10r-white-test':
        # WHITETEST480: the M10-R white balance test switch (on the M10-R screen), its B and C JPEG
        # names and the plan record; 4.79's queue keep-alive and everything it kept stay.
        for marker in (b'm10r/M10RWhiteTest480;', b'M10R_WHITETEST480', b'pref_m10r_white_test480',
                       b'B_PhoneTint', b'C_LampNeutral', b'whiteTest480',
                       b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473',
                       b'm10r/M10RLeica464;', b'M10R_LEICA464', b'M10R_MIXEDLIGHT458'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix',
                     b'pref_m10r_white_test479', b'M10R_WHITETEST479'):
            assert gone not in dex, gone
    if version == '4.79-m9-queue-keepalive':
        # QUEUEMEM479 + QUEUEKEEP479: the free-memory queue rule and the save service; 4.78 stays.
        for marker in (b'capture/PhotoSaveService;', b'QUEUEKEEP479_FOREGROUND_SAVE', b'QUEUEMEM479_FREE_MEMORY_ADMISSION',
                       b'queueMemory479', b'keepAlive479', b'M9Cam:photoSave',
                       b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix'):
            assert gone not in dex, gone
    if version == '4.78-m9-dng-tag-once':
        # DNGTAGONCE478: the push record names the writer that keeps one entry per tag; 4.77 stays.
        for marker in (b'dngTagOnce478', b'DNGTAGONCE478_later_write_replaces',
                       b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix'):
            assert gone not in dex, gone
    if version == '4.77-m9-colour-cores':
        # COLOURCORES477: the sidecar names the new colour worker loop; 4.76's GPU setting stays.
        for marker in (b'colourCores477', b'COLOURCORES477_rows16_claimed_tiled_rotated_writes',
                       b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix'):
            assert gone not in dex, gone
    if version == '4.76-m9-gpu-noise-test':
        for marker in (b'm9/render/M9GpuNoise476;', b'GPUNOISE476', b'pref_m9_gpu_noise_test476', b'gpuNoise476',
                       b'gpuNoiseInfo', b'recheckedExactlyPixels', b'comparedPixelsDiffering',
                       b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'latePair475', b'M9YELLOWFIXED474',
                       b'M9SETTINGSFIXED474', b'M9YELLOWLIFT472', b'M9BACKLIGHT470', b'CRASHCAPTURE473'):
            assert marker in dex, marker
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix'):
            assert gone not in dex, gone
    if version == '4.75-m9-late-pair':
        for marker in (b'm9/preview/M9LatePair475;', b'M9LATEPAIR475', b'latePair475', b'latePaired475',
                       b'meterConfirmed', b'toneConfirmed', b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474',
                       b'uM9YellowLift468', b'm9/render/M9YellowFix468;', b'M9YELLOWLIFT472',
                       b'm9/preview/M9PlainMeter471;', b'uM9Floor471', b'M9BACKLIGHT470',
                       b'crash/OpenMpCopies473;', b'crash/NativeCrashEvidence473;', b'CRASHCAPTURE473'):
            assert marker in dex, marker
        # The 4.74 test switches and the A/B pair stay gone.
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix'):
            assert gone not in dex, gone
    if version == '4.74-m9-settings-fixed':
        for marker in (b'M9YELLOWFIXED474', b'M9SETTINGSFIXED474', b'uM9YellowLift468', b'fixedRevision',
                       b'm9/render/M9YellowFix468;', b'M9YELLOWLIFT472', b'm9/preview/M9PlainMeter471;',
                       b'uM9Floor471', b'M9BACKLIGHT470', b'crash/OpenMpCopies473;', b'OMPDUP473',
                       b'KMP_DUPLICATE_LIB_OK', b'crash/NativeCrashEvidence473;', b'CRASHCAPTURE473'):
            assert marker in dex, marker
        # The five test switches and the A/B pair are gone.
        for gone in (b'pref_m9_compare_yellow_468', b'pref_m9_backlight_469', b'pref_m9_plain_meter_471',
                     b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467', b'A_Current', b'B_YellowFix'):
            assert gone not in dex, gone
    if version == '4.73-crash-capture':
        for marker in (b'crash/OpenMpCopies473;', b'OMPDUP473', b'KMP_DUPLICATE_LIB_OK',
                       b'crash/NativeCrashEvidence473;', b'CRASHCAPTURE473', b'main,system,crash',
                       b'Last M9 render step: ', b'App log before the crash', b'M9YELLOWLIFT472', b'liftTurnDeg',
                       b'm9/preview/M9PlainMeter471;', b'uM9Floor471', b'M9BACKLIGHT470'):
            assert marker in dex, marker
    if version == '4.72-m9-yellow-refit':
        for marker in (b'm9/render/M9YellowFix468;', b'M9YELLOWLIFT472', b'liftTurnDeg', b'liftRevision',
                       b'M9_YELLOW_TEST468', b'pref_m9_compare_yellow_468', b'm9/preview/M9PlainMeter471;',
                       b'M9PLAINMETER471', b'm9/preview/M9LiveDisplay471;', b'uM9Floor471', b'M9BACKLIGHT470'):
            assert marker in dex, marker
    if version == '4.71-m9-plain-meter':
        for marker in (b'm9/preview/M9PlainMeter471;', b'M9PLAINMETER471', b'plain_m9_meter471',
                       b'pref_m9_plain_meter_471', b'plainMeter471', b'plain_meter471_owns_exposure',
                       b'm9/preview/M9LiveDisplay471;', b'M9LIVEDISPLAY471', b'liveDisplay471',
                       b'uM9Floor471', b'blackFloorAppliedLinear', b'M9BACKLIGHT470',
                       b'm9/render/M9YellowFix468;'):
            assert marker in dex, marker
    if version == '4.70-m9-backlight-fix':
        for marker in (b'm9/preview/M9Backlight469;', b'M9BACKLIGHT470', b'backlight469_subject_target',
                       b'pref_m9_backlight_469', b'median_below_bright', b'medianToBrightGapEv',
                       b'meterOverReadModelEv', b'frameQ30Code', b'm9/render/M9YellowFix468;'):
            assert marker in dex, marker
    if version == '4.69-m9-backlight-test':
        for marker in (b'm9/preview/M9Backlight469;', b'M9BACKLIGHT469', b'backlight469_subject_target',
                       b'pref_m9_backlight_469', b'userEvAddsToAuto469', b'frameQ30Code',
                       b'backlight469_owns_exposure', b'm9/render/M9YellowFix468;', b'pref_m9_compare_yellow_468'):
            assert marker in dex, marker
    if version == '4.68-m9-yellow-test':
        for marker in (b'm9/render/M9YellowFix468;', b'M9_YELLOW_TEST468', b'm9YellowTest468',
                       b'm9YellowCompare468', b'pref_m9_compare_yellow_468', b'A_Current', b'B_YellowFix',
                       b'm9/render/M9LampTest467;'):
            assert marker in dex, marker
    if version == '4.67-m9-lamp-test':
        lamp_pins = json.loads((patches / later_stage / 'source-fingerprints.json').read_text())[version]
        extra = scope['resolvedChanges']
        assert set(extra) == set(lamp_pins['parents'])
        assert {Path(p).name for p in extra} == {'build.gradle', 'M9CaptureParameters.java',
                'M9PrimaryRenderQueue.java', 'PreferenceKeys.java', 'preferences.xml', 'preferences_m9.xml'}
        for path, change in extra.items():
            assert change['before'] == lamp_pins['parents'][path]
            assert sha((root / path).read_bytes()) == change['after'], path
        for marker in (b'm9/render/M9LampTest467;', b'M9_LAMP_TEST467', b'm9LampTest467',
                       b'pref_m9_compare_lamp_467', b'pref_m9_lamp_warmth_467',
                       b'A_FullWarmth', b'B_HalfWarmth', b'C_NoExtraWarmth', b'projectionOnly466'):
            assert marker in dex, marker
    if version == '4.66-m9-comparison':
        comparison_pins = json.loads((patches / later_stage / 'source-fingerprints.json').read_text())[version]
        extra = scope['resolvedChanges']
        assert {Path(p).name for p in extra} == {'build.gradle', 'M9CaptureParameters.java', 'M9PrimaryRenderQueue.java'}
        for path, change in extra.items():
            assert change['before'] == comparison_pins['parents'][path]
            assert sha((root / path).read_bytes()) == change['after'], path
        for marker in (b'm9/render/M9Compare466;', b'm9/render/M9Projection466;', b'M9_COMPARE466',
                       b'A_Current', b'B_WB_Chart', b'C_WB_NoChart', b'm9Compare466'):
            assert marker in dex, marker
    if version_number(version) >= 465:
        for marker in (b'm10r/M10RAutoCal465;', b'M10R_AUTOCAL465', b'LEARNED_465',
                       b'm10r_auto_calibration465', b'fallbackCalibration', b'NOT_DAYLIGHT'):
            assert marker in dex, marker
    for marker in ['M9ShadingParallel1A', 'M9EXACTPERF1A_SHADING_ROWBANDS_EXACT', 'saveSingleRawM9PhysicalCfaStaged',
                   'embedInPlace', 'embedStaged', 'StagingNotRestoredException', 'publishStagedDng',
                   'dynamic_tiles_chunk1', 'AutomaticSubjectSelection',
                   'SubjectAnchorPolicy', 'HumanSubjectFocusController', 'PetFocusController',
                   'M9DIAGINDEX1A_BOUNDED', 'M9DngProfileWriter']:
        assert marker.encode() in dex, marker

subprocess.run([str(bt / 'zipalign'), '-f', '-P', '16', '4', str(unsigned), str(aligned)], check=True)
subprocess.run(signer + ['sign', '--ks', str(root / 'key/PcamLeak.jks'), '--ks-key-alias', 'key0',
                         '--ks-pass', 'pass:photoncamera', '--key-pass', 'pass:photoncamera',
                         '--out', str(final), str(aligned)], check=True)
subprocess.run([str(bt / 'zipalign'), '-c', '-P', '16', '4', str(final)], check=True)
cert = subprocess.check_output(signer + ['verify', '--verbose', '--print-certs', str(final)], text=True)
assert certificate in cert and 'Verified using v2 scheme (APK Signature Scheme v2): true' in cert
badging = subprocess.check_output([str(bt / 'aapt2'), 'dump', 'badging', str(final)], text=True)
for required in ("name='com.m9project.m9cam.photon'", f"versionCode='{code}'", f"versionName='{version}'"):
    assert required in badging, required
assert 'application-debuggable' not in badging, 'EXACTPERF1A installer must not be debuggable'
if version.startswith('4.46B-') or version_number(version) >= 448:
    manifest = subprocess.check_output([str(bt / 'aapt2'), 'dump', 'xmltree', '--file',
                                        'AndroidManifest.xml', str(final)], text=True)
    assert 'com.particlesdevs.photoncamera.gallery.ui.GalleryActivityLauncher' in manifest
# Non-debuggable variants shorten resource file paths inside the APK (AGP resource
# optimization). The app addresses resources by ID, so resolve each menu's packaged
# file from the resource table instead of assuming res/xml/<name>.xml.
resource_table = subprocess.check_output([str(bt / 'aapt2'), 'dump', 'resources', str(final)], text=True).splitlines()


def resource_file(name):
    for index, line in enumerate(resource_table):
        words = line.split()
        if len(words) >= 3 and words[0] == 'resource' and words[2] == name:
            for entry in resource_table[index + 1:]:
                if entry.split()[:1] == ['resource']:
                    break
                if '(file)' in entry:
                    return entry.split('(file)', 1)[1].split()[0]
    raise AssertionError(f'Resource file not found: {name}')


if picker365:
    # The 3.65 camera picker's sample photo, lettering and overlay views.
    for name in ('drawable/m9_picker_sample', 'font/m9_instrument', 'id/m9_overlay_renderer', 'id/m9_picker_rail'):
        assert any(line.split()[2:3] == [name] for line in resource_table
                   if line.split()[:1] == ['resource']), f'Resource missing: {name}'

if version_number(version) >= 532:
    # ONBOARDING532: one photo as each camera develops it.
    for name in ('drawable/onboarding532_m9', 'drawable/onboarding532_m10r', 'drawable/onboarding532_monochrom', 'id/onboarding532', 'id/onboarding532_go'):
        assert any(line.split()[2:3] == [name] for line in resource_table
                   if line.split()[:1] == ['resource']), f'Resource missing: {name}'

if version_number(version) >= 551:
    # M9PLUS551: the photos on its card and on the range's.
    for name in ('drawable/m9plus551_sample', 'drawable/m9plus551_strong'):
        assert any(line.split()[2:3] == [name] for line in resource_table
                   if line.split()[:1] == ['resource']), f'Resource missing: {name}'

menu_files = {}
for profile in ('m9', 'monochrom'):
    menu_files[profile] = resource_file('xml/preferences_' + profile)
    menu = subprocess.check_output([str(bt / 'aapt2'), 'dump', 'xmltree', '--file',
                                    menu_files[profile], str(final)], text=True)
    if integrated:
        assert ('pref_m9_lens_falloff' in menu) == (profile == 'm9'), (profile, 'pref_m9_lens_falloff')
        assert ('pref_m9_tungsten_guard' in menu) == (profile == 'm9' and version_number(version) < 524), (profile, 'pref_m9_tungsten_guard')
        if version_number(version) >= 523:
            # LENSCOLOUR525: in every mode from 5.25, with the estimate below it.
            assert ('pref_m9_phone_colour521_v523' in menu) == (profile == 'm9' or version_number(version) >= 525), (profile, 'pref_m9_phone_colour521_v523')
            assert ('pref_lens_estimate525' in menu) == (version_number(version) >= 525), (profile, 'pref_lens_estimate525')
            assert ('pref_lens_match526' in menu) == (version_number(version) >= 526), (profile, 'pref_lens_match526')
            assert ('pref_help532' in menu) == (version_number(version) >= 532), (profile, 'pref_help532')
        if version_number(version) == 523:
            assert ('pref_m9_tungsten_guard_v523' in menu) == (profile == 'm9'), (profile, 'pref_m9_tungsten_guard_v523')
    if centre351:
        assert ('pref_m9_centre_metering' in menu) == (profile == 'm9'), (profile, 'pref_m9_centre_metering')
    if cleanup360:
        assert 'pref_m9_settle_meter' not in menu, (profile, 'pref_m9_settle_meter removed in 3.60')
    elif settle352:
        assert ('pref_m9_settle_meter' in menu) == (profile == 'm9'), (profile, 'pref_m9_settle_meter')
    if mono358:
        assert 'pref_m9_meter_timing' in menu, (profile, 'pref_m9_meter_timing in both profiles')
    elif timing356:
        assert ('pref_m9_meter_timing' in menu) == (profile == 'm9'), (profile, 'pref_m9_meter_timing')
    if autoiso359:
        assert 'pref_m9_auto_iso_rule' in menu, (profile, 'pref_m9_auto_iso_rule in both profiles')
    if zoom361:
        assert 'pref_m9_digital_zoom' in menu, (profile, 'pref_m9_digital_zoom in both profiles')
    if wheel363:
        for control in ('pref_m9_zoom_wheel', 'pref_m9_zoom_wheel_labels'):
            assert control in menu, (profile, control + ' in both profiles')
    for marker in ('pref_focus_tracking', 'pref_focus_tracking_semantic', 'pref_focus_tracking_predictive',
                   'pref_focus_tracking_identity', 'pref_focus_auto_eye_enabled', 'pref_focus_subject_pet',
                   'pref_export_tracking_trace'):
        assert marker in menu, (profile, marker)
if version_number(version) >= 396:
    menu_files['m10r'] = resource_file('xml/preferences_m10r')
    menu = subprocess.check_output([str(bt / 'aapt2'), 'dump', 'xmltree', '--file',
                                    menu_files['m10r'], str(final)], text=True)
    assert 'pref_m9_save_diagnostic_files' in menu, 'M10-R diagnostic switch missing'
    if version_number(version) == 480:
        assert 'pref_m10r_white_test480' in menu, 'M10-R white balance test switch missing from the M10-R screen'
    if version_number(version) >= 485:
        assert 'pref_m10r_white_fix481' not in menu, 'M10-R white balance fix switch still on the M10-R screen'
    elif version_number(version) >= 481:
        assert 'pref_m10r_white_fix481' in menu, 'M10-R white balance fix switch missing from the M10-R screen'
    if version_number(version) >= 483:
        assert 'pref_m10r_backlight483' in menu, 'M10-R backlit exposure switch missing from the M10-R screen'
    if version_number(version) >= 484:
        assert 'pref_m10r_fullres_meter484' in menu, 'M10-R 50 MP meter switch missing from the M10-R screen'

with zipfile.ZipFile(final) as signed:
    assert signed.testzip() is None
    actual = {n: sha(signed.read(n)) for n in signed.namelist() if not signing(n)}
    assert actual == expected, 'Signed APK contents differ from validated build'
    for name in sorted(rebuilt):
        lib = out / name.replace('/', '_')
        lib.write_bytes(signed.read(name))
        for line in subprocess.check_output(['readelf', '-lW', str(lib)], text=True).splitlines():
            if line.strip().startswith('LOAD'):
                assert int(line.split()[-1], 16) >= 16384, (name, line)
        assert 'libomp.so' not in subprocess.check_output(['readelf', '-dW', str(lib)], text=True), name
        symbols = subprocess.check_output(['readelf', '--dyn-syms', '--wide', str(lib)], text=True)
        marker = {'libm9color.so': 'phase_noise_symtile_adaptive_exact',
                  'libm9dngnoise.so': 'phone_noise_shaded_parallel',
                  'libdngCreator.so': 'Java_com_particlesdevs_photoncamera_processing_DngCreator_createDNG',
                  'libmonocolor.so': 'Java_com_particlesdevs_photoncamera_monochrom_render_M9NativeColorCore_renderMonochromeRuns491',
                  }[Path(name).name]
        assert marker in symbols, (name, marker)
        if version_number(version) >= 498 and Path(name).name == 'libmonocolor.so':
            # JPEGGREY498: the JPEG encoder for grey pictures, in both ABIs.
            for entry in ('open', 'encode', 'measured', 'close'):
                assert f'Java_com_particlesdevs_photoncamera_processing_GreyStrips498_{entry}' in symbols, (name, entry)
        if amaze350 and Path(name).name == 'libm9color.so':
            # The phone's arm64 library carries the vector AMaZE; 32-bit ARM keeps the scalar path.
            assert 'm9_amaze_simd_path' in symbols, name
            vector = b'M9AMAZESIMD350_PORTABLE_VECTOR' in lib.read_bytes()
            assert vector == ('arm64-v8a' in name), (name, vector)
        if version_number(version) >= 476 and Path(name).name == 'libm9color.so':
            # GPUNOISE476: the GPU noise filter and its shader are in both ABIs, linked against the
            # system EGL and OpenGL ES 3 libraries.
            assert 'phase_noise_gpu476' in symbols, name
            assert b'#version 310 es' in lib.read_bytes(), name
            needed = subprocess.check_output(['readelf', '-dW', str(lib)], text=True)
            assert 'libEGL.so' in needed and 'libGLESv3.so' in needed, name
        if version_number(version) >= 509 and Path(name).name == 'libm9color.so':
            # M9BESIDE509, LIGHTGPU509: the noise step in separate bands, and the GPU program that reads buffers.
            for marker in (b'm9_noise_job509', b'phase_noise_gpu509_row', b'rawPairs'):
                assert marker in lib.read_bytes(), (name, marker)
        if version_number(version) >= 521 and Path(name).name == 'libm9color.so':
            # M9PHONECOLOUR521: where the yellow lift starts is set from the app.
            assert 'Java_com_particlesdevs_photoncamera_m9_render_M9NativeColorCore_setYellowReach521' in symbols, name
        if version_number(version) >= 477 and Path(name).name == 'libm9color.so':
            # COLOURCORES477: the colour worker loop that claims rows, in both ABIs.
            assert 'm9_colour_cores477' in symbols, name
            assert b'COLOURCORES477_rows16_claimed_tiled_rotated_writes' in lib.read_bytes(), name
        if version_number(version) >= 478 and Path(name).name == 'libdngCreator.so':
            # DNGTAGONCE478: the DNG writer that keeps one entry per tag, in both ABIs.
            assert 'm9_dng_tag_once478' in symbols, name
            assert b'DNGTAGONCE478_later_write_replaces' in lib.read_bytes(), name
        if version_number(version) >= 499 and Path(name).name == 'libdngCreator.so':
            # RAWSAVE499: the DNG without its samples, in both ABIs.
            assert 'Java_com_particlesdevs_photoncamera_processing_DngCreator_around499' in symbols, name
        lib.unlink()
report = dict(status='PASS', version=version, versionCode=code, sha256=sha(final.read_bytes()),
              bytes=final.stat().st_size, parent=parent,
              rebuiltNativeLibraries=rebuilt_hashes,
              otherNativeLibrariesByteIdenticalTo313=sorted(native_names - rebuilt),
              preserved301OriginalAssets=not integrated, bundledModelSha256=expected_model,
              artBaselineProfileAssets=packaged_profile_assets,
              applicationDebuggable=False, signatureMatchesPrior=True, sixteenKiBAligned=True,
              bothProfileMenusVerified=True, packagedMenuFiles=menu_files, nativeProvenance='PASS',
              phoneTimingAndVisualValidationPending=True)
if later:
    report['stage'] = later_stage
if integrated:
    report['previewShaderSha256' if version_number(version) >= 415 else 'released344ShaderSha256'] = expected[preview_shader]
if amaze350:
    report['amazePathByAbi'] = {'arm64-v8a': 'M9AMAZESIMD350_PORTABLE_VECTOR', 'armeabi-v7a': 'SCALAR'}
if jpeg347:
    report['nativeSourceChangesSince346'] = ['libm9color.so']
elif jpegperf:
    report['nativeSourceChangesSince345'] = ['libm9color.so']
(out / 'PACKAGED_VERIFICATION.json').write_text(json.dumps(report, indent=2) + '\n')
(out / 'SHA256SUMS.txt').write_text(report['sha256'] + '  ' + final.name + '\n')
unsigned.unlink(); aligned.unlink()
print(json.dumps(report, indent=2))
