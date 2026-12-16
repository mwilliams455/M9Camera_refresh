# M9Cam 4.48I · Independent telephoto zoom

Use **Settings → Advanced → Diagnostics and comparisons → Logical RAW test → Live zoom**. This experiment only changes the diagnostic session. It saves no images. Normal shooting, renderers and the automatic sweep test are unchanged.

## Phone test

1. Choose a well-lit, stationary subject and start at 1×. Tap the longest focal length. On the Xiaomi 15 Ultra test device this is **99 mm** at **4.13×**. Keep the slider still for a moment.
2. Look for **Native · 99 mm active · RAW ready**. Tap **Check RAW**. Look for **99 mm · Physical RAW verified**. A successful preview alone does not verify the RAW output. If the screen says **99 mm requested · 72 mm active**, leave it there briefly and save the log. Neither the check nor the lock should be enabled in that state.
3. Check **Lock lens** at the bottom right. Zoom past the stop, tap **Unlock**, slide down past 72 mm and back. Check that the highlighted lens follows the visible image. Compare the framing on either side of the stop.
4. Return to 24 mm, lock there, zoom past 99 mm and unlock. Leave the app and return. The session should restore the prior hardware framing with no inherited lock. Share a screen recording and recent logs.

## Request handling

In 4.48H the extra stream reported a centred 989 × 745 crop inside a 4080 × 3072 array at a 4.128× request. A second application of zoom is a hypothesis. That region cannot demonstrate native framing.

A tap on the longest reachable stop tries the bound physical output immediately. Earlier 4.48H shared requests are retained on a continuous sweep until the shared route fails or the stop is selected. The choice is local to a live session. No camera ID, activation threshold or device name is hard-coded.

- **MEMBER** uses only advertised physical request keys. With independent zoom support the parent keeps the selected ratio and the member receives 1×. A supported crop key requests the member's active array. With crop support alone the parent is set to 1×.
- **UNIT** targets only the bound physical surface at 1× with no per-camera settings. The app retains the selected framing and applies only the magnification above the native stop in the viewfinder.
- **SHARED** uses the 4.48H request with a logical and a physical target, without custom physical keys. **LOGICAL** uses just the original logical preview. A failed optional route cannot repeat indefinitely. A lost lock or a failed preview during exposure prevents a silent change of sensor.

The same session retains the logical surface, physical surface and RAW readers. Requests with custom physical keys exclude the logical target because Android leaves simultaneous logical output undefined. See [CameraDevice.createCaptureRequest](https://developer.android.com/reference/android/hardware/camera2/CameraDevice#createCaptureRequest(int,%20java.util.Set%3Cjava.lang.String%3E)).

## Reading the evidence

Filter for **M9PHYSICAL448I** by run, open and session. Check **independentKeys**, **zoomRoute**, **directInvalid**, **directFallback**, **directView**, **liveSettled**, **liveCheck**, **liveRawCrop**, **independentRaw** and **liveSummary**. The parent result is recorded as **reported**. For an isolated request **viewZoom** is calculated from lens geometry, physical crop and view scale. Parent zoom timing is inapplicable there, so **ratioInputMs** is -1. Logical texture gaps include intervals when only the physical output was requested. Use matched frame gaps for continuity.

An isolated preview requires a centred full field within two pixels per edge, unit physical zoom when reported, measured focal length and a physical sensor timestamp matched to the correct texture. The check targets the same member with the same controls, and requires a matching RAW image timestamp, buffer, dimensions, lens, exposure, ISO, calibration and full crop. Its verdict is counted separately from a logical RAW match. This diagnostic establishes metadata and buffer agreement. It cannot establish optical framing or transition smoothness without an on-device comparison.
