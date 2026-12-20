"""A single M9 warmth setting and an optional same-frame comparison, based on verified 4.66."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_314 import REPO, apply_exposure_stage
from prepare_source import inventory, fingerprint

VERSION = '4.67-m9-lamp-test'
PARENT = '4.66-m9-comparison'
STAGE = REPO / 'patches/m9lamp467'
BASE = 'app/src/main/java/com/particlesdevs/photoncamera/'
PARAMS = BASE + 'processing/render/M9CaptureParameters.java'
QUEUE = BASE + 'm9/render/M9PrimaryRenderQueue.java'
KEYS = BASE + 'settings/PreferenceKeys.java'
MENUS = ('app/src/main/res/xml/preferences_m9.xml', 'app/src/main/res/xml/preferences.xml')
GRADLE = 'app/build.gradle'
LITERAL = (GRADLE, PARAMS, QUEUE, KEYS, *MENUS)

MENU = '''        <com.particlesdevs.photoncamera.ui.settings.custompreferences.ManagedSwitchPreference
                android:key="pref_m9_compare_lamp_467"
                android:title="@string/m9_lamp_compare467"
                android:summary="@string/m9_lamp_compare_summary467"
                android:defaultValue="false"
                android:disableDependentsState="true"
                android:layout="@layout/preference_with_margin"
                android:icon="@drawable/ic_saturation" />
        <ListPreference
                android:key="pref_m9_lamp_warmth_467"
                android:dependency="pref_m9_compare_lamp_467"
                android:title="@string/m9_lamp_single467"
                android:dialogTitle="@string/m9_lamp_single467"
                android:layout="@layout/preference_with_margin"
                android:icon="@drawable/ic_saturation"
                android:entries="@array/m9_lamp_options467"
                android:entryValues="@array/m9_lamp_values467"
                android:defaultValue="FULL"
                app:useSimpleSummaryProvider="true" />
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def revise(name, data):
    if name == GRADLE:
        edits = [
            ('versionCode 27479', 'versionCode 27480'),
            ("versionName '4.66-m9-comparison'", "versionName '4.67-m9-lamp-test'"),
            ('M9Cam_4.66_M9Compare-', 'M9Cam_4.67_M9LampTest-'),
        ]
    elif name == PARAMS:
        edits = [
            ('import com.particlesdevs.photoncamera.m9.M9WhiteBalance;',
             'import com.particlesdevs.photoncamera.m9.M9WhiteBalance;\n'
             'import com.particlesdevs.photoncamera.m9.render.M9LampTest467;'),
            ('    private final String sceneWhite426Audit;',
             '    private final String sceneWhite426Audit;\n    public final M9LampTest467 lampTest467;'),
            ('        sceneWhite426Audit = null;', '        sceneWhite426Audit = null;\n        lampTest467 = null;'),
            ('            String sceneAudit) {', '            String sceneAudit, M9LampTest467 lampTest467) {\n'
             '        this.lampTest467 = lampTest467;'),
            ('new M9CaptureParameters(this, photo.whiteBalance, photo.audit, null, null);',
             'new M9CaptureParameters(this, photo.whiteBalance, photo.audit, null, null, null);'),
            ('''    public M9CaptureParameters withSceneWhite(com.particlesdevs.photoncamera.processing.ImageFrame frame,
            android.hardware.camera2.CaptureResult result) {
        if (wb.mode != M9WhiteBalance.Mode.AUTO) return this;''',
             '''    public M9CaptureParameters withSceneWhite(com.particlesdevs.photoncamera.processing.ImageFrame frame,
            android.hardware.camera2.CaptureResult result) {
        return withSceneWhite(frame, result, M9LampTest467.Settings.DEFAULT, false);
    }

    public M9CaptureParameters withSceneWhite(com.particlesdevs.photoncamera.processing.ImageFrame frame,
            android.hardware.camera2.CaptureResult result, M9LampTest467.Settings settings, boolean jpeg) {
        if (wb.mode != M9WhiteBalance.Mode.AUTO) return this;'''),
            ('        return new M9CaptureParameters(this, photo.whiteBalance, photo.lampAudit, photo.autoAudit, photo.audit);',
             '''        M9LampTest467 test = M9LampTest467.resolve(settings, photo.whiteBalance, photo.lampWeight,
                jpeg, M9LampTest467.flash(result));
        return new M9CaptureParameters(this, test.primary, photo.lampAudit, photo.autoAudit,
                test.audit(photo.audit), test);'''),
        ]
    elif name == QUEUE:
        edits = [
            ('''        final M9CaptureParameters captureParameters;
        try {
            captureParameters = M9CaptureParameters.freeze(characteristics,
                    M9WhiteBalance.captured(ProfileCapture.forRequest(captureRequest)));''',
             '''        final M9CaptureParameters captureParameters;
        final M9LampTest467.Settings lampSettings467;
        try {
            final ProfileCapture.Snapshot shutter467 = ProfileCapture.forRequest(captureRequest);
            lampSettings467 = M9LampTest467.captured(shutter467);
            captureParameters = M9CaptureParameters.freeze(characteristics, M9WhiteBalance.captured(shutter467));'''),
            ('captureParameters.withSceneWhite(ownedFrame, captureResult);',
             'captureParameters.withSceneWhite(ownedFrame, captureResult, lampSettings467, output.jpeg);'),
            ('''                final M9Compare466 comparison466 = output.jpeg
                        ? captureParameters.comparison466(ownedFrame, captureResult) : null;
                final Path first466 = comparison466 == null ? dngPath : M9Compare466.name(dngPath, "A_Current");''',
             '''                final M9LampTest467 warmth467 = renderParameters.lampTest467;
                final boolean compare467 = output.jpeg && warmth467 != null && warmth467.extras();
                final Path primary467 = compare467 ? warmth467.first(dngPath) : dngPath;'''),
            ('                        first466, ownedFrame, characteristics, captureResult, captureRequest, cameraRotation,',
             '                        primary467, ownedFrame, characteristics, captureResult, captureRequest, cameraRotation,'),
            ('''                if (comparison466 != null) {
                    comparison466.extras(dngPath, renderResult, processingEventsListener, target466 ->
                            M9R35Renderer.renderAndSavePrimary(target466, ownedFrame, characteristics,''',
             '''                if (compare467 && renderResult != null && renderResult.success && renderResult.jpegPath != null) {
                    M9Compare466 projection = captureParameters.comparison466(ownedFrame, captureResult);
                    M9Compare466.extras467(dngPath, renderResult, processingEventsListener, warmth467,
                            projection, target467 ->
                            M9R35Renderer.renderAndSavePrimary(target467, ownedFrame, characteristics,'''),
        ]
    elif name == KEYS:
        # Lens switching must not resurrect an old three-JPEG preference.
        c = 'com.particlesdevs.photoncamera.m9.render.M9LampTest467.'
        anchor = '        COMMON_KEYS.add(com.particlesdevs.photoncamera.m9.M9Zoom1A.WHEEL_LABELS_KEY);'
        guard = '                    || com.particlesdevs.photoncamera.m9.M9Zoom1A.WHEEL_LABELS_KEY.equals(key)) continue;'
        edits = [(anchor, anchor + '\n        COMMON_KEYS.add(' + c + 'SWITCH);\n        COMMON_KEYS.add(' + c + 'LEVEL);'),
                 (guard, guard + '\n            if (' + c + 'SWITCH.equals(key)\n                    || '
                  + c + 'LEVEL.equals(key)) continue;')]
    elif name in MENUS:
        key = '        <com.particlesdevs.photoncamera.ui.settings.custompreferences.ManagedSwitchPreference android:key="pref_m9_kelvin_table"'
        edits = [(key, MENU + key)]
    else:
        raise ValueError('Unexpected file ' + name)
    for old, new in edits:
        if data.count(old.encode()) != 1 or new.encode() in data:
            raise ValueError('Unexpected parent content in ' + name + ' near ' + old[:55])
        data = data.replace(old.encode(), new.encode())
    return data


def prepare(dest):
    subprocess.run([sys.executable, REPO / 'scripts/ci/prepare_466.py', dest], check=True)
    src = dest / 'PhotonCamera_466'
    target = dest / 'PhotonCamera_467'
    reports = dest / 'verification'
    pins = json.loads((STAGE / 'source-fingerprints.json').read_text())
    hashes = json.loads((STAGE / 'source-hashes.json').read_text())
    before = inventory(src)
    if fingerprint(before) != pins[PARENT]:
        raise ValueError('4.66 parent changed')
    checks = pins[VERSION]
    if (fingerprint(hashes) != checks['changeSha256']
            or sha((STAGE / 'source.patch').read_bytes()) != checks['patchSha256']
            or sha(Path(__file__).read_bytes()) != checks['prepareSha256']):
        raise ValueError('Unrecognised 4.67 change set')
    expected = dict(before)
    for path, pair in hashes.items():
        if before.get(path) != pair['before'] or not path.endswith(('.java', '.xml')):
            raise ValueError('Unexpected source file ' + path)
        expected[path] = pair['after']
    shutil.copytree(src, target, ignore=shutil.ignore_patterns('.git'))
    apply_exposure_stage(target, reports, STAGE.name, VERSION, PARENT)
    resolved = {}
    for name in LITERAL:
        data = (src / name).read_bytes()
        if sha(data) != checks['parents'][name] or name in hashes:
            raise ValueError('Unexpected source ' + name)
        revised = revise(name, data)
        expected[name] = sha(revised)
        (target / name).write_bytes(revised)
        resolved[name] = {'before': sha(data), 'after': expected[name]}
    if inventory(target) != expected:
        raise ValueError('Unexpected 4.67 candidate inventory')
    p = reports / (STAGE.name + '.json')
    report = json.loads(p.read_text())
    report.update(resolvedChanges=resolved, changedFiles=sorted([*hashes, *resolved]),
                  scopedSha256=fingerprint(expected), parentScopedSha256=pins[PARENT])
    p.write_text(json.dumps(report, indent=2) + '\n')
    print('Verified 4.67 candidate', report['scopedSha256'])


if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve())
