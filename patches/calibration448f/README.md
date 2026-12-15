# 4.48F · Measure lens switches and verify physical RAW

Open Settings → Advanced → Diagnostics and comparisons → Logical RAW test. Choose the logical camera in the top right. On the Xiaomi 15 Ultra start with Camera 6. Hold the phone still facing a detailed, distant subject in good light. Tap **Test all lenses** once. Let it zoom in and out, then wait for **Complete**. Use **Done** and **Share recent logs**. Camera selection stays manual. For a comparison, repeat with another camera before sharing. **Check RAW** still uses your exact selected zoom.

The diagnostic runs only while this screen is open. No photos or calibration preferences are saved. There is no device-name or ID override. Ordinary zoom, lens lock, rendering and capture stay as in 4.48E.

## What the diagnostic measures

- Sweep the current logical preview in both directions. The grid samples around physical focal-length ratios, starting at the reported minimum and ending at up to twice the longest reachable ratio. A sample needs a known active ID, reported zoom within 1%, distinct camera timestamps, at least four stable frames spanning 230 ms, 460 ms after the request, and a timestamp match to a displayed texture. Missing samples break the switch bracket. Three consecutive gaps end the sweep.
- Prefer the nominal stop if both directions agree there. Otherwise try a point inside a measured range. A one-direction observation is weaker evidence. If no usable measurement exists, try the nominal control. Every new RAW session must independently confirm its preview, including any bounded retries. A matched single control supplies the first choice for subsequent passes. A shifted diagnostic zoom does not establish the field of view of a native lens.
- Bind each eligible physical RAW reader individually, then the widest and longest together for a return trip. An equal-size control can run if a mixed-size pair fails. When every single control passes, query the complete configuration independently, even after a rejected pair. A negative support result skips opening that configuration. With two members the pair already covers the full set. A device error ends the test.
- In the full session, take one diagnostic exposure per stop in focal-length order and back, sharing one logical preview throughout. The camera, selected reader, actual focal length, RAW dimensions, timestamps, physical metadata, and preview and still IDs must agree at every stop. Buffers are closed without writing any files.

## Reading the export

Filter for M9PHYSICAL448F and group by run, logical, open, session and pass. Sweep lines contain actual zoom, direction, active ID and any measured switch interval fromZoom → toZoom. Look at firstTextureMs for the delay to a matched draw and stepGapMs for the largest display interval within that step, including its boundary. RAW steps include capture work. latencyMs measures the wait for RAW and metadata after submission.

Compare nativeZoom with testZoom, then check supported, outcome and complete. For four lenses look for 4/4 singles, a three-shot PAIR and a seven-shot FULL in its own unchanged session. verifiedSet=true applies only to that configuration in those conditions. It does not qualify saved photos, equivalent framing, exposure or smooth motion in the production viewfinder.
