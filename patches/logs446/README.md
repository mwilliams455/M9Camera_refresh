# M9Cam 4.46 · Share recent logs

Build 27446 adds on-demand sharing to the verified 4.45 live accents source. This adapts PhotonCamera ESD commits 515b227670aa66d6a536337eb36781ac707efd11 and 12fb9ffeaac739872d11d02ae2549385eddd4816 to M9Cam's existing logger and Android file provider.

## Behaviour

- Open Settings → Advanced → Diagnostics and comparisons → Share recent logs. The same action appears alongside tracking trace export in the fallback settings.
- M9Cam retains up to 4,096 messages or 524,288 UTF-16 code units of log text in the current process. The oldest messages expire first. A single message is limited to 32,768 code units. A process restart clears the buffer.
- This captures the app logger only. The existing private journal, automatic diagnostic export switch, tracking trace and crash recovery are unchanged. No camera, rendering, permission or output changes.
- The action writes a snapshot to a private cache file on a worker thread. The Android chooser offers one read-only text attachment. The text includes build, device, Android version, local timestamps and app messages that may contain paths or other sensitive information. Share only with a trusted recipient.
- On the next export the app attempts to remove previous attachments older than a day and keep at most eight including the new one. Android can clear the cache sooner.

## Phone checks

1. With Save diagnostic files off, switch lenses, take a photo and share recent logs. Check the build header and recent timestamps in the received text.
2. Cancel the chooser and share again. Confirm that the setting is unchanged. Repeat from MONO and M10-R.
3. Return to the camera, enable diagnostic files and confirm the existing diagnostic files and tracking trace are still available.
4. Force-stop the app, reopen it and check that only the new process appears in a fresh export.
