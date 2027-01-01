"""Installs M9Cam on the running simulated phone and writes down what its cameras are and what the app does."""
import glob, os, re, subprocess, sys, time

installer, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
APP = 'com.m9project.m9cam.photon'
summary = open(os.path.join(out, 'summary.txt'), 'w')


def say(*words):
    print(*words, flush=True)
    print(*words, file=summary, flush=True)


def adb(*words, binary=False, limit=120):
    try:
        done = subprocess.run(['adb', *words], capture_output=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return b'' if binary else 'TIMEOUT'
    return done.stdout if binary else (done.stdout + done.stderr).decode('utf-8', 'replace')


def shot(name):
    with open(os.path.join(out, name + '.png'), 'wb') as f:
        f.write(adb('exec-out', 'screencap', '-p', binary=True))
    adb('shell', 'uiautomator', 'dump', '/sdcard/ui.xml')
    page = adb('shell', 'cat', '/sdcard/ui.xml')
    with open(os.path.join(out, name + '.xml'), 'w') as f:
        f.write(page)
    words = [w for w in re.findall(r'(?:text|content-desc)="([^"]+)"', page)]
    say('SCREEN', name, words[:40])
    return page


say('ANDROID', adb('shell', 'getprop', 'ro.build.version.release').strip(), adb('shell', 'getprop', 'ro.product.model').strip(),
    adb('shell', 'getprop', 'ro.product.brand').strip(), adb('shell', 'getprop', 'ro.product.cpu.abilist').strip())
cameras = adb('shell', 'dumpsys', 'media.camera')
open(os.path.join(out, 'cameras.txt'), 'w').write(cameras)
say('CONFIG', adb('shell', 'ls', '/vendor/etc/config', '/vendor/lib64/hw').replace('\n', ' ')[:900])
for line in cameras.splitlines():
    if re.search(r'Number of camera devices|Camera .* static information|Facing|Camera \d+:', line):
        say('  ', line.strip()[:160])
for key in ('availableCapabilities', 'referenceIlluminant', 'colorFilterArrangement', 'physicalIds', 'availableFocalLengths',
            'minimumFocusDistance', 'sensor.orientation', 'pixelArraySize', 'maxRegions'):
    for found in re.finditer(r'android\.[\w.]*' + re.escape(key) + r'[^\n]*\n(?:\s+\[[^\n]*\n){1,3}', cameras):
        say('  ', re.sub(r'\s+', ' ', found.group(0))[:220])
apk = glob.glob(os.path.join(installer, '*.apk'))[0]
say('INSTALL', adb('install', '-t', '-g', apk, limit=300).strip()[-80:])
adb('logcat', '-c')
say('START', adb('shell', 'monkey', '-p', APP, '-c', 'android.intent.category.LAUNCHER', '1').strip()[-80:])
for second in (8, 20):
    time.sleep(12 if second == 20 else 8)
    shot('after_%ds' % second)
log = adb('logcat', '-d', '-v', 'time')
open(os.path.join(out, 'log.txt'), 'w').write(log)
for line in [l for l in log.splitlines() if re.search(r'FATAL|AndroidRuntime|setup failed|CameraIDs|configureFailed|onConfigure', l)][:60]:
    say('  ', line[:260])
