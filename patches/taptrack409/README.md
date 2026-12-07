# Tap-to-track autofocus in 4.09

Tapping an object with **Focus tracking** on now locks more often, and the lock lasts longer. This stage changes only `PatchTracker`, the tap handling in `FocusTrackingController`, and a new `TapSelectRetry` policy, plus one controller test. Person, cat and dog recognition, AF region size and cadence, exposure, colour and capture are unchanged.

## Why taps were lost

The 4.08 tracker matched a fixed 21×21 grey patch and needed a clear winner 4 px or more from the best match. That failed in three common cases:

- **Plain or coloured surfaces.** A car body, a painted wall, or a red toy on a grey table has little brightness texture. On sequences made from the reported toy-car preview, 4.08 refused 54% of tap positions straight away, showing "Tracking lost — tap again".
- **The AF hunt after the tap.** While the lens hunts, the preview blurs. The match then also scores well a few pixels from the best one, so that neighbour counted as a rival. Tracking dropped into a hold and ran out at 850 ms.
- **Re-locking after a hold.** Re-locking needed a wider winning margin (0.115) than tracking (0.08). The search window also stayed where the subject was last confirmed. A subject that drifted during the hold either fell outside the window or never won by enough.

## What changes

`PatchTracker` (revision FOCUSTRACK409):

- Matches luma plus two colour-difference planes (R−Y and B−Y, weighted 0.75). An object as bright as its background is still distinct by colour.
- If the tapped spot is too plain or too repetitive at 21×21, selection tries 1.6×, 2.4× and 3.4× larger patches around the same point. A smooth object is then followed by its outline. A blank frame, stripes and checkerboards are still refused at every size.
- A rival is any match more than one patch radius away, or a nearer peak separated from the best by a correlation valley of at least 0.1. Points on the slope of the best match, as in a blurred frame, are no longer rivals.
- The template adapts 12% per confident frame. It resets to the tapped original when it drifts from it, and a match must still correlate at least 0.5 with the original to be published.
- The search window is centred on the position predicted from recent motion, so a steady pan of up to about 30 px per frame stays in view.
- During a hold, the search window follows the best candidate by at most 8 px per frame. Re-locking uses the same 0.08 margin as tracking, still needs a score of at least 0.86 and still needs two consistent frames. The AF region never moves during a hold. The hold limit is still 850 ms.
- The work per frame is about the same as 4.08: 8–9 ms per update on the build machine, against 9–14 ms.

`FocusTrackingController` and `TapSelectRetry`:

- A tap that cannot be locked on its first preview frame is selected again at the same point on the next frames, for up to 300 ms. The tap often jolts the phone. Until a patch locks, the amber pending box shows and no AF region is sent. 4.08 selected the patch from the first frame only. With person, cat and dog recognition on, a refused tap then waited up to 1.35 s for recognition alone. With recognition off, the tap was lost at once.
- A locked patch is followed with updates. With recognition off, 4.08 re-selected the patch on every frame until the first AF request completed.
- The controller's hold timeout reads `PatchTracker.MAX_OCCLUSION_MS`, which is still 850 ms.

## Evidence

The replay harness uses five preview frames: the reported toy-car screenshot with its tracking overlay removed, and four frames from recorded previews. It makes three 4 s synthetic handheld sequences from each, with known ground truth. They include sinusoidal shake, pan, roll and zoom, motion blur, an AF-hunt blur up to σ 2.2 px after the tap, a refocus blur at 2 s, exposure drift and noise. Every tap position on a grid (177 per sequence) is replayed the way the controller drives the tracker, at its real 10 Hz sampling. A tap counts as lost on retirement or a hold longer than 850 ms. On target means within 12 px of the truth in the 192×256 tracker frame, and off target means more than 24 px from it.

| 2,655 taps | 4.08 | 4.09 tracker | 4.09 with 300 ms retry |
| --- | --- | --- | --- |
| Refused at the tap | 41.6% | 6.3% | 4.3% |
| Kept to the end of the clip | 46.0% | 84.0% | 85.8% |
| Lost later | 12.4% | 9.7% | 9.9% |
| Frames with AF applied | 91.1% | 93.2% | 93.2% |
| Applied frames on target | 100.0% | 100.0% | 99.8% |
| Applied frames off target | 0.02% | 0.00% | 0.00% |

On the toy-car sequences alone, 4.08 kept 33.0% of taps to the end and 4.09 keeps 76.3% (77.4% with the retry).

A second set starts each tap out of focus (σ 3–4.5 px), hunts, then sharpens. On 531 taps over three scenes:

- 4.08 refuses 63.7% and keeps 26.9%.
- 4.09 refuses 9.4% and keeps 80.2%, with 99.9% of applied frames on target.
- With the retry, 4.09 refuses 5.5% and keeps 84.0%, with 98.9% on target and none off target.

Before the retry was added, a 700 ms window was tested. It refused 2.3% of taps but put 0.06% of applied frames off target: a late select lands on whatever is under the tap point by then. The 4.08 tracker with the same 700 ms retry put 2.9% off target, so the retry only makes sense with the new uniqueness test.

## Tests

- `host/PatchTracker409Test` (78 checks) covers:
  - a coloured object as bright as its background
  - a plain object on a plain background
  - a blurred AF hunt during motion
  - drift past the search window during a hold
  - an identical look-alike inside the search window
  - stripes and a colour checkerboard
  - a different object fading in
  - a fast steady pan

  The 4.08 tracker fails the colour, plain-object, drift and pan cases. In the drift case it publishes the look-alike's position.
- `host/TapSelectRetryTest` (14 checks) covers the retry window and its edges.
- `PatchTracker3ATest` (36 checks) is the inherited 3.06 suite: translation, scale, occlusion hold and two-frame recovery, the 850 ms limit, stale frames and invalid taps. It passes unchanged, as do the seven tracker cases in the app's `FocusTrackingTest`.
- `FocusTrackingLifecycleTest` gains a Robolectric case. The first frame is too plain to lock, so the controller shows the pending box and keeps the focus session. It samples the tapped point again on the next frame, then locks and sends an AF region. With the 4.08 controller and tracker this case fails. All four lifecycle tests pass, as do `FocusTrackingAfTest` (7) and `FocusTrackingTest` (7).

`scripts/ci/test_tracking.sh` runs both new host suites whenever `TapSelectRetry.java` is present. `verify_tests.py` then expects four lifecycle tests.

## Limits

The sequences move the whole scene, not a subject against its background. When a small plain object is tracked with a large patch, the patch also contains background. If that object then moves on its own, the tracker can stay with the background. The AF point then behaves like a fixed tap at that place, which is no worse than losing the lock. Nothing here has run on a phone yet. When tracking is finally lost, the AF region still returns to the camera's normal region, as in 4.08.
