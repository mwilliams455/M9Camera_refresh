# M9Cam

M9Cam is an Android camera app, built on [PhotonCamera](https://github.com/eszdman/PhotonCamera),
that renders photos the way a Leica M9 or M Monochrom would: their colour and tone, metering, Auto
ISO, frame lines and controls. It is developed on a Xiaomi 17 Ultra.

## Get the app

Signed test installers are on the [Releases](https://github.com/mwilliams455/M9Camera_refresh/releases)
page, one per version, each with its SHA-256 and verification reports. Every successful build of
`main` publishes its version there. Installers are signed with the same key throughout, so each one
installs over the last.

## How this repository works

This is not an assembled Android project. The app source for each version is rebuilt from pinned
sources and a chain of patch stages:

- `patches/<stage>/` holds one change: `source.patch`, the SHA-256 of every file it touches before
  and after (`source-hashes.json`), fingerprints of the whole tree before and after
  (`source-fingerprints.json`) and a README explaining the change.
- `scripts/ci/prepare_NNN.py DEST` rebuilds version 3.NN in `DEST/PhotonCamera_NNN`, checking every
  stage on the way. For example, `python3 scripts/ci/prepare_368.py /tmp/m9` rebuilds 3.68.
- `scripts/ci/README.md` covers building, testing and packaging, and the history of each version.

## Continuous integration

- `.github/workflows/verify-m9cam-current.yml` builds the newest version on a branch (the highest
  `prepare_NNN.py`). It rebuilds the native libraries and checks them against the accepted ones,
  runs the host checks, every selected test suite and CodeQL, then packages and signs the installer
  and runs a storage test on an emulator. It runs on pushes to `main` and `claude/**` branches and
  on pull requests into `main`.
- `.github/workflows/publish-m9cam-release.yml` publishes each successful `main` build as a release
  tagged `m9cam-<version>`.

A golden render check also runs: fixed RAW scenes go through the M9 colour and Monochrom
renderers, and every output pixel must match pinned values, so a change that alters either
look is caught (`scripts/ci/golden/README.md`).

A new version needs only its patch stage and `prepare_NNN.py`; CI picks it up. Older workflows are
kept, unused, in `.github/workflow-archive/`.

## Layout

| Path | Contents |
| --- | --- |
| `patches/` | Patch stages, one per change, with their READMEs, packagers and host checks |
| `scripts/ci/` | Source reconstruction, test and release scripts |
| `docs/` | Project goals, audits, handoffs and verification records; `docs/notes/` holds earlier device findings and design notes |
| `research/`, `forensics/`, `tools/` | Firmware and image research, and the scripts that reproduce it |
| `reference/`, `payload/` | Reference tests and calibration assets used by patch stages |
| `artifacts/`, `test_evidence/` | Earlier delivered builds and comparison images |
| `firmware/` | Hashes only; see below |

## Leica firmware

No Leica firmware is kept here: not the original update files, not decrypted images and not
anything extracted from them. Research downloads the public originals and decrypts them at run
time. `firmware/README.md` records their SHA-256 and how to rebuild the decrypted image.

## History

Each version's README under `patches/` explains what it changed and why. The README this file
replaced, which covered versions up to 2.81, is `docs/notes/README_2.81.txt`.
