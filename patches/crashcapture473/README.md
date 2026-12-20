# M9Cam 4.73 · Crash fix and crash capture

Based on 4.72. The package is unchanged and the version code is 27486. Photos, the live view and every setting are as in 4.72. This stage fixes the crash when an M9 photo is taken in the first seconds after the app opens. It also changes what the app keeps about a crash, and how fast its log reaches the phone's shared storage.

## The crash

On 20 December 2026, 4.72 stopped 5 times between 13:52 and 14:05, according to the logcat taken that afternoon. Each time it was the same:

- Signal 6 (abort) on the `M9PrimaryRender` thread, 4 to 8 seconds after the app started.
- The stack: `M9PrimaryRenderQueue` → `M9R35Renderer.renderAndSavePrimary` → `M9ColourTrial1C.apply` → `trial_variance_parallel` in `libm9color.so` → the OpenMP runtime starting (`__kmp_register_library_startup`) → `__kmp_fatal` → abort.

The same abort happened once on 15 December, 6 seconds after start. Each crash lost the photo being rendered.

**Cause.** Two packaged libraries each link their own copy of the NDK's OpenMP runtime (`libomp.a`): `libm9color.so`, which runs the M9 colour render, and `libncnnMl.so`, which runs the FlowNet and KernelNet networks. Both files carry the runtime and export its 910 `__kmp` symbols. Each copy registers itself in the process when it starts. A copy that starts while another copy is registered aborts with "OMP: Error #15", unless `KMP_DUPLICATE_LIB_OK` is `TRUE`. This is `__kmp_register_library_startup` in LLVM 18's `kmp_runtime.cpp`, the runtime in NDK r27. A statically linked copy removes its registration when the last thread that started it ends.

As the app opens, `PhotonCamera.initModules` starts FlowNet and KernelNet loading on their own threads, and that starts `libncnnMl`'s copy. If an M9 photo is rendered before those threads finish, `libm9color`'s copy starts while `libncnnMl`'s is still registered, and the app aborts. After a crash it is natural to reopen the camera and shoot straight away, so the crash repeated.

**Reproduced off the phone.** On Linux, with NDK r27's x86_64 runtime, two test libraries were each linked with `libomp.a`. A test shim supplied the few Android-only C library symbols. The results:

- A second copy started while the first copy's thread was alive aborted with Error #15.
- Once that thread had ended, the second copy started.
- With `KMP_DUPLICATE_LIB_OK=TRUE`, both copies ran 200 times side by side, with no wrong results.

That test ran on Linux, not on the phone.

## What changed

**Both OpenMP copies are allowed** (`crash/OpenMpCopies473`, `OMPDUP473`). The app class sets `KMP_DUPLICATE_LIB_OK=TRUE` (`android.system.Os.setenv`) as it loads, before any native library can start OpenMP. This happens in every app process. Each library keeps using its own copy: Android loads them as separate libraries, and the crash stack shows `libm9color` calling its own copy. So no render and no network changes. A start-up log line records whether the setting was made.

**Native crash reports carry their own evidence** (`crash/NativeCrashEvidence473`). On the first launch after a native crash, the report (the file shared from the crash screen) now also holds:

- How Android saw the app when it died: on screen or in the background, its memory (PSS and RSS), and the last M9 render step the app had recorded (the same marker as in `M9_RENDER_EXIT` files, for example `render_complete`). This part is always written. It holds no log text.
- **App log before the crash**: the app's own log from 5 minutes before Android recorded the exit to 2 seconds after. It is read from the private log (`files/m9_logs`), and both days are read if the window crosses midnight. A binary search finds the window without reading the whole day. At most 6000 lines or 1.5 MB are kept, newest first.
- **System log for the dead process**: `logcat -d -b main,system,crash --pid=<pid>` from the start of the window. Abort messages (from libc, ART, C++ runtime or the memory allocator) are written by the dying process itself, so they land here if Android still holds them.
- **System crash log**: `logcat -d -b crash` from the start of the window, for crash lines written by other processes on the app's behalf. Android only returns lines the app is allowed to read.

Each logcat call stops after 2 seconds. Each system section keeps at most 3000 lines or 512 KB, newest kept. Any failure is written into the report as a line and never stops the report.

The three log sections are added only while diagnostics are on, as for the Java crash report's log. The report leaves the phone only if it is shared from the crash screen.

**The newest day's log is copied out first** (`util/M9LocalLog1E`). The copy to PhotonLog now takes the newest day first, 1 MB per step instead of 256 KB, still every 5 seconds and only while the camera is open with diagnostics on. A 60 MB day now reaches PhotonLog in about 5 minutes. Older days continue once today's has caught up. Private logs older than 10 days are now removed even if never copied, so private storage stays bounded. Before, they were kept until copied.

## Limits

- The fix lets both OpenMP copies run. It does not remove one of them. One shared runtime, or no OpenMP in one library, would remove the cause. Both mean changing native libraries, and the M9 colour library is kept unchanged, so neither is done here.
- A separate, rarer crash is not changed. It is a bus error (signal 7) inside the object detector's library (`libmediapipe_tasks_jni.so`), seen at 13:50 on 20 December and on 17 and 18 December. That library has no function names, and its cause is not known. The crash capture below keeps its log next time.
- Logs from a crash before 4.73 was installed are not added. The 13:53 crash is too old. Its log can still reach PhotonLog as `log-2026-12-20.txt` with the faster newest-first copy: leave the camera open with diagnostics on for a few minutes.
- The app's log is flushed every second. Up to about a second of the newest lines can be lost at the moment of an abort.
- Android's system log is shared by all apps and fills quickly. The longer the app stays closed after a crash, the less of the system log is left.

## Checks

New `OpenMpCopies473Test` (3): the setting is `KMP_DUPLICATE_LIB_OK=TRUE`, a failed setting is reported and never thrown, and the app class makes it as it loads, before start-up and before the networks start. New `NativeCrashEvidence473Test` (9): journal line recognition, the crash window with stack-frame lines, both days across midnight, the newest lines kept over the caps, an empty section when no log exists, exit details (state, memory, render step), the logcat commands, the tail caps, and a native report with exit details but no logs while diagnostics are off. New `M9LocalLogCopy473Test` (3): today's log is copied before an older backlog in 1 MB steps and every byte is copied once, a refused copy is retried from the same place, and days past 10 days are removed while recent days and today's log stay. `CrashRecoveryTest` (16) and `TrackingTraceExportTest` (4) pass unchanged.

The logcat calls themselves cannot run in host tests. Their first real run is the next crash on the phone.
