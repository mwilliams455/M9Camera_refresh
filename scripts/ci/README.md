# Current M9Cam build and tests

`verify-m9cam-current.yml` builds the newest version on the branch it runs on:
the highest `scripts/ci/prepare_NNN.py` (`current_build.py detect`). It runs on
pushes to main and to `claude/**` branches that touch `patches/`, `scripts/ci/`
or the workflow, on pull requests into main and by hand. A new version needs its
patch stage and prepare script, not a new workflow.

Each run:

- reconstructs every source from 3.44 to the newest and checks each stage's
  fingerprints;
- rebuilds the 3.44 and 3.64 native libraries at the accepted build path and
  runs the native parity checks (3.44 kernels, 3.46 scheduling, 3.49 noise
  cancel, 3.50 vector AMaZE);
- runs the host Java and tracking policy checks, every selected Android suite
  (`verify_tests.py`) and CodeQL on the newest source;
- requires the newest version's native libraries to be identical to 3.64's
  (`native_delta.py ... 364 NNN none`), then packages and signs the installer
  from the 3.13 baseline with `patches/exactperf1a/package.py`, which takes the
  version, parent and stage from the stage report from 3.65 onwards;
- uploads `M9Cam-<version>-installer` (90 days) and runs the shared-storage
  test on an emulator with the signed APK.

The `golden-render` job renders fixed synthetic RAW scenes through the M9 colour and
Monochrom production cores and requires every output pixel to match
`scripts/ci/golden/expected.json` (`scripts/ci/golden/README.md`). It runs in parallel with the
build; if it fails, the workflow fails and no release is published.

Maven Central rate-limits GitHub's hosted runners (HTTP 429), so both Gradle jobs install
`gradle/maven-central-mirror.gradle` as a Gradle init script first: every Maven Central
repository in the build is resolved from Google's mirror of Maven Central instead.

Both jobs also put Robolectric's Android runtimes (android-all-instrumented for Android 15 and 9) in
`~/.m2/repository` before any test runs: from the Actions cache, or fetched once by
`fetch_robolectric_runtimes.py` from Maven Central or Google's mirror of it and kept only if
they match the SHA-512 pinned in that script. Robolectric then never downloads them itself;
when it did, a failed download from Maven Central failed every test class on that Android
version without running it. A Robolectric upgrade that names new runtimes needs them added to
the script.

A version that changes native code fails the 3.64 comparison until its native
parity work is added here, as 3.46 and 3.50 did.

To reproduce locally (the Android and JDK versions are in the workflow):

```sh
python3 scripts/ci/current_build.py detect
install -D -m 644 scripts/ci/gradle/maven-central-mirror.gradle ~/.gradle/init.d/maven-central-mirror.gradle  # optional
python3 scripts/ci/fetch_robolectric_runtimes.py
python3 scripts/ci/prepare_370.py /tmp/m9-current
bash scripts/ci/test_tracking.sh /tmp/m9-current/PhotonCamera_370
python3 scripts/ci/verify_tests.py /tmp/m9-current/PhotonCamera_370 --run
```

## Releases

`publish-m9cam-release.yml` runs after each successful build of main and publishes its signed
installer as a GitHub Release tagged `m9cam-<version>` (for example `m9cam-3.68-zoommeta`) at
the built commit: the APK, `SHA256SUMS.txt` and the packaging, source, test and native
reports. `publish_release.py` checks the APK against the packaging report first, never
replaces an existing release, and marks a release latest only when no released version is
newer. Releases do not expire, unlike the 90-day build artifacts.

