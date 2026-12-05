# M9Cam 3.92: the M10-R live view keeps its look at 50 MP

A screen recording at 10:08:36 showed the M10-R live view at 50 MP without the M10-R look: the
camera's own picture, through the sRGB curve the live view asks the camera for.

The M10-R live view draws each camera frame with a colour transform built from that frame's
capture result (its tone curve, colour matrix and white-balance gains). It pairs a frame with
its own result, or, when the result has not arrived yet, with a result at most 100 ms older.
Otherwise it falls back to the camera's own picture.

With the 50 MP RAW stream configured, the 15 Ultra reports a preview frame's result long after
the frame. From the photographs' sidecars:

| photograph | RAW | newest result when its frame was drawn |
|---|---|---|
| 07:43:48 M9 colour | 12.5 MP | 0 to 33 ms older than the frame |
| 06:32, 07:45:04, 08:49 M9 colour | 50 MP | 266 to 432 ms older |
| 08:56:18 Monochrom | 50 MP | 324 ms older (the result arrived 456 ms after its frame) |

At 50 MP no result within 100 ms of a frame had ever arrived when the frame was drawn, so every
M10-R frame fell back. The M9 colour and Monochrom live views already use the newest result.

## Changes

- **`M10RPreviewState1A.lateForDisplay`** (LATEMETA392): the newest current result before the
  frame, up to 1 s older than it, which arrived in the last 250 ms (so the result stream is
  still running).
- **`M10RPreviewGl1A`**: when the frame has no exact or recent result, and no short grace from
  an exact draw applies, the late result supplies the look. Such a draw
  - is never exact: it sets no plan and does not tell the shutter what was drawn
    (`M10RHostPreview.drawn`);
  - runs no live meter, so the view shows the camera's exposure with the EV you set, which is
    the exposure a 50 MP M10-R photograph is taken at;
  - takes no histogram or centre sample, which would add GPU readbacks and which nothing at the
    shutter reads.
- Status `display_only_late_metadata` and the count `previewLateBindCount` in the preview
  diagnostics.
- **Large-RAW checklist rule 13** (`docs/large-raw-renderers.md`): expect a preview frame's
  result up to half a second after the frame at 50 MP.

## Unchanged

- Every photograph: the M10-R shutter takes its exposure from `M10RHostPreview`, which only an
  exact draw or the latest camera result sets, as before.
- The 12.5 MP live view wherever it showed the look before: an exact, recent (100 ms) or grace
  (120 ms) pairing comes first. Only a frame that showed the camera's own picture now shows the
  look.
- M9 colour and Monochrom.

## Verification

Run `python3 scripts/ci/prepare_392.py DEST` to reconstruct the app.

- `M10RLateMetadataDisplayTest`: a frame 324 ms past its newest result (as at 08:56:18) gets
  that result for display, never a later one; a stalled stream or a result over 1 s old gives
  nothing; a changed look retires older results; a grace from an exact draw still comes first;
  the shutter pair is the camera's latest result.
- `M10RPreviewControlsTest` and `MonoExposureReadinessTest` pass unchanged.

## Still needs a device

- M10-R at 50 MP: the live view shows the M10-R look, as at 12.5 MP.
- M10-R at 12.5 MP: the live view looks as in 3.91.
