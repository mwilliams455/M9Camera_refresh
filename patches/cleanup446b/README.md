# M9Cam 4.46B · Gallery and exposure logs

Build 27448 follows verified 4.46A. The 4.46 preparation script checks each intermediate fingerprint and preserves the existing numeric workflow series. The installer and log header identify 4.46B. The next 4.47 build uses 27449.

The colour and monochrome exposure selectors no longer format the two repeated Dynamic AE Factor and ShutterPriorityCurve messages. ISO, shutter time and step remain in the exact displayed exposure entry. Exposure selection, lens switching, renderers, save paths, warning and error handling and the 4,096-entry limit are unchanged.

Startup and Settings use one launcher alias for the gallery. Android uses the installed application ID as the package and the fully qualified name from the manifest as the component. Hiding disables only the launcher alias. Showing restores its enabled manifest default. The app skips redundant writes and requests that Android leave the process running.

## Device check

1. In M9 or MONO, use Settings → Advanced → App → Hide Gallery Icon. Check the launcher and the in-app gallery. Relaunch M9Cam with the setting on, then turn it off and check that the shortcut returns.
2. Switch lenses, take a photo and share recent logs. Check for the capture exposure, lens events and a successful gallery visibility check. Confirm that the two repeated messages and the missing component error are gone.