To publish an earlier build (including the per-version workflows' installers), run the
workflow by hand on main with that build's run ID. Both triggers need the workflow on main.

## 3.42 baseline

Until 3.67 this workflow reconstructed 3.42-facehighlight1b (version code 27342):

```sh
python3 scripts/ci/prepare_314.py /tmp/m9-342 --adaptive-face-highlight
```

The accepted source descends from 2.95 through the focus and tracking patches.
Reconstruction verifies the models and scoped source digest before applying
the test-only CaptureController fixture. The 2.96 experiment retains its
own historical reconstruction entry point, prepare_source.py.

The workflow runs the tracking policy programs against the reconstructed
classes and checks the selected Android suites against their JUnit XML counts.
It verifies library release resources and runs CodeQL on the same Java/Kotlin
source during Gradle compilation. The verification artifact includes test
reports, source fingerprints, scanned sources and SARIF.

The installer uses the original signing identity and verifies 16 KiB alignment.
The two archives in patches/trackingrecovery1a/baseline contain the 21 native
libraries that differ from or are missing in the Gradle APK. They were extracted
from the signed 3.13 APK (SHA-256
`167393ccfdc25c5d0c232a6012b213b8e5cf1b094ee1a35e540c75faf2e7623c`).
The adjacent manifest pins all 37 native libraries and 301 assets. Packaging
verifies every entry and the signed output. All packaging inputs are available
independently of previous Actions runs.

## 3.43 EXACTPERF1A candidate

`build-m9cam-exactperf1a.yml` reconstructs the performance-only 3.43 candidate with
`prepare_314.py <dest> --exact-perf`, rebuilds the 3.42 parent's native libraries for the
provenance gate, runs the native parity suite and regression tests, and packages the
installer. See patches/exactperf1a/README.md. The workflow above still builds 3.42.
It now runs on manual dispatch only.

## 3.46 JPEGPERF candidate

`build-m9cam-jpegperf346.yml` reconstructs 3.44, 3.45 and the 3.46 candidate with
`prepare_346.py <dest>`. It rebuilds the 3.44 native libraries for the 3.13 provenance gate
and the 3.45 native libraries for the 3.46 delta gate. Then it runs both native parity
suites and the regression tests, and packages the installer. See
patches/jpegperf346/README.md.

## 3.49 JPEGPERF candidate

`build-m9cam-jpegperf349.yml` reconstructs 3.44 through 3.49 with `prepare_349.py <dest>`.
It rebuilds the 3.44 native libraries for the 3.13 provenance gate and the 3.48 libraries
for the delta gate. It runs the 3.46 and 3.49 parity suites and the 3.47 allocation probe,
then the regression tests. It packages the installer and runs the shared-storage suite on an
Android 15 emulator. The 3.46 workflow now runs on manual dispatch only.
See patches/jpegperf349/README.md.

## 3.50 AMAZESIMD test candidate

`build-m9cam-amazesimd350.yml` reconstructs 3.44 through 3.50 with `prepare_350.py <dest>`.
It adds `patches/amazesimd350/host/simd_parity350.py`, which checks that the arm64 vector
AMaZE (under qemu, built with GCC and clang) equals AMaZE's SSE2 path bit for bit, and that
the scalar fallback equals 3.49. The packager checks that only the arm64 `libm9color.so`
carries the vector path. The 3.49 workflow now runs on manual dispatch only.

## 3.51 CENTREMETER test candidate

`build-m9cam-centremeter351.yml` reconstructs 3.44 through 3.51 with `prepare_351.py <dest>`.
3.51 changes only Java and resources. `native_delta.py ... 350 351 none` therefore requires
every native library to match a 3.50 rebuild at the same path. The packager checks that the
centre-metering switch is in the M9 menu only. The 3.50 workflow now runs on manual
dispatch only.

## 3.52 SETTLEMETER test candidate

`build-m9cam-settlemeter352.yml` reconstructs 3.44 through 3.52 with `prepare_352.py <dest>`.
3.52 changes only Java and resources. `native_delta.py ... 351 352 none` therefore requires
every native library to match a 3.51 rebuild at the same path. The packager checks the dex
markers and that the "Settle, then meter" switch is in the M9 menu only. The 3.51 workflow
now runs on manual dispatch only.

## 3.53 METERMEMORY test candidate

`build-m9cam-metermemory353.yml` reconstructs 3.44 through 3.53 with `prepare_353.py <dest>`.
3.53 changes only Java and resources, and deletes the 3.52 motion-hold class and its test.
`native_delta.py ... 352 353 none` therefore requires every native library to match a 3.52
rebuild at the same path. The packager checks the 3.53 dex markers, that the 3.52 motion hold is
gone, and that the "Settle, then meter" switch is in the M9 menu only. The 3.52 workflow now
runs on manual dispatch only.

## 3.54 STEADYSETTLE test candidate

`build-m9cam-steadysettle354.yml` reconstructs 3.44 through 3.54 with `prepare_354.py <dest>`.
3.54 changes only the metering memory's settle test (Java). `native_delta.py ... 353 354 none`
requires every native library to match a 3.53 rebuild. The packager checks that the
speed-based settle is gone. The 3.53 workflow now runs on manual dispatch only.

## 3.55 QUICKHOLD test candidate

`build-m9cam-quickhold355.yml` reconstructs 3.44 through 3.55 with `prepare_355.py <dest>`.
3.55 changes only the metering memory's start-up hold (Java). `native_delta.py ... 354 355 none`
requires every native library to match a 3.54 rebuild. The 3.54 workflow now runs on manual
dispatch only.

## 3.56 METERTIMING test candidate

`build-m9cam-metertiming356.yml` reconstructs 3.44 through 3.56 with `prepare_356.py <dest>`.
3.56 changes only Java and resources. `native_delta.py ... 355 356 none` requires every native
library to match a 3.55 rebuild. The packager checks the 3.56 dex markers and that the
"M9 meter timing" switch is in the M9 menu only. The 3.55 workflow now runs on manual dispatch only.

## 3.57 FASTRECOVER test candidate

`build-m9cam-fastrecover357.yml` reconstructs 3.44 through 3.57 with `prepare_357.py <dest>`.
3.57 changes only the M9 meter timing (Java). `native_delta.py ... 356 357 none` requires every
native library to match a 3.56 rebuild. The 3.56 workflow now runs on manual dispatch only.

## 3.58 MONOTIMING test candidate

`build-m9cam-monotiming358.yml` reconstructs 3.44 through 3.58 with `prepare_358.py <dest>`.
3.58 changes only Java and resources. `native_delta.py ... 357 358 none` requires every native
library to match a 3.57 rebuild. The packager checks the 3.58 dex markers and that the
"M9 meter timing" switch is now in both profile menus. The 3.57 workflow now runs on manual
dispatch only.

## 3.59 AUTOISORULE test candidate

`build-m9cam-autoisorule359.yml` reconstructs 3.44 through 3.59 with `prepare_359.py <dest>`.
3.59 changes only Java and resources (the M9 Auto ISO rule for both profiles).
`native_delta.py ... 358 359 none` requires every native library to match a 3.58 rebuild. The
packager checks the 3.59 dex markers and that the "M9 Auto ISO rule" switch is in both profile
menus. `verify_tests.py` adds `M9AutoIsoRuleTest` (12). The 3.58 workflow now runs on manual
dispatch only.

## 3.60 METERCLEANUP test candidate

`build-m9cam-metercleanup360.yml` reconstructs 3.44 through 3.60 with `prepare_360.py <dest>`.
3.60 removes "Settle, then meter" (3.52-3.55), Java and resources only.
`native_delta.py ... 359 360 none` requires every native library to match a 3.59 rebuild. The
packager requires the removed markers to be absent from the dex and the switch absent from both
menus. `verify_tests.py` drops `M9MeterMemoryTest`, `M9SettleMeterTest` and
`M9AeLockAutomaticTest` when their files are gone. The 3.59 workflow now runs on manual dispatch
only.

## 3.61 DIGITALZOOM test candidate

`build-m9cam-digitalzoom361.yml` reconstructs 3.44 through 3.61 with `prepare_361.py <dest>`.
3.61 adds digital zoom to the M9 colour and Monochrom profiles (Java and resources only).
`native_delta.py ... 360 361 none` requires every native library to match a 3.60 rebuild. The
packager checks the 3.61 dex markers and the "Digital zoom" switch in both profile menus;
`verify_tests.py` adds `M9ZoomTest` (7). The 3.60 workflow now runs on manual dispatch only.

## 3.62 ZOOMHOLD test candidate

`build-m9cam-zoomhold362.yml` reconstructs 3.44 through 3.62 with `prepare_362.py <dest>`.
3.62 adds press-and-hold zoom on the lens buttons (Java only). `native_delta.py ... 361 362 none`
requires every native library to match a 3.61 rebuild. The packager checks the 3.62 dex markers;
`verify_tests.py` adds `M9ZoomHoldTest` (4). The 3.61 workflow now runs on manual dispatch only.

## 3.63 ZOOMWHEEL test candidate

`build-m9cam-zoomwheel363.yml` reconstructs 3.44 through 3.63 with `prepare_363.py <dest>`.
3.63 replaces the straight zoom bar with a zoom wheel and adds a 50 mm / 2x digital preset (Java
and resources only). `native_delta.py ... 362 363 none` requires every native library to match a
3.62 rebuild. The packager checks the 3.63 dex markers and both wheel settings in both menus;
`verify_tests.py` adds `M9ZoomWheelScaleTest` (8). The 3.62 workflow now runs on manual dispatch
only.

## 3.64 WHEELPILL test candidate

`build-m9cam-wheelpill364.yml` reconstructs 3.44 through 3.64 with `prepare_364.py <dest>`.
3.64 keeps the total-zoom pill hidden while the zoom wheel is open (Java and resources only).
`native_delta.py ... 363 364 none` requires every native library to match a 3.63 rebuild. The
3.63 workflow now runs on manual dispatch only.
