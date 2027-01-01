"""Walks through M9Cam on the running simulated phone: each camera look, back and front camera, one photo each.

Writes what happened to out/summary.txt, with small pictures of the screen and of the photos as text, because the
job log is the one place where they can be read from everywhere.
"""
import base64, glob, io, json, os, re, subprocess, sys, time

from PIL import Image, ImageOps, ImageStat

installer, out = sys.argv[1:3]
looks = (sys.argv[3] if len(sys.argv) > 3 else 'M9,MONOCHROM,M10R').split(',')
os.makedirs(out, exist_ok=True)
APP = 'com.m9project.m9cam.photon'
START = APP + '/com.particlesdevs.photoncamera.ui.SplashActivity'
summary = open(os.path.join(out, 'summary.txt'), 'w')


def say(*words):
    print(*words, flush=True)
    print(*words, file=summary, flush=True)


def adb(*words, binary=False, limit=60):
    try:
        done = subprocess.run(['adb', *words], capture_output=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return b'' if binary else 'TIMEOUT'
    return done.stdout if binary else (done.stdout + done.stderr).decode('utf-8', 'replace')


def sh(command, **more):
    return adb('shell', command, **more)


def show(name, data, side):
    """A small copy of a picture, as text."""
    try:
        picture = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB')
        size = picture.size
        # The middle of the picture, and of the screen the part that only the viewfinder fills.
        w, h = size
        top, bottom = (.30, .55) if name.endswith('_screen') else (.25, .75)
        colours = ImageStat.Stat(picture.crop((w // 4, int(h * top), 3 * w // 4, int(h * bottom)))).mean
        say('COLOUR', name, 'x'.join(map(str, size)), *[round(c) for c in colours])
        picture.thumbnail((side, side))
        small = io.BytesIO()
        picture.save(small, 'JPEG', quality=70)
        say('PICTURE', name, 'x'.join(map(str, size)), base64.b64encode(small.getvalue()).decode())
    except Exception as unreadable:
        say('PICTURE', name, 'unreadable', len(data), unreadable)


def page():
    sh('uiautomator dump /sdcard/ui.xml')
    return sh('cat /sdcard/ui.xml')


def words(text):
    return list(dict.fromkeys(re.findall(r'(?:text|content-desc)="([^"]+)"', text)))[:30]


def middle(text, name):
    found = re.search(r'resource-id="[^"]*:id/%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % name, text)
    if not found:
        return None
    a, b, c, d = map(int, found.groups())
    return (a + c) // 2, (b + d) // 2


def settings(look):
    """What a user would have chosen: the look, RAW and JSON files on, the first-start pages done."""
    def xml(rows):
        return "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n%s\n</map>\n" % '\n'.join(rows)
    text = '<string name="%s">%s</string>'
    files = {APP + '_preferences.xml': xml([text % ('pref_active_render_profile', look), text % ('pref_save_raw_key', '1'),
                                            text % ('pref_m9_save_diagnostic_files', '1')]),
             'onboarding532.xml': xml([text % ('stage', 'DONE')])}
    for name, body in files.items():
        with open('/tmp/' + name, 'w') as f:
            f.write(body)
        adb('push', '/tmp/' + name, '/data/local/tmp/' + name)
        home = '/data/data/' + APP
        done = sh('mkdir -p {0}/shared_prefs; cp /data/local/tmp/{1} {0}/shared_prefs/{1}; chown -R $(stat -c %u:%g {0}) {0}/shared_prefs; '
                  'chmod 771 {0}/shared_prefs; chmod 660 {0}/shared_prefs/{1}; restorecon -R {0}/shared_prefs; ls -lZ {0}/shared_prefs/{1}'.format(home, name))
        if '-rw-rw' not in done:
            say('   SETTINGS', done[:300])


def photos():
    return set(sh('find /sdcard/DCIM /sdcard/Pictures /sdcard/Documents -type f 2>/dev/null').split())


def complaints(log):
    wanted = re.compile(r'FATAL|Exception|Error:|failed|cannot|missing|unavailable|rejected', re.I)
    mine = [l for l in log.splitlines() if wanted.search(l) and re.search(r'photoncamera|CaptureController|M9|Mono|M10R|AndroidRuntime|Lens|CameraManager2', l)]
    seen = {}
    for line in mine:
        seen.setdefault(re.sub(r'\d+', '#', line[19:])[:120], line)
    for line in list(seen.values())[:45]:
        say('   LOG', line[:330])


def departed():
    """Why the app is no longer on the screen."""
    say('   CRASH', sh('logcat -b crash -d -v brief')[-6000:])
    events = sh("logcat -b events -d -v brief | grep -E 'am_(proc_died|crash|kill|anr)|wm_(finish|destroy)|am_finish'")
    say('   EVENTS', *['\n      ' + l[:260] for l in events.splitlines() if 'm9cam' in l or 'photoncamera' in l][-15:])
    pid = re.search(r'Start proc (\d+):' + re.escape(APP) + r'/', sh('logcat -d -v brief'))
    own = sh("logcat -d -v brief --pid=%s | tail -n 70" % pid.group(1)) if pid else ''
    say('   OWN', *['\n      ' + l[:260] for l in own.splitlines()])


def shoot(look, side, text):
    """One photo, and everything that was saved for it."""
    shutter = middle(text, 'shutter_button')
    before = photos()
    if not shutter:
        return say('   no shutter button')
    sh('input tap %d %d' % shutter)
    new = set()
    for _ in range(14):
        time.sleep(4)
        now = photos() - before
        if now == new and any(n.endswith('.jpg') for n in now) and any(n.endswith('.dng') for n in now):
            break
        new = now
    if not any(n.endswith('.jpg') for n in new):
        say('   NO PHOTO', look, side)
    for path in sorted(new):
        say('   FILE', path, sh('stat -c %%s "%s"' % path).strip())
    for path in sorted(new):
        if path.endswith('.jpg'):
            show('%s_%s_photo' % (look, side), adb('exec-out', 'cat', path, binary=True), 420)
        elif path.endswith('.json') and 'PRIMARY' in path:
            reason(path)


def viewfinder(seen):
    """The app keeps records that it may not write beside the photos: where the viewfinder's colours come from."""
    home = '/data/data/%s/files/m9diag_spool' % APP
    for path in sorted(set(sh('find %s -type f' % home).split()) - seen):
        seen.add(path)
        if not re.search(r'LIVEPAIR|PRIMARY|CAMERA_START', path):
            continue
        try:
            record = json.loads(sh('cat "%s"' % path, limit=90))
        except ValueError:
            continue
        rows = {}
        def walk(o, at=''):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, at + '.' + k)
            elif re.search(r'(gains|matrix\w*|neutral\w*|white\w*|ready|reason|error|curveOutputError|logicalId|physicalId|requestedId)$', at, re.I):
                rows.setdefault(re.sub(r'.*\.', '', at) + '=' + str(o)[:170], at[-70:])
        walk(record)
        say('   KEPT', os.path.basename(path)[-70:], len(rows))
        for row, at in list(rows.items())[:45]:
            say('      ', at, '|', row)


def reason(path):
    """Everything in a photo's record that says something went wrong."""
    try:
        record = json.loads(sh('cat "%s"' % path, limit=90))
    except ValueError:
        return say('   RECORD unreadable', path)
    def walk(o, at=''):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, at + '.' + k)
        elif isinstance(o, str) and re.search(r'(error|failure|exception|reason)$', at, re.I) and o and len(rows) < 25:
            rows.append((at[-90:], o[:200]))
    rows = []
    walk(record)
    say('   RECORD', os.path.basename(path), len(rows), 'notes')
    for at, o in rows:
        say('      ', at, '=', o)


say('ROOT', adb('root').strip())  # the installer is no debug build, so its settings can only be written by root
adb('wait-for-device')
say('ANDROID', sh('getprop ro.build.version.release').strip(), sh('getprop ro.product.brand').strip(), sh('getprop ro.product.model').strip())
open(os.path.join(out, 'cameras.txt'), 'w').write(sh('dumpsys media.camera'))
sh('settings put global hide_error_dialogs 1; settings put secure immersive_mode_confirmations confirmed; input keyevent 82')
say('INSTALL', adb('install', '--no-incremental', '-t', '-g', glob.glob(os.path.join(installer, '*.apk'))[0], limit=300).strip()[-300:])
kept = set()
for look in looks:
    sh('am force-stop ' + APP)
    # Every look starts with the back camera.
    sh("sed -i '/name=\"camera_id\"/d' /data/data/%s/shared_prefs/_cameras.xml" % APP)
    settings(look)
    sh('logcat -c')
    say('=====', look, sh('am start -W -n ' + START).replace('\n', ' ')[-150:])
    time.sleep(14)
    for side in ('back', 'front'):
        text = page()
        if 'package="%s"' % APP not in text:
            say('   the app is not on the screen', words(text))
            departed()
            break
        if side == 'front':
            flip = middle(text, 'flip_camera_button')
            if not flip:
                say('   no flip button', words(text))
                continue
            sh('input tap %d %d' % flip)
            time.sleep(9)
            text = page()
        say('---', look, side, words(text))
        show('%s_%s_screen' % (look, side), adb('exec-out', 'screencap', '-p', binary=True), 420)
        shoot(look, side, text)
        if side == 'front':
            # The same with the phone on its left side: the photo has to lie as well, and stand upright.
            say('SENSOR', adb('emu', 'sensor', 'set', 'acceleration', '9.8:0:0').strip(), adb('emu', 'sensor', 'get', 'acceleration').strip())
            time.sleep(4)
            shoot(look, 'front_sideways', page())
            adb('emu', 'sensor', 'set', 'acceleration', '0:9.8:0')
        viewfinder(kept)
    log = sh('logcat -d -v time')
    open(os.path.join(out, look + '.log'), 'w').write(log)
    complaints(log)
