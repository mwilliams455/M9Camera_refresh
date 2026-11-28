# M9Cam 3.53 METERMEMORY — meter once, then remember

Parent: **3.52-settlemeter** (27352). Candidate: **3.53-metermemory** (27353). Test build. It
changes when the preview exposure adjusts, not colour or tone, and no native library changes.

## Why

Three 3.52 recordings on the phone showed:

| Recording | What happened |
|---|---|
| Changing room, fast pans | Held through pans; 5 exposure changes in 17.8 s, each one step |
| Living room, window pan | Held at 1/74 s through the window sweep (3.51 dived 2.8–4.0 EV) |
| Same clip, after a lens switch | About 3 s of wrong exposure: the hold could lock onto an unsettled start-up reading |
| Living room, slow pans | No hold at all: about 26 exposure changes per 10 s, a 1.4-stop creep while still, hunting at the window |

Why the slow-pan clip was so busy:
- **The 3.52 hold needed a fast turn.** It started only above 12°/s; slower turns, and walking,
  never triggered it.
- **When not holding, the phone's AE drove every frame.** The phone's auto-exposure passed
  straight through. The 3.51 steady gate only filters the M9 layer's own quarter-stop moves.

## Changes (switch: M9 settings → Capture → **Settle, then meter**, default on)

1. **Metering memory (`M9MeterMemory1A`).** Once the phone is still, the camera meters and
   keeps that exposure. Before it holds, all of these must be true:
   - the phone's AE reports converged;
   - the live exposure has stayed within 0.1 EV for 250 ms after M9 placement reached its target
     (600 ms when there is no placement decision);
   - the phone is still.
2. **Pans detected by turn, not speed.** The gyroscope's per-axis turn is integrated, so hand
   tremor cancels out and a pan accumulates. Only a net turn of 8° or more from where the
   exposure was metered counts as a new view, however slowly it happens. Flicks that return,
   tremor and small reframing keep the exposure.
3. **One-step re-meters.** Each re-meter fades on screen over 300 ms, as in 3.52. Triggers:

   | Trigger | When it fires |
   |---|---|
   | **Settled after a pan** | After a turn of 8° or more, 300 ms below 4°/s. It waits up to 1 s for the phone's AE to finish adjusting, then jumps to the new target in one step. |
   | **Light changed** | While still, the phone's reading differs from the remembered one by 0.5 EV or more for 0.7 s. Shorter or smaller wobbles are ignored. |
   | **Long pan** | A pan longer than 2.5 s takes one fresh reading mid-pan. It re-meters again when the phone stops. |

4. **Start-up and lens-switch guard.** Nothing is held before the first settled reading, and a
   camera close or lens switch starts afresh. The memory and on-screen fade also reset on
   camera close and on AE-L release.
5. **"AE hold" tag.** The focus status line at the top of the viewfinder shows `| AE hold` while
   the exposure is remembered.

AE-L, tap-metering, manual ISO or shutter and bracketing still take precedence. With the switch
off, metering is continuous.

**Trade-off:** while you hold still, light changes smaller than half a stop are not followed
until you turn to a new view.

## Diagnostics

The render JSON's `meterMemory353` block (recorded at the shutter) has:
- phase and reason;
- gyroscope speed and degrees turned since the last metering;
- the phone reading's difference from the remembered one;
- the last re-meter reason;
- counts of holds and of each re-meter type.

The exposure-plan JSON adds `settleAcquireCount`.

## Evidence

- `M9MeterMemoryTest` (11 tests) covers:
  - start-up holding only after a converged, stable, still reading, and never while raising the
    phone;
  - the longer wait without a placement decision;
  - tremor, flicks and a 6° reframe keeping the exposure;
  - a slow 6°/s pan being held, then re-metered once after convergence, with the new view as the
    anchor;
  - re-metering after a pan even if the AE never converges, within 1.3 s;
  - half-stop light changes re-metering while 0.4 EV and short hunting are ignored;
  - a long pan refreshing once without waiting, then re-metering when it stops;
  - the switch off, tap or AE-L releasing, and a lost lock starting afresh;
  - falling back to the stable reading if no fresh probe arrives;
  - working without a gyroscope (light changes only);
  - the diagnostics.
- `M9AeLockTest` (8), `M9AeLockAutomaticTest` (4) and `M9DisplayEaseTest` (5) still pass on the
  host.
- All changed Java files compile against 3.52 with no new errors.
- CI checks that every native library is section-identical to a 3.52 rebuild.
