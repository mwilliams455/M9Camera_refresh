#!/usr/bin/env python3
"""Put Robolectric's Android runtimes in the local Maven repository before the tests run.

Robolectric downloads the Android framework it runs tests on (android-all-instrumented) from
Maven Central the first time a test needs it, and skips the download when the jar is already in
~/.m2/repository. On hosted runners that download sometimes fails, which fails every test class
on that Android version without running it. This script fetches each runtime the suites use,
from Maven Central or Google's mirror of it, and keeps it only if its SHA-512 matches the value
pinned here. CI caches the result, so later runs need no download.

    fetch_robolectric_runtimes.py [--repo DIR]

A runtime already present with the pinned SHA-512 is left as it is. When the app moves to a
Robolectric release that names its runtimes differently, the tests report "Failed to fetch maven
artifact org.robolectric:android-all-instrumented:<version>": add that version here with the
SHA-512 Maven Central publishes for it (<jar>.sha512).
"""
import argparse
import hashlib
import os
import sys
import time
import urllib.request

GROUP_PATH = 'org/robolectric/android-all-instrumented'
ARTIFACT = 'android-all-instrumented'

# Robolectric 4.16.1. Tests at sdk = 35 use Android 15; one test uses sdk = 28 (Android 9).
RUNTIMES = {
    '15-robolectric-13954326-i7':
        '5fc64ffccf4788154162686b3966ddd63abea8326542c465e2a7f0129fc92770'
        'd0e1e8ddcfabd7f1500e491ec02e3b4104b9e51b61fccd9cf08006c9dc02987c',
    '9-robolectric-4913185-2-i7':
        '24687b9ea919eb20f5e27e47274f2aa711e98eb332d4769d34044a3b4952a713'
        '93831d0a3f61ba726dc8fe220673a76138c11a0716f304999e5b029146fe88eb',
}

REPOSITORIES = (
    'https://repo1.maven.org/maven2',
    'https://maven-central.storage-download.googleapis.com/maven2',
)
ROUNDS = 3


def sha512_of(path):
    digest = hashlib.sha512()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def download(url, dest, expected):
    """Download url to dest; True only if the content has the expected SHA-512."""
    part = dest + '.part'
    digest = hashlib.sha512()
    try:
        request = urllib.request.Request(url, headers={'User-Agent': 'm9cam-ci'})
        with urllib.request.urlopen(request, timeout=60) as response, open(part, 'wb') as out:
            for block in iter(lambda: response.read(1 << 20), b''):
                digest.update(block)
                out.write(block)
    except OSError as error:
        print(f'  {url}: {error}')
        if os.path.exists(part):
            os.remove(part)
        return False
    if digest.hexdigest() != expected:
        print(f'  {url}: SHA-512 {digest.hexdigest()[:16]}... is not the pinned {expected[:16]}...')
        os.remove(part)
        return False
    os.replace(part, dest)
    return True


def fetch(repo_dir, version, expected):
    directory = os.path.join(repo_dir, GROUP_PATH, version)
    jar_name = f'{ARTIFACT}-{version}.jar'
    jar = os.path.join(directory, jar_name)
    if os.path.exists(jar):
        if sha512_of(jar) == expected:
            print(f'{version}: present')
            return True
        print(f'{version}: present but not the pinned SHA-512; fetching again')
        os.remove(jar)
    os.makedirs(directory, exist_ok=True)
    for round_ in range(1, ROUNDS + 1):
        for repository in REPOSITORIES:
            url = f'{repository}/{GROUP_PATH}/{version}/{jar_name}'
            if download(url, jar, expected):
                with open(jar + '.sha512', 'w') as f:
                    f.write(expected)
                print(f'{version}: fetched from {repository}')
                return True
        if round_ < ROUNDS:
            time.sleep(30 * round_)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--repo', default=os.path.expanduser('~/.m2/repository'),
                        help='local Maven repository (default: ~/.m2/repository)')
    args = parser.parse_args()
    missing = [v for v, sha in RUNTIMES.items() if not fetch(args.repo, v, sha)]
    if missing:
        sys.exit('could not fetch Robolectric runtime(s): ' + ', '.join(missing))


if __name__ == '__main__':
    main()
