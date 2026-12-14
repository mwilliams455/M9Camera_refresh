# M9Cam 4.46A · Quiet converter logs

4.46A (27447) follows 4.46 (27446). The only change to production Java is the converter's compile-time debug flag. Skipping its per-iteration matrix and colour temperature messages preserves more useful history in the 4,096-entry log buffer. The convergence warning, invalid-input exceptions, camera settings, calculations, export format and buffer limits are unchanged.

The 446 preparation script verifies the original 4.46 stage before applying this patch. The workflow keeps the numeric 4.46 series for native and emulator checks. The APK and diagnostic header use 4.46A. Build codes after this patch advance by one relative to the old formula, starting at 27448 for 4.47.

## Device check

Switch lenses with Lens lock off, take a photo and open Settings → Advanced → Diagnostics and comparisons → Share recent logs. Confirm the new build header, look for lens or capture events and check that debug lines tagged D/Converter are absent. Retain any warnings or errors. The rolling buffer is still bounded, so export promptly.
