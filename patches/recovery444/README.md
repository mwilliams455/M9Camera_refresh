# M9Cam 4.44 · Crash recovery

Adapt [PhotonCamera de283ac](https://github.com/eszdman/PhotonCamera/commit/de283ac9caa12e4a1d5a5ff7603c613c1a76daa0)
on top of the accepted 4.43 gallery build.

The launcher, report screen and dedicated report provider run in the private
Android recovery process. Camera modules stay in the main process. An unlocked
launcher start offers the latest pending report before starting the camera.
Secure and external capture intents keep their direct route into the camera.

The Java handler records an exception in private storage before passing it on.
M9RenderCrash1D keeps its existing render checkpoints and exit diagnostics.
Up to 300 recent logcat lines from the failing process are requested only with
diagnostics enabled. The native check uses Android 11 or later and considers
only the latest main-process exit from the current install. On Android 12 or
later the report can include a system trace up to 4 MiB when available.

Sharing is optional. The Android chooser receives a read-only URI for a copy
in the report cache. A trace is shared in a ZIP alongside the text. Otherwise
the attachment is a text file. Dismiss removes the pending files and opens
the camera. Previously shared copies older than seven days are removed on
the next share. The regular gallery and benchmark provider is unchanged.

## Verification

The regression suite exercises Java handler chaining, private writes, native
history filtering, trace limits, attachments, secure capture, the launch
decision and dismissal. CrashRecoveryDeviceTest checks process assignments
and reads a synthetic report through the signed app's recovery provider.

On a phone, use the regular launcher after an unexpected exit. Check that
the report can be shared and that dismissing it opens the camera without
bringing the same report back on the next launch. No deliberate crash is
needed for normal testing.
